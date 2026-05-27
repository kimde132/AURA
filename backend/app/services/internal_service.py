"""내부 수신 서비스 - Device Control API → Backend 스캔 결과 처리.

스캔 처리 흐름:
  1. scan_sessions 생성 (status=RUNNING)
  2. sections.last_scanned_at IS NULL → is_initial_scan=True
  3. before snapshot: section 단위 batches 조회
  4. items 순회
     - read_success=False → scan_logs(read_failed) 후 스킵
     - GS1-128 바코드 파싱 (_extract_gtin)
     - SKU 매핑: get_sku_by_barcode → 없으면 임시 SKU 자동 생성
     - 바코드 없음 → scan_logs(sku_mapping_failed) 후 스킵
  5. (section_id, sku_id, expiry_date) 단위 수량 집계 → 절대값 reconcile
     - is_initial_scan=True: expiry_date별 batch 초기화만 (events 미생성)
     - is_initial_scan=False: expiry_date별 qty 교체 → total delta → picking/replenishment event
  6. sections.last_scanned_at 갱신
  7. scan_sessions FINISHED + is_initial_scan 기록
"""
from __future__ import annotations

import os
import uuid
from datetime import date, datetime, timezone
from typing import Any

from app.models.internal import (
    FefoViolation,
    ScanItemUpdateResponse,
    ScanResultResponse,
)
from app.repositories.interfaces.alerts_repo_interface import AlertsRepositoryInterface
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface
from app.services.interfaces.internal_service_interface import (
    InternalServiceInterface,
)


NOISE_DELTA_THRESHOLD = 1

