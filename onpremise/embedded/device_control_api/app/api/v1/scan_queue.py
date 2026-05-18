"""POST /scan-queue — 첫 섹션 이동 후 SSS 역호출 대기 (enterprise 모드, ADR-039).

AI 서버가 스캔 대상 section_id 목록을 제출하면 person_count 확인 후
즉시 또는 대기 후 goto_sec로 첫 섹션 이동한다.
이후 스캔 루프는 기업 SSS가 /shot-image, /move, /analyze/overview 역호출로 주도한다.
SECTION_FINISH 처리는 /analyze/overview 핸들러(motion_service)에서 수행한다.
"""
from __future__ import annotations

import asyncio
import logging
import time

from fastapi import APIRouter, Request, status
from pydantic import BaseModel

from app.core.deps import get_queue_service

log = logging.getLogger(__name__)
router = APIRouter(tags=["scan"])


class ScanQueueRequest(BaseModel):
    sections: list[int]
    plotter_id: str
    zone_id: str = ""


async def _scan_section(
    section_id: int,
    scan_id: int,
    jetson,
) -> None:
    log.info("[scan_section] start section_id=%d scan_id=%d", section_id, scan_id)
    await jetson.set_position(str(section_id))
    await asyncio.sleep(5.0)  # 물리 이동 완료 후 진동 안정화 대기
    log.info("[scan_section] ready section_id=%d scan_id=%d — SSS 역호출 대기", section_id, scan_id)


async def _run_scan(
    sections: list[int],
    plotter_id: str,
    jetson,
) -> dict:
    base_id = int(time.time() * 1000)
    for idx, section_id in enumerate(sections):
        scan_id = base_id + idx * 100_000
        try:
            await _scan_section(section_id, scan_id, jetson)
        except Exception:
            log.exception("[run_scan] section_id=%d 실패 — 다음 section 계속", section_id)
    return {"sections": sections, "plotter_id": plotter_id}


@router.post("/scan-queue", status_code=status.HTTP_202_ACCEPTED)
async def post_scan_queue(payload: ScanQueueRequest, request: Request) -> dict:
    queue_svc = get_queue_service(request)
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
