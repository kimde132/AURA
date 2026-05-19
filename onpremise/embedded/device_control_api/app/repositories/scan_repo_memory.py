"""In-memory 스캔 저장소 — Mock/개발 환경용.

프로덕션에서는 MongoDB 구현체로 교체 가능 (ScanRepositoryInterface 준수).
프로세스 재시작 시 데이터는 사라진다.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.repositories.interfaces.scan_repo_interface import ScanRepositoryInterface


class ScanRepositoryMemory(ScanRepositoryInterface):
    def __init__(self) -> None:
        self._sessions: dict[int, dict[str, Any]] = {}
        self._items: dict[int, dict[int, dict[str, Any]]] = {}
        self._snapshots: list[dict[str, Any]] = []

    async def create_scan_session(
        self, scan_id: int, section_id: str, site_id: str, zone_id: str
    ) -> None:
        if scan_id in self._sessions:
            return
        now = datetime.now(timezone.utc).isoformat()
        self._sessions[scan_id] = {
            "scan_id": scan_id,
            "site_id": site_id,
            "zone_id": zone_id,
            "section_id": section_id,
            "status": "IN_PROGRESS",
            "started_at": now,
        }
        self._items[scan_id] = {}

    async def upsert_item(
        self, scan_id: int, item_id: int, data: dict[str, Any]
    ) -> None:
        if scan_id not in self._items:
            self._items[scan_id] = {}
        now = datetime.now(timezone.utc).isoformat()
        existing = self._items[scan_id].get(item_id)
        if existing:
            self._items[scan_id][item_id] = {**existing, **data, "updated_at": now}
        else:
            self._items[scan_id][item_id] = {
                "item_id": item_id,
                "retry_count": 0,
                **data,
                "created_at": now,
                "updated_at": now,
            }

    async def get_items(self, scan_id: int) -> list[dict[str, Any]]:
        return list(self._items.get(scan_id, {}).values())

    async def finish_scan_session(
        self, scan_id: int, summary: dict[str, Any]
    ) -> None:
        if scan_id in self._sessions:
            self._sessions[scan_id].update(summary)

    async def save_inventory_snapshots(
        self, docs: list[dict[str, Any]]
    ) -> None:
        self._snapshots.extend(docs)
