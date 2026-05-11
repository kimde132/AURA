"""스캔 도메인 Repository.

MongoDB scan_sessions / scan_items / scan_logs 컬렉션 직접 접근.
"""
from __future__ import annotations

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface


class ScanRepository(ScanRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db

    # ===== scan_sessions =====

    async def upsert_scan_session(
        self, scan_id: int, fields: dict[str, Any]
    ) -> None:
        await self.db.scan_sessions.update_one(
            {"scan_id": scan_id},
            {"$set": fields},
            upsert=True,
        )

    async def update_scan_session(
        self, scan_id: int, fields: dict[str, Any]
    ) -> None:
        await self.db.scan_sessions.update_one(
            {"scan_id": scan_id},
            {"$set": fields},
        )

    async def get_scan_session(
        self, scan_id: int, projection: dict[str, Any] | None = None
    ) -> dict[str, Any] | None:
        return await self.db.scan_sessions.find_one(
            {"scan_id": scan_id}, projection
        )

    # ===== scan_items =====

    async def upsert_scan_item(
        self, scan_id: int, item_id: int, fields: dict[str, Any]
    ) -> None:
        await self.db.scan_items.update_one(
            {"scan_id": scan_id, "item_id": item_id},
            {"$set": fields},
            upsert=True,
        )

    async def update_scan_item_with_retry(
        self, scan_id: int, item_id: int, set_fields: dict[str, Any]
    ) -> None:
        await self.db.scan_items.update_one(
            {"scan_id": scan_id, "item_id": item_id},
            {"$set": set_fields, "$inc": {"retry_count": 1}},
        )

    async def find_scan_items(self, scan_id: int) -> list[dict[str, Any]]:
        cursor = self.db.scan_items.find({"scan_id": scan_id})
        return await cursor.to_list(length=None)

    # ===== scan_logs =====

    async def insert_scan_log(self, log: dict[str, Any]) -> None:
        await self.db.scan_logs.insert_one(log)
