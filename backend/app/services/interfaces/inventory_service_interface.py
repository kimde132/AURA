"""재고 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any

from app.models.inventory import (
    BatchesResponse,
    EventSnapshotsResponse,
    InboundCreateResponse,
    InventoryEventsResponse,
    ManualAdjustResponse,
    RefillRequestCreateResponse,
    RefillRequestListResponse,
    SectionDetailResponse,
    StockDetail,
    StockListResponse,
    StockTrendResponse,
    ZoneSectionsResponse,
)


class InventoryServiceInterface(ABC):
    @abstractmethod
    async def get_stock(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: int | None = None,
        search: str | None = None,
        status: str | None = None,
        sort_by: str = "capacity_rate",
        order: str = "asc",
        page: int = 1,
        limit: int = 20,
        lang: str = "ko",
    ) -> StockListResponse: ...

    @abstractmethod
    async def get_stock_by_sku(
        self,
        site_id: str,
        sku_id: str,
        lang: str = "ko",
    ) -> StockDetail: ...

    @abstractmethod
    async def get_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: int | None = None,
        sku_id: str | None = None,
    ) -> BatchesResponse: ...

    @abstractmethod
    async def get_events(
        self,
        site_id: str,
        sku_id: str | None = None,
        zone_id: str | None = None,
        section_id: int | None = None,
        event_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
        lang: str = "ko",
    ) -> InventoryEventsResponse: ...

    @abstractmethod
    async def get_event_snapshots(
        self, site_id: str, event_id: str
    ) -> EventSnapshotsResponse: ...

    @abstractmethod
    async def get_zone_sections(
        self,
        site_id: str,
        zone_id: str,
        lang: str = "ko",
    ) -> ZoneSectionsResponse: ...

    @abstractmethod
    async def get_zone_section_detail(
        self,
        site_id: str,
        zone_id: str,
        section_id: int,
        lang: str = "ko",
    ) -> SectionDetailResponse: ...

    @abstractmethod
    async def get_stock_trend(
        self,
        site_id: str,
        sku_id: str,
        period: str = "7d",
    ) -> StockTrendResponse: ...

    @abstractmethod
    async def create_refill_requests(
        self,
        site_id: str,
        items: list[dict[str, Any]],
        reason: str | None,
        requested_by: str,
    ) -> RefillRequestCreateResponse: ...

    @abstractmethod
    async def list_refill_requests(
        self,
        site_id: str,
        statuses: list[str] | None = None,
        page: int = 1,
        limit: int = 20,
        lang: str = "ko",
    ) -> RefillRequestListResponse: ...

    @abstractmethod
    async def manual_adjust(
        self,
        site_id: str,
        sku_id: str,
        section_id: int,
        adjusted_qty: int,
        reason: str,
        adjusted_by: str,
    ) -> ManualAdjustResponse: ...

    @abstractmethod
    async def register_inbound(
        self,
        site_id: str,
        sku_id: str,
        section_id: int,
        expiry_date: date,
        qty: int,
        registered_by: str,
    ) -> InboundCreateResponse: ...
