"""POST /motion/event — AI 추론 서버에서 모션 감지 신호 수신."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Literal

import httpx
from fastapi import APIRouter, Request, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.deps import get_motion_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/motion", tags=["motion"])

# event_type → 클라우드 /events/access event_type 매핑.
# "enter"는 전송하지 않으므로 포함하지 않음.
_RELAY_MAP: dict[str, str] = {
    "exit": "ZONE_EXIT",
    "motion": "ROI_ENTER",
    "motion_detected": "ROI_ENTER",
}


class MotionEvent(BaseModel):
    site_id: str
    zone_id: str
    section_id: str
    event_type: Literal["enter", "exit", "motion"]
    person_count: int
    timestamp: datetime


async def _relay_to_backend(payload: MotionEvent) -> None:
    """클라우드 POST /events/access relay. fire-and-forget — 실패해도 무시."""
    relay_type = _RELAY_MAP.get(payload.event_type)
    if relay_type is None:
        log.debug("event_type=%s: relay 생략", payload.event_type)
        return

    body: dict = {
        "event_type": relay_type,
        "camera_id": settings.CAMERA_ID,
        "timestamp": payload.timestamp.isoformat(),
    }
    if relay_type == "ROI_ENTER":
        body["roi_id"] = payload.section_id

    url = f"{settings.BACKEND_URL}/api/v1/events/access"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.post(url, json=body)
            log.debug("relay %s → %s status=%d", payload.event_type, url, resp.status_code)
    except Exception:
        log.warning("relay to %s failed (fire-and-forget, 무시)", url, exc_info=True)


@router.post("/event", status_code=status.HTTP_202_ACCEPTED)
async def post_motion_event(payload: MotionEvent, request: Request) -> dict[str, bool]:
    # 클라우드 백엔드 relay (fire-and-forget — 실패해도 handle_event는 반드시 실행)
    asyncio.create_task(_relay_to_backend(payload))

    service = get_motion_service(request)
    await service.handle_event(payload.model_dump())
    return {"accepted": True}