# 2026-05-21 시연 임시 — 박스 4개를 section_id 1~4에 분산 + SSS 결과 무관하게 강제 매핑.
# 시연 종료·SSS sku 인식 정확도 회복 후 운영 EC2의 .env에서 BE_DEMO_STUB=false 설정.
# 운영 capacity_settings·batches doc은 별도 SQL/Mongo update로 정합 (docs/plan/z_motor_temp_clamp.md).
#
# env-driven (default true) — 2026-05-22 hardcoded 분기에서 승격.
# inventory_repo.py 의 _DEMO_LAST_SCAN_* 와 동일 토글 (paired mock).
_BE_DEMO_STUB = os.getenv("BE_DEMO_STUB", "true").lower() in {"true", "1", "yes"}
DEMO_SECTION_TO_SKU: dict[int, str] = {
    1: "20763000001136",  # 타이레놀 500mg (sku_id = barcode, 실 운영 형식)
    2: "20753000091136",  # 판콜에이
    3: "20763000091136",  # 게보린 (S-3 삭제됨 — local 에선 매핑 안 됨)
    4: "20763000033617",  # 훼스탈 플러스 (S-4)
}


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

        # sections.last_scanned_at IS NULL → 초기 스캔 (배치 초기화만, 이벤트 미생성)
        last_scanned_at = await self.inventory_repo.get_section_last_scanned_at(section_id)
        is_initial_scan = last_scanned_at is None

        before_docs = await self.inventory_repo.find_batch_documents(
            site_id, zone_id=zone_id, section_id=section_id
        )
        before_by_section_sku: dict[tuple[int, str], dict[str, Any]] = {
            (int(d["section_id"]), d["sku_id"]): d for d in before_docs
        }

        items = payload.get("items", [])
        event_ids: list[str] = []
        identified, unknown = 0, 0
        # (section_id, sku_id) → {expiry_date: qty}
        scan_qty_map: dict[tuple[int, str], dict[str | None, int]] = {}

        for sr in items:
            sr_section_id = int(sr["section_id"])

            if not sr.get("read_success"):
                await self._log_failure(
                    scan_id, site_id, zone_id, section_id,
                    {**sr, "reason": "read_failed"}, now,
                )
                unknown += 1
                continue

            sku_id, identified_flag, log_reason, expiry_date = await self._map_sku(
                site_id, sr, section_id=sr_section_id
            )
            # barcode·expiry_date는 식별 성공 여부와 무관하게 항상 scan_items에 보존
            await self.scan_repo.upsert_scan_item(scan_id, sr.get("item_id"), {
                "scan_id": scan_id,
                "section_id": sr_section_id,
                "item_id": sr.get("item_id"),
                "sku_id": sku_id,
                "barcode": sr.get("barcode"),
                "ocr_text": sr.get("ocr_text"),
                "expiry_date": expiry_date,  # SSS 값 우선, fallback: 바코드 AI(17)
                "read_success": bool(sr.get("read_success")),
                "read_method": sr.get("read_method"),
                "sku_identified": identified_flag,
                "created_at": now,
                "updated_at": now,
            })

            if not identified_flag:
                unknown += 1
                await self._log_failure(
                    scan_id, site_id, zone_id, section_id,
                    {**sr, "reason": log_reason or "sku_mapping_failed"}, now,
                )
                continue

            if log_reason:  # "auto_created_sku"
                await self._log_failure(
                    scan_id, site_id, zone_id, section_id,
                    {**sr, "reason": log_reason}, now,
                )
            identified += 1

            key = (sr_section_id, sku_id)
            bucket = scan_qty_map.setdefault(key, {})
            bucket[expiry_date] = bucket.get(expiry_date, 0) + int(sr.get("quantity", 1))

        # (section_id, sku_id) 단위로 expiry_date별 batch 집계 후 reconcile
        for (sr_section_id, sku_id), scan_by_expiry in scan_qty_map.items():
            before_doc = before_by_section_sku.get((sr_section_id, sku_id))
            event_id = await self._reconcile_section(
                site_id, zone_id, sr_section_id, scan_id, sku_id,
                before_doc, scan_by_expiry, is_initial_scan, now,
            )
            if event_id:
                event_ids.append(event_id)

        # sections.last_scanned_at 갱신 (초기·이후 스캔 모두)
        await self.inventory_repo.update_section_last_scanned_at(section_id, now)

        total_items = (
            payload.get("read_success_count", 0)
            + payload.get("read_fail_count", 0)
        )
        await self.scan_repo.update_scan_session(scan_id, {
            "status": "FINISHED",
            "is_initial_scan": is_initial_scan,
            "section_total_quantity": payload.get(
                "detected_item_count", total_items or len(items)
            ),
            "identified_quantity": identified,
            "unknown_quantity": unknown,
            "read_success_count": payload.get("read_success_count", identified),
            "read_fail_count": payload.get("read_fail_count", unknown),
            "fefo_violation_count": 0,
            "finished_at": now,
        })

        return ScanResultResponse(
            scan_id=scan_id,
            section_total_quantity=payload.get(
                "detected_item_count", total_items or len(items)
            ),
            identified_quantity=identified,
            unknown_quantity=unknown,
            event_ids=event_ids,
            fefo_violations=[],
        )

    async def update_scan_item(self, payload: dict[str, Any]) -> ScanItemUpdateResponse:
        scan_id = payload["scan_id"]
        item = payload["item"]
        session_doc = await self.scan_repo.get_scan_session(scan_id, {"site_id": 1})
        site_id = session_doc.get("site_id") if session_doc else None
        sku_id, identified, _log_reason, expiry_date = (
            await self._map_sku(site_id, item, section_id=payload.get("section_id"))
            if site_id else (None, False, None, None)
        )
        now = datetime.now(timezone.utc)

        await self.scan_repo.update_scan_item_with_retry(scan_id, item["item_id"], {
            "sku_id": sku_id,
            "sku_identified": identified,
            "barcode": item.get("barcode"),
            "ocr_text": item.get("ocr_text"),
            "expiry_date": expiry_date,  # SSS 값 우선, fallback: 바코드 AI(17)
            "read_success": bool(item.get("read_success")),
            "read_method": item.get("read_method"),
            "updated_at": now,
        })
        if not identified and site_id:
            await self._log_failure(
                scan_id, site_id, None, payload.get("section_id"), item, now
            )

        return ScanItemUpdateResponse(
            item_id=item["item_id"],
            sku_id=sku_id,
            sku_identified=identified,
        )

    # ===== reconcile =====

    async def _reconcile_section(
        self,
        site_id: str,
        zone_id: str,
        section_id: int,
        scan_id: int,
        sku_id: str,
        before_doc: dict[str, Any] | None,
        scan_by_expiry: dict[str | None, int],
        is_initial_scan: bool,
        now: datetime,
    ) -> str | None:
        """expiry_date별 스캔 절대값으로 batches 업데이트 → total delta → 재고 이벤트.

        초기 스캔: expiry_date별 batch 신규 생성만, inventory_events 미생성.
        이후 스캔:
          - 기존 batch expiry_date 존재 → qty 교체 (없는 경우 qty=0, 이력 보존)
          - 신규 expiry_date → batch INSERT
          - total delta 계산 → picking / replenishment 이벤트
        """
        if is_initial_scan:
            new_batches = [
                {
                    "batch_id": f"batch_{uuid.uuid4().hex[:12]}",
                    "expiry_date": exp,
                    "qty": qty,
                    "registered_at": now,
                    "source": "initial_scan",
                }
                for exp, qty in scan_by_expiry.items()
                if qty > 0
            ]
            if new_batches:
                total_qty = sum(b["qty"] for b in new_batches)
                await self.inventory_repo.replace_batches(
                    site_id, section_id, sku_id, new_batches, total_qty, "compliant", now,
                )
            return None

        existing_batches: list[dict[str, Any]] = [
            dict(b) for b in (before_doc or {}).get("batches", [])
        ]
        before_qty = sum(int(b.get("qty", 0)) for b in existing_batches)

        # 기존 batch의 expiry_date는 scan 값으로 교체 (없으면 qty=0, 이력 보존)
        seen_expiry: set[str | None] = set()
        new_batches: list[dict[str, Any]] = []
        for b in existing_batches:
            exp = b.get("expiry_date")
            seen_expiry.add(exp)
            b["qty"] = scan_by_expiry.get(exp, 0)
            new_batches.append(b)

        # 이번 스캔에 처음 등장한 expiry_date → 신규 batch
        for exp, qty in scan_by_expiry.items():
            if exp not in seen_expiry and qty > 0:
                new_batches.append({
                    "batch_id": f"batch_{uuid.uuid4().hex[:12]}",
                    "expiry_date": exp,
                    "qty": qty,
                    "registered_at": now,
                    "source": "scan",
                })

        new_batches.sort(key=lambda b: b.get("expiry_date") or "9999-99-99")
        after_qty = sum(int(b.get("qty", 0)) for b in new_batches)
        delta = after_qty - before_qty

        # expiry_date 분포 변화는 delta 여부와 무관하게 항상 저장
        await self.inventory_repo.replace_batches(
            site_id, section_id, sku_id, new_batches, after_qty, "compliant", now,
        )

        if abs(delta) < NOISE_DELTA_THRESHOLD:
            return None

        event_type = "replenishment" if delta > 0 else "picking"
        event_id = f"evt_scan_{uuid.uuid4().hex[:12]}"
        # batches_affected: BatchAffected 5 필드 dict 적재 — BE Pydantic 모델 정합.
        # qty 변화 있는 batch만 affected (replenishment 신규 batch는 qty_before=0).
        existing_qty_by_id: dict[str, int] = {
            b["batch_id"]: int(b.get("qty", 0))
            for b in existing_batches
            if b.get("batch_id")
        }
        batches_affected: list[dict[str, Any]] = []
        for b in new_batches:
            bid = b.get("batch_id")
            if not bid:
                continue
            qty_after_b = int(b.get("qty", 0))
            qty_before_b = existing_qty_by_id.get(bid, 0)
            if qty_after_b == qty_before_b:
                continue
            batches_affected.append({
                "batch_id": bid,
                "expiry_date": b.get("expiry_date"),   # string 'YYYY-MM-DD' or None (GS1-128 미파싱 시)
                "qty_before": qty_before_b,
                "qty_after": qty_after_b,
                "qty_delta": qty_after_b - qty_before_b,
            })
        await self.inventory_repo.insert_inventory_event({
            "event_id": event_id,
            "site_id": site_id,
            "event_type": event_type,
            "zone_id": zone_id,
            "section_id": section_id,
            "sku_id": sku_id,
            "before_qty": before_qty,
            "after_qty": after_qty,
            "delta_qty": delta,
            "fefo_compliant": True,
            "detected_by": "system",
            "batches_affected": batches_affected,
            "scan_id": scan_id,
            "created_at": now,
        })
        return event_id

    async def _insert_fefo_alert(
        self,
        *,
        site_id: str,
        zone_id: str | None,
        section_id: int | None,
        section_name: str | None,
        zone_name: str | None,
        display_name: str | None,
        v: dict[str, Any],
        now: datetime,
    ) -> None:
        """FEFO 위반 알림 insert (S14P31S302-496 정합).

        severity=warning, title="FEFO Violation" (납품용 i18n), status=pending,
        target denormalize. section_name / display_name 은 호출 측에서 영문화된 값으로 전달.
        """
        alert_id = f"alert_{uuid.uuid4().hex[:12]}"
        await self.alerts_repo.insert_alert({
            "alert_id": alert_id,
            "site_id": site_id,
            "alert_type": "fefo_violation",
            "severity": "warning",
            "title": "FEFO Violation",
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
                f"FEFO violation detected — section {v.get('section_id') or section_id} "
                f"/ sku {v['sku_id']}"
            ),
            "created_at": now,
        })

    # ===== helpers =====

    async def _map_sku(
        self, site_id: str, item: dict[str, Any], section_id: int | None = None
    ) -> tuple[str | None, bool, str | None, str | None]:
        """(sku_id, identified, log_reason, expiry_date) 반환.

        expiry_date: SSS 값 우선, None 이면 바코드 AI(17) fallback.
        log_reason: None=정상 | "auto_created_sku"=임시 SKU 생성 | None+identified=False=매핑 실패

        2026-05-21 시연 임시 — DEMO_SECTION_TO_SKU에 등록된 section_id는
        SSS의 barcode/OCR 인식 결과 무관하게 강제 매핑.
        SSS의 sku 정확도가 낮아 시연 매끄러움 보장용. detected_item_count로 reconcile.
        docs/plan/z_motor_temp_clamp.md (시연 임시 fix 묶음) 참조.
        """
        # 시연 강제 매핑 — 박스 4개를 section 1~4에 분산 (BE_DEMO_STUB=true 일 때만)
        if _BE_DEMO_STUB and section_id in DEMO_SECTION_TO_SKU:
            demo_sku_id = DEMO_SECTION_TO_SKU[section_id]
            expiry_date_fallback = item.get("expiry_date") or "2026-08-20"
            return demo_sku_id, True, None, expiry_date_fallback

        raw_barcode = item.get("barcode") or ""
        barcode = _extract_gtin(raw_barcode)
        expiry_date: str | None = item.get("expiry_date") or _extract_expiry(raw_barcode)

        if not barcode:
            return None, False, None, expiry_date

        sku = await self.inventory_repo.get_sku_by_barcode(site_id, barcode)
        if sku:
            return sku["sku_id"], True, None, expiry_date

        sku_id = await self.inventory_repo.create_temp_sku(site_id, barcode)
        return sku_id, True, "auto_created_sku", expiry_date

    async def _log_failure(
        self,
        scan_id: int,
        site_id: str,
        zone_id: str | None,
        section_id: int | None,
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


def _extract_gtin(barcode: str) -> str:
    """GS1-128 AI(01) GTIN 추출. 일반 바코드는 그대로 반환.

    "(01)12345678901234..." → "12345678901234"
    "0112345678901234..."  → "12345678901234"  (괄호 없는 raw 형식)
    그 외                  → barcode 원문
    """
    if barcode.startswith("(01)"):
        return barcode[4:18]
    if barcode.startswith("01") and len(barcode) >= 16:
        return barcode[2:16]
    return barcode


def _extract_expiry(barcode: str) -> str | None:
    """GS1-128 AI(17) 유통기한 추출 → YYYY-MM-DD 변환. 없으면 None.

    "(17)260101" → "2026-01-01"
    DD=00 (GS1 관례: 해당 월 말일) → calendar로 실제 말일 계산.
    괄호 없는 raw 형식은 AI 순서가 불확정이므로 미지원.
    """
    import calendar
    import re
    m = re.search(r'\(17\)(\d{6})', barcode)
    if not m:
        return None
    yymmdd = m.group(1)
    yy, mm, dd = yymmdd[:2], yymmdd[2:4], yymmdd[4:6]
    year = f"20{yy}"
    if dd == "00":
        last_day = calendar.monthrange(int(year), int(mm))[1]
        dd = str(last_day).zfill(2)
    return f"{year}-{mm}-{dd}"
