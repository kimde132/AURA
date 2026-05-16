"""Zone 접근 이벤트 처리 서비스."""
from __future__ import annotations

from datetime import datetime, timezone

from app.repositories.interfaces.events_repo_interface import EventsRepositoryInterface
from app.services.interfaces.events_service_interface import EventsServiceInterface


class EventsService(EventsServiceInterface):
    def __init__(self, repo: EventsRepositoryInterface) -> None:
        self.repo = repo

    async def handle_access_event(self, payload: dict) -> dict:
        """camera_roi_mappings 조회 → MongoDB 저장 → Socket.io emit용 정보 반환.

        Returns:
            dict with keys: site_id, zone_id, section_id

        Raises:
            ValueError: camera_id + plotter_id 조합이 매핑 테이블에 없을 때
        """
        camera_id = payload["camera_id"]
        plotter_id = payload.get("plotter_id")

        mapping = await self.repo.find_camera_roi_mapping(camera_id, plotter_id)
        if mapping is None:
            raise ValueError("camera_roi_mapping not found")

        zone_id = mapping["zone_id"]
        section_id = mapping["section_id"]
        site_id = mapping["site_id"]

        now = datetime.now(timezone.utc)
        doc = {
            "event_type": payload["event_type"],
            "camera_id": camera_id,
            "plotter_id": plotter_id,
            "zone_id": zone_id,
            "section_id": section_id,
            "site_id": site_id,
            "timestamp": payload["timestamp"],
            "received_at": now,
            "created_at": now,
        }
        await self.repo.save_zone_access_event(doc)

        return {"site_id": site_id, "zone_id": zone_id, "section_id": section_id}
