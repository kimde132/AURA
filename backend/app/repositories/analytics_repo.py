"""운영 통계 도메인 Repository.

- MySQL: monthly_consumption, kpi_snapshots
- MongoDB: zone_access_events, inventory_events (집계 쿼리 위주)
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.interfaces.analytics_repo_interface import (
    AnalyticsRepositoryInterface,
)


class AnalyticsRepository(AnalyticsRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase, session: AsyncSession):
        self.db = db
        self.session = session

    # ===== MySQL: monthly_consumption =====

    async def find_monthly_consumption(
        self,
        site_id: str,
        sku_id: str | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT site_id, sku_id, year, month, total_qty, picking_count
            FROM monthly_consumption
            WHERE site_id = :site_id
        """
        params: dict[str, Any] = {"site_id": site_id}
        if sku_id:
            sql += " AND sku_id = :sku_id"
            params["sku_id"] = sku_id
        if year is not None:
            sql += " AND year = :year"
            params["year"] = year
        if month is not None:
            sql += " AND month = :month"
            params["month"] = month
        sql += " ORDER BY year DESC, month DESC"
        result = await self.session.execute(text(sql), params)
        return [dict(r) for r in result.mappings().all()]

    # ===== MySQL: kpi_snapshots =====

    async def find_kpi_snapshots(
        self, site_id: str, start_date: date, end_date: date
    ) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT snapshot_date, inventory_accuracy, fefo_compliance,
                       ocr_success_rate, detection_accuracy, false_positive_rate,
                       total_picking, total_replenishment, fefo_violation_count
                FROM kpi_snapshots
                WHERE site_id = :site_id
                  AND snapshot_date BETWEEN :start_date AND :end_date
                ORDER BY snapshot_date ASC
            """),
            {"site_id": site_id, "start_date": start_date, "end_date": end_date},
        )
        return [dict(r) for r in result.mappings().all()]

    async def get_kpi_snapshot_latest(self, site_id: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT snapshot_date, inventory_accuracy, fefo_compliance,
                       ocr_success_rate, detection_accuracy, false_positive_rate
                FROM kpi_snapshots
                WHERE site_id = :site_id
                ORDER BY snapshot_date DESC
                LIMIT 1
            """),
            {"site_id": site_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    # ===== MongoDB: zone_access_events =====

    async def aggregate_zone_access(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
    ) -> list[dict[str, Any]]:
        match: dict[str, Any] = {
            "site_id": site_id,
            "created_at": {"$gte": start_date, "$lte": end_date},
        }
        if zone_id:
            match["zone_id"] = zone_id
        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            {"$group": {
                "_id": "$zone_id",
                "access_count": {"$sum": 1},
                "confirmed_count": {"$sum": {"$cond": ["$access_confirmed", 1, 0]}},
                "avg_dwell_time_sec": {"$avg": "$dwell_time_sec"},
            }},
        ]
        return await self.db.zone_access_events.aggregate(pipeline).to_list(length=None)

    async def aggregate_zone_access_daily(
        self,
        site_id: str,
        zone_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[dict[str, Any]]:
        pipeline = [
            {"$match": {
                "site_id": site_id,
                "zone_id": zone_id,
                "created_at": {"$gte": start_date, "$lte": end_date},
            }},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "count": {"$sum": 1},
            }},
            {"$sort": {"_id": 1}},
        ]
        return await self.db.zone_access_events.aggregate(pipeline).to_list(length=None)

    # ===== MongoDB: inventory_events (analytics용 집계) =====

    async def aggregate_outbound_frequency(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        match: dict[str, Any] = {
            "site_id": site_id,
            "event_type": "picking",
            "created_at": {"$gte": start_date, "$lte": end_date},
        }
        if zone_id:
            match["zone_id"] = zone_id
        pipeline = [
            {"$match": match},
            {"$group": {
                "_id": "$sku_id",
                "picking_count": {"$sum": 1},
                "total_qty": {"$sum": {"$abs": "$delta_qty"}},
            }},
            {"$sort": {"picking_count": -1}},
            {"$limit": limit},
        ]
        return await self.db.inventory_events.aggregate(pipeline).to_list(length=limit)

    async def aggregate_event_summary(
        self, site_id: str, start_date: datetime, end_date: datetime
    ) -> dict[str, int]:
        """전체 picking·replenishment 건수 합계."""
        pipeline = [
            {"$match": {
                "site_id": site_id,
                "created_at": {"$gte": start_date, "$lte": end_date},
            }},
            {"$group": {"_id": "$event_type", "count": {"$sum": 1}}},
        ]
        docs = await self.db.inventory_events.aggregate(pipeline).to_list(length=None)
        return {d["_id"]: int(d["count"]) for d in docs}

    async def find_inventory_events_log(
        self,
        site_id: str,
        keyword: str | None = None,
        zone_id: str | None = None,
        sku_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """/analytics/events의 inventory 카테고리 소스."""
        f: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            f["zone_id"] = zone_id
        if sku_id:
            f["sku_id"] = sku_id
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["created_at"] = range_
        if keyword:
            f["$or"] = [
                {"sku_id": {"$regex": keyword, "$options": "i"}},
                {"section_id": {"$regex": keyword, "$options": "i"}},
            ]
        cursor = (
            self.db.inventory_events.find(f)
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def count_inventory_events_log(
        self,
        site_id: str,
        keyword: str | None = None,
        zone_id: str | None = None,
        sku_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int:
        f: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            f["zone_id"] = zone_id
        if sku_id:
            f["sku_id"] = sku_id
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["created_at"] = range_
        if keyword:
            f["$or"] = [
                {"sku_id": {"$regex": keyword, "$options": "i"}},
                {"section_id": {"$regex": keyword, "$options": "i"}},
            ]
        return await self.db.inventory_events.count_documents(f)
