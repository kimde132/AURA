"""EventsService 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod


class EventsServiceInterface(ABC):
    @abstractmethod
    async def handle_access_event(self, payload: dict) -> str | None:
        """zone_access_events 저장 후 Socket.io emit에 필요한 site_id 반환."""
        ...
