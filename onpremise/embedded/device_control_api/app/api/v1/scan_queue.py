"""POST /scan-queue — DCA 자체 스캔 루프 (GPU EC2 SSS 연동, ADR-031).

AI 서버가 스캔 대상 section_id 목록을 제출하면 person_count 확인 후
즉시 또는 대기 후 순서대로 각 section을 스캔하고 결과를 백엔드로 전송한다.

스캔 루프 (section 당):
  1. goto_sec  — jetson.set_position(section_id)
  2. shot_image — jetson.shot_image()
  3. execute_analyze_overview → next_action 분기
     - SECTION_FINISH / None / "" → 종료 (내부에서 백엔드 전송)
     - MOVE_FRONT / MOVE_BACK    → execute_analyze_overview 내부에서 Z 이동 완료 → 재촬영
     - RETRY                     → 각 target_item_id 재촬영 후 overview 재시도
     - MOVE_RIGHT/LEFT/UP/DOWN   → XY 이동 후 재촬영
"""
from __future__ import annotations

import asyncio
import logging
import time

from fastapi import APIRouter, Request, status
from pydantic import BaseModel

from app.core.deps import get_motion_service, get_queue_service
from app.services.motion_service import MotionService

log = logging.getLogger(__name__)
router = APIRouter(tags=["scan-queue"])

_FINISH_ACTIONS = frozenset({"SECTION_FINISH", "", None})
_Z_ACTIONS = frozenset({"MOVE_FRONT", "MOVE_BACK"})
_XY_ACTIONS = frozenset({
    "MOVE_RIGHT", "MOVE_LEFT", "MOVE_UP", "MOVE_DOWN", "NEXT_AREA",
    "MOVE_UP_SECTION", "MOVE_RIGHT_SECTION",
})
_XY_DIR: dict[str, str] = {
    "MOVE_RIGHT":         "+x",
    "MOVE_LEFT":          "-x",
    "MOVE_UP":            "+y",
    "MOVE_DOWN":          "-y",
    "NEXT_AREA":          "+x",
    "MOVE_UP_SECTION":    "+y",
    "MOVE_RIGHT_SECTION": "+x",
}
_MAX_OVERVIEW_FRAMES = 10
_MAX_RETRY_PER_ITEM = 3


class ScanQueueRequest(BaseModel):
    sections: list[int]
    plotter_id: str
    zone_id: str = ""


async def _scan_section(
    section_id: int,
    scan_id: int,
    zone_id: str,
    motion_svc: MotionService,
    jetson,
) -> None:
    log.info("[scan_section] start section_id=%d scan_id=%d", section_id, scan_id)
    await jetson.set_position(str(section_id))
    await asyncio.sleep(5.0)  # 물리 이동 완료 후 진동 안정화 대기 — HW팀 실측 후 조정 가능

    frame_id = 0
    retry_counts: dict[int, int] = {}

    for _ in range(_MAX_OVERVIEW_FRAMES):
        image = await jetson.shot_image()
        try:
            await jetson.z_home()
        except Exception as exc:
            log.error("[scan_section] z_home failed after snap section_id=%d: %s", section_id, exc)
        log.info("[scan_section] overview section_id=%d frame_id=%d", section_id, frame_id)

        response = await motion_svc.execute_analyze_overview(
            image_data=image,
            scan_id=scan_id,
            section_id=section_id,
            frame_id=frame_id,
            zone_id=zone_id,
        )
        frame_id += 1
        action = response.next_action
        log.info(
            "[scan_section] next_action=%s section_id=%d targets=%s",
            action, section_id, response.retry_target_ids,
        )

        if action in _FINISH_ACTIONS:
            break

        if action in _Z_ACTIONS:
            # execute_analyze_overview 내부에서 Z 이동 + sleep 완료 → 재촬영
            continue

        if action == "RETRY":
            for target_id in response.retry_target_ids:
                rc = retry_counts.get(target_id, 0) + 1
                retry_counts[target_id] = rc
                if rc > _MAX_RETRY_PER_ITEM:
                    log.warning(
                        "[scan_section] retry limit reached item_id=%d — 스킵", target_id
                    )
                    continue
                log.info(
                    "[scan_section] retry section_id=%d item_id=%d attempt=%d",
                    section_id, target_id, rc,
                )
                retry_image = await jetson.shot_image()
                try:
                    await jetson.z_home()
                except Exception as exc:
                    log.error("[scan_section] z_home failed after retry snap item_id=%d: %s", target_id, exc)
                await motion_svc.execute_analyze_retry(
                    image_data=retry_image,
                    scan_id=scan_id,
                    section_id=section_id,
                    target_item_id=target_id,
                    retry_count=rc,
                    zone_id=zone_id,
                )
            continue  # retry 완료 후 overview 재시도

        if action in _XY_ACTIONS:
            direction = _XY_DIR[action]
            dist = int(response.next_action_mm or 200)
            log.info("[scan_section] XY move dir=%s dist=%dmm", direction, dist)
            await jetson.move(direction, dist)
            await asyncio.sleep(5.0)  # 물리 이동 완료 후 진동 안정화 대기 — HW팀 실측 후 조정 가능
            continue

        log.warning("[scan_section] unknown action=%s — section 종료", action)
        break

    log.info("[scan_section] done section_id=%d scan_id=%d", section_id, scan_id)


async def _run_scan(
    sections: list[int],
    plotter_id: str,
    zone_id: str,
    motion_svc: MotionService,
    jetson,
) -> dict:
    base_id = int(time.time() * 1000)
    for idx, section_id in enumerate(sections):
        scan_id = base_id + idx * 100_000
        try:
            await _scan_section(section_id, scan_id, zone_id, motion_svc, jetson)
        except Exception:
            log.exception("[run_scan] section_id=%d 실패 — 다음 section 계속", section_id)
    return {"sections": sections, "plotter_id": plotter_id}


@router.post("/scan-queue", status_code=status.HTTP_202_ACCEPTED)
async def post_scan_queue(payload: ScanQueueRequest, request: Request) -> dict:
    queue_svc = get_queue_service(request)
    motion_svc = get_motion_service(request)
    jetson = request.app.state.services["jetson"]
    person_count = await queue_svc.get_person_count(payload.plotter_id)

    log.info(
        "[scan-queue] sections=%s plotter_id=%s person_count=%d",
        payload.sections, payload.plotter_id, person_count,
    )

    asyncio.create_task(
        queue_svc.enqueue_or_execute(
            payload.plotter_id,
            lambda: _run_scan(
                payload.sections,
                payload.plotter_id,
                payload.zone_id,
                motion_svc,
                jetson,
            ),
        )
    )

    queued = person_count > 0
    return {
        "status": "queued" if queued else "accepted",
        "message": "인원 감지 중 — 대기 큐에 등록되었습니다" if queued else "즉시 스캔을 시작합니다",
        "sections": payload.sections,
        "plotter_id": payload.plotter_id,
    }
