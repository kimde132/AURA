"""알림 도메인 Repository.

MongoDB alerts 컬렉션에 대한 CRUD를 담당한다.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.interfaces.alerts_repo_interface import AlertsRepositoryInterface


class AlertsRepository(AlertsRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    async def find_alerts(
        self,
        site_id: str,
        status: str | None = None,
        alert_type: str | None = None,
        severity: str | None = None,
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        f = self._build_filter(
            site_id, status, alert_type, severity, sku_id, section_id, zone_id,
        )
        cursor = self.db.alerts.find(f, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count_alerts(
        self,
        site_id: str,
        status: str | None = None,
        alert_type: str | None = None,
        severity: str | None = None,
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
    ) -> int:
        return await self.db.alerts.count_documents(
            self._build_filter(
                site_id, status, alert_type, severity, sku_id, section_id, zone_id,
            )
        )

    async def count_pending(self, site_id: str) -> int:
        return await self.db.alerts.count_documents(
            {"site_id": site_id, "status": "pending"}
        )

    async def count_in_process(self, site_id: str) -> int:
        return await self.db.alerts.count_documents(
            {"site_id": site_id, "status": "in_process"}
        )

    async def count_critical(self, site_id: str) -> int:
        return await self.db.alerts.count_documents(
            {"site_id": site_id, "severity": "critical"}
        )

    async def get_alert(self, alert_id: str) -> dict[str, Any] | None:
        return await self.db.alerts.find_one({"alert_id": alert_id})

    async def update_alert_status(
        self, alert_id: str, status: str, read_at: datetime | None = None
    ) -> bool:
        update: dict[str, Any] = {"status": status}
        if read_at is not None:
            update["read_at"] = read_at
        result = await self.db.alerts.update_one(
            {"alert_id": alert_id}, {"$set": update}
        )
        return result.matched_count > 0

    async def insert_alert(self, alert: dict[str, Any]) -> str:
        result = await self.db.alerts.insert_one(alert)
        return str(result.inserted_id)

    @staticmethod
    def _build_filter(
        site_id: str,
        status: str | None,
        alert_type: str | None,
        severity: str | None,
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
    ) -> dict[str, Any]:
        f: dict[str, Any] = {"site_id": site_id}
        if status:
            f["status"] = status
        if alert_type:
            f["alert_type"] = alert_type
        if severity:
            f["severity"] = severity
        # target.* 는 alert insert 시점에 denormalize 된 값
        if sku_id:
            f["target.sku_id"] = sku_id
        if section_id:
            f["target.section_id"] = section_id
        if zone_id:
            f["target.zone_id"] = zone_id
        return f
