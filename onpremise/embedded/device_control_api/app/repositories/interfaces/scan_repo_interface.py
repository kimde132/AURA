"""스캔 데이터 저장소 인터페이스.

scan_sessions  : 스캔 단위 메타 (상태, 집계값)
scan_items     : 감지된 개별 아이템 (barcode, sku_id, retry_count 등)
inventory_snapshots : SECTION_FINISH 시점 SKU별 수량 스냅샷
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ScanRepositoryInterface(ABC):
    @abstractmethod
    async def create_scan_session(
        self, scan_id: str, section_id: str, site_id: str, zone_id: str
    ) -> None: ...

    @abstractmethod
    async def upsert_item(
        self, scan_id: str, item_id: int, data: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def get_items(self, scan_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def finish_scan_session(
        self, scan_id: str, summary: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def save_inventory_snapshots(
        self, docs: list[dict[str, Any]]
    ) -> None: ...
