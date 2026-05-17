"""SSS 요청/응답 도메인 모델."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AnalysisItem(BaseModel):
    item_id: str
    barcode: str | None = None
    quantity: int = 1
    confidence: float
    bbox: list[int] = Field(default_factory=list)  # [x1, y1, x2, y2]


class AnalysisResponse(BaseModel):
    success: bool = True
    scan_id: int
    section_id: str
    detected_item_count: int
    next_action: Literal["SUCCESS", "RETRY", "UNKNOWN"]
    items: list[AnalysisItem] = Field(default_factory=list)
