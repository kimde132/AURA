"""현장 설정 조회 인터페이스 — barcode → SKU 매핑 등."""
from __future__ import annotations

from abc import ABC, abstractmethod


class SiteConfigInterface(ABC):
    @abstractmethod
    async def lookup_sku_by_barcode(self, site_id: str, barcode: str) -> str | None:
        """barcode → sku_id 매핑. 매핑 실패 시 None (UNKNOWN 처리)."""
        ...
