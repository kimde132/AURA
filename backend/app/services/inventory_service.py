"""재고 서비스 - 현황·배치·이벤트·수동 보정·입고."""
from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

log = logging.getLogger(__name__)

from app.models.inventory import (
    Batch,
    BatchesResponse,
    EventSnapshotItem,
    EventSnapshotsResponse,
    InboundCreateResponse,
    InventoryEvent,
    InventoryEventsResponse,
    ManualAdjustResponse,
    RefillRequestCreateResponse,
    RefillRequestItem,
    RefillRequestListResponse,
    SectionBatches,
    SectionDetailResponse,
    SectionDetailSkuItem,
    StockDetail,
    StockItem,
    StockListResponse,
    StockTrendItem,
    StockTrendResponse,
    ZoneSectionItem,
    ZoneSectionsResponse,
)
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.services.interfaces.inventory_service_interface import (
    InventoryServiceInterface,
)


class OverstockValidationError(ValueError):
    """overstock 상태 SKU에 대한 보충 요청 시 발생."""


class InventoryService(InventoryServiceInterface):
    def __init__(self, repo: InventoryRepositoryInterface):
        self.repo = repo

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
    ) -> StockListResponse:
        """재고 현황 목록.

        흐름: fetch 전체 → enrich(SKU/Section/Capacity/Consumption)
            → filter(search, status) → sort → paginate.
        total_count 는 필터 적용 후 기준이다.
        """
        docs = await self.repo.find_batch_documents(
            site_id, zone_id=zone_id, section_id=section_id
        )
        sku_ids = list({d["sku_id"] for d in docs})

        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}

        capacity_rows = await self.repo.find_capacity_settings(site_id)
        capacity_map = _index_capacity(capacity_rows)

        sections = await self.repo.find_sections(site_id)
        section_map = {s["section_id"]: s for s in sections}

        today = datetime.now(timezone.utc)
        consumption_map = await self._fetch_monthly_consumption(
            site_id, sku_ids, today.year, today.month
        )

        # 운영 자동 적재 batch 중 sku_id/section_id/zone_id 누락 doc 방어 — 그 doc은 응답에서 제외.
        # _build_stock_item이 KeyError 또는 StockItem 검증 실패로 500을 일으키던 케이스 차단.
        valid_docs = [d for d in docs if d.get("sku_id") and d.get("section_id") and d.get("zone_id")]
        items: list[dict[str, Any]] = []
        for d in valid_docs:
            try:
                items.append(self._build_stock_item(d, sku_map, capacity_map, section_map,
                                                    consumption_map, lang))
            except Exception:
                log.warning("[get_stock] build_stock_item 실패 — doc 제외: sku=%s section=%s",
                            d.get("sku_id"), d.get("section_id"))
                continue

        items = _filter_stock_items(items, search=search, status=status)
        items = _sort_stock_items(items, sort_by=sort_by, order=order)

        total = len(items)
        skip = max(page - 1, 0) * limit
        page_items = items[skip : skip + limit]
        # StockItem 검증 실패 개별 흡수 — 한 row가 전체 응답 망가뜨리지 않도록.
        stock_items: list[StockItem] = []
        for it in page_items:
            try:
                stock_items.append(StockItem(**it))
            except Exception:
                log.warning("[get_stock] StockItem 검증 실패 — item 제외: sku=%s", it.get("sku_id"))
                continue
        return StockListResponse(
            items=stock_items,
            total_count=total,
        )

    async def get_stock_by_sku(
        self,
        site_id: str,
        sku_id: str,
        lang: str = "ko",
    ) -> StockDetail:
        """단건 SKU 재고 조회.

        SKU 가 여러 섹션에 분포할 수 있으므로 수량은 섹션 전체 합산,
        위치(location_label)는 첫 섹션 기준을 사용한다.
        """
        docs = await self.repo.find_batch_documents(site_id, sku_id=sku_id)
        if not docs:
            raise ValueError("해당 SKU 의 재고 정보가 없습니다.")

        sku = await self.repo.get_sku(sku_id)
        if not sku:
            raise ValueError("SKU 마스터를 찾을 수 없습니다.")

        capacity_rows = await self.repo.find_capacity_settings(site_id, sku_id=sku_id)
        capacity_map = _index_capacity(capacity_rows)

        sections = await self.repo.find_sections(site_id)
        section_map = {s["section_id"]: s for s in sections}

        today = datetime.now(timezone.utc)
        consumption_map = await self._fetch_monthly_consumption(
            site_id, [sku_id], today.year, today.month
        )

        # 수량 합산
        current_qty = sum(int(d.get("total_qty", 0)) for d in docs)
        # standard_qty: SKU 전체 기준 우선, 없으면 섹션별 합산
        standard_qty: int = capacity_map.get((sku_id, None)) or 0
        if standard_qty == 0:
            standard_qty = sum(
                capacity_map.get((sku_id, d.get("section_id")), 0) for d in docs
            )
        standard_qty = int(standard_qty)
        capacity_rate = (current_qty / standard_qty) if standard_qty > 0 else 0.0
        stock_status = _classify_stock(current_qty, standard_qty, sku_id)

        first = docs[0]
        sec_info = section_map.get(first.get("section_id"), {}) or {}
        section_name = _resolve_section_name(sec_info, lang)
        zone_name = sec_info.get("zone_name")

        last_updated = max(
            (d.get("last_updated_at") for d in docs if d.get("last_updated_at")),
            default=None,
        )

        location_label = " / ".join(
            p for p in (zone_name, section_name) if p
        )

        return StockDetail(
            sku_id=sku_id,
            display_name=_resolve_display_name(sku, lang),
            section_id=first.get("section_id"),
            section_name=section_name,
            zone_id=first.get("zone_id"),
            zone_name=zone_name,
            current_qty=current_qty,
            monthly_consumption=int(consumption_map.get(sku_id, 0)),
            standard_qty=standard_qty,
            capacity_rate=round(capacity_rate, 4),
            stock_status=stock_status,
            capacity_status=current_qty - standard_qty,
            safety_stock=int(sku.get("safety_stock") or 0),
            shortage_qty=max(0, int(sku.get("safety_stock") or 0) - current_qty),
            fefo_status=first.get("fefo_status", "unknown"),
            last_updated_at=last_updated,
            category=sku.get("category"),
            supplier=None,                  # skus 테이블 미존재 컬럼 — 후속 작업에서 추가
            uom=sku.get("unit"),            # skus.unit → uom 매핑
            warehouse_id=site_id,           # 1 site = 1 warehouse 가정
            location_label=location_label,
        )

    def _build_stock_item(
        self,
        d: dict[str, Any],
        sku_map: dict[str, dict[str, Any]],
        capacity_map: dict[tuple[str, str | None], int],
        section_map: dict[str, dict[str, Any]],
        consumption_map: dict[str, int],
        lang: str,
    ) -> dict[str, Any]:
        sku = sku_map.get(d["sku_id"], {})
        standard_qty = capacity_map.get((d["sku_id"], d.get("section_id")))
        if not standard_qty:
            standard_qty = capacity_map.get((d["sku_id"], None), 0)
        standard_qty = int(standard_qty or 0)
        current = int(d.get("total_qty", 0))
        capacity_rate = (current / standard_qty) if standard_qty > 0 else 0.0
        sec_info = section_map.get(d.get("section_id"), {}) or {}
        safety = int(sku.get("safety_stock") or 0)
        return {
            "sku_id": d["sku_id"],
            "display_name": _resolve_display_name(sku, lang),
            "section_id": d.get("section_id"),
            "section_name": _resolve_section_name(sec_info, lang),
            "zone_id": d["zone_id"],
            "zone_name": sec_info.get("zone_name"),
            "current_qty": current,
            "monthly_consumption": int(consumption_map.get(d["sku_id"], 0)),
            "standard_qty": standard_qty,
            "capacity_rate": round(capacity_rate, 4),
            "stock_status": _classify_stock(current, standard_qty, d["sku_id"]),
            "capacity_status": current - standard_qty,
            "safety_stock": safety,
            "shortage_qty": max(0, safety - current),
            "fefo_status": d.get("fefo_status", "unknown"),
            "last_updated_at": d.get("last_updated_at"),
        }

    async def get_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: int | None = None,
        sku_id: str | None = None,
    ) -> BatchesResponse:
        docs = await self.repo.find_batch_documents(
            site_id, zone_id=zone_id, section_id=section_id, sku_id=sku_id
        )
        sku_ids = list({d["sku_id"] for d in docs})
        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s["sku_name"] for s in skus}

        items: list[SectionBatches] = []
        for d in docs:
            # FEFO 정렬 — None은 마지막 (string 비교 시 안전 fallback)
            batches = sorted(d.get("batches", []), key=lambda b: b.get("expiry_date") or "9999-99-99")
            for i, b in enumerate(batches):
                b["is_priority"] = i == 0
            items.append(SectionBatches(
                section_id=d["section_id"],
                zone_id=d["zone_id"],
                sku_id=d["sku_id"],
                sku_name=sku_map.get(d["sku_id"], d["sku_id"]),
                total_qty=int(d.get("total_qty", 0)),
                batches=[Batch(
                    batch_id=b["batch_id"],
                    expiry_date=_to_iso_date(b.get("expiry_date")),
                    qty=int(b["qty"]),
                    is_priority=bool(b.get("is_priority", False)),
                ) for b in batches],
                fefo_status=d.get("fefo_status", "unknown"),
            ))
        return BatchesResponse(items=items)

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
    ) -> InventoryEventsResponse:
        skip = max(page - 1, 0) * limit
        events = await self.repo.find_inventory_events(
            site_id, sku_id=sku_id, zone_id=zone_id, section_id=section_id,
            event_type=event_type, start_date=start_date, end_date=end_date,
            skip=skip, limit=limit,
        )
        total = await self.repo.count_inventory_events(
            site_id, sku_id=sku_id, zone_id=zone_id, section_id=section_id,
            event_type=event_type, start_date=start_date, end_date=end_date,
        )
        sku_ids = list({e["sku_id"] for e in events if e.get("sku_id")})
        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}
        items: list[InventoryEvent] = []
        for e in events:
            sku = sku_map.get(e.get("sku_id"), {})
            # FE Q-10: display_name denormalize. sku_name도 유지(하위 호환).
            display_name = _resolve_display_name(sku, lang) if sku else e.get("sku_id", "")
            sku_name = sku.get("sku_name") if sku else e.get("sku_id", "")
            items.append(InventoryEvent(
                event_id=e["event_id"],
                event_type=e["event_type"],
                sku_id=e["sku_id"],
                sku_name=sku_name,
                display_name=display_name,
                section_id=e["section_id"],
                zone_id=e["zone_id"],
                before_qty=int(e.get("before_qty", 0)),
                after_qty=int(e.get("after_qty", 0)),
                delta_qty=int(e.get("delta_qty", 0)),
                fefo_compliant=bool(e.get("fefo_compliant", True)),
                detected_by=e.get("detected_by", ""),
                created_at=e["created_at"],
                batches_affected=_normalize_batches_affected(e.get("batches_affected")),
                scan_id=e.get("scan_id"),
            ))
        return InventoryEventsResponse(
            items=items, total_count=total, page=page, limit=limit,
        )

    async def get_zone_sections(
        self,
        site_id: str,
        zone_id: str,
        lang: str = "ko",
    ) -> ZoneSectionsResponse:
        sections = await self.repo.find_sections_by_zone(site_id, zone_id)
        if not sections:
            return ZoneSectionsResponse(items=[])

        docs = await self.repo.find_batch_documents(site_id, zone_id=zone_id)
        cap_rows = await self.repo.find_capacity_settings(site_id)
        cap_map: dict[tuple[str, str], int] = {
            (r["sku_id"], r["section_id"]): int(r.get("standard_qty") or 0)
            for r in cap_rows
        }

        # group batch docs by section_id
        section_docs: dict[str, list[dict[str, Any]]] = {
            s["section_id"]: [] for s in sections
        }
        for d in docs:
            sec_id = d.get("section_id", "")
            if sec_id in section_docs:
                section_docs[sec_id].append(d)

        items: list[ZoneSectionItem] = []
        for sec in sections:
            sec_id = sec["section_id"]
            sec_docs = section_docs[sec_id]
            total_qty = sum(int(d.get("total_qty", 0)) for d in sec_docs)
            standard_qty = sum(
                cap_map.get((d["sku_id"], sec_id), 0) for d in sec_docs
            )
            capacity_rate = (total_qty / standard_qty) if standard_qty > 0 else 0.0
            sku_count = len({d["sku_id"] for d in sec_docs})
            items.append(ZoneSectionItem(
                section_id=sec_id,
                section_name=_resolve_section_name(sec, lang) or sec["section_name"],
                section_code=sec.get("section_code"),  # FE Q-4 (ADR-030)
                total_qty=total_qty,
                standard_qty=standard_qty,
                capacity_rate=round(capacity_rate, 4),
                stock_status=_classify_stock(total_qty, standard_qty),
                sku_count=sku_count,
            ))

        return ZoneSectionsResponse(items=items)

    async def get_zone_section_detail(
        self,
        site_id: str,
        zone_id: str,
        section_id: int,
        lang: str = "ko",
    ) -> SectionDetailResponse:
        sections = await self.repo.find_sections_by_zone(site_id, zone_id)
        section = next((s for s in sections if s["section_id"] == section_id), None)
        if not section:
            raise ValueError(f"섹션을 찾을 수 없습니다: {section_id}")

        docs = await self.repo.find_batch_documents(site_id, section_id=section_id)
        sku_ids = [d["sku_id"] for d in docs]
        skus = await self.repo.find_skus_by_ids(sku_ids)
        sku_map = {s["sku_id"]: s for s in skus}

        cap_rows = await self.repo.find_capacity_settings(site_id, section_id=section_id)
        cap_map: dict[str, int] = {
            r["sku_id"]: int(r.get("standard_qty") or 0) for r in cap_rows
        }

        open_alert_count = await self.repo.count_open_alerts_for_section(site_id, section_id)
        # FE Q-2 (audit F6-1): scan_summary 평탄화 — repo dict를 SectionDetailResponse 평탄 필드로 직접 매핑.
        # 이력 없으면 5 필드 모두 None.
        scan_summary_dict = await self.repo.find_latest_section_scan_summary(site_id, section_id) or {}

        skus_out: list[SectionDetailSkuItem] = []
        for d in docs:
            sku = sku_map.get(d["sku_id"], {})
            current = int(d.get("total_qty", 0))
            standard = cap_map.get(d["sku_id"], 0)
            capacity_rate = (current / standard) if standard > 0 else 0.0
            skus_out.append(SectionDetailSkuItem(
                sku_id=d["sku_id"],
                display_name=_resolve_display_name(sku, lang),
                current_qty=current,
                standard_qty=standard,
                capacity_rate=round(capacity_rate, 4),
                stock_status=_classify_stock(current, standard),
                fefo_status=d.get("fefo_status", "unknown"),
            ))

        sec_total = sum(int(d.get("total_qty", 0)) for d in docs)
        sec_standard = sum(cap_map.get(d["sku_id"], 0) for d in docs)
        sec_capacity_rate = (sec_total / sec_standard) if sec_standard > 0 else 0.0

        return SectionDetailResponse(
            section_id=section_id,
            section_name=_resolve_section_name(section, lang) or section["section_name"],
            section_code=section.get("section_code"),  # FE Q-4 (ADR-030)
            zone_id=zone_id,
            zone_name=section.get("zone_name"),
            total_qty=sec_total,
            standard_qty=sec_standard,
            capacity_rate=round(sec_capacity_rate, 4),
            stock_status=_classify_stock(sec_total, sec_standard),
            skus=skus_out,
            open_alert_count=open_alert_count,
            section_total_quantity=scan_summary_dict.get("section_total_quantity"),
            identified_quantity=scan_summary_dict.get("identified_quantity"),
            unknown_quantity=scan_summary_dict.get("unknown_quantity"),
            last_scan_at=scan_summary_dict.get("last_scan_at"),
            scan_delta=scan_summary_dict.get("scan_delta"),
        )

    async def create_refill_requests(
        self,
        site_id: str,
        items: list[dict[str, Any]],
        reason: str | None,
        requested_by: str,
    ) -> RefillRequestCreateResponse:
        sku_ids = [item["sku_id"] for item in items]
        qty_by_sku = {item["sku_id"]: item["requested_qty"] for item in items}

        skus = await self.repo.find_skus_by_ids(sku_ids)
        found_ids = {s["sku_id"] for s in skus}
        missing = [sid for sid in sku_ids if sid not in found_ids]
        if missing:
            raise ValueError(f"존재하지 않는 SKU: {', '.join(missing)}")

        all_docs = await self.repo.find_batch_documents(site_id)
        cap_rows = await self.repo.find_capacity_settings(site_id)
        cap_map = _index_capacity(cap_rows)
        docs_by_sku: dict[str, list[dict[str, Any]]] = {}
        for d in all_docs:
            docs_by_sku.setdefault(d["sku_id"], []).append(d)

        overstock_ids = []
        for sku_id in sku_ids:
            sku_docs = docs_by_sku.get(sku_id, [])
            total_qty = sum(int(d.get("total_qty", 0)) for d in sku_docs)
            std_qty = int(cap_map.get((sku_id, None)) or 0)
            if std_qty == 0:
                std_qty = sum(cap_map.get((sku_id, d.get("section_id")), 0) for d in sku_docs)
            if _classify_stock(total_qty, std_qty) == "overstock":
                overstock_ids.append(sku_id)

        if overstock_ids:
            raise OverstockValidationError(
                f"overstock 상태 SKU는 보충 요청 불가: {', '.join(overstock_ids)}"
            )

        now = datetime.now(timezone.utc)
        rows = []
        request_ids = []
        for sku_id in sku_ids:
            req_id = str(uuid.uuid4())
            request_ids.append(req_id)
            rows.append({
                "request_id": req_id,
                "site_id": site_id,
                "sku_id": sku_id,
                "requested_qty": qty_by_sku[sku_id],
                "reason": reason,
                "status": "pending",
                "requested_by": requested_by,
                "requested_at": now,
            })

        await self.repo.insert_refill_requests(rows)
        return RefillRequestCreateResponse(
            request_ids=request_ids,
            sku_count=len(request_ids),
            status="pending",
            created_at=now,
        )

    async def list_refill_requests(
        self,
        site_id: str,
        statuses: list[str] | None = None,
        page: int = 1,
        limit: int = 20,
        lang: str = "ko",
    ) -> RefillRequestListResponse:
        skip = max(page - 1, 0) * limit
        rows = await self.repo.find_refill_requests(site_id, statuses=statuses, skip=skip, limit=limit)
        total = await self.repo.count_refill_requests(site_id, statuses=statuses)
        items: list[RefillRequestItem] = []
        for row in rows:
            items.append(RefillRequestItem(
                request_id=row["request_id"],
                sku_id=row["sku_id"],
                display_name=_resolve_display_name(row, lang),
                requested_qty=int(row["requested_qty"]),
                reason=row.get("reason"),
                status=row["status"],
                requested_by=row["requested_by"],
                requested_at=row["requested_at"],
                handled_by=row.get("handled_by"),
                handled_at=row.get("handled_at"),
            ))
        return RefillRequestListResponse(
            items=items, total_count=total, page=page, limit=limit,
        )

    async def get_stock_trend(
        self,
        site_id: str,
        sku_id: str,
        period: str = "7d",
    ) -> StockTrendResponse:
        sku = await self.repo.get_sku(sku_id)
        if not sku:
            raise ValueError(f"SKU를 찾을 수 없습니다: {sku_id}")

        days = 30 if period == "30d" else 7
        now = datetime.now(timezone.utc)
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        start = start - timedelta(days=days - 1)

        raw = await self.repo.aggregate_sku_daily_trend(site_id, sku_id, start, now)
        event_map: dict[str, dict[str, Any]] = {r["_id"]: r for r in raw}

        # seed qty: last known qty before the window, or 0
        seed_qty = await self.repo.get_sku_qty_before_date(site_id, sku_id, start)
        running_qty = seed_qty if seed_qty is not None else 0

        items: list[StockTrendItem] = []
        for i in range(days):
            date_str = (start + timedelta(days=i)).strftime("%Y-%m-%d")
            if date_str in event_map:
                row = event_map[date_str]
                inbound = int(row.get("inbound_qty", 0))
                outbound = int(row.get("outbound_qty", 0))
                running_qty = max(int(row.get("last_after_qty", running_qty)), 0)
            else:
                inbound = 0
                outbound = 0
                running_qty = max(running_qty, 0)
            items.append(StockTrendItem(
                date=date_str,
                qty=running_qty,
                inbound_qty=inbound,
                outbound_qty=outbound,
            ))

        return StockTrendResponse(sku_id=sku_id, period=period, items=items)

    async def manual_adjust(
        self,
        site_id: str,
        sku_id: str,
        section_id: int,
        adjusted_qty: int,
        reason: str,
        adjusted_by: str,
    ) -> ManualAdjustResponse:
        doc = await self.repo.get_batch_document(site_id, section_id, sku_id)
        if not doc:
            raise ValueError("해당 섹션·SKU 배치 정보를 찾을 수 없습니다.")
        before = int(doc.get("total_qty", 0))
        delta = adjusted_qty - before
        if delta > 0:
            raise ValueError("수량 증가는 /inventory/inbound로 등록하세요.")

        batches = sorted(doc.get("batches", []), key=lambda b: b.get("expiry_date") or "9999-99-99")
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
            site_id, section_id, sku_id, batches, adjusted_qty,
            doc.get("fefo_status", "unknown"), now,
        )
        event_id = f"evt_manual_{uuid.uuid4().hex[:12]}"
        await self.repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": "picking",
            "zone_id": doc["zone_id"],
            "section_id": section_id,
            "sku_id": sku_id,
            "before_qty": before,
            "after_qty": adjusted_qty,
            "delta_qty": delta,
            "fefo_compliant": True,
            "detected_by": adjusted_by,
            "reason": reason,
            "created_at": now,
        })
        return ManualAdjustResponse(
            event_id=event_id,
            before_qty=before,
            after_qty=adjusted_qty,
            adjusted_by=adjusted_by,
            created_at=now,
        )

    async def register_inbound(
        self,
        site_id: str,
        sku_id: str,
        section_id: int,
        expiry_date: str,
        qty: int,
        registered_by: str,
    ) -> InboundCreateResponse:
        existing = await self.repo.get_batch_document(site_id, section_id, sku_id)
        if not existing:
            raise ValueError("섹션 정보가 등록되어 있지 않습니다. 먼저 섹션·SKU 매핑이 필요합니다.")

        now = datetime.now(timezone.utc)
        # expiry_date는 'YYYY-MM-DD' string (expiry_date_string_unify plan)
        batch_id = f"batch_{uuid.uuid4().hex[:12]}"
        merged = False
        batches = list(existing.get("batches", []))
        for b in batches:
            if b.get("expiry_date") == expiry_date:
                b["qty"] = int(b["qty"]) + qty
                merged = True
                break
        if not merged:
            batches.append({
                "batch_id": batch_id,
                "expiry_date": expiry_date,
                "qty": qty,
                "registered_at": now,
                "source": "manual",
            })
        batches.sort(key=lambda b: b.get("expiry_date") or "9999-99-99")
        new_total = sum(int(b["qty"]) for b in batches)
        await self.repo.replace_batches(
            site_id, section_id, sku_id, batches, new_total,
            existing.get("fefo_status", "compliant"), now,
        )

        event_id = f"evt_manual_{uuid.uuid4().hex[:12]}"
        await self.repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": "replenishment",
            "zone_id": existing["zone_id"],
            "section_id": section_id,
            "sku_id": sku_id,
            "before_qty": int(existing.get("total_qty", 0)),
            "after_qty": new_total,
            "delta_qty": qty,
            "fefo_compliant": True,
            "detected_by": registered_by,
            "created_at": now,
        })
        return InboundCreateResponse(
            batch_id=batch_id,
            sku_id=sku_id,
            section_id=section_id,
            expiry_date=expiry_date,
            qty=qty,
            registered_by=registered_by,
            created_at=now,
        )

    async def get_event_snapshots(
        self, site_id: str, event_id: str
    ) -> EventSnapshotsResponse:
        """inventory_event → scan_id → image_assets → presigned URLs."""
        from app.services.s3_service import get_s3_service

        event = await self.repo.find_event_by_id(event_id)
        if not event or event.get("site_id") != site_id:
            raise ValueError(f"이벤트를 찾을 수 없습니다: {event_id}")

        scan_id = event.get("scan_id")
        if not scan_id:
            return EventSnapshotsResponse(event_id=event_id, scan_id=None, snapshots=[])

        assets = await self.repo.find_image_assets("scan", str(scan_id))
        s3 = get_s3_service()
        snapshots: list[EventSnapshotItem] = []
        for asset in assets:
            presigned_url = await s3.generate_presigned_url(asset["s3_url"])
            snapshots.append(EventSnapshotItem(
                id=str(asset["id"]),
                presigned_url=presigned_url,
                file_size_kb=asset.get("file_size_kb"),
                captured_at=asset["created_at"],
            ))

        return EventSnapshotsResponse(
            event_id=event_id, scan_id=str(scan_id), snapshots=snapshots,
        )

    # ===== helpers =====

    async def _fetch_monthly_consumption(
        self, site_id: str, sku_ids: list[str], year: int, month: int
    ) -> dict[str, int]:
        if not sku_ids:
            return {}
        rows = await self.repo.find_monthly_consumption_for_skus(site_id, sku_ids, year, month)
        return {r["sku_id"]: int(r.get("total_qty") or 0) for r in rows}


