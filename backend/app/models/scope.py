"""스코프(zone 리스트 + worst stock_status) 모델."""
from __future__ import annotations

from pydantic import BaseModel

from app.models.inventory import StockStatus


# ---------- GET /scope/zones ----------

class ZoneScopeItem(BaseModel):
    zone_id: str
    zone_name: str
    status: StockStatus
    below_standard_sku_count: int
    section_count: int
    low_stock_section_count: int


class ZoneScopeResponse(BaseModel):
    zones: list[ZoneScopeItem]
