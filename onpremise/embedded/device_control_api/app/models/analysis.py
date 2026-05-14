"""분석 서버 요청/응답 모델.

overview 모드: 촬영 위치에서 전체 아이템 감지 결과
retry 모드: 특정 item_id 재촬영 결과
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AnalysisItem(BaseModel):
    item_id: int
    sku_id: str | None = None          # 분석 서버 반환값 아님 — SKU 매핑 후 채워짐
    barcode: str | None = None
    expiry_date: str | None = None     # YYYY-MM-DD
    read_success: bool
    read_method: str | None = None     # "barcode" | "ocr" | None
    quantity: int = 1
    reason: str | None = None
    # SSS 응답 위치 정보 (수량 계산 로직은 추후)
    view_row_index: int | None = None
    view_col_index: int | None = None
    # v2 save_status 필드
    save_status: str | None = None     # "CONFIRMED" | "PENDING" | "RETRY_REQUIRED" | "SKIPPED"
    save_reason: str | None = None
    column_status: str | None = None   # "SAFE_COLUMN" | "RETRY_COLUMN" | "CLIPPED_COLUMN" | "PAST_CLIPPED_COLUMN"


class AnalysisResponse(BaseModel):
    scan_id: int
    mode: Literal["overview", "retry"]
    section_id: str
    frame_id: int
    next_action: str  # SECTION_FINISH | RETRY | NEXT_AREA | MOVE_*
    next_action_mm: float = 0.0
    reason: str | None = None
    target_item_id: int | None = None

    # overview 전용
    retry_target_ids: list[int] = Field(default_factory=list)
    detected_item_count: int = 0
    read_success_count: int = 0
    read_fail_count: int = 0
    items: list[AnalysisItem] = Field(default_factory=list)

    # v2 save_status 분류 리스트 (overview 전용)
    confirmed_items: list[AnalysisItem] = Field(default_factory=list)
    pending_items: list[AnalysisItem] = Field(default_factory=list)
    retry_items: list[AnalysisItem] = Field(default_factory=list)
    skipped_items: list[AnalysisItem] = Field(default_factory=list)

    # retry 전용
    read_success: bool = False
    item: AnalysisItem | None = None
