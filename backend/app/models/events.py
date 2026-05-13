"""POST /events/access Request/Response 모델."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, model_validator


class ZoneAccessEventRequest(BaseModel):
    event_type: Literal["ZONE_EXIT", "ROI_ENTER"]
    camera_id: str
    roi_id: str | None = None
    timestamp: datetime

    @model_validator(mode="after")
    def _roi_required_for_enter(self) -> "ZoneAccessEventRequest":
        if self.event_type == "ROI_ENTER" and not self.roi_id:
            raise ValueError("roi_id is required when event_type is ROI_ENTER")
        return self


class ZoneAccessEventResponse(BaseModel):
    success: bool
    message: str
