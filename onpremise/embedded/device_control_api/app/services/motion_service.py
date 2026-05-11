"""모션 이벤트 처리 + Section별 타이머 관리 (ADR-014).

상태 모델 (Section 단위):
  person_count    : 현재 ROI 안에 있는 사람 수
  last_motion_at  : 마지막 모션 감지 시각
  delay_task      : 딜레이 대기 중인 asyncio.Task (None 이면 대기 없음)
  scan_task       : 스캔 진행 중인 asyncio.Task (None 이면 스캔 없음)

이벤트 처리 흐름:
  enter   → person_count 갱신, 진행 중 스캔 cancel + HOME, delay 재계산
  exit    → person_count 갱신, person==0 이면 delay 재계산
  motion  → last_motion_at 갱신, person==0 이면 delay 재계산

스캔 흐름 (_run_scan):
  set_position → shot_image → analyze → next_action 있으면 move 후 반복
  next_action 없으면 클라우드 백엔드 POST /internal/scan/result 송신
  진행 중 cancel 되면 HOME 복귀
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import httpx

from app.core.config import Settings
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface
from app.services.interfaces.jetson_client_interface import JetsonClientInterface

log = logging.getLogger(__name__)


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
    ):
        self.jetson = jetson
        self.analysis = analysis
        self.settings = settings
        self._state: dict[str, SectionState] = {}
        self._lock = asyncio.Lock()

    async def handle_event(self, event: dict[str, Any]) -> None:
        site_id = event["site_id"]
        zone_id = event["zone_id"]
        section_id = event["section_id"]
        event_type = event["event_type"]
        person_count = int(event.get("person_count", 0))

        async with self._lock:
            state = self._state.setdefault(section_id, SectionState())

            if event_type == "enter":
                state.person_count = person_count
                # 재진입 시 진행 중 스캔 즉시 취소 (ADR-014 결정 4)
                if state.scan_task and not state.scan_task.done():
                    state.scan_task.cancel()
                    log.info("[%s] scan cancelled by re-entry", section_id)
            elif event_type == "exit":
                state.person_count = person_count
            elif event_type == "motion":
                state.last_motion_at = datetime.now(timezone.utc)

            # 딜레이 타이머는 매 이벤트마다 리셋 (간단·안전)
            if state.delay_task and not state.delay_task.done():
                state.delay_task.cancel()

            if state.person_count == 0:
                state.delay_task = asyncio.create_task(
                    self._wait_then_scan(site_id, zone_id, section_id)
                )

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
        scan_id = int(datetime.now(timezone.utc).timestamp() * 1000)
        slot_results: list[dict[str, Any]] = []
        slot_depth: list[dict[str, Any]] = []

        try:
            await self.jetson.set_position(section_id)
            next_action: str | None = "_start"  # 초기 진입용 sentinel
            while next_action is not None:
                if next_action != "_start":
                    next_action_mm = getattr(self, "_pending_mm", 0) or 0
                    await self.jetson.move(next_action, int(next_action_mm))

                jpeg = await self.jetson.shot_image()
                result = await self.analysis.analyze(jpeg, section_id)
                slot_results.extend(result.get("slot_results", []))
                slot_depth.extend(result.get("slot_depth", []))
                next_action = result.get("next_action")
                self._pending_mm = result.get("next_action_mm")

            await self._send_scan_result({
                "scan_id": scan_id,
                "site_id": site_id,
                "zone_id": zone_id,
                "section_id": section_id,
                "slot_results": slot_results,
                "slot_depth": slot_depth,
                "read_success_count": sum(
                    1 for s in slot_results if s.get("read_success")
                ),
                "read_fail_count": sum(
                    1 for s in slot_results if not s.get("read_success")
                ),
            })
        except asyncio.CancelledError:
            log.info("[%s] scan interrupted, returning HOME", section_id)
            try:
                await self.jetson.home()
            except Exception as e:  # HOME 실패는 로그만
                log.warning("[%s] HOME after cancel failed: %s", section_id, e)
            raise
        except Exception:
            log.exception("[%s] scan failed", section_id)
            try:
                await self.jetson.home()
            except Exception:
                pass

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
