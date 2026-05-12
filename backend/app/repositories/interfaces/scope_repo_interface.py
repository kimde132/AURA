"""스코프(zones) Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ScopeRepositoryInterface(ABC):

    @abstractmethod
    async def find_zones(self, site_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_batch_documents_by_zone(
        self, site_id: str, zone_id: str
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_capacity_settings(self, site_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_section_counts_by_zone(self, site_id: str) -> dict[str, int]: ...
