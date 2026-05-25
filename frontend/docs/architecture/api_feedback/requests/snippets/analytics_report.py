"""07 Operational Stats — AI 원인분석 리포트 (LLM 호출 endpoint) 스키마.

backend_analytics_report_request.md §3 정합.
숫자·예측은 FE 가 결정형으로 산출해서 보냄. LLM 은 그 위에 *자연어 해설* 만 작성.

────────────────────────────────────────────────────────────────
📂 paste 위치: backend/app/models/analytics_report.py
   (백엔드 담당자: `cp` 후 prefix-경로만 backend 구조에 맞춰 두시면 됨)
────────────────────────────────────────────────────────────────
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Period(BaseModel):
    """기간 (YYYY-MM-DD)."""

    from_: str = Field(alias="from")
    to: str

    model_config = ConfigDict(populate_by_name=True)


class KPI(BaseModel):
    inbound_total: int
    outbound_total: int
    shortage_count: int
    fefo_violations: int
    vs_prev_inbound_pct: float | None = None
    vs_prev_outbound_pct: float | None = None


class ShortageItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: int
    standard_qty: int
    shortage_qty: int
    status: str


class FefoViolation(BaseModel):
    sku_id: str
    display_name: str
    violation_type: str
    zone_id: str


class ZoneFlow(BaseModel):
    zone_id: str
    inbound: int
    outbound: int


class Summary(BaseModel):
    kpi: KPI
    shortage_top: list[ShortageItem] = Field(default_factory=list)
    fefo_violations: list[FefoViolation] = Field(default_factory=list)
    zone_flow: list[ZoneFlow] = Field(default_factory=list)


class ForecastItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: float
    daily_consumption: float
    days_to_stockout: float
    r_squared: float | None = None


class ReportRequest(BaseModel):
    lang: Literal["ko", "en"] = "ko"
    period: Period
    summary: Summary
    forecast: list[ForecastItem] = Field(default_factory=list)


class ReportResponse(BaseModel):
    narrative: str
    model: str
    generated_at: datetime
    input_tokens: int | None = None
    output_tokens: int | None = None
