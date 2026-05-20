"""POST /events/access Request/Response 모델."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ZoneAccessEventRequest(BaseModel):
    # ADR-033(2026-05-21 보강): DCA가 PLOTTER_EXIT → ZONE_EXIT 변환 후 relay.
    # PLOTTER_*는 클라우드 BE 직접 호출 시나리오 없음 (ADR-026 DCA 단일 창구) — Literal에서 제거.
    event_type: Literal["ZONE_EXIT"]
    camera_id: str
    plotter_id: str | None = None
    timestamp: datetime


class ZoneAccessEventResponse(BaseModel):
    success: bool
    message: str
