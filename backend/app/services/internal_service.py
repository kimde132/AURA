"""내부 수신 서비스 - Device Control API → Backend 스캔 결과 처리.

스캔 흐름 (06_api_spec.md 참조):
  1. scan_sessions 생성 (status=RUNNING)
  2. items[] → scan_items 저장
  3. barcode → SKU 매핑 시도, 실패 시 ocr_text 보조 (현재 ocr_text 보조 미구현)
  4. 매핑 실패 항목은 scan_logs에 기록
  5. scan_sessions 갱신 (status=FINISHED, 집계값 저장)

* Depth 기반 수량 delta 산출 / batches 갱신 / inventory_events 생성은
  본 서비스에서는 담당하지 않는다 (별도 후속 단계 필요).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.internal import ScanResultResponse
from app.repositories.interfaces.inventory_repo_interface import (
    InventoryRepositoryInterface,
)
from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface
from app.services.interfaces.internal_service_interface import (
    InternalServiceInterface,
)


class InternalService(InternalServiceInterface):
    def __init__(
        self,
        inventory_repo: InventoryRepositoryInterface,
        scan_repo: ScanRepositoryInterface,
    ):
        self.inventory_repo = inventory_repo
        self.scan_repo = scan_repo

    async def process_scan_result(self, payload: dict[str, Any]) -> ScanResultResponse:
        scan_id = payload["scan_id"]
        site_id = payload["site_id"]
        zone_id = payload.get("zone_id")
        section_id = payload.get("section_id")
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

        items = payload.get("items", [])
        identified, unknown = 0, 0
        unknown_items: list[dict[str, Any]] = []

        for item in items:
            sku_id, identified_flag = await self._map_sku(site_id, item)
            doc = {
                "scan_id": scan_id,
                "section_id": section_id,
                "item_id": item.get("item_id"),
                "sku_id": sku_id,
                "barcode": item.get("barcode"),
                "ocr_text": item.get("ocr_text"),
                "expiry_date": item.get("expiry_date"),
                "read_success": bool(item.get("read_success")),
                "read_method": item.get("read_method"),
                "sku_identified": identified_flag,
                "quantity": int(item.get("quantity") or 0),
                "reason": item.get("reason"),
                "retry_count": int(item.get("retry_count") or 0),
                "created_at": now,
                "updated_at": now,
            }
            await self.scan_repo.upsert_scan_item(scan_id, item.get("item_id"), doc)
            if identified_flag:
                identified += 1
            else:
                unknown += 1
                unknown_items.append(item)

        for item in unknown_items:
            await self._log_failure(scan_id, site_id, zone_id, section_id, item, now)

        await self.scan_repo.update_scan_session(scan_id, {
            "status": "FINISHED",
            "section_total_quantity": payload.get("detected_item_count", len(items)),
            "identified_quantity": identified,
            "unknown_quantity": unknown,
            "read_success_count": payload.get("read_success_count", identified),
            "read_fail_count": payload.get("read_fail_count", unknown),
            "finished_at": now,
        })

        return ScanResultResponse(
            scan_id=scan_id,
            section_total_quantity=payload.get("detected_item_count", len(items)),
            identified_quantity=identified,
            unknown_quantity=unknown,
            event_ids=[],
            fefo_violations=[],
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

    # ===== helpers =====

    async def _map_sku(
        self, site_id: str, item: dict[str, Any]
    ) -> tuple[str | None, bool]:
        barcode = item.get("barcode")
        if barcode:
            sku = await self.inventory_repo.get_sku_by_code(site_id, barcode)
            if sku:
                return sku["sku_id"], True
        # ocr_text 보조 매핑은 미구현 (sku_name LIKE 검색 메서드 미존재)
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
            "section_id": section_id,
            "item_id": item.get("item_id"),
            "failure_reason": item.get("reason") or "sku_mapping_failed",
            "barcode": item.get("barcode"),
            "ocr_text": item.get("ocr_text"),
            "confidence": item.get("confidence"),
            "retry_count": int(item.get("retry_count") or 0),
            "created_at": now,
        })
