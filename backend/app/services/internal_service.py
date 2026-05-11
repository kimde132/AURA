"""내부 수신 서비스 - Device Control API → Backend 스캔 결과 처리.

스캔 처리 흐름:
  1. scan_sessions 생성 (status=RUNNING)
  2. before snapshot: section 단위 batches 조회
  3. slot_results 순회 (item 단위 — 각 entry 가 section_id + item_id 보유)
     - confidence < 80% → scan_logs 기록 후 스킵
     - SKU 매핑 (barcode 우선, 실패 시 매핑 실패 기록)
     - depth_mm → after_qty 환산 (depth_mm / sku.depth_mm)
     - delta = after_qty - before_qty
     - delta 절대값 ≤ 1 → 노이즈로 스킵 (ADR-013)
     - delta < 0 (피킹): FEFO 차감 시뮬레이션 + 위반 감지
     - delta > 0 (보충): OCR expiry로 신규/병합 배치, fefo_compliant=True
  4. batches 갱신 (replace_batches)
  5. inventory_events 적재 (detected_by=system, batches_affected 포함)
  6. FEFO 위반 시 alerts insert (alert_type=fefo_violation)
  7. scan_sessions FINISHED + 집계값 갱신

FEFO 위반 감지 (ADR-013):
  피킹 시 시뮬레이션상 batch_1 depleted였는데, OCR이 batch_1 expiry를
  여전히 잔존으로 보고 → 위반 (가장 빠른 expiry가 안 빠진 것)
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from app.models.internal import FefoViolation, ScanResultResponse
from app.repositories.interfaces.alerts_repo_interface import AlertsRepositoryInterface
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface
from app.services.interfaces.internal_service_interface import (
    InternalServiceInterface,
)


CONFIDENCE_THRESHOLD = 0.80
NOISE_DELTA_THRESHOLD = 1


class InternalService(InternalServiceInterface):
    def __init__(
        self,
        inventory_repo: InventoryRepositoryInterface,
        scan_repo: ScanRepositoryInterface,
        alerts_repo: AlertsRepositoryInterface,
    ):
        self.inventory_repo = inventory_repo
        self.scan_repo = scan_repo
        self.alerts_repo = alerts_repo

    async def process_scan_result(self, payload: dict[str, Any]) -> ScanResultResponse:
        scan_id = payload["scan_id"]
        site_id = payload["site_id"]
        zone_id = payload["zone_id"]
        section_id = payload["section_id"]
        now = datetime.now(timezone.utc)

        await self.scan_repo.upsert_scan_session(scan_id, {
            "scan_id": scan_id,
            "site_id": site_id,
            "zone_id": zone_id,
            "section_id": section_id,
            "status": "RUNNING",
            "started_at": now,
            "created_at": now,
        })

        before_docs = await self.inventory_repo.find_batch_documents(
            site_id, zone_id=zone_id, section_id=section_id
        )
        # section_id + sku_id 가 batches 도큐먼트 키.
        # 한 section 에 여러 SKU 가 있을 수 있으므로 (section_id, sku_id) 튜플로 인덱싱.
        before_by_section_sku: dict[tuple[str, str], dict[str, Any]] = {
            (d["section_id"], d["sku_id"]): d for d in before_docs
        }
        # depth_mm 는 section 단위 측정값.
        depth_by_section: dict[str, float] = {
            d["section_id"]: float(d["depth_mm"])
            for d in payload.get("slot_depth", [])
        }

        slot_results = payload.get("slot_results", [])
        event_ids: list[str] = []
        violations: list[dict[str, Any]] = []
        identified, unknown = 0, 0

        for sr in slot_results:
            sr_section_id = sr["section_id"]
            confidence = sr.get("confidence") or 0.0

            if confidence < CONFIDENCE_THRESHOLD:
                await self._log_failure(
                    scan_id, site_id, zone_id, section_id,
                    {**sr, "reason": "confidence_low"}, now,
                )
                unknown += 1
                continue

            sku_id, identified_flag = await self._map_sku(site_id, sr)
            await self.scan_repo.upsert_scan_item(scan_id, sr.get("item_id"), {
                "scan_id": scan_id,
                "section_id": sr_section_id,
                "item_id": sr.get("item_id"),
                "sku_id": sku_id,
                "barcode": sr.get("barcode"),
                "ocr_text": sr.get("ocr_text"),
                "expiry_date": sr.get("expiry_date"),
                "read_success": bool(sr.get("read_success")),
                "read_method": sr.get("read_method"),
                "sku_identified": identified_flag,
                "confidence": confidence,
                "created_at": now,
                "updated_at": now,
            })

            if not identified_flag:
                unknown += 1
                await self._log_failure(
                    scan_id, site_id, zone_id, section_id, sr, now
                )
                continue
            identified += 1

            event_id, violation = await self._reconcile_section(
                site_id, zone_id, sr_section_id, scan_id, sku_id,
                before_by_section_sku.get((sr_section_id, sku_id)),
                depth_by_section.get(sr_section_id),
                sr, now,
            )
            if event_id:
                event_ids.append(event_id)
            if violation:
                violations.append(violation)

        if violations:
            # FEFO 위반 알림 denormalize 용 enrichment.
            # section 은 요청당 1개로 고정이므로 단건 조회, SKU 는 위반 건수만큼 배치 조회.
            sections = await self.inventory_repo.find_sections(site_id)
            section_map = {s["section_id"]: s for s in sections}
            sec_info = section_map.get(section_id, {}) or {}
            sku_ids_with_violation = list({v["sku_id"] for v in violations})
            sku_rows = await self.inventory_repo.find_skus_by_ids(sku_ids_with_violation)
            sku_name_map = {s["sku_id"]: s.get("sku_name") for s in sku_rows}

            for v in violations:
                await self._insert_fefo_alert(
                    site_id=site_id,
                    zone_id=zone_id,
                    section_id=section_id,
                    section_name=sec_info.get("section_name"),
                    zone_name=sec_info.get("zone_name"),
                    display_name=sku_name_map.get(v["sku_id"]),
                    v=v,
                    now=now,
                )

        total_items = (
            payload.get("read_success_count", 0)
            + payload.get("read_fail_count", 0)
        )
        await self.scan_repo.update_scan_session(scan_id, {
            "status": "FINISHED",
            "section_total_quantity": payload.get(
                "detected_item_count", total_items or len(slot_results)
            ),
            "identified_quantity": identified,
            "unknown_quantity": unknown,
            "read_success_count": payload.get("read_success_count", identified),
            "read_fail_count": payload.get("read_fail_count", unknown),
            "fefo_violation_count": len(violations),
            "finished_at": now,
        })

        return ScanResultResponse(
            scan_id=scan_id,
            section_total_quantity=payload.get(
                "detected_item_count", total_items or len(slot_results)
            ),
            identified_quantity=identified,
            unknown_quantity=unknown,
            event_ids=event_ids,
            fefo_violations=[FefoViolation(**v) for v in violations],
        )

    async def update_scan_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        scan_id = payload["scan_id"]
        item = payload["item"]
        session_doc = await self.scan_repo.get_scan_session(scan_id, {"site_id": 1})
        site_id = session_doc.get("site_id") if session_doc else None
        sku_id, identified = (
            await self._map_sku(site_id, item) if site_id else (None, False)
        )
        now = datetime.now(timezone.utc)

        await self.scan_repo.update_scan_item_with_retry(scan_id, item["item_id"], {
            "sku_id": sku_id,
            "sku_identified": identified,
            "barcode": item.get("barcode"),
            "ocr_text": item.get("ocr_text"),
            "expiry_date": item.get("expiry_date"),
            "read_success": bool(item.get("read_success")),
            "read_method": item.get("read_method"),
            "updated_at": now,
        })
        if not identified and site_id:
            await self._log_failure(
                scan_id, site_id, None, payload.get("section_id"), item, now
            )

        return {"item_id": item["item_id"], "sku_id": sku_id, "sku_identified": identified}

    # ===== reconcile =====

    async def _reconcile_section(
        self,
        site_id: str,
        zone_id: str,
        section_id: str,
        scan_id: int,
        sku_id: str,
        before_doc: dict[str, Any] | None,
        depth_mm: float | None,
        sr: dict[str, Any],
        now: datetime,
    ) -> tuple[str | None, dict[str, Any] | None]:
        if not before_doc or before_doc.get("sku_id") != sku_id or depth_mm is None:
            return None, None

        sku = await self.inventory_repo.get_sku(sku_id)
        sku_depth = float((sku or {}).get("depth_mm") or 0)
        if sku_depth <= 0:
            return None, None

        before_qty = int(before_doc.get("total_qty", 0))
        after_qty = max(0, round(depth_mm / sku_depth))
        delta = after_qty - before_qty

        if abs(delta) <= NOISE_DELTA_THRESHOLD:
            return None, None

        if delta < 0:
            return await self._handle_picking(
                site_id, zone_id, section_id, scan_id, sku_id,
                before_doc, before_qty, after_qty, delta, sr, now,
            )
        return await self._handle_replenishment(
            site_id, zone_id, section_id, scan_id, sku_id,
            before_doc, before_qty, delta, sr, now,
        )

    async def _handle_picking(
        self,
        site_id: str,
        zone_id: str,
        section_id: str,
        scan_id: int,
        sku_id: str,
        before_doc: dict[str, Any],
        before_qty: int,
        after_qty: int,
        delta: int,
        sr: dict[str, Any],
        now: datetime,
    ) -> tuple[str, dict[str, Any] | None]:
        sorted_batches: list[dict[str, Any]] = sorted(
            (dict(b) for b in before_doc.get("batches", [])),
            key=lambda b: b["expiry_date"],
        )
        batch_1 = sorted_batches[0] if sorted_batches else None

        remaining = -delta
        for b in sorted_batches:
            take = min(int(b.get("qty", 0)), remaining)
            b["qty"] = int(b["qty"]) - take
            remaining -= take
            if remaining == 0:
                break
        new_batches = [b for b in sorted_batches if int(b.get("qty", 0)) > 0]

        violation: dict[str, Any] | None = None
        fefo_compliant = True
        ocr_expiry = sr.get("expiry_date")
        batch_1_depleted_in_sim = batch_1 is not None and not any(
            b.get("batch_id") == batch_1.get("batch_id") for b in new_batches
        )
        if (
            batch_1_depleted_in_sim
            and ocr_expiry is not None
            and _same_date(ocr_expiry, batch_1.get("expiry_date"))
        ):
            fefo_compliant = False
            actual = (
                sorted_batches[1] if len(sorted_batches) >= 2 else batch_1
            )
            violation = {
                "section_id": section_id,
                "sku_id": sku_id,
                "expected_batch_id": batch_1.get("batch_id"),
                "expected_expiry": _to_date(batch_1.get("expiry_date")),
                "actual_batch_id": actual.get("batch_id"),
                "actual_expiry": _to_date(actual.get("expiry_date")),
                "detected_at": now,
            }

        await self.inventory_repo.replace_batches(
            site_id, section_id, sku_id, new_batches, after_qty,
            "compliant" if fefo_compliant else "violation", now,
        )
        batches_affected = [
            b.get("batch_id") for b in sorted_batches if b.get("batch_id")
        ]
        event_id = f"evt_scan_{uuid.uuid4().hex[:12]}"
        await self.inventory_repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": "picking",
            "zone_id": zone_id,
            "section_id": section_id,
            "sku_id": sku_id,
            "before_qty": before_qty,
            "after_qty": after_qty,
            "delta_qty": delta,
            "fefo_compliant": fefo_compliant,
            "detected_by": "system",
            "batches_affected": batches_affected,
            "scan_id": scan_id,
            "created_at": now,
        })
        return event_id, violation

    async def _handle_replenishment(
        self,
        site_id: str,
        zone_id: str,
        section_id: str,
        scan_id: int,
        sku_id: str,
        before_doc: dict[str, Any],
        before_qty: int,
        delta: int,
        sr: dict[str, Any],
        now: datetime,
    ) -> tuple[str, None]:
        ocr_expiry = sr.get("expiry_date")
        batches: list[dict[str, Any]] = [
            dict(b) for b in before_doc.get("batches", [])
        ]
        new_batch_id = f"batch_{uuid.uuid4().hex[:12]}"
        affected_batch_id = new_batch_id

        if ocr_expiry is not None:
            expiry_dt = _to_datetime(ocr_expiry)
            merged = False
            for b in batches:
                if _same_date(b.get("expiry_date"), expiry_dt):
                    b["qty"] = int(b.get("qty", 0)) + delta
                    affected_batch_id = b.get("batch_id") or new_batch_id
                    merged = True
                    break
            if not merged:
                batches.append({
                    "batch_id": new_batch_id,
                    "expiry_date": expiry_dt,
                    "qty": delta,
                    "registered_at": now,
                    "source": "scan",
                })
        else:
            batches.append({
                "batch_id": new_batch_id,
                "expiry_date": None,
                "qty": delta,
                "registered_at": now,
                "source": "scan",
            })

        batches = [b for b in batches if int(b.get("qty", 0)) > 0]
        batches.sort(key=lambda b: b.get("expiry_date") or datetime.max)
        new_total = sum(int(b.get("qty", 0)) for b in batches)

        await self.inventory_repo.replace_batches(
            site_id, section_id, sku_id, batches, new_total, "compliant", now,
        )
        event_id = f"evt_scan_{uuid.uuid4().hex[:12]}"
        await self.inventory_repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": "replenishment",
            "zone_id": zone_id,
            "section_id": section_id,
            "sku_id": sku_id,
            "before_qty": before_qty,
            "after_qty": new_total,
            "delta_qty": delta,
            "fefo_compliant": True,
            "detected_by": "system",
            "batches_affected": [affected_batch_id],
            "scan_id": scan_id,
            "created_at": now,
        })
        return event_id, None

    async def _insert_fefo_alert(
        self,
        *,
        site_id: str,
        zone_id: str | None,
        section_id: str | None,
        section_name: str | None,
        zone_name: str | None,
        display_name: str | None,
        v: dict[str, Any],
        now: datetime,
    ) -> None:
        """FEFO 위반 알림 insert (S14P31S302-496 정합).

        severity=warning, title="FEFO 위반", status=pending, target denormalize.
        """
        alert_id = f"alert_{uuid.uuid4().hex[:12]}"
        await self.alerts_repo.insert_alert({
            "alert_id": alert_id,
            "site_id": site_id,
            "alert_type": "fefo_violation",
            "severity": "warning",
            "title": "FEFO 위반",
            "status": "pending",
            "target": {
                "sku_id": v["sku_id"],
                "display_name": display_name,
                "section_id": v.get("section_id") or section_id,
                "section_name": section_name,
                "zone_id": zone_id,
                "zone_name": zone_name,
                "expected_batch_id": v["expected_batch_id"],
                "actual_batch_id": v["actual_batch_id"],
            },
            "message": (
                f"FEFO 위반 감지: section {v.get('section_id') or section_id} "
                f"/ sku {v['sku_id']}"
            ),
            "created_at": now,
        })

    # ===== helpers =====

    async def _map_sku(
        self, site_id: str, item: dict[str, Any]
    ) -> tuple[str | None, bool]:
        barcode = item.get("barcode")
        if barcode:
            sku = await self.inventory_repo.get_sku_by_code(site_id, barcode)
            if sku:
                return sku["sku_id"], True
        return None, False

    async def _log_failure(
        self,
        scan_id: int,
        site_id: str,
        zone_id: str | None,
        section_id: str | None,
        item: dict[str, Any],
        now: datetime,
    ) -> None:
        await self.scan_repo.insert_scan_log({
            "scan_id": scan_id,
            "site_id": site_id,
            "zone_id": zone_id,
            "section_id": item.get("section_id") or section_id,
            "item_id": item.get("item_id"),
            "failure_reason": item.get("reason") or "sku_mapping_failed",
            "barcode": item.get("barcode"),
            "ocr_text": item.get("ocr_text"),
            "confidence": item.get("confidence"),
            "retry_count": int(item.get("retry_count") or 0),
            "created_at": now,
        })


# ===== module-level helpers =====


def _to_date(v: Any) -> date | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    return None


def _to_datetime(v: Any) -> datetime | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime.combine(v, datetime.min.time(), tzinfo=timezone.utc)
    return None


def _same_date(a: Any, b: Any) -> bool:
    da, db = _to_date(a), _to_date(b)
    return da is not None and da == db
