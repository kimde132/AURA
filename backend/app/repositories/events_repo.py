"""Zone 접근 이벤트 Repository (MongoDB + MySQL)."""
from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.interfaces.events_repo_interface import EventsRepositoryInterface


class EventsRepository(EventsRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase, session: AsyncSession) -> None:
        self.db = db
        self.session = session

    async def find_camera_roi_mapping(
        self, camera_id: str, plotter_id: str | None
    ) -> dict | None:
        if plotter_id is not None:
            sql = text(
                "SELECT zone_id, section_id, site_id"
                " FROM camera_roi_mappings"
                " WHERE camera_id = :camera_id AND plotter_id = :plotter_id"
                " LIMIT 1"
            )
            params = {"camera_id": camera_id, "plotter_id": plotter_id}
        else:
            sql = text(
                "SELECT zone_id, section_id, site_id"
                " FROM camera_roi_mappings"
                " WHERE camera_id = :camera_id"
                " LIMIT 1"
            )
            params = {"camera_id": camera_id}

        result = await self.session.execute(sql, params)
        row = result.mappings().first()
        if row is None:
            return None
        return {
            "zone_id": row["zone_id"],
            "section_id": row["section_id"],
            "site_id": row["site_id"],
        }

    async def save_zone_access_event(self, doc: dict) -> None:
        await self.db.zone_access_events.insert_one(doc)
