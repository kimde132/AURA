"""AI 모니터링 도메인 Repository.

MongoDB scan_logs, motion_logs, detection_metrics 조회.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.interfaces.monitoring_repo_interface import (
    MonitoringRepositoryInterface,
)


class MonitoringRepository(MonitoringRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    # ===== scan_logs =====

    async def find_scan_logs(
        self,
        site_id: str,
        failure_reason: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        f = self._build_log_filter(site_id, zone_id, start_date, end_date)
        if failure_reason:
            f["failure_reason"] = failure_reason
        cursor = self.db.scan_logs.find(f).sort("created_at", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count_scan_logs(
        self,
        site_id: str,
        failure_reason: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int:
        f = self._build_log_filter(site_id, zone_id, start_date, end_date)
        if failure_reason:
            f["failure_reason"] = failure_reason
        return await self.db.scan_logs.count_documents(f)

    # ===== motion_logs =====

    async def find_motion_logs(
        self,
        site_id: str,
        log_type: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        f = self._build_log_filter(site_id, zone_id, start_date, end_date)
        if log_type:
            f["log_type"] = log_type
        cursor = self.db.motion_logs.find(f).sort("created_at", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count_motion_logs(
        self,
        site_id: str,
        log_type: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int:
        f = self._build_log_filter(site_id, zone_id, start_date, end_date)
        if log_type:
            f["log_type"] = log_type
        return await self.db.motion_logs.count_documents(f)

    # ===== detection_metrics =====

    async def find_detection_metrics(
        self,
        site_id: str,
        metric_type: str,
        component: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[dict[str, Any]]:
        f: dict[str, Any] = {"site_id": site_id, "metric_type": metric_type}
        if component:
            f["component"] = component
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["measured_at"] = range_
        cursor = self.db.detection_metrics.find(f).sort("measured_at", 1)
        return await cursor.to_list(length=None)

    async def aggregate_metric_summary(
        self,
        site_id: str,
        metric_type: str,
        component: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any] | None:
        match: dict[str, Any] = {"site_id": site_id, "metric_type": metric_type}
        if component:
            match["component"] = component
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            match["measured_at"] = range_
        pipeline = [
            {"$match": match},
            {"$group": {
                "_id": None,
                "avg_value": {"$avg": "$value"},
                "min_value": {"$min": "$value"},
                "max_value": {"$max": "$value"},
                "below_threshold_count": {"$sum": {"$cond": ["$is_below_threshold", 1, 0]}},
                "threshold": {"$last": "$threshold"},
            }},
        ]
        docs = await self.db.detection_metrics.aggregate(pipeline).to_list(length=1)
        return docs[0] if docs else None

    async def find_latest_metric_per_component(
        self, site_id: str
    ) -> list[dict[str, Any]]:
        """device-status용. 컴포넌트별 가장 최근 metric 1건씩."""
        pipeline = [
            {"$match": {"site_id": site_id}},
            {"$sort": {"measured_at": -1}},
            {"$group": {
                "_id": "$component",
                "metric_type": {"$first": "$metric_type"},
                "value": {"$first": "$value"},
                "is_below_threshold": {"$first": "$is_below_threshold"},
                "measured_at": {"$first": "$measured_at"},
            }},
        ]
        return await self.db.detection_metrics.aggregate(pipeline).to_list(length=None)

    async def find_threshold_breaches(
        self,
        site_id: str,
        component: str | None = None,
        keyword: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """system-logs용. is_below_threshold=True인 metric을 시간 역순으로."""
        f: dict[str, Any] = {"site_id": site_id, "is_below_threshold": True}
        if component:
            f["component"] = component
        if keyword:
            f["metric_type"] = {"$regex": keyword, "$options": "i"}
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["measured_at"] = range_
        cursor = self.db.detection_metrics.find(f).sort("measured_at", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count_threshold_breaches(
        self,
        site_id: str,
        component: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int:
        f: dict[str, Any] = {"site_id": site_id, "is_below_threshold": True}
        if component:
            f["component"] = component
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["measured_at"] = range_
        return await self.db.detection_metrics.count_documents(f)

    # ===== helpers =====

    @staticmethod
    def _build_log_filter(
        site_id: str,
        zone_id: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
    ) -> dict[str, Any]:
        f: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            f["zone_id"] = zone_id
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["created_at"] = range_
        return f
