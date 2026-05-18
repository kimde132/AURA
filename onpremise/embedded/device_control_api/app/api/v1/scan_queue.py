"""POST /scan-queue — DCA 스캔 루프 (enterprise 모드, ADR-039).

AI 서버가 스캔 대상 section_id 목록을 제출하면 person_count 확인 후
즉시 또는 대기 후 첫 섹션 이동.
DCA가 snap(1회) + analyze/overview를 최초 forward.
이후 next_action 분기:
  MOVE_* → 이동 후 재촬영(1회) + overview 재호출
  RETRY  → 기존 이미지 재사용, snap 없음
  SECTION_FINISH → 종료
"""
from __future__ import annotations

import asyncio
import logging
import time

from fastapi import APIRouter, Request, status
from pydantic import BaseModel

from app.core.deps import get_motion_service, get_queue_service

log = logging.getLogger(__name__)
router = APIRouter(tags=["scan"])

MAX_ITERATIONS = 20

_XY_ACTIONS = frozenset({
    "MOVE_RIGHT", "MOVE_LEFT", "MOVE_UP", "MOVE_DOWN",
    "NEXT_AREA", "MOVE_RIGHT_SECTION", "MOVE_UP_SECTION",
})
_XY_ACTION_TO_DIR: dict[str, str] = {
    "MOVE_RIGHT":         "+x",
    "MOVE_LEFT":          "-x",
    "MOVE_UP":            "+y",
    "MOVE_DOWN":          "-y",
    "NEXT_AREA":          "+x",
    "MOVE_RIGHT_SECTION": "+x",
    "MOVE_UP_SECTION":    "+y",
}


class ScanQueueRequest(BaseModel):
    sections: list[int]
    plotter_id: str
    zone_id: str = ""


