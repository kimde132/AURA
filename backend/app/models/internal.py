"""내부 수신 도메인 Request/Response 모델.

- POST /internal/scan/result : 분석 서버 → Backend 스캔 결과 수신
- 분석 서버 응답 구조를 1차 검증하며, 기타 보조 필드는 `extra="allow"`로 통과시켜
  하위호환을 유지한다.
"""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


# ---------- POST /internal/scan/result : Request ----------


class ScanItem(BaseModel):
    """분석 서버가 보고하는 item 단위 인식 결과 (ADR-020: section_id 기준)."""
    section_id: int
    item_id: int | None = None
    barcode: str | None = None
    ocr_text: str | None = None
    confidence: float | None = None
    read_success: bool
    quantity: int = 1
    expiry_date: str | None = None   # 'YYYY-MM-DD' (expiry_date_string_unify plan)
    read_method: str | None = None
    reason: str | None = None
    retry_count: int = 0


class ScanResultRequest(BaseModel):
    """분석 서버 스캔 결과 페이로드.

    site_id/zone_id/section_id는 명시 필드로 승격됨.
    `extra="allow"`는 분석 서버가 추가하는 보조 필드(detected_item_count 등)를
    안전하게 통과시키기 위함.
    """
    model_config = ConfigDict(extra="allow")

    scan_id: int
    site_id: str
    zone_id: str
    section_id: int
    mode: str | None = None
    next_action: str | None = None
    next_action_mm: float | None = None
    reason: str | None = None
    target_item_id: int | None = None
    read_success_count: int = 0
    read_fail_count: int = 0
    items: list[ScanItem] = []


# ---------- POST /internal/scan/result : Response ----------


class FefoViolation(BaseModel):
    """스캔 처리 중 감지된 FEFO 위반 1건.

    expected_*는 정렬 1순위(가장 짧은 expiry) 배치, actual_*는 실제 피킹된 배치.
    """
    section_id: int
    sku_id: str
    expected_batch_id: str
    expected_expiry: str   # 'YYYY-MM-DD' (expiry_date_string_unify)
    actual_batch_id: str
    actual_expiry: str
    detected_at: datetime


class ScanResultResponse(BaseModel):
    """process_scan_result 응답.

    기존 동작 유지를 위해 집계 필드(scan_id/section_total/identified/unknown)도 함께 반환.
    """
    scan_id: int
    section_total_quantity: int
    identified_quantity: int
    unknown_quantity: int
    event_ids: list[str] = []
    fefo_violations: list[FefoViolation] = []


# ---------- POST /internal/scan/item-update : Response ----------

class ScanItemUpdateResponse(BaseModel):
    item_id: int
    sku_id: str | None = None
    sku_identified: bool


# ---------- POST /internal/scan/{scan_id}/image : Response ----------

class ScanImageUploadResponse(BaseModel):
    scan_id: int
    s3_key: str


# ---------- POST /internal/scan/state : Response ----------

class ScanStateResponse(BaseModel):
    scan_id: int
    status: str   # accepted | moving | scanning | analyzing | finished | error


# ---------- GET/POST/PUT /internal/sections* : Response (DCA SectionResponse 호환) ----------
#
# DCA가 직접 호출 — SuccessResponse 래핑 없이 dict/list 직반환 유지.
# 본 모델은 `response_model` schema 노출용. 응답 본문 키·구조는 `_sec_row()`와 1:1 동일.

class InternalSectionResponse(BaseModel):
    section_id: int
    section_name: str
    section_no: int | None = None    # plotter_sections 매핑 없으면 None
    zone_id: str
    plotter_id: str | None = None
    x_mm: float | None = None
    y_mm: float | None = None
    z_mm: float | None = None
    camera_id: str | None = None
    created_at: datetime
    updated_at: datetime | None = None


# ---------- POST /internal/ai/settings-sync : Response ----------

class AiSettingsSectionMapping(BaseModel):
    section_code: str | None = None
    section_id: int
    section_no: int | None = None     # plotter_sections 매핑 없으면 None


class AiSettingsSyncResponse(BaseModel):
    timezone: str
    delay_sec: int
    section_mappings: list[AiSettingsSectionMapping]
