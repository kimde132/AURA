"""Mock 현장 설정 — 하드코딩 barcode → sku_id 매핑.

02_data.sql 초기 데이터와 연동: sku-001, sku-003, sku-002
"""
from __future__ import annotations

import logging

from app.services.interfaces.site_config_interface import SiteConfigInterface

log = logging.getLogger(__name__)

_BARCODE_MAP: dict[str, str] = {
    "8801234567890": "sku-001",
    "8809876543210": "sku-003",
    "8805555555555": "sku-002",
}


class SiteConfigMock(SiteConfigInterface):
    async def lookup_sku_by_barcode(self, site_id: str, barcode: str) -> str | None:
        sku_id = _BARCODE_MAP.get(barcode)
        log.info("[mock] barcode=%s → sku_id=%s", barcode, sku_id)
        return sku_id
