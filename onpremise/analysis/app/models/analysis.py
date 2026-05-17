"""SSS 요청/응답 도메인 모델."""
from __future__ import annotations

from pydantic import BaseModel, Field


class AnalysisItem(BaseModel):
    item_id: int
    sku: str | None = None
    barcode: str | None = None
    expiry_date: str | None = None
    read_success: bool
    sku_identified: bool = False
    read_method: str | None = None
    reason: str | None = None
    quantity: int = 1
    # 내부 신뢰도 점수 — DCA 파싱 시 무시됨
    confidence: float = 0.0
    bbox: list[int] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    mode: str
    scan_id: int
    section_id: int
    frame_id: int
    next_action: str
    next_action_mm: float = 0.0
    reason: str | None = None
    target_item_id: int | None = None
    retry_target_ids: list[int] = Field(default_factory=list)
    detected_item_count: int
    read_success_count: int
    read_fail_count: int
    items: list[AnalysisItem] = Field(default_factory=list)
