"""모션 이벤트 처리 + Section별 타이머 관리 (ADR-014).

상태 모델 (Section 단위):
  person_count    : 현재 ROI 안에 있는 사람 수
  last_motion_at  : 마지막 모션 감지 시각
  delay_task      : 딜레이 대기 중인 asyncio.Task
  scan_task       : 스캔 진행 중인 asyncio.Task

스캔 흐름 (_run_scan):
  set_position → 루프:
    shot_image → analyze_overview → next_action 처리
      SECTION_FINISH : _handle_section_finish → 종료
      RETRY          : _handle_retry per target_item_id → set_position 복귀
      NEXT_AREA/MOVE_*: move(방향, mm) → 계속
  max_iterations=20 초과 시 강제 종료
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import httpx

from app.core.config import Settings
from app.models.analysis import AnalysisItem, AnalysisResponse
from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface
from app.services.interfaces.jetson_client_interface import JetsonClientInterface
from app.services.interfaces.site_config_interface import SiteConfigInterface

log = logging.getLogger(__name__)

_ACTION_TO_DIR: dict[str, str] = {
    "MOVE_RIGHT": "+x",
    "MOVE_LEFT":  "-x",
    "MOVE_UP":    "+y",
    "MOVE_DOWN":  "-y",
    "MOVE_FRONT": "+z",
    "MOVE_BACK":  "-z",
    "NEXT_AREA":  "+x",
}

MAX_ITERATIONS = 20
MAX_RETRY = 3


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
    ):
        self.jetson = jetson
        self.analysis = analysis
        self.settings = settings
        self.scan_repo = scan_repo
        self.site_config = site_config
        self._state: dict[str, SectionState] = {}
        self._lock = asyncio.Lock()

    # ===== 공개 API =====

    async def handle_event(self, event: dict[str, Any]) -> None:
        # roi_id를 section 상태 키로 사용. site_id/zone_id는 클라우드가 매핑으로 결정.
        section_id = event.get("roi_id") or ""
        event_type = event["event_type"]

        async with self._lock:
            state = self._state.setdefault(section_id, SectionState())

            if event_type == "enter":
                state.person_count = 1
                if state.scan_task and not state.scan_task.done():
                    state.scan_task.cancel()
                    log.info("[%s] scan cancelled by re-entry", section_id)
            elif event_type == "exit":
                state.person_count = 0
            elif event_type == "motion_detected":
                state.last_motion_at = datetime.now(timezone.utc)

            if state.delay_task and not state.delay_task.done():
                state.delay_task.cancel()

            if state.person_count == 0:
                state.delay_task = asyncio.create_task(
                    self._wait_then_scan("", "", section_id)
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

    async def _wait_then_scan(
        self, site_id: str, zone_id: str, section_id: str
    ) -> None:
        try:
            await asyncio.sleep(self.settings.DELAY_SECONDS)
        except asyncio.CancelledError:
            return

        async with self._lock:
            state = self._state.get(section_id)
            if not state or state.person_count > 0:
                return
            state.scan_task = asyncio.create_task(
                self._run_scan(site_id, zone_id, section_id)
            )

    async def _run_scan(
        self, site_id: str, zone_id: str, section_id: str
    ) -> None:
        scan_id = f"scan_{uuid.uuid4().hex[:12]}"
        frame_id = 0
        iterations = 0
        last_response: AnalysisResponse | None = None

        try:
            await self.scan_repo.create_scan_session(scan_id, section_id, site_id, zone_id)
            await self.jetson.set_position(section_id)

            while iterations < MAX_ITERATIONS:
                iterations += 1
                jpeg = await self.jetson.shot_image()
                response = await self.analysis.analyze_overview(
                    scan_id=scan_id,
                    section_id=section_id,
                    frame_id=frame_id,
                    image_data=jpeg,
                )
                frame_id += 1
                last_response = response

                await self._process_overview_items(scan_id, section_id, site_id, response)

                next_action = response.next_action

                if next_action == "SECTION_FINISH":
                    await self._handle_section_finish(scan_id, section_id, site_id, response)
                    return

                elif next_action == "RETRY":
                    # v1: retry_target_ids, v2: retry_items — 중복 제거 후 통합
                    target_ids = list(response.retry_target_ids)
                    retry_item_ids = [item.item_id for item in response.retry_items]
                    all_targets = list(dict.fromkeys(target_ids + retry_item_ids))
                    for target_id in all_targets:
                        await self._handle_retry(scan_id, section_id, site_id, target_id)
                    await self.jetson.set_position(section_id)

                elif next_action in _ACTION_TO_DIR:
                    direction = _ACTION_TO_DIR[next_action]
                    await self.jetson.move(direction, int(response.next_action_mm or 0))

                else:
                    log.warning("[%s] unknown next_action=%s, stopping", section_id, next_action)
                    break

            if iterations >= MAX_ITERATIONS:
                log.error(
                    "[%s] max_iterations=%d exceeded, forcing SECTION_FINISH",
                    section_id, MAX_ITERATIONS,
                )
                await self._handle_section_finish(scan_id, section_id, site_id, last_response)

        except asyncio.CancelledError:
            log.info("[%s] scan interrupted, returning HOME", section_id)
            try:
                await self.jetson.home()
            except Exception as e:
                log.warning("[%s] HOME after cancel failed: %s", section_id, e)
            raise
        except Exception:
            log.exception("[%s] scan failed", section_id)
            try:
                await self.jetson.home()
            except Exception:
                pass

    async def _process_overview_items(
        self,
        scan_id: str,
        section_id: str,
        site_id: str,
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
                await self._store_item(scan_id, section_id, site_id, item, retry_count=0)
            for item in response.pending_items:
                log.info(
                    "[%s] PENDING item_id=%d save_reason=%s",
                    section_id, item.item_id, item.save_reason,
                )
            # retry_items는 RETRY next_action 분기에서 처리
            for item in response.skipped_items:
                log.debug("[%s] SKIPPED item_id=%d", section_id, item.item_id)
        else:
            # 하위 호환: save_status 없는 v1 응답 — items 전체 저장
            for item in response.items:
                await self._store_item(scan_id, section_id, site_id, item, retry_count=0)

    async def _store_item(
        self,
        scan_id: str,
        section_id: str,
        site_id: str,
        item: AnalysisItem,
        retry_count: int,
    ) -> None:
        mapped_sku_id: str | None = None
        if item.read_success and item.barcode:
            mapped_sku_id = await self.site_config.lookup_sku_by_barcode(site_id, item.barcode)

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
        section_id: str,
        site_id: str,
        target_item_id: int,
    ) -> None:
        for attempt in range(1, MAX_RETRY + 1):
            jpeg = await self.jetson.shot_image()
            response = await self.analysis.analyze_retry(
                scan_id=scan_id,
                section_id=section_id,
                target_item_id=target_item_id,
                retry_count=attempt,
                image_data=jpeg,
            )

            if response.next_action in _ACTION_TO_DIR:
                direction = _ACTION_TO_DIR[response.next_action]
                await self.jetson.move(direction, int(response.next_action_mm or 0))

            if response.item:
                await self._store_item(
                    scan_id, section_id, site_id, response.item, retry_count=attempt
                )
                if response.item.read_success:
                    log.info(
                        "[%s] retry success item_id=%d attempt=%d",
                        section_id, target_item_id, attempt,
                    )
                    return

        log.warning(
            "[%s] item_id=%d failed after %d retries → UNKNOWN",
            section_id, target_item_id, MAX_RETRY,
        )

    async def _handle_section_finish(
        self,
        scan_id: str,
        section_id: str,
        site_id: str,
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
            "[%s] SECTION_FINISH scan_id=%s items=%d identified=%d unknown=%d",
            section_id, scan_id, len(items), len(identified), len(unknown_items),
        )

        await self._send_scan_result({
            "scan_id": scan_id,
            "site_id": site_id,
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
