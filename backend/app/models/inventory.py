"""재고/대시보드 도메인 Request/Response 모델.

- /dashboard/*  KPI 카드·위젯
- /inventory/*  재고 현황·배치·이벤트·수동 보정/입고
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


FefoStatus = Literal["compliant", "violated", "unknown"]


# ---------- /dashboard/inbound, /dashboard/outbound ----------

class FlowKpiResponse(BaseModel):
    """Inbound/Outbound KPI 카드 공통 스키마. change_rate는 0~1 범위."""
    cases: int
    units: int
    change_rate: float


# ---------- /dashboard/validity ----------

class ValidityKpiResponse(BaseModel):
    total_risk_count: int
    critical_count: int
    warning_count: int
    delta_count: int
    base_days: int


# ---------- /dashboard/capacity ----------

StockStatus = Literal[
    "out_of_stock", "critical", "warning", "watch", "normal", "overstock"
]


class CapacityScopeSummary(BaseModel):
    standard_coverage: float       # sum(min(qty, std_qty)) / sum(std_qty), 0~1
    below_baseline_count: int      # standard_qty 미달 SKU 수
    total_shortage_qty: int        # 부족 수량 합계


class CapacityAlertSummary(BaseModel):
    urgent_count: int              # out_of_stock + critical 합


class TopAttentionItem(BaseModel):
    sku_id: str
    display_name: str              # lang에 따라 sku_name_en or sku_name
    stock_status: StockStatus
    current_qty: int
    standard_qty: int
    capacity_rate: float           # current_qty / standard_qty, 0~1+
    section_id: int
    section_name: str
    zone_id: str
    zone_name: str


class CapacityKpiResponse(BaseModel):
    scope_summary: CapacityScopeSummary
    alert_summary: CapacityAlertSummary
    top_attention_list: list[TopAttentionItem]


# ---------- /dashboard/top-items ----------

class TopItem(BaseModel):
    sku_id: str
    display_name: str
    quantity: int
    rank: int


class TopItemsResponse(BaseModel):
    inbound: list[TopItem]
    outbound: list[TopItem]


# ---------- /dashboard/validity-list ----------

class ValidityListItem(BaseModel):
    sku_id: str
    display_name: str
    section_id: int
    section_name: str
    zone_id: str
    zone_name: str
    days_remaining: int            # 음수는 0으로 클램프 — 만료는 status로 표현
    batch_qty: int
    status: Literal["normal", "warning", "critical", "expired"]


class ValidityListResponse(BaseModel):
    items: list[ValidityListItem]


# ---------- GET /inventory/stock ----------

class StockItem(BaseModel):
    """재고 목록 항목.

    - display_name: Accept-Language 헤더 기반 (sku_name_en or sku_name)
    - standard_qty: capacity_settings.standard_qty (구 capacity)
    - capacity_rate: current_qty / standard_qty (0 ~ 1+)
    - stock_status: capacity_rate 기반 6단계 (StockStatus)
    - capacity_status: current_qty - standard_qty (양수=초과, 음수=부족)
    """
    sku_id: str
    display_name: str
    section_id: int
    section_name: str | None = None
    zone_id: str
    zone_name: str | None = None
    current_qty: int
    monthly_consumption: int
    standard_qty: int
    capacity_rate: float
    stock_status: StockStatus
    capacity_status: int
    safety_stock: int
    shortage_qty: int
    fefo_status: FefoStatus
    last_updated_at: datetime | None = None


class StockListResponse(BaseModel):
    items: list[StockItem]
    total_count: int


# ---------- GET /inventory/stock/{sku_id} ----------

class StockDetail(StockItem):
    """단건 SKU 재고 조회. StockItem 필드 + 추가 메타데이터.

    - category : skus.category
    - supplier : skus 테이블에 컬럼 없음 → 항상 null (후속 작업에서 컬럼 추가)
    - uom      : skus.unit 매핑 (개/캡슐/정 등)
    - warehouse_id : site_id 와 동일 (현 단계에서 1 site = 1 warehouse 가정)
    - location_label : "{zone_name} / {section_name}"
    """
    category: str | None = None
    supplier: str | None = None
    uom: str | None = None
    warehouse_id: str | None = None
    location_label: str


# ---------- GET /inventory/zones/{zone_id}/sections ----------

class ZoneSectionItem(BaseModel):
    section_id: int
    section_name: str
    section_code: str | None = None    # FE Q-4 (ADR-030)
    total_qty: int
    standard_qty: int
    capacity_rate: float
    stock_status: StockStatus
    sku_count: int


class ZoneSectionsResponse(BaseModel):
    items: list[ZoneSectionItem]


# ---------- GET /inventory/zones/{zone_id}/sections/{section_id} ----------

class SectionDetailSkuItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: int
    standard_qty: int
    capacity_rate: float
    stock_status: StockStatus
    fefo_status: FefoStatus


class SectionDetailResponse(BaseModel):
    section_id: int
    section_name: str
    section_code: str | None = None
    zone_id: str
    zone_name: str | None = None
    total_qty: int
    standard_qty: int
    capacity_rate: float
    stock_status: StockStatus
    skus: list[SectionDetailSkuItem]
    open_alert_count: int
    # FE Q-2 (audit F6-1): 최근 FINISHED scan_session 요약 — 평탄 5 필드.
    # scan_summary nested에서 평탄화 (FE SectionDetailPage가 detail에 직접 접근).
    # 이력 없으면 5 필드 모두 None.
    section_total_quantity: int | None = None
    identified_quantity: int | None = None
    unknown_quantity: int | None = None
    last_scan_at: datetime | None = None
    scan_delta: int | None = None


# ---------- GET /inventory/stock/{sku_id}/trend ----------

class StockTrendItem(BaseModel):
    date: str                          # 'YYYY-MM-DD'
    qty: int
    inbound_qty: int
    outbound_qty: int


class StockTrendResponse(BaseModel):
    sku_id: str
    period: str                        # '7d' | '30d'
    items: list[StockTrendItem]


# ---------- GET /inventory/batches ----------

class Batch(BaseModel):
    batch_id: str
    expiry_date: str | None = None   # ISO 'YYYY-MM-DD' (ADR-044). GS1-128 AI(17) 미파싱 시 None
    qty: int
    is_priority: bool


class SectionBatches(BaseModel):
    """Section + SKU 단위 배치 묶음 (구 SlotBatches)."""
    section_id: int
    zone_id: str
    sku_id: str
    sku_name: str
    total_qty: int
    batches: list[Batch]
    fefo_status: FefoStatus


class BatchesResponse(BaseModel):
    items: list[SectionBatches]


# ---------- GET /inventory/events ----------

class BatchAffected(BaseModel):
    """inventory_events.batches_affected 항목.

    expiry_date asc 정렬 — expiry_service의 _first_batch_expiry/_last_batch_expiry가
    affected[0]/affected[-1]을 expected/actual 비교에 사용한다.
    expiry_date: ISO 'YYYY-MM-DD' string. GS1-128 AI(17) 미파싱 시 None 가능.
    """
    batch_id: str
    expiry_date: str | None = None
    qty_before: int
    qty_after: int
    qty_delta: int


class InventoryEvent(BaseModel):
    event_id: str
    event_type: Literal["picking", "replenishment"]
    sku_id: str
    sku_name: str
    display_name: str                  # FE Q-10 denormalize (FEFO와 일관)
    section_id: int
    zone_id: str
    before_qty: int
    after_qty: int
    delta_qty: int
    fefo_compliant: bool
    detected_by: str
    created_at: datetime
    batches_affected: list[BatchAffected] | None = None
    scan_id: int | None = None         # backend_snapshot_agreements §2 — FE snapshot 버튼 렌더 분기


class InventoryEventsResponse(BaseModel):
    items: list[InventoryEvent]
    total_count: int
    page: int
    limit: int


# ---------- GET /inventory/events/{event_id}/snapshots ----------

class EventSnapshotItem(BaseModel):
    id: str
    presigned_url: str
    file_size_kb: int | None = None
    captured_at: datetime


class EventSnapshotsResponse(BaseModel):
    event_id: str
    scan_id: str | None = None
    snapshots: list[EventSnapshotItem]


# ---------- POST /inventory/manual ----------

class ManualAdjustRequest(BaseModel):
    sku_id: str
    section_id: int
    adjusted_qty: int
    reason: str


class ManualAdjustResponse(BaseModel):
    event_id: str
    before_qty: int
    after_qty: int
    adjusted_by: str
    created_at: datetime


# ---------- POST /inventory/refill-requests ----------

class RefillRequestCreateItem(BaseModel):
    sku_id: str
    requested_qty: int


class RefillRequestCreateRequest(BaseModel):
    items: list[RefillRequestCreateItem]
    reason: str | None = None


class RefillRequestCreateResponse(BaseModel):
    request_ids: list[str]
    sku_count: int
    status: str
    created_at: datetime


# ---------- GET /inventory/refill-requests ----------

class RefillRequestItem(BaseModel):
    request_id: str
    sku_id: str
    display_name: str
    requested_qty: int
    reason: str | None = None
    status: str
    requested_by: str
    requested_at: datetime
    handled_by: str | None = None
    handled_at: datetime | None = None


class RefillRequestListResponse(BaseModel):
    items: list[RefillRequestItem]
    total_count: int
    page: int
    limit: int


# ---------- POST /inventory/inbound ----------

class InboundCreateRequest(BaseModel):
    sku_id: str
    section_id: int
    expiry_date: str   # 'YYYY-MM-DD' (expiry_date_string_unify plan)
    qty: int


class InboundCreateResponse(BaseModel):
    batch_id: str
    sku_id: str
    section_id: int
    expiry_date: str
    qty: int
    registered_by: str
    created_at: datetime
