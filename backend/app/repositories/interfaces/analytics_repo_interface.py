"""운영 통계 도메인 Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any


class AnalyticsRepositoryInterface(ABC):
    # ===== MySQL =====

    @abstractmethod
    async def find_monthly_consumption(
        self,
        site_id: str,
        sku_id: str | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_kpi_snapshots(
        self, site_id: str, start_date: date, end_date: date
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_kpi_snapshot_latest(self, site_id: str) -> dict[str, Any] | None: ...

    # ===== MongoDB: zone_access_events =====

    @abstractmethod
    async def aggregate_zone_access(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def aggregate_zone_access_daily(
        self,
        site_id: str,
        zone_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[dict[str, Any]]: ...

    # ===== MongoDB: inventory_events (analytics 집계) =====

    @abstractmethod
    async def aggregate_outbound_frequency(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def aggregate_event_summary(
        self, site_id: str, start_date: datetime, end_date: datetime
    ) -> dict[str, int]: ...

    @abstractmethod
    async def find_inventory_events_log(
        self,
        site_id: str,
        keyword: str | None = None,
        zone_id: str | None = None,
        sku_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_inventory_events_log(
        self,
        site_id: str,
        keyword: str | None = None,
        zone_id: str | None = None,
        sku_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int: ...
