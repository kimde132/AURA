"""분석 서버 요청/응답 모델.

overview 모드: 촬영 위치에서 전체 아이템 감지 결과
retry 모드: 특정 item_id 재촬영 결과
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class AnalysisItem(BaseModel):
    item_id: int
    sku_id: str | None = None          # 분석 서버 반환값 아님 — SKU 매핑 후 채워짐
    barcode: str | None = None
    expiry_date: str | None = None     # YYYY-MM-DD
    read_success: bool
    read_method: str | None = None     # "barcode" | "ocr" | None
    quantity: int = 1
    reason: str | None = None
    ocr_text: str | None = None
    # SSS 응답 위치 정보
    view_row_index: int | None = None
    view_col_index: int | None = None
    visual_row_index: int | None = None
    visual_col_index: int | None = None
    row_index: int | None = None
    col_index: int | None = None
    center_x_ratio: float | None = None
    center_y_ratio: float | None = None
    # 클리핑 정보
    is_clipped_left: bool = False
    is_clipped_right: bool = False
    is_clipped_top: bool = False
    is_clipped_bottom: bool = False
    needs_retry: bool = False
    retry_count: int = 0
    # v2 save_status 필드
    save_status: str | None = None     # "CONFIRMED" | "PENDING" | "RETRY_REQUIRED" | "SKIPPED"
    save_reason: str | None = None
    column_status: str | None = None   # "SAFE_COLUMN" | "RETRY_COLUMN" | "CLIPPED_COLUMN" | "PAST_CLIPPED_COLUMN"
    column_reason: str | None = None
    label_bbox: dict | None = None
    barcode_bbox: dict | None = None


class AnalysisResponse(BaseModel):
    scan_id: int
    mode: Literal["overview", "retry"]
    section_id: int | str = 0
    frame_id: int
    next_action: str  # SECTION_FINISH | MOVE_FRONT/BACK | MOVE_LEFT/RIGHT/UP/DOWN | NEXT_AREA | MOVE_*_SECTION (retry는 retry_target_ids 필드)
    next_action_mm: float = 0.0
    reason: str | None = None
    target_item_id: int | None = None

    # overview 전용
    retry_target_ids: list[int] = Field(default_factory=list)
    retry_target_column: int | None = None
    detected_item_count: int = 0
    read_success_count: int = 0
    read_fail_count: int = 0
    items: list[AnalysisItem] = Field(default_factory=list)

    # v2 save_status 분류 리스트 (overview 전용)
    confirmed_items: list[AnalysisItem] = Field(default_factory=list)
    pending_items: list[AnalysisItem] = Field(default_factory=list)
    retry_items: list[AnalysisItem] = Field(default_factory=list)
    skipped_items: list[AnalysisItem] = Field(default_factory=list)
    confirmed_count: int = 0
    pending_count: int = 0
    retry_count: int = 0
    skipped_count: int = 0

    # 시각화 요약 (기업 SSS v2)
    visual_column_summary: dict | None = None
    visual_row_summary: dict | None = None
    horizontal_progress: dict | None = None
    frame_window: dict | None = None

    # retry 전용
    read_success: bool = False
    item: AnalysisItem | None = None

    @field_validator("section_id", mode="before")
    @classmethod
    def coerce_section_id(cls, v: Any) -> int | str:
        """기업 SSS가 section_id를 문자열로 반환하는 경우 int 변환 시도."""
        try:
            return int(v)
        except (TypeError, ValueError):
            return v
