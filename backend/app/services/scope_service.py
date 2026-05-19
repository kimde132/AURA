"""스코프(zone 리스트 + worst stock_status) 서비스."""
from __future__ import annotations

from typing import Any

from app.models.scope import ZoneScopeItem, ZoneScopeResponse
from app.repositories.interfaces.scope_repo_interface import ScopeRepositoryInterface
from app.services.interfaces.scope_service_interface import ScopeServiceInterface


# stock_status 위험도 (낮을수록 위험)
_STATUS_RANK = {
    "out_of_stock": 0,
    "critical": 1,
    "warning": 2,
    "watch": 3,
    "normal": 4,
    "overstock": 5,
}


class ScopeService(ScopeServiceInterface):
    def __init__(self, repo: ScopeRepositoryInterface):
        self.repo = repo

    async def get_zones(self, site_id: str) -> ZoneScopeResponse:
        """zone 목록 + 각 zone의 worst stock_status 계산."""
        zones = await self.repo.find_zones(site_id)
        capacity_rows = await self.repo.find_capacity_settings(site_id)
        section_counts = await self.repo.find_section_counts_by_zone(site_id)

        std_per_sku: dict[str, int] = {}
        cap_per_section: dict[tuple[str, str], int] = {}
        for row in capacity_rows:
            sku_id = row["sku_id"]
            sec_id = row["section_id"]
            qty = int(row.get("standard_qty") or 0)
            std_per_sku[sku_id] = std_per_sku.get(sku_id, 0) + qty
            cap_per_section[(sku_id, sec_id)] = qty

        items: list[ZoneScopeItem] = []
        for zone in zones:
            zone_id = zone["zone_id"]
            docs = await self.repo.find_batch_documents_by_zone(site_id, zone_id)

            qty_per_sku: dict[str, int] = {}
            for d in docs:
                sid = d["sku_id"]
                qty_per_sku[sid] = qty_per_sku.get(sid, 0) + int(d.get("total_qty", 0))

            worst_status = "normal"
            below_count = 0
            for sku_id, current in qty_per_sku.items():
                std = std_per_sku.get(sku_id, 0)
                rate = (current / std) if std else 0.0
                status = _classify_stock(current, rate)
                if std and current < std:
                    below_count += 1
                if _STATUS_RANK[status] < _STATUS_RANK[worst_status]:
                    worst_status = status

            # low_stock_section_count: sections where worst per-section SKU status < normal
            section_qty: dict[str, dict[str, int]] = {}
            for d in docs:
                sec_id = d.get("section_id", "")
                sku_id = d["sku_id"]
                if sec_id not in section_qty:
                    section_qty[sec_id] = {}
                section_qty[sec_id][sku_id] = (
                    section_qty[sec_id].get(sku_id, 0) + int(d.get("total_qty", 0))
                )
            low_stock_section_count = 0
            for sec_id, sku_qtys in section_qty.items():
                sec_worst = "normal"
                for sku_id, current in sku_qtys.items():
                    std = cap_per_section.get((sku_id, sec_id), 0)
                    rate = (current / std) if std else 0.0
                    status = _classify_stock(current, rate)
                    if _STATUS_RANK[status] < _STATUS_RANK[sec_worst]:
                        sec_worst = status
                if _STATUS_RANK[sec_worst] < _STATUS_RANK["normal"]:
                    low_stock_section_count += 1

            items.append(ZoneScopeItem(
                zone_id=zone_id,
                zone_name=zone["zone_name"],
                status=worst_status,
                below_standard_sku_count=below_count,
                section_count=section_counts.get(zone_id, 0),
                low_stock_section_count=low_stock_section_count,
            ))

        return ZoneScopeResponse(zones=items)


def _classify_stock(current_qty: int, capacity_rate: float) -> str:
    if current_qty == 0:
        return "out_of_stock"
    if capacity_rate < 0.20:
        return "critical"
    if capacity_rate < 0.70:
        return "warning"
    if capacity_rate < 0.95:
        return "watch"
    if capacity_rate <= 1.05:
        return "normal"
    return "overstock"
