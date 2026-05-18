"""SSS 요청/응답 도메인 모델 — 기업 SSS 응답 구조 호환."""
from __future__ import annotations

from pydantic import BaseModel, Field


class AnalysisItem(BaseModel):
    item_id: int
    barcode: str | None = None
    expiry_date: str | None = None       # YYYY-MM-DD
    read_success: bool
    read_method: str | None = None       # "barcode" | "contour" | None
    quantity: int = 1
    confidence: float = 0.0
    bbox: list[int] = Field(default_factory=list)   # [x1, y1, x2, y2]
    # 기업 SSS 호환 분류 필드
    save_status: str | None = None       # CONFIRMED | PENDING | RETRY_REQUIRED | SKIPPED
    save_reason: str | None = None
    column_status: str | None = None
    column_reason: str | None = None
    # 클리핑 정보
    is_clipped_left: bool = False
    is_clipped_right: bool = False
    is_clipped_top: bool = False
    is_clipped_bottom: bool = False
    needs_retry: bool = False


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
    # 기업 SSS 호환 분류 리스트
    confirmed_items: list[AnalysisItem] = Field(default_factory=list)
    pending_items: list[AnalysisItem] = Field(default_factory=list)
    retry_items: list[AnalysisItem] = Field(default_factory=list)
    skipped_items: list[AnalysisItem] = Field(default_factory=list)
    confirmed_count: int = 0
    pending_count: int = 0
    retry_count: int = 0
    skipped_count: int = 0