def _index_capacity(rows: list[dict[str, Any]]) -> dict[tuple[str, str | None], int]:
    """(sku_id, section_id) → standard_qty. section_id=None 이면 SKU 전체 기준 행."""
    out: dict[tuple[str, str | None], int] = {}
    for r in rows:
        out[(r["sku_id"], r.get("section_id"))] = int(r.get("standard_qty") or 0)
    return out


def _resolve_display_name(sku: dict[str, Any], lang: str) -> str:
    """Accept-Language 분기 — en 이면 sku_name_en, 아니면 sku_name. 둘 다 없으면 sku_id."""
    if lang == "en":
        return sku.get("sku_name_en") or sku.get("sku_name") or sku.get("sku_id", "")
    return sku.get("sku_name") or sku.get("sku_id", "")


def _resolve_section_name(section: dict[str, Any] | None, lang: str) -> str | None:
    """sections 행 dict 에서 lang 기반 section 표시명 선택. NULL 인 경우 fallback.

    en  → section_name_en (NULL 이면 section_name fallback)
    ko/* → section_name
    """
    if not section:
        return None
    if lang == "en":
        return section.get("section_name_en") or section.get("section_name")
    return section.get("section_name")


# 시연 demo SKU — 더 타이트한 threshold (alert_jobs.py 의 _DEMO_TIGHT_SKUS 와 동기).
_DEMO_TIGHT_SKUS = frozenset({"20763000001136", "20753000091136"})


