"""POST /events/access Request/Response 모델."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ZoneAccessEventRequest(BaseModel):
    event_type: Literal["ZONE_EXIT", "PLOTTER_ENTER", "PLOTTER_EXIT"]
    camera_id: str
    plotter_id: str | None = None
    timestamp: datetime


class ZoneAccessEventResponse(BaseModel):
    success: bool
    message: str
