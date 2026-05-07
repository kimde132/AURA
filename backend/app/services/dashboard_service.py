"""대시보드 KPI 카드·위젯 서비스."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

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
}


class DashboardService(DashboardServiceInterface):
    def __init__(
        self,
        inventory_repo: InventoryRepositoryInterface,
        expiry_repo: ExpiryRepositoryInterface,
        alerts_repo: AlertsRepositoryInterface,
    ):
        self.inventory_repo = inventory_repo
        self.expiry_repo = expiry_repo
        self.alerts_repo = alerts_repo

    async def get_inbound(self, site_id: str, **kwargs: Any) -> dict[str, Any]:
        return await self._flow_kpi(site_id, "replenishment", **kwargs)

    async def get_outbound(self, site_id: str, **kwargs: Any) -> dict[str, Any]:
        return await self._flow_kpi(site_id, "picking", **kwargs)

    async def _flow_kpi(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        compare_to: str | None = None,
    ) -> dict[str, Any]:
        end_date = end_date or datetime.now(timezone.utc)
        start_date = start_date or end_date - timedelta(days=7)

        current = await self.inventory_repo.aggregate_event_totals(
            site_id, event_type, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
        )
        change_rate = 0.0
        if compare_to in _PERIOD_OFFSET:
            offset = _PERIOD_OFFSET[compare_to]
            prev = await self.inventory_repo.aggregate_event_totals(
                site_id, event_type, zone_id=zone_id,
                start_date=start_date - offset, end_date=end_date - offset,
            )
            if prev["units"] > 0:
                change_rate = round((current["units"] - prev["units"]) / prev["units"] * 100, 2)

        daily = await self.inventory_repo.aggregate_daily_units(
            site_id, event_type, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
        )
        sparkline = [{"date": d["_id"], "units": int(d["units"])} for d in daily]
        return {
            "cases": current["cases"],
            "units": current["units"],
            "change_rate": change_rate,
            "sparkline": sparkline,
        }

    async def get_validity(self, site_id: str, zone_id: str | None = None) -> dict[str, Any]:
        today_dt = _today_dt()
        thresholds = [
            ("expired", None, today_dt),
            ("critical", today_dt, today_dt + timedelta(days=7)),
            ("warning", today_dt + timedelta(days=7), today_dt + timedelta(days=30)),
        ]
        buckets = await self.expiry_repo.count_by_expiry_buckets(
            site_id, thresholds, zone_id=zone_id
        )
        critical = int(buckets.get("critical", 0)) + int(buckets.get("expired", 0))
        warning = int(buckets.get("warning", 0))
        new_alerts = await self.alerts_repo.find_alerts(
            site_id, alert_type=None, skip=0, limit=200,
        )
        yesterday = today_dt - timedelta(days=1)
        new_count = sum(
            1 for a in new_alerts
            if str(a.get("alert_type", "")).startswith("expiry_")
            and _to_dt(a.get("created_at")) >= yesterday
        )
        return {
            "total_risk_count": critical + warning,
            "critical_count": critical,
            "warning_count": warning,
            "new_since_yesterday": new_count,
        }

    async def get_capacity(self, site_id: str, zone_id: str | None = None) -> dict[str, Any]:
        docs = await self.inventory_repo.find_batch_documents(site_id, zone_id=zone_id)
        capacity_rows = await self.inventory_repo.find_capacity_settings(site_id)
        sku_ids = list({d["sku_id"] for d in docs})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}

        qty_per_sku: dict[str, int] = {}
        for d in docs:
            qty_per_sku[d["sku_id"]] = qty_per_sku.get(d["sku_id"], 0) + int(d.get("total_qty", 0))

        items: list[dict[str, Any]] = []
        sum_qty, sum_cap, below = 0, 0, 0
        for sku_id, current in qty_per_sku.items():
            sku = sku_map.get(sku_id, {})
            cap = _capacity_for_sku(capacity_rows, sku_id)
            safety = int(sku.get("safety_stock") or 0)
            status = "normal"
            if current < safety:
                status = "shortage"
                below += 1
            elif cap and current > cap:
                status = "excess"
            utilized = round(current / cap * 100, 2) if cap else 0.0
            items.append({
                "sku_id": sku_id,
                "sku_name": sku.get("sku_name", sku_id),
                "current_qty": current,
                "capacity": cap,
                "utilized_pct": utilized,
                "status": status,
            })
            sum_qty += current
            sum_cap += cap
        overall_pct = round(sum_qty / sum_cap * 100, 2) if sum_cap else 0.0
        return {
            "utilized_pct": overall_pct,
            "below_baseline_count": below,
            "items": items,
        }

    async def get_top_items(
        self,
        site_id: str,
        type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        end_date = end_date or datetime.now(timezone.utc)
        start_date = start_date or end_date - timedelta(days=7)
        event_type = "replenishment" if type == "inbound" else "picking"
        rows = await self.inventory_repo.aggregate_top_skus(
            site_id, event_type, zone_id=zone_id,
            start_date=start_date, end_date=end_date, limit=limit,
        )
        sku_ids = [r["_id"] for r in rows]
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}
        items = [
            {
                "sku_id": r["_id"],
                "sku_name": sku_map.get(r["_id"], r["_id"]),
                "quantity": int(r["quantity"]),
                "rank": idx + 1,
            }
            for idx, r in enumerate(rows)
        ]
        return {"type": type, "items": items}

    async def get_validity_list(
        self, site_id: str, zone_id: str | None = None, limit: int = 5
    ) -> dict[str, Any]:
        today_dt = _today_dt()
        rows = await self.expiry_repo.find_unwound_batches(
            site_id, zone_id=zone_id,
            expiry_before=today_dt + timedelta(days=30),
            sort="asc", skip=0, limit=limit,
        )
        sku_ids = list({r["sku_id"] for r in rows})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}
        items = []
        for r in rows:
            days = _days_remaining(r.get("expiry_date"), today_dt)
            items.append({
                "sku_id": r["sku_id"],
                "sku_name": sku_map.get(r["sku_id"], r["sku_id"]),
                "slot_id": r["slot_id"],
                "zone_id": r.get("zone_id", ""),
                "days_remaining": days,
                "qty": int(r.get("qty", 0)),
                "status": _classify(days),
            })
        return {"items": items}

    async def get_watchlist(
        self,
        site_id: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
    ) -> dict[str, Any]:
        watch_types = {"stock_low", "capacity_excess", "capacity_shortage"}
        # 단일 alert_type 필터 미지원 — 전체에서 가져와 클라이언트 필터
        rows = await self.alerts_repo.find_alerts(site_id, skip=0, limit=200)
        items = []
        for a in rows:
            if a.get("alert_type") not in watch_types:
                continue
            target = a.get("target", {})
            items.append({
                "sku_id": target.get("sku_id"),
                "sku_name": target.get("sku_name"),
                "status_type": a["alert_type"],
                "description": a.get("message", ""),
                "occurred_at": a.get("created_at"),
            })
            if len(items) >= limit:
                break
        return {"items": items}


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


def _classify(days: int) -> str:
    if days < 0:
        return "expired"
    if days <= 7:
        return "critical"
    if days <= 30:
        return "warning"
    return "normal"


def _capacity_for_sku(capacity_rows: list[dict[str, Any]], sku_id: str) -> int:
    rows = [r for r in capacity_rows if r["sku_id"] == sku_id]
    null_row = next((r for r in rows if r.get("slot_id") is None), None)
    if null_row:
        return int(null_row.get("capacity") or 0)
    return sum(int(r.get("capacity") or 0) for r in rows)