def _classify_stock(qty: int, standard_qty: int, sku_id: str | None = None) -> str:
    """capacity_rate 기반 6단계 분류 (ADR-012 정합).

    standard_qty 가 0 이면 절대 수량으로만 판단.

    2026-05-26 — 일반 SKU: 70~130% normal (loose). 시연 SKU (_DEMO_TIGHT_SKUS): <60% critical.
    """
    if standard_qty <= 0:
        return "out_of_stock" if qty == 0 else "normal"
    if qty == 0:
        return "out_of_stock"
    rate = qty / standard_qty
    if sku_id in _DEMO_TIGHT_SKUS:
        if rate < 0.60:
            return "critical"
        if rate <= 1.30:
            return "normal"
        return "overstock"
    if rate < 0.20:
        return "critical"
    if rate < 0.50:
        return "warning"
    if rate < 0.70:
        return "watch"
    if rate <= 1.30:
        return "normal"
    return "overstock"


_STOCK_SORT_KEYS = {"capacity_rate", "current_qty", "display_name"}


def _filter_stock_items(
    items: list[dict[str, Any]],
    *,
    search: str | None,
    status: str | None,
) -> list[dict[str, Any]]:
    """search 는 sku_id/display_name 부분일치(대소문자 무시), status 는 csv 멤버십."""
    out = items
    if search:
        kw = search.lower()
        out = [
            it for it in out
            if kw in (it.get("sku_id") or "").lower()
            or kw in (it.get("display_name") or "").lower()
        ]
    if status:
        wanted = {s.strip() for s in status.split(",") if s.strip()}
        if wanted:
            out = [it for it in out if it.get("stock_status") in wanted]
    return out


