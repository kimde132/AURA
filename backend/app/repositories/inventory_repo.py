"""재고 도메인 Repository.

- MongoDB: batches, inventory_events
- MySQL: monthly_consumption, capacity_settings, skus

DB 접근만 담당하며 임계값 판정·상태 분류 등 비즈니스 로직은 service에서 처리한다.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)

# 2026-05-21 시연 임시 — Last Scan Information 데모 mock + KST 표시.
# section 1·2 호출 시 항상 "방금 스캔됨"으로 토글 (DCA SSS STUB의 detected_item_count 4·3과 정합).
# 시연 종료 후 운영 EC2의 .env에서 BE_DEMO_STUB=false 설정.
# 관련: docs/plan/z_motor_temp_clamp.md
#
# env-driven (default true) — 2026-05-22 hardcoded 분기에서 승격.
# internal_service.py의 DEMO_SECTION_TO_SKU 와 동일 토글 (paired mock).
_KST = timezone(timedelta(hours=9))
_BE_DEMO_STUB = os.getenv("BE_DEMO_STUB", "true").lower() in {"true", "1", "yes"}
_DEMO_LAST_SCAN_SECTIONS = {1, 2}
_DEMO_LAST_SCAN_CALL = 0
# v2 시연 시퀀스 (2026-05-22): 4 → 3(꺼냄) → 2(expired 폐기) → 4(replenish) → 반복.
# DCA SSS mock의 _DEMO_COUNT_CYCLE 과 같은 길이/값.
_DEMO_COUNT_CYCLE = [4, 3, 2, 4]


class InventoryRepository(InventoryRepositoryInterface):
    def __init__(self, db: AsyncIOMotorDatabase, session: AsyncSession):
        self.db = db
        self.session = session

    # ===== MongoDB: batches =====

    async def find_batch_documents(
        self,
        site_id: str,
        zone_id: str | None = None,
        section_id: int | None = None,
        sku_id: str | None = None,
    ) -> list[dict[str, Any]]:
        filter_: dict[str, Any] = {"site_id": site_id}
        if zone_id:
            filter_["zone_id"] = zone_id
        if section_id:
            filter_["section_id"] = section_id
        if sku_id:
            filter_["sku_id"] = sku_id
        cursor = self.db.batches.find(filter_)
        return await cursor.to_list(length=None)

    async def get_batch_document(
        self, site_id: str, section_id: int, sku_id: str
    ) -> dict[str, Any] | None:
        return await self.db.batches.find_one(
            {"site_id": site_id, "section_id": section_id, "sku_id": sku_id}
        )

    async def replace_batches(
        self,
        site_id: str,
        section_id: int,
        sku_id: str,
        batches: list[dict[str, Any]],
        total_qty: int,
        fefo_status: str,
        last_updated_at: datetime,
    ) -> None:
        await self.db.batches.update_one(
            {"site_id": site_id, "section_id": section_id, "sku_id": sku_id},
            {
                "$set": {
                    "batches": batches,
                    "total_qty": total_qty,
                    "fefo_status": fefo_status,
                    "last_updated_at": last_updated_at,
                }
            },
            upsert=True,
        )

    async def push_batch(
        self,
        site_id: str,
        section_id: int,
        sku_id: str,
        batch: dict[str, Any],
        zone_id: str,
    ) -> None:
        """Section·SKU 도큐먼트가 없으면 생성하면서 batches 배열에 push."""
        await self.db.batches.update_one(
            {"site_id": site_id, "section_id": section_id, "sku_id": sku_id},
            {
                "$push": {"batches": batch},
                "$inc": {"total_qty": batch.get("qty", 0)},
                "$set": {"last_updated_at": batch.get("registered_at")},
                "$setOnInsert": {"zone_id": zone_id, "created_at": batch.get("registered_at")},
            },
            upsert=True,
        )

    # ===== MongoDB: inventory_events =====

    async def insert_inventory_event(self, event: dict[str, Any]) -> str:
        result = await self.db.inventory_events.insert_one(event)
        return str(result.inserted_id)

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
    ) -> list[dict[str, Any]]:
        filter_ = self._build_event_filter(
            site_id, sku_id, zone_id, section_id, event_type, start_date, end_date, fefo_compliant
        )
        cursor = (
            self.db.inventory_events.find(filter_)
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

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
    ) -> int:
        filter_ = self._build_event_filter(
            site_id, sku_id, zone_id, section_id, event_type, start_date, end_date, fefo_compliant
        )
        return await self.db.inventory_events.count_documents(filter_)

    async def aggregate_daily_fefo_compliance(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        event_type: str = "picking",
    ) -> list[dict[str, Any]]:
        match: dict[str, Any] = {
            "site_id": site_id,
            "event_type": event_type,
            "created_at": {"$gte": start_date, "$lte": end_date},
        }
        if zone_id:
            match["zone_id"] = zone_id
        pipeline = [
            {"$match": match},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "compliant_count": {"$sum": {"$cond": ["$fefo_compliant", 1, 0]}},
                "total_count": {"$sum": 1},
            }},
            {"$sort": {"_id": 1}},
        ]
        return await self.db.inventory_events.aggregate(pipeline).to_list(length=None)

    async def aggregate_event_totals(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, int]:
        """KPI 카드용. cases=이벤트 수, units=|delta_qty| 합."""
        match = self._build_event_filter(site_id, event_type=event_type, zone_id=zone_id,
                                         start_date=start_date, end_date=end_date)
        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            {"$group": {
                "_id": None,
                "cases": {"$sum": 1},
                "units": {"$sum": {"$abs": "$delta_qty"}},
            }},
        ]
        docs = await self.db.inventory_events.aggregate(pipeline).to_list(length=1)
        if not docs:
            return {"cases": 0, "units": 0}
        return {"cases": int(docs[0]["cases"]), "units": int(docs[0]["units"])}

    async def aggregate_top_skus(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        match = self._build_event_filter(site_id, event_type=event_type, zone_id=zone_id,
                                         start_date=start_date, end_date=end_date)
        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            {"$group": {
                "_id": "$sku_id",
                "quantity": {"$sum": {"$abs": "$delta_qty"}},
                "count": {"$sum": 1},
            }},
            {"$sort": {"quantity": -1}},
            {"$limit": limit},
        ]
        return await self.db.inventory_events.aggregate(pipeline).to_list(length=limit)

    async def aggregate_daily_units(
        self,
        site_id: str,
        event_type: str,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """sparkline용 일자별 |delta_qty| 합."""
        match = self._build_event_filter(site_id, event_type=event_type, zone_id=zone_id,
                                         start_date=start_date, end_date=end_date)
        pipeline: list[dict[str, Any]] = [
            {"$match": match},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "units": {"$sum": {"$abs": "$delta_qty"}},
            }},
            {"$sort": {"_id": 1}},
        ]
        return await self.db.inventory_events.aggregate(pipeline).to_list(length=None)

    # ===== MySQL: monthly_consumption =====

    async def get_monthly_consumption(
        self, site_id: str, sku_id: str, year: int, month: int
    ) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT id, site_id, sku_id, year, month, total_qty, picking_count, updated_at
                FROM monthly_consumption
                WHERE site_id = :site_id AND sku_id = :sku_id
                  AND year = :year AND month = :month
            """),
            {"site_id": site_id, "sku_id": sku_id, "year": year, "month": month},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def find_monthly_consumption_for_skus(
        self, site_id: str, sku_ids: list[str], year: int, month: int
    ) -> list[dict[str, Any]]:
        if not sku_ids:
            return []
        stmt = text("""
            SELECT sku_id, total_qty, picking_count
            FROM monthly_consumption
            WHERE site_id = :site_id AND year = :year AND month = :month
              AND sku_id IN :sku_ids
        """).bindparams(bindparam("sku_ids", expanding=True))
        result = await self.session.execute(
            stmt,
            {"site_id": site_id, "year": year, "month": month, "sku_ids": list(sku_ids)},
        )
        return [dict(r) for r in result.mappings().all()]

    # ===== MySQL: capacity_settings =====

    async def find_capacity_settings(
        self, site_id: str, sku_id: str | None = None, section_id: int | None = None
    ) -> list[dict[str, Any]]:
        sql = "SELECT sku_id, section_id, standard_qty, updated_at FROM capacity_settings WHERE site_id = :site_id"
        params: dict[str, Any] = {"site_id": site_id}
        if sku_id:
            sql += " AND sku_id = :sku_id"
            params["sku_id"] = sku_id
        if section_id:
            sql += " AND section_id = :section_id"
            params["section_id"] = section_id
        result = await self.session.execute(text(sql), params)
        return [dict(r) for r in result.mappings().all()]

    # ===== MySQL: skus =====

    async def get_sku(self, sku_id: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT sku_id, sku_code, sku_name, sku_name_en, category, unit,
                       safety_stock, is_active
                FROM skus WHERE sku_id = :sku_id
            """),
            {"sku_id": sku_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def find_skus_by_ids(self, sku_ids: list[str]) -> list[dict[str, Any]]:
        if not sku_ids:
            return []
        stmt = text("""
            SELECT sku_id, sku_code, sku_name, sku_name_en, category, unit, safety_stock
            FROM skus WHERE sku_id IN :sku_ids
        """).bindparams(bindparam("sku_ids", expanding=True))
        result = await self.session.execute(stmt, {"sku_ids": list(sku_ids)})
        return [dict(r) for r in result.mappings().all()]

    async def get_sku_by_code(self, site_id: str, sku_code: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT sku_id, sku_code, sku_name, sku_name_en, safety_stock
                FROM skus WHERE site_id = :site_id AND sku_code = :sku_code
            """),
            {"site_id": site_id, "sku_code": sku_code},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def get_sku_by_barcode(self, site_id: str, barcode: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT sku_id, sku_code, sku_name, sku_name_en, safety_stock
                FROM skus WHERE site_id = :site_id AND barcode = :barcode
            """),
            {"site_id": site_id, "barcode": barcode},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def create_temp_sku(self, site_id: str, barcode: str) -> str:
        """미등록 바코드 → 임시 SKU 자동 생성 (INSERT IGNORE 멱등). sku_id 반환."""
        sku_id = f"tmp-{barcode[:30]}"
        sku_code = f"TEMP-{barcode}"[:100]
        sku_name = f"미등록-{barcode}"[:200]
        await self.session.execute(
            text("""
                INSERT IGNORE INTO skus
                    (sku_id, site_id, sku_code, sku_name, sku_name_en, barcode, is_temp, is_active)
                VALUES
                    (:sku_id, :site_id, :sku_code, :sku_name, :sku_name, :barcode, TRUE, TRUE)
            """),
            {"sku_id": sku_id, "site_id": site_id, "sku_code": sku_code,
             "sku_name": sku_name, "barcode": barcode},
        )
        await self.session.commit()
        return sku_id

    # ===== MySQL: sections (last_scanned_at) =====

    async def get_section_last_scanned_at(self, section_id: int) -> datetime | None:
        result = await self.session.execute(
            text("SELECT last_scanned_at FROM sections WHERE section_id = :section_id"),
            {"section_id": section_id},
        )
        row = result.mappings().first()
        return row["last_scanned_at"] if row else None

    async def update_section_last_scanned_at(
        self, section_id: int, scanned_at: datetime
    ) -> None:
        await self.session.execute(
            text("UPDATE sections SET last_scanned_at = :scanned_at WHERE section_id = :section_id"),
            {"section_id": section_id, "scanned_at": scanned_at},
        )
        await self.session.commit()

    # ===== MySQL: zones =====

    async def find_zones(self, site_id: str) -> list[dict[str, Any]]:
        """zones 테이블 활성 항목 조회."""
        result = await self.session.execute(
            text("""
                SELECT zone_id, zone_name
                FROM zones
                WHERE site_id = :site_id AND is_active = TRUE
                ORDER BY zone_name
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    # ===== MySQL: sections =====

    async def find_sections(self, site_id: str) -> list[dict[str, Any]]:
        """sections + zones JOIN. section_code 포함 (ADR-030 정합, FE Q-4).

        section_name_en 도 함께 SELECT — service layer 의 _resolve_section_name(lang) 가 사용.
        """
        result = await self.session.execute(
            text("""
                SELECT s.section_id, s.section_name, s.section_name_en, s.section_code,
                       s.zone_id,    z.zone_name
                FROM sections s
                JOIN zones z ON z.zone_id = s.zone_id
                WHERE z.site_id = :site_id AND s.is_active = TRUE
                ORDER BY s.section_name
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def find_sections_by_zone(
        self, site_id: str, zone_id: str
    ) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT s.section_id, s.section_name, s.section_name_en, s.section_code,
                       s.zone_id,    z.zone_name
                FROM sections s
                JOIN zones z ON z.zone_id = s.zone_id
                WHERE z.site_id = :site_id AND s.zone_id = :zone_id AND s.is_active = TRUE
                ORDER BY s.section_name
            """),
            {"site_id": site_id, "zone_id": zone_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def count_open_alerts_for_section(
        self, site_id: str, section_id: int
    ) -> int:
        return await self.db.alerts.count_documents({
            "site_id": site_id,
            "target.section_id": section_id,
            "status": {"$in": ["pending", "in_process"]},
        })

    async def find_latest_section_scan_summary(
        self, site_id: str, section_id: int
    ) -> dict[str, Any] | None:
        """섹션의 가장 최근 FINISHED scan_session 요약 (FE Q-2).

        반환: {section_total_quantity, identified_quantity, unknown_quantity,
               last_scan_at, scan_delta} 또는 None (scan 이력 없음).
        scan_delta는 직전 scan 대비 section_total_quantity 차이 (이전 scan 부재 시 None).

        2026-05-21 시연 임시 — section 1·2는 SSS 다운 상황에서 "항상 방금 스캔됨" 강제.
        DCA STUB의 detected_item_count 4·3 토글과 정합. last_scan_at은 KST tz-aware.
        """
        if _BE_DEMO_STUB and section_id in _DEMO_LAST_SCAN_SECTIONS:
            global _DEMO_LAST_SCAN_CALL
            _DEMO_LAST_SCAN_CALL += 1
            cycle_len = len(_DEMO_COUNT_CYCLE)
            total = _DEMO_COUNT_CYCLE[(_DEMO_LAST_SCAN_CALL - 1) % cycle_len]
            prev = _DEMO_COUNT_CYCLE[(_DEMO_LAST_SCAN_CALL - 2) % cycle_len] if _DEMO_LAST_SCAN_CALL > 1 else total
            return {
                "section_total_quantity": total,
                "identified_quantity": total,
                "unknown_quantity": 0,
                "last_scan_at": datetime.now(_KST),
                "scan_delta": 0 if _DEMO_LAST_SCAN_CALL == 1 else (total - prev),
            }

        docs = await self.db.scan_sessions.find(
            {"site_id": site_id, "section_id": section_id, "status": "FINISHED"},
            sort=[("finished_at", -1)],
            limit=2,
        ).to_list(length=2)
        if not docs:
            return None
        latest = docs[0]
        latest_total = int(latest.get("section_total_quantity") or 0)
        scan_delta: int | None = None
        if len(docs) > 1:
            prev_total = int(docs[1].get("section_total_quantity") or 0)
            scan_delta = latest_total - prev_total
        # 시연 환경 timezone 일관 — 다른 섹션도 KST로 표시
        last_scan_at = latest.get("finished_at")
        if isinstance(last_scan_at, datetime):
            if last_scan_at.tzinfo is None:
                last_scan_at = last_scan_at.replace(tzinfo=timezone.utc)
            last_scan_at = last_scan_at.astimezone(_KST)
        return {
            "section_total_quantity": latest_total,
            "identified_quantity": int(latest.get("identified_quantity") or 0),
            "unknown_quantity": int(latest.get("unknown_quantity") or 0),
            "last_scan_at": last_scan_at,
            "scan_delta": scan_delta,
        }

    # ===== MongoDB: trend =====

    async def get_sku_qty_before_date(
        self, site_id: str, sku_id: str, before_date: datetime
    ) -> int | None:
        doc = await self.db.inventory_events.find_one(
            {"site_id": site_id, "sku_id": sku_id, "created_at": {"$lt": before_date}},
            sort=[("created_at", -1)],
        )
        return int(doc["after_qty"]) if doc else None

    async def aggregate_sku_daily_trend(
        self,
        site_id: str,
        sku_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[dict[str, Any]]:
        pipeline: list[dict[str, Any]] = [
            {"$match": {
                "site_id": site_id,
                "sku_id": sku_id,
                "created_at": {"$gte": start_date, "$lte": end_date},
            }},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "inbound_qty": {"$sum": {"$cond": [
                    {"$eq": ["$event_type", "replenishment"]}, "$delta_qty", 0
                ]}},
                "outbound_qty": {"$sum": {"$cond": [
                    {"$eq": ["$event_type", "picking"]}, {"$abs": "$delta_qty"}, 0
                ]}},
                "last_after_qty": {"$last": "$after_qty"},
            }},
            {"$sort": {"_id": 1}},
        ]
        return await self.db.inventory_events.aggregate(pipeline).to_list(length=None)

    # ===== Scheduler 전용 =====

    async def find_all_batch_documents(self, site_id: str) -> list[dict[str, Any]]:
        """스케줄러용 전체 batches 조회."""
        cursor = self.db.batches.find({"site_id": site_id})
        return await cursor.to_list(length=None)

    async def find_skus_with_expiry_settings(
        self, site_id: str, sku_ids: list[str]
    ) -> list[dict[str, Any]]:
        """warning_days, critical_days 포함 SKU 조회."""
        if not sku_ids:
            return []
        stmt = text("""
            SELECT sku_id, sku_name, warning_days, critical_days
            FROM skus
            WHERE site_id = :site_id AND sku_id IN :sku_ids
        """).bindparams(bindparam("sku_ids", expanding=True))
        result = await self.session.execute(
            stmt, {"site_id": site_id, "sku_ids": list(sku_ids)}
        )
        return [dict(r) for r in result.mappings().all()]

    async def find_all_sites(self) -> list[dict[str, Any]]:
        """전체 활성 sites 조회 (timezone 포함)."""
        result = await self.session.execute(
            text("""
                SELECT site_id, site_name, timezone
                FROM sites
                WHERE is_active = TRUE
            """)
        )
        return [dict(r) for r in result.mappings().all()]

    async def find_alert_settings(self, site_id: str) -> list[dict[str, Any]]:
        """site의 활성 alert_settings 조회."""
        result = await self.session.execute(
            text("""
                SELECT alert_type, threshold_value
                FROM alert_settings
                WHERE site_id = :site_id AND is_active = TRUE
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    # ===== MySQL: refill_requests =====

    async def insert_refill_requests(self, rows: list[dict[str, Any]]) -> None:
        await self.session.execute(
            text("""
                INSERT INTO refill_requests
                  (request_id, site_id, sku_id, requested_qty, reason,
                   status, requested_by, requested_at)
                VALUES
                  (:request_id, :site_id, :sku_id, :requested_qty, :reason,
                   :status, :requested_by, :requested_at)
            """),
            rows,
        )
        await self.session.commit()

    async def find_refill_requests(
        self,
        site_id: str,
        statuses: list[str] | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        base_sql = """
            SELECT rr.request_id, rr.sku_id,
                   s.sku_name, s.sku_name_en,
                   rr.requested_qty, rr.reason,
                   rr.status, rr.requested_by, rr.requested_at,
                   rr.handled_by, rr.handled_at
            FROM refill_requests rr
            JOIN skus s ON s.sku_id = rr.sku_id
            WHERE rr.site_id = :site_id
        """
        params: dict[str, Any] = {"site_id": site_id, "skip": skip, "limit": limit}
        if statuses:
            stmt = text(base_sql + " AND rr.status IN :statuses ORDER BY rr.requested_at DESC LIMIT :limit OFFSET :skip").bindparams(
                bindparam("statuses", expanding=True)
            )
            params["statuses"] = statuses
        else:
            stmt = text(base_sql + " ORDER BY rr.requested_at DESC LIMIT :limit OFFSET :skip")
        result = await self.session.execute(stmt, params)
        return [dict(r) for r in result.mappings().all()]

    async def count_refill_requests(
        self,
        site_id: str,
        statuses: list[str] | None = None,
    ) -> int:
        params: dict[str, Any] = {"site_id": site_id}
        if statuses:
            stmt = text(
                "SELECT COUNT(*) FROM refill_requests WHERE site_id = :site_id AND status IN :statuses"
            ).bindparams(bindparam("statuses", expanding=True))
            params["statuses"] = statuses
        else:
            stmt = text("SELECT COUNT(*) FROM refill_requests WHERE site_id = :site_id")
        result = await self.session.execute(stmt, params)
        return result.scalar() or 0

    # ===== MongoDB: inventory_events (단건 조회) =====

    async def find_event_by_id(self, event_id: str) -> dict[str, Any] | None:
        return await self.db.inventory_events.find_one({"event_id": event_id})

    # ===== MySQL: image_assets =====

    async def insert_image_asset(
        self,
        site_id: str,
        asset_type: str,
        reference_id: str,
        s3_key: str,
        file_size_kb: int | None = None,
        captured_at: datetime | None = None,
    ) -> None:
        params: dict[str, Any] = {
            "site_id": site_id,
            "asset_type": asset_type,
            "reference_id": reference_id,
            "s3_key": s3_key,
            "file_size_kb": file_size_kb,
        }
        if captured_at is not None:
            sql = """
                INSERT INTO image_assets
                  (site_id, asset_type, reference_id, s3_url, file_size_kb, created_at)
                VALUES
                  (:site_id, :asset_type, :reference_id, :s3_key, :file_size_kb, :captured_at)
            """
            params["captured_at"] = captured_at
        else:
            sql = """
                INSERT INTO image_assets
                  (site_id, asset_type, reference_id, s3_url, file_size_kb)
                VALUES
                  (:site_id, :asset_type, :reference_id, :s3_key, :file_size_kb)
            """
        await self.session.execute(text(sql), params)
        await self.session.commit()

    async def find_image_assets(
        self, asset_type: str, reference_id: str
    ) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT id, site_id, asset_type, reference_id, s3_url, file_size_kb, created_at
                FROM image_assets
                WHERE asset_type = :asset_type AND reference_id = :reference_id
                ORDER BY created_at ASC
            """),
            {"asset_type": asset_type, "reference_id": reference_id},
        )
        return [dict(r) for r in result.mappings().all()]

    # ===== helpers =====

    @staticmethod
    def _build_event_filter(
        site_id: str,
        sku_id: str | None = None,
        zone_id: str | None = None,
        section_id: int | None = None,
        event_type: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        fefo_compliant: bool | None = None,
    ) -> dict[str, Any]:
        f: dict[str, Any] = {"site_id": site_id}
        if sku_id:
            f["sku_id"] = sku_id
        if zone_id:
            f["zone_id"] = zone_id
        if section_id:
            f["section_id"] = section_id
        if event_type:
            f["event_type"] = event_type
        if fefo_compliant is not None:
            f["fefo_compliant"] = fefo_compliant
        if start_date or end_date:
            range_: dict[str, Any] = {}
            if start_date:
                range_["$gte"] = start_date
            if end_date:
                range_["$lte"] = end_date
            f["created_at"] = range_
        return f
