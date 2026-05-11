"""알림 도메인 Request/Response 모델."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel


AlertSeverity = Literal["info", "warning", "critical"]
AlertStatus = Literal["pending", "in_process", "completed", "cancelled"]


# ---------- GET /alerts ----------

class AlertItem(BaseModel):
    alert_id: str
    alert_type: str
    severity: AlertSeverity
    title: str
    message: str
    target: dict[str, Any]
    status: AlertStatus
    created_at: datetime


class AlertsListResponse(BaseModel):
    pending_count: int          # 구 unread_count — status=pending 건수
    in_process_count: int       # status=in_process 건수
    critical_count: int         # severity=critical 건수 (status 무관)
    items: list[AlertItem]
    total_count: int


# ---------- PATCH /alerts/{alert_id} ----------

class AlertStatusUpdateRequest(BaseModel):
    status: AlertStatus


# ---------- GET /alerts/settings ----------

class AlertSetting(BaseModel):
    alert_type: str
    threshold_value: int
    threshold_unit: str
    is_active: bool


class AlertSettingsResponse(BaseModel):
    items: list[AlertSetting]


# ---------- PATCH /alerts/settings/{alert_type} ----------

class AlertSettingUpdateRequest(BaseModel):
    threshold_value: int
    is_active: bool
