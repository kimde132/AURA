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

class SparklinePoint(BaseModel):
    date: date
    units: int


class FlowKpiResponse(BaseModel):
    """Inbound/Outbound KPI 카드 공통 스키마."""
    cases: int
    units: int
    change_rate: float
    sparkline: list[SparklinePoint]


# ---------- /dashboard/validity ----------

class ValidityKpiResponse(BaseModel):
    total_risk_count: int
    critical_count: int
    warning_count: int
    new_since_yesterday: int


# ---------- /dashboard/capacity ----------

class CapacityItem(BaseModel):
    sku_id: str
    sku_name: str
    current_qty: int
    capacity: int
    utilized_pct: float
    status: Literal["normal", "excess", "shortage"]


class CapacityKpiResponse(BaseModel):
    utilized_pct: float
    below_baseline_count: int
    items: list[CapacityItem]


# ---------- /dashboard/top-items ----------

class TopItem(BaseModel):
    sku_id: str
    sku_name: str
    quantity: int
    rank: int


class TopItemsResponse(BaseModel):
    type: Literal["inbound", "outbound"]
    items: list[TopItem]


# ---------- /dashboard/validity-list ----------

class ValidityListItem(BaseModel):
    sku_id: str
    sku_name: str
    slot_id: str
    zone_id: str
    days_remaining: int
    qty: int
    status: Literal["normal", "warning", "critical", "expired"]


class ValidityListResponse(BaseModel):
    items: list[ValidityListItem]


# ---------- /dashboard/watchlist ----------

class WatchlistItem(BaseModel):
    sku_id: str
    sku_name: str
    status_type: Literal["stock_low", "capacity_excess", "capacity_shortage"]
    description: str
    occurred_at: datetime


class WatchlistResponse(BaseModel):
    items: list[WatchlistItem]


# ---------- GET /inventory/stock ----------

class StockItem(BaseModel):
    sku_id: str
    sku_name: str
    slot_id: str
    zone_id: str
    current_qty: int
    monthly_consumption: int
    capacity: int
    capacity_status: int
    safety_stock: int
    shortage_qty: int
    fefo_status: FefoStatus
    last_updated_at: datetime


class StockListResponse(BaseModel):
    items: list[StockItem]
    total_count: int


# ---------- GET /inventory/batches ----------

class Batch(BaseModel):
    batch_id: str
    expiry_date: date
    qty: int
    is_priority: bool


class SlotBatches(BaseModel):
    slot_id: str
    zone_id: str
    section_id: str
    sku_id: str
    sku_name: str
    total_qty: int
    batches: list[Batch]
    fefo_status: FefoStatus


class BatchesResponse(BaseModel):
    items: list[SlotBatches]


# ---------- GET /inventory/events ----------

class InventoryEvent(BaseModel):
    event_id: str
    event_type: Literal["picking", "replenishment"]
    sku_id: str
    sku_name: str
    slot_id: str
    zone_id: str
    before_qty: int
    after_qty: int
    delta_qty: int
    fefo_compliant: bool
    detected_by: str
    created_at: datetime


class InventoryEventsResponse(BaseModel):
    items: list[InventoryEvent]
    total_count: int
    page: int
    limit: int


# ---------- POST /inventory/manual ----------

class ManualAdjustRequest(BaseModel):
    sku_id: str
    slot_id: str
    adjusted_qty: int
    reason: str


class ManualAdjustResponse(BaseModel):
    event_id: str
    before_qty: int
    after_qty: int
    adjusted_by: str
    created_at: datetime


# ---------- POST /inventory/inbound ----------

class InboundCreateRequest(BaseModel):
    sku_id: str
    slot_id: str
    expiry_date: date
    qty: int


class InboundCreateResponse(BaseModel):
    batch_id: str
    sku_id: str
    slot_id: str
    expiry_date: date
    qty: int
    registered_by: str
    created_at: datetime
