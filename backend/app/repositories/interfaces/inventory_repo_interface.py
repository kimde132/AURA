"""재고 도메인 Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class InventoryRepositoryInterface(ABC):
    # ===== MongoDB: batches =====

    @abstractmethod
    async def find_batch_documents(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: int | None = None,
        sku_id: str | None = None,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_batch_document(
        self, site_id: str, section_id: int, sku_id: str
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def replace_batches(
        self,
        site_id: str,
        section_id: int,
        sku_id: str,
        batches: list[dict[str, Any]],
        total_qty: int,
        fefo_status: str,
        last_updated_at: datetime,
    ) -> None: ...

    @abstractmethod
    async def push_batch(
        self,
        site_id: str,
        section_id: int,
        sku_id: str,
        batch: dict[str, Any],
        zone_id: str,
    ) -> None: ...

    # ===== MongoDB: inventory_events =====

    @abstractmethod
    async def insert_inventory_event(self, event: dict[str, Any]) -> str: ...

    @abstractmethod
    async def find_inventory_events(
        self,
        site_id: str,
        sku_id: str | None = None,
        zone_id: str | None = None,
        section_id: int | None = None,
        event_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        fefo_compliant: bool | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_inventory_events(
        self,
        site_id: str,
        sku_id: str | None = None,
        zone_id: str | None = None,
        section_id: int | None = None,
        event_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        fefo_compliant: bool | None = None,
    ) -> int: ...

    @abstractmethod
    async def get_sku_qty_before_date(
        self, site_id: str, sku_id: str, before_date: datetime
    ) -> int | None: ...

    @abstractmethod
    async def aggregate_sku_daily_trend(
        self,
        site_id: str,
        sku_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def aggregate_daily_fefo_compliance(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        event_type: str = "picking",
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def aggregate_event_totals(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, int]: ...

    @abstractmethod
    async def aggregate_top_skus(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def aggregate_daily_units(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[dict[str, Any]]: ...

    # ===== MySQL: monthly_consumption =====

    @abstractmethod
    async def get_monthly_consumption(
        self, site_id: str, sku_id: str, year: int, month: int
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def find_monthly_consumption_for_skus(
        self, site_id: str, sku_ids: list[str], year: int, month: int
    ) -> list[dict[str, Any]]: ...

    # ===== MySQL: capacity_settings =====

    @abstractmethod
    async def find_capacity_settings(
        self, site_id: str, sku_id: str | None = None, section_id: int | None = None
    ) -> list[dict[str, Any]]: ...

    # ===== MySQL: skus =====

    @abstractmethod
    async def get_sku(self, sku_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def find_skus_by_ids(self, sku_ids: list[str]) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_sku_by_code(self, site_id: str, sku_code: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_sku_by_barcode(self, site_id: str, barcode: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def create_temp_sku(self, site_id: str, barcode: str) -> str: ...

    # ===== MySQL: sections (last_scanned_at) =====

    @abstractmethod
    async def get_section_last_scanned_at(self, section_id: int) -> datetime | None: ...

    @abstractmethod
    async def update_section_last_scanned_at(
        self, section_id: int, scanned_at: datetime
    ) -> None: ...

    # ===== MySQL: zones =====

    @abstractmethod
    async def find_zones(self, site_id: str) -> list[dict[str, Any]]: ...

    # ===== MySQL: sections =====

    @abstractmethod
    async def find_sections(self, site_id: str) -> list[dict[str, Any]]:
        """section_id → section_name + zone 정보 매핑용. sections JOIN zones."""
        ...

    @abstractmethod
    async def find_sections_by_zone(
        self, site_id: str, zone_id: str
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_open_alerts_for_section(
        self, site_id: str, section_id: int
    ) -> int: ...

    # ===== Scheduler 전용 =====

    @abstractmethod
    async def find_all_batch_documents(self, site_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_skus_with_expiry_settings(
        self, site_id: str, sku_ids: list[str]
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_all_sites(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_alert_settings(self, site_id: str) -> list[dict[str, Any]]: ...

    # ===== MySQL: refill_requests =====

    @abstractmethod
    async def insert_refill_requests(self, rows: list[dict[str, Any]]) -> None: ...

    @abstractmethod
    async def find_refill_requests(
        self,
        site_id: str,
        statuses: list[str] | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_refill_requests(
        self,
        site_id: str,
        statuses: list[str] | None = None,
    ) -> int: ...

    # ===== MongoDB: inventory_events (단건 조회) =====

    @abstractmethod
    async def find_event_by_id(self, event_id: str) -> dict[str, Any] | None: ...

    # ===== MySQL: image_assets =====

    @abstractmethod
    async def insert_image_asset(
        self,
        site_id: str,
        asset_type: str,
        reference_id: str,
        s3_key: str,
        file_size_kb: int | None = None,
        captured_at: datetime | None = None,
    ) -> None: ...

    @abstractmethod
    async def find_image_assets(
        self, asset_type: str, reference_id: str
    ) -> list[dict[str, Any]]: ...
