"""대시보드 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from app.models.inventory import (
    CapacityKpiResponse,
    FlowKpiResponse,
    TopItemsResponse,
    ValidityKpiResponse,
    ValidityListResponse,
)


class DashboardServiceInterface(ABC):
    @abstractmethod
    async def get_inbound(self, site_id: str, **kwargs: Any) -> FlowKpiResponse: ...

    @abstractmethod
    async def get_outbound(self, site_id: str, **kwargs: Any) -> FlowKpiResponse: ...

    @abstractmethod
    async def get_validity(
        self,
        site_id: str,
        zone_id: str | None = None,
        compare_to: str | None = None,
    ) -> ValidityKpiResponse: ...

    @abstractmethod
    async def get_capacity(
        self,
        site_id: str,
        zone_id: str | None = None,
        lang: str = "ko",
    ) -> CapacityKpiResponse: ...

    @abstractmethod
    async def get_top_items(
        self,
        site_id: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
        lang: str = "ko",
    ) -> TopItemsResponse: ...

    @abstractmethod
    async def get_validity_list(
        self,
        site_id: str,
        zone_id: str | None = None,
        limit: int = 5,
        lang: str = "ko",
    ) -> ValidityListResponse: ...
