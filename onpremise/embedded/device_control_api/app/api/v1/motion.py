"""POST /event/access — AI 서버(고정 카메라)로부터 인원 감지 이벤트 수신 (ADR-029)."""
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

router = APIRouter(prefix="/event", tags=["scan"])

# PLOTTER_EXIT → 클라우드 ZONE_EXIT 로 relay. PLOTTER_ENTER 는 relay 생략.
# ADR-033(2026-05-21 보강): AI 단일 source 가정 — ZONE_EXIT 수신 정의 제거.
# 외부 장비 도입 시 재정의 필요.
_RELAY_MAP: dict[str, str] = {
    "PLOTTER_EXIT": "ZONE_EXIT",
}


class AccessEvent(BaseModel):
    event_type: Literal["PLOTTER_ENTER", "PLOTTER_EXIT"]
    camera_id: str
    plotter_id: str | None = None
    current_person_count: int = 0
    timestamp: datetime


async def _relay_to_backend(payload: AccessEvent) -> None:
    """클라우드 POST /events/access relay. fire-and-forget — 실패해도 무시."""
    relay_type = _RELAY_MAP.get(payload.event_type)
    if relay_type is None:
        return

    body: dict = {
        "event_type": relay_type,
        "camera_id": payload.camera_id,
        "timestamp": payload.timestamp.isoformat(),
    }
    if payload.plotter_id:
        body["plotter_id"] = payload.plotter_id

    url = f"{settings.BACKEND_URL}/api/v1/events/access"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.post(url, json=body)
            log.debug("relay %s → %s status=%d", payload.event_type, url, resp.status_code)
    except Exception:
        log.warning("relay to %s failed (fire-and-forget, 무시)", url, exc_info=True)


_EVENT_LABEL: dict[str, str] = {
    "PLOTTER_ENTER": "ENTER (인원 진입)",
    "PLOTTER_EXIT":  "EXIT  (인원 이탈)",
}


@router.post("/access", status_code=status.HTTP_202_ACCEPTED)
async def post_access_event(
    payload: AccessEvent, request: Request
) -> dict[str, bool]:
    label = _EVENT_LABEL.get(payload.event_type, payload.event_type)
    log.info(
        "[event/access] %s plotter=%s count=%d camera=%s ts=%s",
        label,
        payload.plotter_id or "(none)",
        payload.current_person_count,
        payload.camera_id,
        payload.timestamp.isoformat(),
    )
    asyncio.create_task(_relay_to_backend(payload))

    service = get_motion_service(request)
    await service.handle_event(payload.model_dump())
    return {"accepted": True}
