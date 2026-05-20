"""유통기한·FEFO 도메인 Response 모델."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


ExpiryStatus = Literal["normal", "warning", "critical", "expired"]


# ---------- GET /expiry/batches ----------

class ExpiryBatchItem(BaseModel):
    sku_id: str
    sku_name: str
    section_id: int
    batch_id: str
    expiry_date: str   # 'YYYY-MM-DD' (expiry_date_string_unify plan)
    days_remaining: int
    qty: int
    status: ExpiryStatus
    is_priority: bool


class ExpiryBatchesResponse(BaseModel):
    items: list[ExpiryBatchItem]
    total_count: int


# ---------- GET /expiry/risk-items ----------

class RiskSummary(BaseModel):
    normal_count: int
    warning_count: int
    critical_count: int
    expired_count: int


class RiskItem(BaseModel):
    sku_id: str
    sku_name: str
    section_id: int
    days_remaining: int
    qty: int
    status: ExpiryStatus


class RiskItemsResponse(BaseModel):
    summary: RiskSummary
    items: list[RiskItem]


# ---------- GET /expiry/fefo/compliance ----------

class FefoCompliancePoint(BaseModel):
    date: date
    rate: float
    compliant_count: int
    total_count: int


class FefoComplianceResponse(BaseModel):
    overall_rate: float
    compliant_count: int
    total_count: int
    trend: list[FefoCompliancePoint]


# ---------- GET /expiry/fefo/violations ----------

class FefoViolation(BaseModel):
    event_id: str
    sku_id: str
    sku_name: str
    section_id: int
    zone_id: str
    violation_type: str
    expected_expiry: str | None = None      # 'YYYY-MM-DD' (expiry_date_string_unify). batches_affected 비어있을 때 None
    actual_expiry: str | None = None
    created_at: datetime


class FefoViolationsResponse(BaseModel):
    total_violations: int
    items: list[FefoViolation]


# ---------- GET /expiry/fefo/by-zone ----------

class ZoneFefoViolation(BaseModel):
    event_id: str
    sku_name: str
    section_id: int
    created_at: datetime


class FefoByZoneResponse(BaseModel):
    zone_id: str
    compliance_rate: float
    violation_count: int
    violations: list[ZoneFefoViolation]
