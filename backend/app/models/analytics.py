"""운영 통계 도메인 Response 모델."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


# ---------- GET /analytics/consumption ----------

class ConsumptionItem(BaseModel):
    sku_id: str
    display_name: str
    year: int
    month: int
    consumed_units: int
    picking_count: int
    rank: int


class ConsumptionResponse(BaseModel):
    items: list[ConsumptionItem]


# ---------- GET /analytics/outbound-frequency ----------

class OutboundFrequencyItem(BaseModel):
    sku_id: str
    display_name: str
    picks: int
    total_qty: int
    rank: int


class OutboundFrequencyResponse(BaseModel):
    items: list[OutboundFrequencyItem]


# ---------- GET /analytics/zone-access ----------

class ZoneAccessTrendPoint(BaseModel):
    date: date
    count: int


class ZoneAccessItem(BaseModel):
    zone_id: str
    zone_name: str
    access_count: int
    confirmed_count: int
    avg_dwell_time_sec: int
    trend: list[ZoneAccessTrendPoint]


class ZoneAccessResponse(BaseModel):
    items: list[ZoneAccessItem]


# ---------- GET /analytics/stats ----------

class StatsExpiry(BaseModel):
    warning_count: int
    critical_count: int
    expired_count: int


class StatsFefoWatch(BaseModel):
    compliance_rate: float
    violations: int
    latest_issue: str | None = None


class StatsInventory(BaseModel):
    total_picking: int
    total_replenishment: int
    shortage_count: int


class StatsResponse(BaseModel):
    expiry: StatsExpiry
    fefo_watch: StatsFefoWatch
    inventory: StatsInventory
    inventory_accuracy: float


# ---------- GET /analytics/events ----------

class AnalyticsEvent(BaseModel):
    event_id: str
    category: Literal["inventory", "motion", "system", "user"]
    event_type: str
    message: str
    zone_id: str | None = None
    sku_id: str | None = None
    created_by: str
    occurred_at: datetime


class AnalyticsEventsResponse(BaseModel):
    items: list[AnalyticsEvent]
    total_count: int
    page: int
    limit: int


# ---------- GET /analytics/kpi ----------

class KpiTrendPoint(BaseModel):
    date: date
    inventory_accuracy: float
    fefo_compliance: float


class KpiResponse(BaseModel):
    inventory_accuracy: float
    fefo_compliance: float
    ocr_success_rate: float
    detection_accuracy: float
    false_positive_rate: float
    trend: list[KpiTrendPoint]
