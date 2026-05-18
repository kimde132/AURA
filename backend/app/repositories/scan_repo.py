"""스캔 도메인 Repository.

MongoDB scan_sessions / scan_items / scan_logs 컬렉션 직접 접근.
"""
from __future__ import annotations

import datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface


def _coerce_dates(fields: dict[str, Any]) -> dict[str, Any]:
    """datetime.date → datetime.datetime 변환 (BSON은 date 타입 미지원)."""
    result = {}
    for k, v in fields.items():
        if type(v) is datetime.date:
            result[k] = datetime.datetime(v.year, v.month, v.day, tzinfo=datetime.timezone.utc)
        else:
            result[k] = v
    return result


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

    async def push_scan_state(
        self, scan_id: int, entry: dict[str, Any], session_fields: dict[str, Any]
    ) -> None:
        """status_history[]에 push + 세션 최신 상태 갱신 (ADR-039 scan_state).

        upsert로 동작: scan_sessions doc이 아직 없는 경우(자동 흐름의 첫 accepted 등)도
        새로 만들어 적재한다. session_fields에는 trigger_source/zone_id/section_id 등 메타.
        """
        await self.db.scan_sessions.update_one(
            {"scan_id": scan_id},
            {
                "$push": {"status_history": entry},
                "$set": {**session_fields, "scan_id": scan_id},
            },
            upsert=True,
        )

    # ===== scan_items =====

    async def upsert_scan_item(
        self, scan_id: int, item_id: int, fields: dict[str, Any]
    ) -> None:
        await self.db.scan_items.update_one(
            {"scan_id": scan_id, "item_id": item_id},
            {"$set": _coerce_dates(fields)},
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
