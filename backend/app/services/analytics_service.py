"""운영 통계 서비스."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.models.analytics import (
    AnalyticsEvent,
    AnalyticsEventsResponse,
    ConsumptionItem,
    ConsumptionResponse,
    KpiResponse,
    KpiTrendPoint,
    OutboundFrequencyItem,
    OutboundFrequencyResponse,
    StatsExpiry,
    StatsFefoWatch,
    StatsInventory,
    StatsResponse,
    ZoneAccessItem,
    ZoneAccessResponse,
    ZoneAccessTrendPoint,
)
from app.repositories.interfaces.analytics_repo_interface import (
    AnalyticsRepositoryInterface,
)
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.repositories.interfaces.monitoring_repo_interface import (
    MonitoringRepositoryInterface,
)
from app.services.interfaces.analytics_service_interface import (
    AnalyticsServiceInterface,
)


class AnalyticsService(AnalyticsServiceInterface):
    def __init__(
        self,
        analytics_repo: AnalyticsRepositoryInterface,
        inventory_repo: InventoryRepositoryInterface,
        monitoring_repo: MonitoringRepositoryInterface,
    ):
        self.analytics_repo = analytics_repo
        self.inventory_repo = inventory_repo
        self.monitoring_repo = monitoring_repo

    async def get_consumption(
        self,
        site_id: str,
        year: int,
        sku_id: str | None = None,
        month: int | None = None,
        lang: str = "ko",
    ) -> ConsumptionResponse:
        rows = await self.analytics_repo.find_monthly_consumption(
            site_id, sku_id=sku_id, year=year, month=month,
        )
        sku_ids = list({r["sku_id"] for r in rows})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}

        # sku별 consumed_units 합산 → rank 산정
        totals: dict[str, int] = {}
        for r in rows:
            totals[r["sku_id"]] = totals.get(r["sku_id"], 0) + int(r["total_qty"] or 0)
        rank_map = {
            sku: rank
            for rank, (sku, _) in enumerate(
                sorted(totals.items(), key=lambda kv: kv[1], reverse=True), start=1
            )
        }

        items = [
            ConsumptionItem(
                sku_id=r["sku_id"],
                display_name=_display_name(sku_map.get(r["sku_id"], {}), lang) or r["sku_id"],
                year=int(r["year"]),
                month=int(r["month"]),
                consumed_units=int(r["total_qty"] or 0),
                picking_count=int(r["picking_count"] or 0),
                rank=rank_map[r["sku_id"]],
            )
            for r in rows
        ]
        return ConsumptionResponse(items=items)

    async def get_outbound_frequency(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        limit: int = 10,
        lang: str = "ko",
    ) -> OutboundFrequencyResponse:
        rows = await self.analytics_repo.aggregate_outbound_frequency(
            site_id, start_date, end_date, zone_id=zone_id, limit=limit,
        )
        sku_ids = [r["_id"] for r in rows]
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}
        items = [
            OutboundFrequencyItem(
                sku_id=r["_id"],
                display_name=_display_name(sku_map.get(r["_id"], {}), lang) or r["_id"],
                picks=int(r["picking_count"]),
                total_qty=int(r["total_qty"]),
                rank=idx + 1,
            )
            for idx, r in enumerate(rows)
        ]
        return OutboundFrequencyResponse(items=items)

    async def get_zone_access(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
    ) -> ZoneAccessResponse:
        zones = await self.inventory_repo.find_zones(site_id)
        zone_name_map = {z["zone_id"]: z["zone_name"] for z in zones}

        agg = await self.analytics_repo.aggregate_zone_access(
            site_id, start_date, end_date, zone_id=zone_id,
        )
        items: list[ZoneAccessItem] = []
        for row in agg:
            zid = row["_id"]
            trend_rows = await self.analytics_repo.aggregate_zone_access_daily(
                site_id, zid, start_date, end_date,
            )
            items.append(ZoneAccessItem(
                zone_id=zid,
                zone_name=zone_name_map.get(zid, zid),
                access_count=int(row.get("access_count", 0)),
                confirmed_count=int(row.get("confirmed_count", 0)),
                avg_dwell_time_sec=int(row.get("avg_dwell_time_sec") or 0),
                trend=[
                    ZoneAccessTrendPoint(date=t["_id"], count=int(t["count"]))
                    for t in trend_rows
                ],
            ))
        return ZoneAccessResponse(items=items)

    async def get_stats(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> StatsResponse:
        event_summary = await self.analytics_repo.aggregate_event_summary(
            site_id, start_date, end_date,
        )
        latest = await self.analytics_repo.get_kpi_snapshot_latest(site_id)
        kpi = latest or {}

        fefo_violations = await self.inventory_repo.count_inventory_events(
            site_id, start_date=start_date, end_date=end_date, fefo_compliant=False,
        )
        compliance = float(kpi.get("fefo_compliance") or 0.0)
        return StatsResponse(
            expiry=StatsExpiry(
                warning_count=0,
                critical_count=0,
                expired_count=0,
            ),
            fefo_watch=StatsFefoWatch(
                compliance_rate=compliance,
                violations=fefo_violations,
                latest_issue=None,
            ),
            inventory=StatsInventory(
                total_picking=int(event_summary.get("picking", 0)),
                total_replenishment=int(event_summary.get("replenishment", 0)),
                shortage_count=0,
            ),
            inventory_accuracy=float(kpi.get("inventory_accuracy") or 0.0),
        )

    async def get_events(
        self,
        site_id: str,
        category: str | None = None,
        keyword: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        zone_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> AnalyticsEventsResponse:
        skip = max(page - 1, 0) * limit
        if category in (None, "inventory"):
            raw = await self.analytics_repo.find_inventory_events_log(
                site_id, keyword=keyword, zone_id=zone_id,
                start_date=start_date, end_date=end_date,
                skip=skip, limit=limit,
            )
            total = await self.analytics_repo.count_inventory_events_log(
                site_id, keyword=keyword, zone_id=zone_id,
                start_date=start_date, end_date=end_date,
            )
            items = [
                AnalyticsEvent(
                    event_id=e.get("event_id", ""),
                    category="inventory",
                    event_type=e.get("event_type", ""),
                    message=_format_inventory_desc(e),
                    zone_id=e.get("zone_id"),
                    sku_id=e.get("sku_id"),
                    created_by=e.get("detected_by", "system"),
                    occurred_at=e.get("created_at"),
                )
                for e in raw
            ]
            return AnalyticsEventsResponse(
                items=items, total_count=total, page=page, limit=limit,
            )

        if category == "motion":
            raw = await self.monitoring_repo.find_motion_logs(
                site_id, zone_id=zone_id,
                start_date=start_date, end_date=end_date,
                skip=skip, limit=limit,
            )
            total = await self.monitoring_repo.count_motion_logs(
                site_id, zone_id=zone_id, start_date=start_date, end_date=end_date,
            )
            items = [
                AnalyticsEvent(
                    event_id=str(m.get("_id", m.get("log_id", ""))),
                    category="motion",
                    event_type=m.get("log_type", ""),
                    message=f"{m.get('motion_pattern', '')} (zone={m.get('zone_id')})",
                    zone_id=m.get("zone_id"),
                    sku_id=None,
                    created_by="system",
                    occurred_at=m.get("created_at"),
                )
                for m in raw
            ]
            return AnalyticsEventsResponse(
                items=items, total_count=total, page=page, limit=limit,
            )

        if category == "system":
            raw = await self.monitoring_repo.find_threshold_breaches(
                site_id, start_date=start_date, end_date=end_date,
                skip=skip, limit=limit,
            )
            total = await self.monitoring_repo.count_threshold_breaches(
                site_id, start_date=start_date, end_date=end_date,
            )
            items = [
                AnalyticsEvent(
                    event_id=str(m.get("_id", "")),
                    category="system",
                    event_type=m.get("metric_type", ""),
                    message=f"{m.get('metric_type')} below threshold ({m.get('value')})",
                    zone_id=None,
                    sku_id=None,
                    created_by="system",
                    occurred_at=m.get("measured_at"),
                )
                for m in raw
            ]
            return AnalyticsEventsResponse(
                items=items, total_count=total, page=page, limit=limit,
            )

        return AnalyticsEventsResponse(
            items=[], total_count=0, page=page, limit=limit,
        )

    async def get_kpi(
        self,
        site_id: str,
        start_date: date,
        end_date: date,
    ) -> KpiResponse:
        snapshots = await self.analytics_repo.find_kpi_snapshots(site_id, start_date, end_date)
        latest = snapshots[-1] if snapshots else {}
        trend = [
            KpiTrendPoint(
                date=s["snapshot_date"],
                inventory_accuracy=float(s.get("inventory_accuracy") or 0),
                fefo_compliance=float(s.get("fefo_compliance") or 0),
            )
            for s in snapshots
        ]
        return KpiResponse(
            inventory_accuracy=float(latest.get("inventory_accuracy") or 0),
            fefo_compliance=float(latest.get("fefo_compliance") or 0),
            ocr_success_rate=float(latest.get("ocr_success_rate") or 0),
            detection_accuracy=float(latest.get("detection_accuracy") or 0),
            false_positive_rate=float(latest.get("false_positive_rate") or 0),
            trend=trend,
        )


def _display_name(sku: dict[str, Any], lang: str) -> str:
    """Accept-Language 분기 — en 이면 sku_name_en, 아니면 sku_name. dashboard_service 와 동일 패턴."""
    if lang == "en":
        return sku.get("sku_name_en") or sku.get("sku_name") or sku.get("sku_id", "")
    return sku.get("sku_name") or sku.get("sku_id", "")


def _format_inventory_desc(e: dict[str, Any]) -> str:
    return (
        f"{e.get('sku_id', '')} ({e.get('section_id', '')}) "
        f"{e.get('event_type', '')} {e.get('delta_qty', 0)}"
    )
