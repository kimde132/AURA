"""내부 수신 도메인 Request/Response 모델.

- POST /internal/scan/result : 분석 서버 → Backend 스캔 결과 수신
- 분석 서버 응답 구조를 1차 검증하며, 기타 보조 필드는 `extra="allow"`로 통과시켜
  하위호환을 유지한다.
"""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


# ---------- POST /internal/scan/result : Request ----------


class SlotResult(BaseModel):
    """분석 서버가 보고하는 item 단위 인식 결과.

    section_id 가 어느 섹션 소속인지, item_id 가 그 섹션 내 임시 식별자(분석 서버 부여).
    (구 slot_id 필드는 section_id 로 통일됨 — slot 개념 제거)
    """
    section_id: str
    item_id: int | None = None
    barcode: str | None = None
    ocr_text: str | None = None
    confidence: float | None = None
    read_success: bool
    expiry_date: date | None = None
    read_method: str | None = None
    reason: str | None = None
    retry_count: int = 0


class SlotDepth(BaseModel):
    """Section 단위 Depth 측정값 (mm). 클래스명은 호환을 위해 유지."""
    section_id: str
    depth_mm: float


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
    section_id: str
    mode: str | None = None
    next_action: str | None = None
    next_action_mm: float | None = None
    reason: str | None = None
    target_item_id: int | None = None    # 구 target_slot_id — 분석 서버 item 단위 추적
    read_success_count: int = 0
    read_fail_count: int = 0
    slot_results: list[SlotResult] = []
    slot_depth: list[SlotDepth] = []


# ---------- POST /internal/scan/result : Response ----------


class FefoViolation(BaseModel):
    """스캔 처리 중 감지된 FEFO 위반 1건.

    expected_*는 정렬 1순위(가장 짧은 expiry) 배치, actual_*는 실제 피킹된 배치.
    """
    section_id: str
    sku_id: str
    expected_batch_id: str
    expected_expiry: date
    actual_batch_id: str
    actual_expiry: date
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
