"""EventsRepository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod


class EventsRepositoryInterface(ABC):
    @abstractmethod
    async def find_camera_roi_mapping(
        self, camera_id: str, plotter_id: str | None
    ) -> dict | None:
        """camera_roi_mappings 조회.

        plotter_id가 None이면 camera_id만으로 첫 번째 매핑 반환.
        미존재 시 None 반환.
        반환 dict 키: zone_id, section_id, site_id
        """
        ...

    @abstractmethod
    async def save_zone_access_event(self, doc: dict) -> None: ...
