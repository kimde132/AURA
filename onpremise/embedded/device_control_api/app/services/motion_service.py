"""모션 이벤트 처리 + Section별 타이머 관리 (ADR-014).

상태 모델 (Section 단위):
  person_count    : 현재 ROI 안에 있는 사람 수
  last_motion_at  : 마지막 모션 감지 시각
  delay_task      : 딜레이 대기 중인 asyncio.Task
  scan_task       : 스캔 진행 중인 asyncio.Task

스캔 흐름 (_run_scan):
  camera_id + plotter_id → camera_roi_mappings → section(int PK, section_no, 좌표)
  set_position(section_no) → 루프:
    get_position() → shot_image → analyze_overview → next_action 처리
      SECTION_FINISH : _handle_section_finish → 종료
      RETRY          : _handle_retry per target_item_id → set_position 복귀
      NEXT_AREA/MOVE_*: move(방향, mm) → 계속
  max_iterations=20 초과 시 강제 종료
"""
from __future__ import annotations

import asyncio
import logging
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.core.config import Settings
from app.models.analysis import AnalysisItem, AnalysisResponse
from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface
from app.services.interfaces.jetson_client_interface import JetsonClientInterface
from app.services.interfaces.site_config_interface import SiteConfigInterface
from app.services.section_service import SectionService

log = logging.getLogger(__name__)

_ACTION_TO_DIR: dict[str, str] = {
    "MOVE_RIGHT": "+x",
    "MOVE_LEFT":  "-x",
    "MOVE_UP":    "+y",
    "MOVE_DOWN":  "-y",
    "NEXT_AREA":  "+x",
}

MAX_ITERATIONS = 20
MAX_RETRY = 3
_FALLBACK_SECTION_ID = 0   # MySQL 미연결 또는 매핑 없을 때 fallback (Mock 모드용)


@dataclass
class SectionState:
    person_count: int = 0
    last_motion_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    delay_task: asyncio.Task | None = None
    scan_task: asyncio.Task | None = None


