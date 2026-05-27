"""운영 통계 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any

from app.models.analytics import (
    AnalyticsEventsResponse,
    ConsumptionResponse,
    KpiResponse,
    OutboundFrequencyResponse,
    StatsResponse,
    ZoneAccessResponse,
)


class AnalyticsServiceInterface(ABC):
    @abstractmethod
    async def get_consumption(
        self,
        site_id: str,
        year: int,
        sku_id: str | None = None,
        month: int | None = None,
        lang: str = "ko",
    ) -> ConsumptionResponse: ...

    @abstractmethod
    async def get_outbound_frequency(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        limit: int = 10,
        lang: str = "ko",
    ) -> OutboundFrequencyResponse: ...

    @abstractmethod
    async def get_zone_access(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
    ) -> ZoneAccessResponse: ...

    @abstractmethod
    async def get_stats(
        self, site_id: str, start_date: datetime, end_date: datetime
    ) -> StatsResponse: ...

    @abstractmethod
    async def get_events(
        self,
        site_id: str,
        category: str | None = None,
        keyword: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        zone_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> AnalyticsEventsResponse: ...

    @abstractmethod
    async def get_kpi(
        self, site_id: str, start_date: date, end_date: date
    ) -> KpiResponse: ...
