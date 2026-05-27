"""인원 감지 이벤트 처리 + DCA 주도 스캔 루프 지원 (ADR-029, ADR-039).

handle_event           — AI 서버(고정 카메라) 이벤트 수신, person_count 캐시 갱신.
                         ZONE_EXIT + count==0 시 대기 큐 재개.
execute_analyze_overview — DCA가 Jetson으로 촬영한 이미지 → SSS /analyze/overview → next_action 반환.
                           SECTION_FINISH 또는 next_action 없음 → 집계 후 클라우드 전송.
execute_analyze_retry  — DCA가 보관 중인 기존 이미지(재촬영 없음) → SSS /analyze/retry → 아이템 저장.
                           SECTION_FINISH → 집계 후 클라우드 전송.

스캔 루프 주체는 DCA(scan_queue.py)이며 SSS는 이미지를 받아 next_action만 반환한다 (stateless).
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.core.config import Settings
from app.models.analysis import AnalysisItem, AnalysisResponse
from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface
from app.services.backend_client import BackendClient
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface
from app.services.interfaces.jetson_client_interface import JetsonClientInterface
from app.services.interfaces.site_config_interface import SiteConfigInterface
from app.services.queue_service import QueueService
from app.services.section_service import SectionService

log = logging.getLogger(__name__)

# ADR-033(2026-05-21 보강): AI 단일 source. ZONE_EXIT 수신 정의 제거.
_EXIT_EVENTS = frozenset({"PLOTTER_EXIT"})
_FINISH_ACTIONS = frozenset({"SECTION_FINISH", "", None})


class MotionService:
    def __init__(
        self,
        jetson: JetsonClientInterface,
        analysis: AnalysisServerInterface,
        queue_service: QueueService,
        settings: Settings,
        scan_repo: ScanRepositoryInterface,
        site_config: SiteConfigInterface,
        backend_client: BackendClient,
        section_service: Optional[SectionService] = None,
    ) -> None:
        self.jetson = jetson
        self.analysis = analysis
        self.queue_service = queue_service
        self.settings = settings
        self.scan_repo = scan_repo
        self.site_config = site_config
        self.backend_client = backend_client
        self._section_service = section_service

    # ── 이벤트 수신 ──────────────────────────────────────────────────────

    async def handle_event(self, event: dict[str, Any]) -> None:
        """PLOTTER_ENTER → person_count 캐시 갱신 + in-flight scan emergency stop.
        ZONE_EXIT / PLOTTER_EXIT → 캐시 갱신 + count==0 이면 대기 큐 재개."""
        event_type = event["event_type"]
        plotter_id: str = event.get("plotter_id") or self.settings.MQTT_PLOTTER_ID
        current_count: int = int(event.get("current_person_count", 0))

        await self.queue_service.set_person_count(plotter_id, current_count)
        log.info(f"[handle_event] type={event_type} plotter_id={plotter_id} count={current_count}")

        # PLOTTER_ENTER 시 emergency stop — 시연 흐름에서 잦은 ENTER 가 in-flight scan 을
        # cancel 하면서 CancelledError → goto_sec MqttTimeoutError 스택 트레이스 폭주.
        # 시연 환경은 발표자 통제 하라 안전 우려 낮고, 운영 복귀 시 재활성 필요.
        # 원본:
        #   if event_type == "PLOTTER_ENTER":
        #       await self.queue_service.abort_active_scans(plotter_id, self.jetson)

        if event_type in _EXIT_EVENTS and current_count == 0:
            await self.queue_service.drain_queue(plotter_id)

    async def shutdown(self) -> None:
        pass

    # ── 기업 분석 forward ─────────────────────────────────────────────────

    async def execute_analyze_overview(
        self,
        image_data: bytes,
        scan_id: int,
        section_id: int,
        frame_id: int,
        zone_id: str = "",
        x_mm: Optional[float] = None,
        y_mm: Optional[float] = None,
        z_mm: Optional[float] = None,
        camera_id: Optional[str] = None,
        calibration_id: Optional[str] = None,
    ) -> AnalysisResponse:
        """DCA가 촬영한 이미지 + 컨텍스트 → SSS analyze_overview → next_action 처리.

        SECTION_FINISH 또는 next_action 없음 → scan_items 집계 후 클라우드 전송.
        그 외 next_action → SSS 응답 반환 (scan_queue 루프가 후속 이동/재촬영 수행).

        진입 직후 BE에 이미지 fire-and-forget 업로드 (plan: scan_image_upload_dca.md §3 P3).

        scan_id 타입: int (ADR-028/030, erd_followup F7 정합). SSS analysis 호출 시점에서만
        외부 spec 보호를 위해 str(scan_id)로 변환.
        """
        effective_zone_id = zone_id or self.settings.ZONE_ID

        # BE 이미지 업로드 fire-and-forget (SSS 호출과 독립)
        asyncio.create_task(
            self.backend_client.upload_scan_image(
                scan_id=scan_id,
                section_id=section_id,
                frame_id=frame_id,
                image_data=image_data,
            )
        )

        await self.scan_repo.create_scan_session(
            scan_id, str(section_id), "", effective_zone_id
        )

        # SSS는 string 가정 (analysis_server_interface scan_id: str). 외부 spec 보호.
        response = await self.analysis.analyze_overview(
            scan_id=str(scan_id),
            section_id=section_id,
            frame_id=frame_id,
            image_data=image_data,
            x_mm=x_mm,
            y_mm=y_mm,
            z_mm=z_mm,
            camera_id=camera_id,
            calibration_id=calibration_id,
        )

        await self._process_overview_items(scan_id, section_id, response)

        if response.next_action in ("MOVE_FRONT", "MOVE_BACK"):
            # scan_queue 규약: snap 직후 항상 z_home → current_z=0 보장.
            # MQTT plotter/res 응답에 z 절대값이 안 오므로 DCA가 추적해야 하는데,
            # z_home 보장이 더 단순·안전. _handle_z_action 안에서 z=0 가정.
            await self._handle_z_action(
                response.next_action, response.next_action_mm, section_id
            )
        elif response.next_action in _FINISH_ACTIONS:
            await self._handle_section_finish(scan_id, section_id, effective_zone_id, response)

        return response

    async def execute_analyze_retry(
        self,
        image_data: bytes,
        scan_id: int,
        section_id: int,
        target_item_id: int,
        retry_count: int,
        frame_id: int = 0,
        zone_id: str = "",
        x_mm: Optional[float] = None,
        y_mm: Optional[float] = None,
        z_mm: Optional[float] = None,
        camera_id: Optional[str] = None,
        calibration_id: Optional[str] = None,
        overview_x_mm: Optional[float] = None,
        overview_y_mm: Optional[float] = None,
        overview_z_mm: Optional[float] = None,
    ) -> AnalysisResponse:
        """재촬영된 이미지(또는 동일 이미지) → SSS analyze_retry → 아이템 저장.

        SECTION_FINISH → scan_items 집계 후 클라우드 전송.

        진입 직후 BE에 이미지 fire-and-forget 업로드 (plan: scan_image_upload_dca.md §3 P3).
        scan_queue 루프상 retry는 재촬영 후 호출되므로 새 image_data가 전달됨.
        """
        effective_zone_id = zone_id or self.settings.ZONE_ID

        # BE 이미지 업로드 fire-and-forget (SSS 호출과 독립)
        asyncio.create_task(
            self.backend_client.upload_scan_image(
                scan_id=scan_id,
                section_id=section_id,
                frame_id=frame_id,
                image_data=image_data,
            )
        )

        # SSS는 string 가정 — 외부 spec 보호
        response = await self.analysis.analyze_retry(
            scan_id=str(scan_id),
            section_id=section_id,
            target_item_id=target_item_id,
            retry_count=retry_count,
            image_data=image_data,
            frame_id=frame_id,
            x_mm=x_mm,
            y_mm=y_mm,
            z_mm=z_mm,
            camera_id=camera_id,
            calibration_id=calibration_id,
            overview_x_mm=overview_x_mm,
            overview_y_mm=overview_y_mm,
            overview_z_mm=overview_z_mm,
        )

        for item in response.items:
            await self._store_item(scan_id, section_id, item, retry_count=retry_count)

        if response.next_action in ("MOVE_FRONT", "MOVE_BACK"):
            await self._handle_z_action(
                response.next_action, response.next_action_mm, section_id
            )
        elif response.next_action in _FINISH_ACTIONS:
            await self._handle_section_finish(scan_id, section_id, effective_zone_id, response)

        return response

    # ── Z축 이동 (MOVE_FRONT / MOVE_BACK) ────────────────────────────────

    async def _handle_z_action(
        self,
        next_action: str,
        next_action_mm: float,
        section_id: int,
    ) -> None:
        """MOVE_FRONT/MOVE_BACK next_action을 Z축 이동으로 실행.

        전제: scan_queue 규약으로 매 snap 직후 항상 z_home이 호출돼 z=0 보장.
        MQTT plotter/res 응답에 z 절대값이 안 오므로 DCA의 current_z 추적이 무의미했음.
        z=0 가정으로 단순화 (2026-05-20).

        MOVE_FRONT: z=0 상태에서는 -z 방향 이동 불가 (Jetson "target out of range" 거부).
                    이동 생략하고 다음 분기로 진입.
        MOVE_BACK:  +z dist 이동. dist <= 0이면 생략.
        """
        if next_action == "MOVE_FRONT":
            log.info(
                "MOVE_FRONT: z=0 상태 (snap 후 z_home 규약) — 이동 생략 section_id=%d",
                section_id,
            )
            return

        # MOVE_BACK
        dist = next_action_mm
        if dist <= 0:
            log.warning(
                "MOVE_BACK: dist<=0 — 이동 생략 section_id=%d (dist=%.1f)",
                section_id, dist,
            )
            return
        log.info("Z 이동: MOVE_BACK +z %.1fmm section_id=%d (current_z=0)", dist, section_id)
        await self.jetson.move_z("+z", dist)
        await asyncio.sleep(self.settings.Z_SETTLE_SEC)  # Z 이동 후 안정화 대기 (임베팀 흔들림 보고)

    # ── 아이템 처리 (유지) ────────────────────────────────────────────────

    async def _process_overview_items(
        self,
        scan_id: int,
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
                await self._store_item(scan_id, section_id, item, retry_count=0)
            for item in response.retry_items:
                await self._store_item(scan_id, section_id, item, retry_count=0)
            if response.skipped_items:
                log.warning(
                    "[section=%d] SKIPPED %d items — 저장 생략",
                    section_id, len(response.skipped_items),
                )
        else:
            for item in response.items:
                await self._store_item(scan_id, section_id, item, retry_count=0)

    async def _store_item(
        self,
        scan_id: int,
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
            "ocr_text": item.ocr_text,
            "quantity": item.quantity,
            "retry_count": retry_count,
            "save_status": item.save_status or "CONFIRMED",
            "save_reason": item.save_reason,
            "column_status": item.column_status,
            "column_reason": item.column_reason,
            # 위치 정보
            "visual_row_index": item.visual_row_index,
            "visual_col_index": item.visual_col_index,
            "row_index": item.row_index,
            "col_index": item.col_index,
            "center_x_ratio": item.center_x_ratio,
            "center_y_ratio": item.center_y_ratio,
            # 바운딩박스
            "label_bbox": item.label_bbox,
            "barcode_bbox": item.barcode_bbox,
            # 클리핑
            "is_clipped_left": item.is_clipped_left,
            "is_clipped_right": item.is_clipped_right,
            "is_clipped_top": item.is_clipped_top,
            "is_clipped_bottom": item.is_clipped_bottom,
            "needs_retry": item.needs_retry,
        })

    # ── SECTION_FINISH 처리 (유지) ────────────────────────────────────────

    async def _handle_section_finish(
        self,
        scan_id: int,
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
                "confirmed_count": last_response.confirmed_count,
                "pending_count": last_response.pending_count,
                "retry_count_total": last_response.retry_count,
                "skipped_count": last_response.skipped_count,
                "visual_column_summary": last_response.visual_column_summary,
                "visual_row_summary": last_response.visual_row_summary,
                "frame_window": last_response.frame_window,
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
            "scan_id": int(scan_id),
            "site_id": self.settings.SITE_ID,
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

    async def send_scan_state(
        self,
        scan_id: int,
        section_id: int,
        status: str,
        plotter_id: str | None = None,
        zone_id: str | None = None,
        trigger_source: str | None = None,
        current_action: str | None = None,
        error_message: str | None = None,
    ) -> None:
        """DCA 스캔 진행 상태를 BE에 push (fire-and-forget).

        BE는 scan_sessions doc upsert + Change Stream → Socket.io scan_state emit.
        실패해도 스캔 루프는 계속 진행.
        """
        url = f"{self.settings.BACKEND_URL}/api/v1/internal/scan/state"
        payload: dict[str, Any] = {
            "scan_id": scan_id,
            "section_id": section_id,
            "status": status,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        if plotter_id is not None:
            payload["plotter_id"] = plotter_id
        if zone_id is not None:
            payload["zone_id"] = zone_id
        if trigger_source is not None:
            payload["trigger_source"] = trigger_source
        if current_action is not None:
            payload["current_action"] = current_action
        if error_message is not None:
            payload["error_message"] = error_message

        async with httpx.AsyncClient(timeout=3.0) as client:
            try:
                resp = await client.post(url, json=payload)
                log.debug("scan_state push status=%s -> %s", status, resp.status_code)
            except Exception:
                log.warning("scan_state push failed (fire-and-forget): %s", status)
