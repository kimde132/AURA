"""대시보드 KPI 카드·위젯 서비스."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.models.inventory import (
    CapacityAlertSummary,
    CapacityKpiResponse,
    CapacityScopeSummary,
    FlowKpiResponse,
    TopAttentionItem,
    TopItem,
    TopItemsResponse,
    ValidityKpiResponse,
    ValidityListItem,
    ValidityListResponse,
)
from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.repositories.interfaces.alerts_repo_interface import AlertsRepositoryInterface
from app.repositories.interfaces.expiry_repo_interface import ExpiryRepositoryInterface
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.services.interfaces.dashboard_service_interface import (
    DashboardServiceInterface,
)


_PERIOD_OFFSET = {
    "prev_day": timedelta(days=1),
    "prev_week": timedelta(days=7),
    "prev_month": timedelta(days=30),
    # "prev_period"는 (end - start) 길이 기반으로 동적 계산 — _flow_kpi/get_validity 내부 처리.
}

# stock_status 위험도 (낮을수록 위험)
_STATUS_RANK = {
    "out_of_stock": 0,
    "critical": 1,
    "warning": 2,
    "watch": 3,
    "normal": 4,
    "overstock": 5,
}


class DashboardService(DashboardServiceInterface):
    def __init__(
        self,
        inventory_repo: InventoryRepositoryInterface,
        expiry_repo: ExpiryRepositoryInterface,
        alerts_repo: AlertsRepositoryInterface,
        admin_repo: AdminRepositoryInterface,
    ):
        self.inventory_repo = inventory_repo
        self.expiry_repo = expiry_repo
        self.alerts_repo = alerts_repo
        self.admin_repo = admin_repo

    async def get_inbound(self, site_id: str, **kwargs: Any) -> FlowKpiResponse:
        return await self._flow_kpi(site_id, "replenishment", **kwargs)

    async def get_outbound(self, site_id: str, **kwargs: Any) -> FlowKpiResponse:
        return await self._flow_kpi(site_id, "picking", **kwargs)

    async def _flow_kpi(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        compare_to: str | None = None,
    ) -> FlowKpiResponse:
        end_date = end_date or datetime.now(timezone.utc)
        start_date = start_date or end_date - timedelta(days=7)

        current = await self.inventory_repo.aggregate_event_totals(
            site_id, event_type, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
        )

        change_rate = 0.0
        prev_start, prev_end = _resolve_prev_window(start_date, end_date, compare_to)
        if prev_start is not None and prev_end is not None:
            prev = await self.inventory_repo.aggregate_event_totals(
                site_id, event_type, zone_id=zone_id,
                start_date=prev_start, end_date=prev_end,
            )
            if prev["units"] > 0:
                change_rate = round((current["units"] - prev["units"]) / prev["units"], 4)

        return FlowKpiResponse(
            cases=int(current["cases"]),
            units=int(current["units"]),
            change_rate=change_rate,
        )

    async def get_validity(
        self,
        site_id: str,
        zone_id: str | None = None,
        compare_to: str | None = None,
    ) -> ValidityKpiResponse:
        # alert_settings에서 expiry_warning threshold_value 조회 → base_days
        base_days = 30
        try:
            settings_rows = await self.admin_repo.find_alert_settings(site_id)
            for row in settings_rows:
                if row.get("alert_type") == "expiry_warning":
                    base_days = int(row.get("threshold_value") or 30)
                    break
        except Exception:
            base_days = 30

        today_dt = _today_dt()
        thresholds = [
            ("expired", None, today_dt),
            ("critical", today_dt, today_dt + timedelta(days=7)),
            ("warning", today_dt + timedelta(days=7), today_dt + timedelta(days=base_days)),
        ]
        buckets = await self.expiry_repo.count_by_expiry_buckets(
            site_id, thresholds, zone_id=zone_id
        )
        critical = int(buckets.get("critical", 0)) + int(buckets.get("expired", 0))
        warning = int(buckets.get("warning", 0))

        # delta_count: compare_to 기준점 이후 신규 expiry alert 수
        delta_count = await self._count_new_expiry_alerts(site_id, compare_to)

        return ValidityKpiResponse(
            total_risk_count=critical + warning,
            critical_count=critical,
            warning_count=warning,
            delta_count=delta_count,
            base_days=base_days,
        )

    async def _count_new_expiry_alerts(
        self, site_id: str, compare_to: str | None
    ) -> int:
        today_dt = _today_dt()
        if compare_to in _PERIOD_OFFSET:
            since = today_dt - _PERIOD_OFFSET[compare_to]
        elif compare_to == "prev_period":
            # 명시적 윈도우가 없으므로 1일 전을 폴백
            since = today_dt - timedelta(days=1)
        else:
            since = today_dt - timedelta(days=1)

        new_alerts = await self.alerts_repo.find_alerts(
            site_id, alert_type=None, skip=0, limit=200,
        )
        return sum(
            1 for a in new_alerts
            if str(a.get("alert_type", "")).startswith("expiry_")
            and _to_dt(a.get("created_at")) >= since
        )

    async def get_capacity(
        self,
        site_id: str,
        zone_id: str | None = None,
        lang: str = "ko",
    ) -> CapacityKpiResponse:
        docs = await self.inventory_repo.find_batch_documents(site_id, zone_id=zone_id)
        capacity_rows = await self.inventory_repo.find_capacity_settings(site_id)
        sku_ids = list({d["sku_id"] for d in docs})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}
        zones = await self.inventory_repo.find_zones(site_id)
        zone_name_map = {z["zone_id"]: z["zone_name"] for z in zones}

        # SKU별 현재 수량/대표 zone·section 집계
        qty_per_sku: dict[str, int] = {}
        zone_per_sku: dict[str, str] = {}
        section_per_sku: dict[str, str] = {}
        for d in docs:
            sid = d["sku_id"]
            qty_per_sku[sid] = qty_per_sku.get(sid, 0) + int(d.get("total_qty", 0))
            zone_per_sku.setdefault(sid, d.get("zone_id", ""))
            section_per_sku.setdefault(sid, d.get("section_id", ""))

        sum_min, sum_std = 0, 0
        below_count, total_shortage = 0, 0
        urgent_count = 0
        attention: list[TopAttentionItem] = []

        for sku_id, current in qty_per_sku.items():
            sku = sku_map.get(sku_id, {})
            std_qty = _standard_qty_for_sku(capacity_rows, sku_id)
            rate = (current / std_qty) if std_qty else 0.0
            status = _classify_stock(current, rate, sku_id)

            sum_min += min(current, std_qty)
            sum_std += std_qty
            if current < std_qty:
                below_count += 1
                total_shortage += std_qty - current
            if status in ("out_of_stock", "critical"):
                urgent_count += 1

            if status not in ("normal", "overstock"):
                z_id = zone_per_sku.get(sku_id, "")
                raw_sec = section_per_sku.get(sku_id)
                attention.append(TopAttentionItem(
                    sku_id=sku_id,
                    display_name=_display_name(sku, lang),
                    stock_status=status,
                    current_qty=current,
                    standard_qty=std_qty,
                    capacity_rate=round(rate, 4),
                    section_id=int(raw_sec) if raw_sec else 0,
                    section_name=str(raw_sec) if raw_sec else "",
                    zone_id=z_id,
                    zone_name=zone_name_map.get(z_id, z_id),
                ))

        attention.sort(key=lambda x: (_STATUS_RANK[x.stock_status], x.capacity_rate))

        standard_coverage = round(sum_min / sum_std, 4) if sum_std else 0.0
        return CapacityKpiResponse(
            scope_summary=CapacityScopeSummary(
                standard_coverage=standard_coverage,
                below_baseline_count=below_count,
                total_shortage_qty=total_shortage,
            ),
            alert_summary=CapacityAlertSummary(urgent_count=urgent_count),
            top_attention_list=attention,
        )

    async def get_top_items(
        self,
        site_id: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
        lang: str = "ko",
    ) -> TopItemsResponse:
        end_date = end_date or datetime.now(timezone.utc)
        start_date = start_date or end_date - timedelta(days=7)

        inbound_rows = await self.inventory_repo.aggregate_top_skus(
            site_id, "replenishment", zone_id=zone_id,
            start_date=start_date, end_date=end_date, limit=limit,
        )
        outbound_rows = await self.inventory_repo.aggregate_top_skus(
            site_id, "picking", zone_id=zone_id,
            start_date=start_date, end_date=end_date, limit=limit,
        )

        sku_ids = list({r["_id"] for r in inbound_rows} | {r["_id"] for r in outbound_rows})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}

        def _to_items(rows: list[dict[str, Any]]) -> list[TopItem]:
            return [
                TopItem(
                    sku_id=r["_id"],
                    display_name=_display_name(sku_map.get(r["_id"], {}), lang),
                    quantity=int(r["quantity"]),
                    rank=idx + 1,
                )
                for idx, r in enumerate(rows)
            ]

        return TopItemsResponse(
            inbound=_to_items(inbound_rows),
            outbound=_to_items(outbound_rows),
        )

    async def get_validity_list(
        self,
        site_id: str,
        zone_id: str | None = None,
        limit: int = 5,
        lang: str = "ko",
    ) -> ValidityListResponse:
        today_dt = _today_dt()
        rows = await self.expiry_repo.find_unwound_batches(
            site_id, zone_id=zone_id,
            expiry_before=today_dt + timedelta(days=30),
            sort="asc", skip=0, limit=limit,
        )
        sku_ids = list({r["sku_id"] for r in rows})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}
        zones = await self.inventory_repo.find_zones(site_id)
        zone_name_map = {z["zone_id"]: z["zone_name"] for z in zones}

        items: list[ValidityListItem] = []
        for r in rows:
            days = max(_days_remaining(r.get("expiry_date"), today_dt), 0)
            z_id = r.get("zone_id", "")
            raw_sec = r.get("section_id")
            items.append(ValidityListItem(
                sku_id=r["sku_id"],
                display_name=_display_name(sku_map.get(r["sku_id"], {}), lang),
                section_id=int(raw_sec) if raw_sec else 0,
                section_name=str(raw_sec) if raw_sec else "",
                zone_id=z_id,
                zone_name=zone_name_map.get(z_id, z_id),
                days_remaining=days,
                batch_qty=int(r.get("qty", 0)),
                status=_classify_expiry(_days_remaining(r.get("expiry_date"), today_dt)),
            ))
        return ValidityListResponse(items=items)


def _today_dt() -> datetime:
    today = date.today()
    return datetime(today.year, today.month, today.day, tzinfo=timezone.utc)


def _to_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value)).replace(tzinfo=timezone.utc)


def _days_remaining(expiry: Any, today_dt: datetime) -> int:
    if isinstance(expiry, datetime):
        expiry_d = expiry.date()
    elif isinstance(expiry, date):
        expiry_d = expiry
    else:
        expiry_d = date.fromisoformat(str(expiry)[:10])
    return (expiry_d - today_dt.date()).days


def _classify_expiry(days: int) -> str:
    if days < 0:
        return "expired"
    if days <= 7:
        return "critical"
    if days <= 30:
        return "warning"
    return "normal"


# 시연 demo SKU — 더 타이트 (alert_jobs.py 의 _DEMO_TIGHT_SKUS 와 동기).
_DEMO_TIGHT_SKUS_DASH = frozenset({"20763000001136", "20753000091136"})


def _classify_stock(current_qty: int, capacity_rate: float, sku_id: str | None = None) -> str:
    """6단계 stock_status 분류.

    일반 SKU: critical<20% / warning<50% / watch<70% / normal<=130% / overstock>130%
    시연 SKU (_DEMO_TIGHT_SKUS_DASH): critical<60% / normal<=130%
    """
    if current_qty == 0:
        return "out_of_stock"
    if sku_id in _DEMO_TIGHT_SKUS_DASH:
        if capacity_rate < 0.60:
            return "critical"
        if capacity_rate <= 1.30:
            return "normal"
        return "overstock"
    if capacity_rate < 0.20:
        return "critical"
    if capacity_rate < 0.50:
        return "warning"
    if capacity_rate < 0.70:
        return "watch"
    if capacity_rate <= 1.30:
        return "normal"
    return "overstock"


def _standard_qty_for_sku(capacity_rows: list[dict[str, Any]], sku_id: str) -> int:
    """SKU의 standard_qty 합계.

    section_id IS NULL 행이 있으면 SKU 전체 기준값으로 우선 사용,
    없으면 섹션별 standard_qty 합산.
    """
    rows = [r for r in capacity_rows if r["sku_id"] == sku_id]
    null_row = next((r for r in rows if r.get("section_id") is None), None)
    if null_row:
        return int(null_row.get("standard_qty") or 0)
    return sum(int(r.get("standard_qty") or 0) for r in rows)


def _display_name(sku: dict[str, Any], lang: str) -> str:
    """lang에 따라 영어/한글 이름 선택. 영어가 비어있으면 한글 폴백."""
    if lang == "en":
        return sku.get("sku_name_en") or sku.get("sku_name") or sku.get("sku_id", "")
    return sku.get("sku_name") or sku.get("sku_id", "")


def _resolve_prev_window(
    start_date: datetime, end_date: datetime, compare_to: str | None
) -> tuple[datetime | None, datetime | None]:
    """compare_to에 맞춰 이전 기간 윈도우 반환. None/미지원이면 (None, None)."""
    if compare_to == "prev_period":
        length = end_date - start_date
        return start_date - length, end_date - length
    if compare_to in _PERIOD_OFFSET:
        offset = _PERIOD_OFFSET[compare_to]
        return start_date - offset, end_date - offset
    return None, None