def _sort_stock_items(
    items: list[dict[str, Any]],
    *,
    sort_by: str,
    order: str,
) -> list[dict[str, Any]]:
    key = sort_by if sort_by in _STOCK_SORT_KEYS else "capacity_rate"
    reverse = (order or "").lower() == "desc"
    if key == "display_name":
        items.sort(key=lambda it: (it.get("display_name") or "").lower(), reverse=reverse)
    else:
        items.sort(key=lambda it: it.get(key) or 0, reverse=reverse)
    return items


def _to_iso_date(v: Any) -> str | None:
    """expiry_date 정규화 — datetime/date/string 어떤 형태든 'YYYY-MM-DD' string 또는 None.

    historical doc에 datetime(시간 정보 포함)이 있어도 안전하게 응답 변환.
    expiry_date_string_unify plan 마이그레이션 완료 후에는 string만 들어오지만,
    혹시 모를 잔여 datetime doc 보호망.
    """
    if v is None:
        return None
    if isinstance(v, str):
        return v[:10]   # 'YYYY-MM-DD' 길이만 (timestamp string 잘림 방지)
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, date):
        return v.isoformat()
    return None


def _normalize_batches_affected(value: Any) -> list[dict[str, Any]] | None:
    """historical doc의 batches_affected를 BatchAffected 모델 형태로 정규화.

    - dict list (5 필드): expiry_date만 string 정규화하여 통과
    - string list (legacy batch_id만 적재): batch_id만 채운 dict 5 필드로 확장 (qty 정보 없음 → 0)
    - None: None
    """
    if value is None:
        return None
    if not isinstance(value, list):
        return None
    normalized: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, dict):
            normalized.append({
                "batch_id": item.get("batch_id", ""),
                "expiry_date": _to_iso_date(item.get("expiry_date")),
                "qty_before": int(item.get("qty_before", 0)),
                "qty_after": int(item.get("qty_after", 0)),
                "qty_delta": int(item.get("qty_delta", 0)),
            })
        elif isinstance(item, str):
            # legacy: batch_id만 있는 string list — 다른 필드는 0 fallback
            normalized.append({
                "batch_id": item,
                "expiry_date": None,
                "qty_before": 0,
                "qty_after": 0,
                "qty_delta": 0,
            })
    return normalized