async def _scan_section(
    section_id: int,
    scan_id: int,
    jetson,
    motion_svc,
) -> None:
    log.info("[scan_section] start section_id=%d scan_id=%d", section_id, scan_id)

    # 1. goto_sec → MQTT Future resolve (Jetson 이동 완료 응답) + 진동 안정화
    await jetson.set_position(str(section_id))
    await asyncio.sleep(5.0)
    log.info("[scan_section] 이동 완료 section_id=%d — snap 시작", section_id)

    # 2. snap 1회 — 섹션 도착 후 정지 상태에서 촬영
    image_data = await jetson.shot_image()
    if not image_data:
        log.error("[scan_section] snap 실패 section_id=%d — 섹션 스킵", section_id)
        return

    # 3. z_home (실패해도 스캔 계속)
    try:
        await jetson.z_home()
    except Exception:
        log.error("[scan_section] z_home 실패 section_id=%d — 계속 진행", section_id, exc_info=True)

    await asyncio.sleep(2.0)

    # 4. overview 1회 forward → SSS
    scan_id_str = str(scan_id)
    zone_id = motion_svc.settings.ZONE_ID
    frame_id = 1

    response = await motion_svc.execute_analyze_overview(
        image_data=image_data,
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        zone_id=zone_id,
    )

    # 5. next_action 분기 루프
    for _iteration in range(MAX_ITERATIONS):
        next_action = response.next_action

        # null/빈 문자열 → SECTION_FINISH 간주
        if not next_action:
            log.warning(
                "[scan] next_action=null — SECTION_FINISH로 처리 (section_id=%d)",
                section_id,
            )
            break  # execute_analyze_overview가 이미 _handle_section_finish 호출

        if next_action == "SECTION_FINISH":
            log.info("[scan_section] SECTION_FINISH section_id=%d", section_id)
            break  # execute_analyze_overview가 이미 _handle_section_finish 호출

        if next_action in ("MOVE_FRONT", "MOVE_BACK"):
            # execute_analyze_overview가 이미 _handle_z_action (move_z + sleep) 호출
            # 새 위치에서 재촬영 후 overview 재호출
            log.info("[scan_section] %s — 재촬영 section_id=%d", next_action, section_id)
            image_data = await jetson.shot_image()
            if not image_data:
                log.error("[scan_section] %s 재촬영 실패 section_id=%d — 강제 종료", next_action, section_id)
                await motion_svc._handle_section_finish(scan_id_str, section_id, zone_id, response)
                return
            frame_id += 1
            response = await motion_svc.execute_analyze_overview(
                image_data=image_data,
                scan_id=scan_id,
                section_id=section_id,
                frame_id=frame_id,
                zone_id=zone_id,
            )
            continue

        if next_action in _XY_ACTIONS:
            dist = response.next_action_mm or 0.0
            direction = _XY_ACTION_TO_DIR[next_action]
            log.info(
                "[scan_section] XY 이동: %s dir=%s dist=%.1fmm section_id=%d",
                next_action, direction, dist, section_id,
            )
            await jetson.move(direction, int(dist))
            await asyncio.sleep(5.0)
            # 새 위치에서 재촬영 후 overview 재호출
            image_data = await jetson.shot_image()
            if not image_data:
                log.error("[scan_section] XY 이동 후 snap 실패 section_id=%d — 강제 종료", section_id)
                await motion_svc._handle_section_finish(scan_id_str, section_id, zone_id, response)
                return
            frame_id += 1
            response = await motion_svc.execute_analyze_overview(
                image_data=image_data,
                scan_id=scan_id,
                section_id=section_id,
                frame_id=frame_id,
                zone_id=zone_id,
            )
            continue

        if next_action == "RETRY":
            retry_ids = response.retry_target_ids
            log.info("[scan_section] RETRY ids=%s section_id=%d", retry_ids, section_id)
            # snap 없음 — 기존 overview 이미지 재사용 (이동 중 촬영 방지)
            for idx, target_id in enumerate(retry_ids):
                retry_resp = await motion_svc.execute_analyze_retry(
                    image_data=image_data,
                    scan_id=scan_id,
                    section_id=section_id,
                    target_item_id=target_id,
                    retry_count=idx + 1,
                    zone_id=zone_id,
                )
                # SECTION_FINISH 시 execute_analyze_retry가 이미 _handle_section_finish 호출
                if not retry_resp.next_action or retry_resp.next_action == "SECTION_FINISH":
                    break
            else:
                # 모든 retry 완료 but SECTION_FINISH 미발생 → 강제 종료
                await motion_svc._handle_section_finish(
                    scan_id=scan_id_str,
                    section_id=section_id,
                    zone_id=zone_id,
                    last_response=None,
                )
            break

        # unknown next_action → 경고 후 강제 종료
        log.warning(
            "[scan_section] unknown next_action=%s section_id=%d — SECTION_FINISH 강제 처리",
            next_action, section_id,
        )
        await motion_svc._handle_section_finish(
            scan_id=scan_id_str,
            section_id=section_id,
            zone_id=zone_id,
            last_response=response,
        )
        break

    else:
        log.warning(
            "[scan_section] MAX_ITERATIONS=%d 초과 — SECTION_FINISH 강제 처리 section_id=%d",
            MAX_ITERATIONS, section_id,
        )
        await motion_svc._handle_section_finish(
            scan_id=scan_id_str,
            section_id=section_id,
            zone_id=zone_id,
            last_response=None,
        )


async def _run_scan(
    sections: list[int],
    plotter_id: str,
    jetson,
    motion_svc,
) -> dict:
    if not sections:
        log.warning("[run_scan] sections 비어있음 — 이동 없음")
        return {"sections": sections, "plotter_id": plotter_id}

    if len(sections) > 1:
        log.warning(
            "[run_scan] sections=%s — 첫 섹션만 이동. 나머지는 SSS/AI 서버 주도.",
            sections,
        )

    section_id = sections[0]
    scan_id = int(time.time() * 1000)
    try:
        await _scan_section(section_id, scan_id, jetson, motion_svc)
    except Exception:
        log.exception("[run_scan] section_id=%d 스캔 실패", section_id)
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
                jetson,
                motion_svc,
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
