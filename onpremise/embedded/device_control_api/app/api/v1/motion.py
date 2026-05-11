"""POST /motion/event — AI 추론 서버에서 모션 감지 신호 수신."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request, status
from pydantic import BaseModel

from app.core.deps import get_motion_service

router = APIRouter(prefix="/motion", tags=["motion"])


class MotionEvent(BaseModel):
    site_id: str
    zone_id: str
    section_id: str
    event_type: Literal["enter", "exit", "motion"]
    person_count: int
    timestamp: datetime


@router.post("/event", status_code=status.HTTP_202_ACCEPTED)
async def post_motion_event(payload: MotionEvent, request: Request) -> dict[str, bool]:
    service = get_motion_service(request)
    await service.handle_event(payload.model_dump())
    return {"accepted": True}