class MotionService:
    def __init__(
        self,
        jetson: JetsonClientInterface,
        analysis: AnalysisServerInterface,
        settings: Settings,
        scan_repo: ScanRepositoryInterface,
        site_config: SiteConfigInterface,
        section_service: Optional[SectionService] = None,
    ):
        self.jetson = jetson
        self.analysis = analysis
        self.settings = settings
        self.scan_repo = scan_repo
        self.site_config = site_config
        self._section_service = section_service
        self._state: dict[str, SectionState] = {}
        self._lock = asyncio.Lock()

    # ===== 공개 API =====

    async def handle_event(self, event: dict[str, Any]) -> None:
        section_key = event.get("roi_id") or ""   # 상태 머신 string 키 (roi_id 그대로 사용)
        camera_id   = event.get("camera_id") or ""
        event_type  = event["event_type"]

        async with self._lock:
            state = self._state.setdefault(section_key, SectionState())

            if event_type == "enter":
                state.person_count = 1
                if state.scan_task and not state.scan_task.done():
                    state.scan_task.cancel()
                    log.info("[%s] scan cancelled by re-entry", section_key)
            elif event_type == "exit":
                state.person_count = 0
            elif event_type == "motion_detected":
                state.last_motion_at = datetime.now(timezone.utc)

            if state.delay_task and not state.delay_task.done():
                state.delay_task.cancel()

            if state.person_count == 0:
                state.delay_task = asyncio.create_task(
                    self._wait_then_scan(camera_id, section_key)
                )

    async def shutdown(self) -> None:
        async with self._lock:
            tasks: list[asyncio.Task] = []
            for state in self._state.values():
                for t in (state.delay_task, state.scan_task):
                    if t and not t.done():
                        t.cancel()
                        tasks.append(t)
        for t in tasks:
            try:
                await t
            except (asyncio.CancelledError, Exception):
                pass

    # ===== 내부 스캔 흐름 =====

    async def _wait_then_scan(self, camera_id: str, section_key: str) -> None:
        try:
            await asyncio.sleep(self.settings.DELAY_SECONDS)
        except asyncio.CancelledError:
            return

        async with self._lock:
            state = self._state.get(section_key)
            if not state or state.person_count > 0:
                return
            state.scan_task = asyncio.create_task(
                self._run_scan(camera_id, section_key)
            )

    async def _run_scan(self, camera_id: str, section_key: str) -> None:
        # 1) camera_roi_mappings → Section 조회 (section_id, section_no, 좌표)
        db_section_id: int = _FALLBACK_SECTION_ID
        section_no_str: str = section_key   # fallback: roi_id as-is (DEVICE_MOCK_MODE)
        zone_id: str = ""
        section_x_mm: Optional[float] = None
        section_y_mm: Optional[float] = None
        section_z_mm: Optional[float] = None
        section_camera_id: Optional[str] = None

        if self._section_service is not None:
            section = await self._section_service.find_section_by_mapping(
                camera_id, self.settings.MQTT_PLOTTER_ID
            )
            if section is None:
                # TODO: camera_roi_mappings 업데이트 후 제거 — 임시 fallback
                log.warning(
                    "[%s] camera_roi_mapping 없음 camera_id=%s plotter_id=%s — fallback section_id=1 (임시)",
                    section_key, camera_id, self.settings.MQTT_PLOTTER_ID,
                )
                db_section_id  = 1
                section_no_str = "1"
            else:
                db_section_id     = section.section_id
                section_no_str    = str(section.section_no)
                zone_id           = section.zone_id
                section_x_mm      = section.x_mm
                section_y_mm      = section.y_mm
                section_z_mm      = section.z_mm
                section_camera_id = section.camera_id
        else:
            log.warning(
                "[%s] SectionService 미연결 — fallback section_id=%d (DEVICE_MOCK_MODE 확인)",
                section_key, _FALLBACK_SECTION_ID,
            )

        scan_id = random.randint(1, 999999)  # int, SSS /analyze/overview 요구사항
        frame_id = 0
        iterations = 0
        last_response: AnalysisResponse | None = None

        try:
            await self.scan_repo.create_scan_session(
                scan_id, str(db_section_id), "", zone_id
            )
            await self.jetson.set_position(section_no_str)

            overview_x_mm: Optional[float] = None
            overview_y_mm: Optional[float] = None

            while iterations < MAX_ITERATIONS:
                iterations += 1

                # 2) 플로터 실시간 좌표 조회 (p_z 신뢰도 낮으므로 overview_z_mm=None)
                try:
                    pos = await self.jetson.get_position()
                    overview_x_mm = pos.get("p_x")
                    overview_y_mm = pos.get("p_y")
                except Exception as exc:
                    log.warning("[%s] get_position 실패: %s", section_key, exc)
                    overview_x_mm = overview_y_mm = None

                jpeg = await self.jetson.shot_image()
                response = await self.analysis.analyze_overview(
                    scan_id=scan_id,
                    section_id=db_section_id,
                    frame_id=frame_id,
                    image_data=jpeg,
                    x_mm=section_x_mm,
                    y_mm=section_y_mm,
                    z_mm=section_z_mm,
                    camera_id=section_camera_id,
                    calibration_id=None,   # HW팀 실측값 공유 전까지 None
                )
                frame_id += 1
                last_response = response

                await self._process_overview_items(scan_id, db_section_id, response)

                next_action = response.next_action

                if next_action == "SECTION_FINISH":
                    await self._handle_section_finish(
                        scan_id, db_section_id, zone_id, response
                    )
                    return

                elif next_action == "RETRY":
                    # v1: retry_target_ids, v2: retry_items — 중복 제거 후 통합
                    target_ids = list(response.retry_target_ids)
                    retry_item_ids = [item.item_id for item in response.retry_items]
                    all_targets = list(dict.fromkeys(target_ids + retry_item_ids))
                    for target_id in all_targets:
                        await self._handle_retry(
                            scan_id, db_section_id, target_id,
                            x_mm=section_x_mm,
                            y_mm=section_y_mm,
                            z_mm=section_z_mm,
                            camera_id=section_camera_id,
                            overview_x_mm=overview_x_mm,
                            overview_y_mm=overview_y_mm,
                        )
                    await self.jetson.set_position(section_no_str)

                elif next_action in _ACTION_TO_DIR:
                    direction = _ACTION_TO_DIR[next_action]
                    dist_mm = max(0, int(response.next_action_mm or 0))
                    # XY 이동 전 Z 복귀 (스펙 §7-3 step 3)
                    if section_z_mm is not None:
                        await self.jetson.move_z("-z", section_z_mm)
                    await self.jetson.move(direction, dist_mm)
                    # XY 이동 후 Z 재상승
                    if section_z_mm is not None:
                        await self.jetson.move_z("+z", section_z_mm)

                else:
                    log.warning("[%s] unknown next_action=%s, stopping", section_key, next_action)
                    break

            if iterations >= MAX_ITERATIONS:
                log.error(
                    "[%s] max_iterations=%d 초과 — 강제 SECTION_FINISH",
                    section_key, MAX_ITERATIONS,
                )
                await self._handle_section_finish(
                    scan_id, db_section_id, zone_id, last_response
                )

        except asyncio.CancelledError:
            log.info("[%s] scan interrupted, returning HOME", section_key)
            try:
                await self.jetson.home()
            except Exception as exc:
                log.warning("[%s] HOME after cancel failed: %s", section_key, exc)
            raise
        except Exception:
            log.exception("[%s] scan failed", section_key)
            try:
                await self.jetson.home()
            except Exception:
                pass

    async def _process_overview_items(
        self,
        scan_id: str,
        section_id: int,
        response: AnalysisResponse,
    ) -> None:
        is_v2 = bool(
            response.confirmed_items
            or response.pending_items
            or response.retry_items
            or response.skipped_items
        )

        if is_v2:
            for item in response.confirmed_items:
                await self._store_item(scan_id, section_id, item, retry_count=0)
            for item in response.pending_items:
                log.info(
                    "[section=%d] PENDING item_id=%d save_reason=%s",
                    section_id, item.item_id, item.save_reason,
                )
            # retry_items는 RETRY next_action 분기에서 처리
            for item in response.skipped_items:
                log.debug("[section=%d] SKIPPED item_id=%d", section_id, item.item_id)
        else:
            # 하위 호환: save_status 없는 v1 응답 — items 전체 저장
            for item in response.items:
                await self._store_item(scan_id, section_id, item, retry_count=0)

    async def _store_item(
        self,
        scan_id: str,
        section_id: int,
        item: AnalysisItem,
        retry_count: int,
    ) -> None:
        mapped_sku_id: str | None = None
        if item.read_success and item.barcode:
            mapped_sku_id = await self.site_config.lookup_sku_by_barcode("", item.barcode)

        await self.scan_repo.upsert_item(scan_id, item.item_id, {
            "scan_id": scan_id,
            "section_id": section_id,
            "sku_id": mapped_sku_id,
            "barcode": item.barcode,
            "expiry_date": item.expiry_date,
            "read_success": item.read_success,
            "sku_identified": mapped_sku_id is not None,
            "read_method": item.read_method,
            "reason": item.reason,
            "quantity": item.quantity,
            "retry_count": retry_count,
            "save_status": item.save_status or "CONFIRMED",
            "save_reason": item.save_reason,
            "column_status": item.column_status,
        })

    async def _handle_retry(
        self,
        scan_id: str,
        section_id: int,
        target_item_id: int,
        x_mm: Optional[float] = None,
        y_mm: Optional[float] = None,
        z_mm: Optional[float] = None,
        camera_id: Optional[str] = None,
        overview_x_mm: Optional[float] = None,
        overview_y_mm: Optional[float] = None,
    ) -> None:
        for attempt in range(1, MAX_RETRY + 1):
            jpeg = await self.jetson.shot_image()
            response = await self.analysis.analyze_retry(
                scan_id=scan_id,
                section_id=section_id,
                target_item_id=target_item_id,
                retry_count=attempt,
                image_data=jpeg,
                x_mm=x_mm,
                y_mm=y_mm,
                z_mm=z_mm,
                camera_id=camera_id,
                calibration_id=None,
                overview_x_mm=overview_x_mm,
                overview_y_mm=overview_y_mm,
                overview_z_mm=None,   # p_z 신뢰도 낮으므로 항상 None
            )

            if response.next_action in _ACTION_TO_DIR:
                direction = _ACTION_TO_DIR[response.next_action]
                await self.jetson.move(direction, int(response.next_action_mm or 0))

            if response.item:
                await self._store_item(
                    scan_id, section_id, response.item, retry_count=attempt
                )
                if response.item.read_success:
                    log.info(
                        "[section=%d] retry success item_id=%d attempt=%d",
                        section_id, target_item_id, attempt,
                    )
                    return

        log.warning(
            "[section=%d] item_id=%d failed after %d retries → UNKNOWN",
            section_id, target_item_id, MAX_RETRY,
        )

    async def _handle_section_finish(
        self,
        scan_id: str,
        section_id: int,
        zone_id: str,
        last_response: AnalysisResponse | None,
    ) -> None:
        now = datetime.now(timezone.utc)
        items = await self.scan_repo.get_items(scan_id)

        identified = [i for i in items if i.get("sku_identified")]
        unknown_items = [i for i in items if not i.get("sku_identified")]

        sku_quantities: dict[str, int] = {}
        for item in items:
            key = item.get("sku_id") or "UNKNOWN"
            sku_quantities[key] = sku_quantities.get(key, 0) + item.get("quantity", 1)

        summary: dict[str, Any] = {
            "status": "FINISHED",
            "finished_at": now.isoformat(),
            "section_total_quantity": len(items),
            "identified_quantity": len(identified),
            "unknown_quantity": len(unknown_items),
        }
        if last_response:
            summary.update({
                "detected_item_count": last_response.detected_item_count,
                "read_success_count": last_response.read_success_count,
                "read_fail_count": last_response.read_fail_count,
            })

        await self.scan_repo.finish_scan_session(scan_id, summary)

        snapshots = [
            {
                "scan_id": scan_id,
                "section_id": section_id,
                "sku_id": sku_id,
                "quantity": qty,
                "captured_at": now.isoformat(),
            }
            for sku_id, qty in sku_quantities.items()
        ]
        await self.scan_repo.save_inventory_snapshots(snapshots)

        log.info(
            "[section=%d] SECTION_FINISH scan_id=%s items=%d identified=%d unknown=%d",
            section_id, scan_id, len(items), len(identified), len(unknown_items),
        )

        await self._send_scan_result({
            "scan_id": scan_id,
            "zone_id": zone_id,
            "section_id": section_id,
            "items": items,
            "snapshots": snapshots,
            **summary,
        })

    async def _send_scan_result(self, payload: dict[str, Any]) -> None:
        url = f"{self.settings.BACKEND_URL}/api/v1/internal/scan/result"
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                log.info(
                    "scan result sent section=%s status=%s",
                    payload.get("section_id"), resp.status_code,
                )
            except Exception:
                log.exception("failed to send scan result to %s", url)
