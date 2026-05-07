"""재고 서비스 - 현황·배치·이벤트·수동 보정·입고."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.services.interfaces.inventory_service_interface import (
    InventoryServiceInterface,
)


class InventoryService(InventoryServiceInterface):
    def __init__(self, repo: InventoryRepositoryInterface):
        self.repo = repo

    async def get_stock(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> dict[str, Any]:
        docs = await self.repo.find_batch_documents(
            site_id, zone_id=zone_id, section_id=section_id
        )
        total = len(docs)
        skip = max(page - 1, 0) * limit
        page_docs = docs[skip : skip + limit]

        sku_ids = list({d["sku_id"] for d in page_docs})
        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}

        capacity_rows = await self.repo.find_capacity_settings(site_id)
        capacity_map = _index_capacity(capacity_rows)

        today = datetime.now(timezone.utc)
        consumption_map = await self._fetch_monthly_consumption(
            site_id, sku_ids, today.year, today.month
        )

        items: list[dict[str, Any]] = []
        for d in page_docs:
            sku = sku_map.get(d["sku_id"], {})
            cap = capacity_map.get((d["sku_id"], d["slot_id"]))
            cap = cap or capacity_map.get((d["sku_id"], None), 0)
            current = int(d.get("total_qty", 0))
            safety = int(sku.get("safety_stock") or 0)
            items.append({
                "sku_id": d["sku_id"],
                "sku_name": sku.get("sku_name", d["sku_id"]),
                "slot_id": d["slot_id"],
                "zone_id": d["zone_id"],
                "current_qty": current,
                "monthly_consumption": int(consumption_map.get(d["sku_id"], 0)),
                "capacity": int(cap or 0),
                "capacity_status": current - int(cap or 0),
                "safety_stock": safety,
                "shortage_qty": max(0, safety - current),
                "fefo_status": d.get("fefo_status", "unknown"),
                "last_updated_at": d.get("last_updated_at"),
            })
        return {"items": items, "total_count": total}

    async def get_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: str | None = None,
        slot_id: str | None = None,
        sku_id: str | None = None,
    ) -> dict[str, Any]:
        docs = await self.repo.find_batch_documents(
            site_id, zone_id=zone_id, section_id=section_id, slot_id=slot_id, sku_id=sku_id
        )
        sku_ids = list({d["sku_id"] for d in docs})
        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}

        items: list[dict[str, Any]] = []
        for d in docs:
            batches = sorted(d.get("batches", []), key=lambda b: b["expiry_date"])
            for i, b in enumerate(batches):
                b["is_priority"] = i == 0
            items.append({
                "slot_id": d["slot_id"],
                "zone_id": d["zone_id"],
                "section_id": d["section_id"],
                "sku_id": d["sku_id"],
                "sku_name": sku_map.get(d["sku_id"], d["sku_id"]),
                "total_qty": int(d.get("total_qty", 0)),
                "batches": batches,
                "fefo_status": d.get("fefo_status", "unknown"),
            })
        return {"items": items}

    async def get_events(
        self,
        site_id: str,
        sku_id: str | None = None,
        zone_id: str | None = None,
        event_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> dict[str, Any]:
        skip = max(page - 1, 0) * limit
        events = await self.repo.find_inventory_events(
            site_id, sku_id=sku_id, zone_id=zone_id, event_type=event_type,
            start_date=start_date, end_date=end_date, skip=skip, limit=limit,
        )
        total = await self.repo.count_inventory_events(
            site_id, sku_id=sku_id, zone_id=zone_id, event_type=event_type,
            start_date=start_date, end_date=end_date,
        )
        sku_ids = list({e["sku_id"] for e in events if e.get("sku_id")})
        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}
        for e in events:
            e["sku_name"] = sku_map.get(e.get("sku_id"), e.get("sku_id", ""))
        return {"items": events, "total_count": total, "page": page, "limit": limit}

    async def manual_adjust(
        self,
        site_id: str,
        sku_id: str,
        slot_id: str,
        adjusted_qty: int,
        reason: str,
        adjusted_by: str,
    ) -> dict[str, Any]:
        doc = await self.repo.get_batch_document(site_id, slot_id, sku_id)
        if not doc:
            raise ValueError("해당 슬롯·SKU 배치 정보를 찾을 수 없습니다.")
        before = int(doc.get("total_qty", 0))
        delta = adjusted_qty - before
        if delta > 0:
            raise ValueError("수량 증가는 /inventory/inbound로 등록하세요.")

        batches = sorted(doc.get("batches", []), key=lambda b: b["expiry_date"])
        remaining = -delta
        for b in batches:
            take = min(int(b.get("qty", 0)), remaining)
            b["qty"] = int(b["qty"]) - take
            remaining -= take
            if remaining == 0:
                break
        batches = [b for b in batches if int(b["qty"]) > 0]

        now = datetime.now(timezone.utc)
        await self.repo.replace_batches(
            site_id, slot_id, sku_id, batches, adjusted_qty,
            doc.get("fefo_status", "unknown"), now,
        )
        event_id = f"evt_manual_{uuid.uuid4().hex[:12]}"
        await self.repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": "picking",
            "zone_id": doc["zone_id"],
            "section_id": doc["section_id"],
            "slot_id": slot_id,
            "sku_id": sku_id,
            "before_qty": before,
            "after_qty": adjusted_qty,
            "delta_qty": delta,
            "fefo_compliant": True,
            "detected_by": adjusted_by,
            "reason": reason,
            "created_at": now,
        })
        return {
            "event_id": event_id,
            "before_qty": before,
            "after_qty": adjusted_qty,
            "adjusted_by": adjusted_by,
            "created_at": now,
        }

    async def register_inbound(
        self,
        site_id: str,
        sku_id: str,
        slot_id: str,
        expiry_date: date,
        qty: int,
        registered_by: str,
    ) -> dict[str, Any]:
        existing = await self.repo.get_batch_document(site_id, slot_id, sku_id)
        if not existing:
            raise ValueError("슬롯 정보가 등록되어 있지 않습니다. 먼저 슬롯·SKU 매핑이 필요합니다.")

        now = datetime.now(timezone.utc)
        expiry_dt = datetime.combine(expiry_date, datetime.min.time(), tzinfo=timezone.utc)
        batch_id = f"batch_{uuid.uuid4().hex[:12]}"
        merged = False
        batches = list(existing.get("batches", []))
        for b in batches:
            if b.get("expiry_date") == expiry_dt or b.get("expiry_date") == expiry_date:
                b["qty"] = int(b["qty"]) + qty
                merged = True
                break
        if not merged:
            batches.append({
                "batch_id": batch_id,
                "expiry_date": expiry_dt,
                "qty": qty,
                "registered_at": now,
                "source": "manual",
            })
        batches.sort(key=lambda b: b["expiry_date"])
        new_total = sum(int(b["qty"]) for b in batches)
        await self.repo.replace_batches(
            site_id, slot_id, sku_id, batches, new_total,
            existing.get("fefo_status", "compliant"), now,
        )

        event_id = f"evt_manual_{uuid.uuid4().hex[:12]}"
        await self.repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": "replenishment",
            "zone_id": existing["zone_id"],
            "section_id": existing["section_id"],
            "slot_id": slot_id,
            "sku_id": sku_id,
            "before_qty": int(existing.get("total_qty", 0)),
            "after_qty": new_total,
            "delta_qty": qty,
            "fefo_compliant": True,
            "detected_by": registered_by,
            "created_at": now,
        })
        return {
            "batch_id": batch_id,
            "sku_id": sku_id,
            "slot_id": slot_id,
            "expiry_date": expiry_date,
            "qty": qty,
            "registered_by": registered_by,
            "created_at": now,
        }

    # ===== helpers =====

    async def _fetch_monthly_consumption(
        self, site_id: str, sku_ids: list[str], year: int, month: int
    ) -> dict[str, int]:
        if not sku_ids:
            return {}
        rows = await self.repo.find_monthly_consumption_for_skus(site_id, sku_ids, year, month)
        return {r["sku_id"]: int(r.get("total_qty") or 0) for r in rows}


def _index_capacity(rows: list[dict[str, Any]]) -> dict[tuple[str, str | None], int]:
    """(sku_id, slot_id) → standard_qty. slot_id=None이면 SKU 전체 기준 행.

    DB 컬럼은 capacity_settings.standard_qty이며, /inventory/stock 응답은
    하위호환을 위해 'capacity' 키로 노출한다.
    """
    out: dict[tuple[str, str | None], int] = {}
    for r in rows:
        out[(r["sku_id"], r.get("slot_id"))] = int(r.get("standard_qty") or 0)
    return out
