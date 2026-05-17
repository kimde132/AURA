"""스코프(zone 단위) 조회 Repository.

- MySQL zones / capacity_settings
- MongoDB batches (zone_id 기준)

zone 단위의 worst stock_status 산출에 필요한 최소한의 조회만 담당하며,
status 분류·집계는 service에서 처리한다.
"""
from __future__ import annotations

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.interfaces.scope_repo_interface import ScopeRepositoryInterface


class ScopeRepository(ScopeRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase, session: AsyncSession):
        self.db = db
        self.session = session

    async def find_zones(self, site_id: str) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT zone_id, zone_name
                FROM zones
                WHERE site_id = :site_id AND is_active = TRUE
                ORDER BY zone_name
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def find_batch_documents_by_zone(
        self, site_id: str, zone_id: str
    ) -> list[dict[str, Any]]:
        cursor = self.db.batches.find({"site_id": site_id, "zone_id": zone_id})
        return await cursor.to_list(length=None)

    async def find_capacity_settings(self, site_id: str) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT sku_id, section_id, standard_qty, updated_at
                FROM capacity_settings
                WHERE site_id = :site_id
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def find_section_counts_by_zone(self, site_id: str) -> dict[str, int]:
        result = await self.session.execute(
            text("""
                SELECT s.zone_id, COUNT(*) AS cnt
                FROM sections s
                JOIN zones z ON z.zone_id = s.zone_id
                WHERE z.site_id = :site_id AND s.is_active = TRUE
                GROUP BY s.zone_id
            """),
            {"site_id": site_id},
        )
        return {r["zone_id"]: int(r["cnt"]) for r in result.mappings().all()}
