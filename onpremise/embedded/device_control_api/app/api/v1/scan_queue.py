"""POST /scan-queue — AI 서버(고정 카메라) 전용 스캔 구역 큐 등록 (ADR-031).

AI 서버가 스캔 대상 section_id 목록을 제출하면
QueueService를 통해 person_count 확인 후 즉시 수락 또는 대기 등록.
응답은 fire-and-forget — HTTP 응답은 즉시 반환.
"""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.core.config import settings
from app.core.deps import get_queue_service

router = APIRouter(tags=["scan-queue"])


class ScanQueueRequest(BaseModel):
    sections: list[int]
    plotter_id: str


@router.post("/scan-queue")
async def post_scan_queue(payload: ScanQueueRequest, request: Request) -> dict:
    queue_svc = get_queue_service(request)
    person_count = await queue_svc.get_person_count(payload.plotter_id)

    async def _noop() -> dict:
        return {"sections": payload.sections, "plotter_id": payload.plotter_id}

    asyncio.create_task(
        queue_svc.enqueue_or_execute(payload.plotter_id, _noop)
    )

    queued = person_count > 0
    return {
        "status": "queued" if queued else "accepted",
        "message": "인원 감지 중 — 대기 큐에 등록되었습니다" if queued else "즉시 스캔을 시작합니다",
        "sections": payload.sections,
        "plotter_id": payload.plotter_id,
    }
