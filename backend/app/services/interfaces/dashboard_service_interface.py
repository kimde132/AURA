"""대시보드 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class DashboardServiceInterface(ABC):
    @abstractmethod
    async def get_inbound(self, site_id: str, **kwargs: Any) -> dict[str, Any]: ...

    @abstractmethod
    async def get_outbound(self, site_id: str, **kwargs: Any) -> dict[str, Any]: ...

    @abstractmethod
    async def get_validity(
        self, site_id: str, zone_id: str | None = None
    ) -> dict[str, Any]: ...

    @abstractmethod
    async def get_capacity(
        self, site_id: str, zone_id: str | None = None
    ) -> dict[str, Any]: ...

    @abstractmethod
    async def get_top_items(
        self,
        site_id: str,
        type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
    ) -> dict[str, Any]: ...

    @abstractmethod
    async def get_validity_list(
        self, site_id: str, zone_id: str | None = None, limit: int = 5
    ) -> dict[str, Any]: ...

    @abstractmethod
    async def get_watchlist(
        self,
        site_id: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
    ) -> dict[str, Any]: ...
