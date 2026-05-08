"""내부 수신 도메인 Request/Response 모델.

- POST /internal/scan/result : 분석 서버 → Backend 스캔 결과 수신
- 분석 서버 응답 구조를 1차 검증하며, 기존 service가 읽는 추가 필드는
  `extra="allow"`로 통과시켜 하위호환을 유지한다.
"""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


# ---------- POST /internal/scan/result : Request ----------


class SlotResult(BaseModel):
    """슬롯별 인식 결과 (분석 서버 → Backend)."""
    slot_id: str
    barcode: str | None = None
    ocr_text: str | None = None
    confidence: float | None = None
    read_success: bool


class SlotDepth(BaseModel):
    """슬롯별 Depth 측정값 (mm)."""
    slot_id: str
    depth_mm: float


class ScanResultRequest(BaseModel):
    """분석 서버 스캔 결과 페이로드.

    `extra="allow"`로 site_id/zone_id/section_id 등 추가 필드 통과 허용
    (기존 InternalService가 읽는 키를 깨지 않기 위함).
    """
    model_config = ConfigDict(extra="allow")

    scan_id: int
    mode: str | None = None
    next_action: str | None = None
    next_action_mm: float | None = None
    reason: str | None = None
    target_slot_id: str | None = None
    read_success_count: int = 0
    read_fail_count: int = 0
    slot_results: list[SlotResult] = []
    slot_depth: list[SlotDepth] = []


# ---------- POST /internal/scan/result : Response ----------


class FefoViolation(BaseModel):
    """스캔 처리 중 감지된 FEFO 위반 1건.

    expected_*는 정렬 1순위(가장 짧은 expiry) 배치, actual_*는 실제 피킹된 배치.
    """
    slot_id: str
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
