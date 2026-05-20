"""유통기한·FEFO 서비스."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.models.expiry import (
    ExpiryBatchItem,
    ExpiryBatchesResponse,
    FefoByZoneResponse,
    FefoCompliancePoint,
    FefoComplianceResponse,
    FefoViolation,
    FefoViolationsResponse,
    RiskItem,
    RiskItemsResponse,
    RiskSummary,
    ZoneFefoViolation,
)
from app.repositories.interfaces.expiry_repo_interface import ExpiryRepositoryInterface
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.services.interfaces.expiry_service_interface import ExpiryServiceInterface


WARNING_DAYS = 30
CRITICAL_DAYS = 7


def _classify(days_remaining: int) -> str:
    if days_remaining < 0:
        return "expired"
    if days_remaining <= CRITICAL_DAYS:
        return "critical"
    if days_remaining <= WARNING_DAYS:
        return "warning"
    return "normal"


class ExpiryService(ExpiryServiceInterface):
    def __init__(
        self,
        expiry_repo: ExpiryRepositoryInterface,
        inventory_repo: InventoryRepositoryInterface,
    ):
        self.expiry_repo = expiry_repo
        self.inventory_repo = inventory_repo

    async def get_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        sku_id: str | None = None,
        status: str | None = None,
        sort: str = "expiry_asc",
        page: int = 1,
        limit: int = 20,
    ) -> ExpiryBatchesResponse:
        today_dt = _today_dt()
        expiry_before, expiry_after = _status_to_range(status, today_dt)
        skip = max(page - 1, 0) * limit
        sort_dir = "asc" if sort == "expiry_asc" else "desc"

        rows = await self.expiry_repo.find_unwound_batches(
            site_id, zone_id=zone_id, sku_id=sku_id,
            expiry_before=expiry_before, expiry_after=expiry_after,
            sort=sort_dir, skip=skip, limit=limit,
        )
        total = await self.expiry_repo.count_unwound_batches(
            site_id, zone_id=zone_id, sku_id=sku_id,
            expiry_before=expiry_before, expiry_after=expiry_after,
        )

        sku_ids = list({r["sku_id"] for r in rows})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}

        priority_seen: set[str] = set()
        items: list[ExpiryBatchItem] = []
        for r in rows:
            days = _days_remaining(r["expiry_date"], today_dt)
            key = r["sku_id"]
            is_priority = key not in priority_seen
            priority_seen.add(key)
            items.append(ExpiryBatchItem(
                sku_id=r["sku_id"],
                sku_name=sku_map.get(r["sku_id"], r["sku_id"]),
                section_id=int(r["section_id"]) if r.get("section_id") else 0,
                batch_id=r["batch_id"],
                expiry_date=_to_iso_date_str(r.get("expiry_date")) or "",
                days_remaining=days,
                qty=int(r.get("qty", 0)),
                status=_classify(days),
                is_priority=is_priority,
            ))
        return ExpiryBatchesResponse(items=items, total_count=total)

    async def get_risk_items(
        self, site_id: str, zone_id: str | None = None, status: str | None = None
    ) -> RiskItemsResponse:
        today_dt = _today_dt()
        thresholds = [
            ("expired", None, today_dt),
            ("critical", today_dt, today_dt + timedelta(days=CRITICAL_DAYS)),
            ("warning",
             today_dt + timedelta(days=CRITICAL_DAYS),
             today_dt + timedelta(days=WARNING_DAYS)),
            ("normal", today_dt + timedelta(days=WARNING_DAYS), None),
        ]
        summary = await self.expiry_repo.count_by_expiry_buckets(
            site_id, thresholds, zone_id=zone_id,
        )

        expiry_before, expiry_after = _status_to_range(status, today_dt)
        if expiry_before is None and expiry_after is None:
            expiry_before = today_dt + timedelta(days=WARNING_DAYS)
        rows = await self.expiry_repo.find_unwound_batches(
            site_id, zone_id=zone_id,
            expiry_before=expiry_before, expiry_after=expiry_after,
            sort="asc", skip=0, limit=200,
        )
        sku_ids = list({r["sku_id"] for r in rows})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}

        items: list[RiskItem] = []
        for r in rows:
            days = _days_remaining(r["expiry_date"], today_dt)
            items.append(RiskItem(
                sku_id=r["sku_id"],
                sku_name=sku_map.get(r["sku_id"], r["sku_id"]),
                section_id=int(r["section_id"]) if r.get("section_id") else 0,
                days_remaining=days,
                qty=int(r.get("qty", 0)),
                status=_classify(days),
            ))
        return RiskItemsResponse(
            summary=RiskSummary(
                normal_count=int(summary.get("normal", 0)),
                warning_count=int(summary.get("warning", 0)),
                critical_count=int(summary.get("critical", 0)),
                expired_count=int(summary.get("expired", 0)),
            ),
            items=items,
        )

    async def get_fefo_compliance(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        period: str = "daily",
    ) -> FefoComplianceResponse:
        daily = await self.inventory_repo.aggregate_daily_fefo_compliance(
            site_id, start_date, end_date, zone_id=zone_id,
        )
        compliant = sum(int(d["compliant_count"]) for d in daily)
        total = sum(int(d["total_count"]) for d in daily)
        rate = round(compliant / total * 100, 2) if total else 0.0
        trend = [
            FefoCompliancePoint(
                date=d["_id"],
                rate=round(int(d["compliant_count"]) / int(d["total_count"]) * 100, 2)
                if d["total_count"] else 0.0,
                compliant_count=int(d["compliant_count"]),
                total_count=int(d["total_count"]),
            )
            for d in daily
        ]
        return FefoComplianceResponse(
            overall_rate=rate,
            compliant_count=compliant,
            total_count=total,
            trend=trend,
        )

    async def get_fefo_violations(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        sku_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> FefoViolationsResponse:
        skip = max(page - 1, 0) * limit
        events = await self.inventory_repo.find_inventory_events(
            site_id, sku_id=sku_id, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
            fefo_compliant=False, skip=skip, limit=limit,
        )
        total = await self.inventory_repo.count_inventory_events(
            site_id, sku_id=sku_id, zone_id=zone_id,
            start_date=start_date, end_date=end_date, fefo_compliant=False,
        )
        sku_ids = list({e["sku_id"] for e in events if e.get("sku_id")})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}
        items = [
            FefoViolation(
                event_id=e.get("event_id", ""),
                sku_id=e.get("sku_id", ""),
                sku_name=sku_map.get(e.get("sku_id"), e.get("sku_id", "")),
                section_id=int(e["section_id"]) if e.get("section_id") else 0,
                zone_id=e.get("zone_id", ""),
                violation_type=e.get("event_type", "picking"),
                expected_expiry=_first_batch_expiry(e),
                actual_expiry=_last_batch_expiry(e),
                created_at=e["created_at"],
            )
            for e in events
        ]
        return FefoViolationsResponse(total_violations=total, items=items)

    async def get_fefo_by_zone(
        self,
        site_id: str,
        zone_id: str,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> FefoByZoneResponse:
        end_date = end_date or _today_dt()
        start_date = start_date or end_date - timedelta(days=30)

        all_events = await self.inventory_repo.find_inventory_events(
            site_id, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
            skip=0, limit=10000,
        )
        violations_raw = [e for e in all_events if not e.get("fefo_compliant", True)]
        total = len(all_events)
        rate = round((total - len(violations_raw)) / total * 100, 2) if total else 0.0

        sku_ids = list({e["sku_id"] for e in violations_raw if e.get("sku_id")})
        skus = await self.inventory_repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}
        violations = [
            ZoneFefoViolation(
                event_id=e.get("event_id", ""),
                sku_name=sku_map.get(e.get("sku_id"), e.get("sku_id", "")),
                section_id=int(e["section_id"]) if e.get("section_id") else 0,
                created_at=e["created_at"],
            )
            for e in violations_raw
        ]
        return FefoByZoneResponse(
            zone_id=zone_id,
            compliance_rate=rate,
            violation_count=len(violations_raw),
            violations=violations,
        )


def _today_dt() -> datetime:
    today = date.today()
    return datetime(today.year, today.month, today.day, tzinfo=timezone.utc)


def _days_remaining(expiry: Any, today_dt: datetime) -> int:
    """expiry_date(datetime/date/string/None) → 남은 일수.

    None·invalid 입력 시 0 반환 (방어). 호출자가 _classify로 status 산정 시
    0 → expired 처리되므로 안전 fallback.
    """
    if expiry is None:
        return 0
    if isinstance(expiry, datetime):
        expiry_d = expiry.date()
    elif isinstance(expiry, date):
        expiry_d = expiry
    else:
        try:
            expiry_d = date.fromisoformat(str(expiry)[:10])
        except (ValueError, TypeError):
            return 0
    return (expiry_d - today_dt.date()).days


def _status_to_range(
    status: str | None, today_dt: datetime
) -> tuple[datetime | None, datetime | None]:
    """status 필터를 (expiry_before, expiry_after) 범위로 변환."""
    if status == "expired":
        return today_dt, None
    if status == "critical":
        return today_dt + timedelta(days=CRITICAL_DAYS), today_dt
    if status == "warning":
        return today_dt + timedelta(days=WARNING_DAYS), today_dt + timedelta(days=CRITICAL_DAYS)
    if status == "normal":
        return None, today_dt + timedelta(days=WARNING_DAYS)
    return None, None


def _first_batch_expiry(event: dict[str, Any]) -> str | None:
    return _affected_expiry_at(event, 0)


def _last_batch_expiry(event: dict[str, Any]) -> str | None:
    return _affected_expiry_at(event, -1)


def _affected_expiry_at(event: dict[str, Any], idx: int) -> str | None:
    """batches_affected[idx].expiry_date를 'YYYY-MM-DD' string으로 반환.

    historical doc 보호:
    - dict 5 필드: 정상 path. expiry_date 추출 후 string 정규화
    - string list (legacy batch_id만): expiry_date 없음 → None
    - None/빈 리스트: None
    """
    affected = event.get("batches_affected") or []
    if not affected:
        return None
    item = affected[idx]
    if isinstance(item, dict):
        return _to_iso_date_str(item.get("expiry_date"))
    return None


def _to_iso_date_str(v: Any) -> str | None:
    """expiry_date 정규화 — datetime/date/string → 'YYYY-MM-DD' string."""
    if v is None:
        return None
    if isinstance(v, str):
        return v[:10]
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, date):
        return v.isoformat()
    return None
