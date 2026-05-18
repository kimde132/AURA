"""스캔 도메인 Repository 인터페이스.

scan_sessions / scan_items / scan_logs 컬렉션 접근.
Device Control API 스캔 결과 적재용.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ScanRepositoryInterface(ABC):
    # ===== scan_sessions =====

    @abstractmethod
    async def upsert_scan_session(
        self, scan_id: int, fields: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def update_scan_session(
        self, scan_id: int, fields: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def get_scan_session(
        self, scan_id: int, projection: dict[str, Any] | None = None
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def push_scan_state(
        self, scan_id: int, entry: dict[str, Any], session_fields: dict[str, Any]
    ) -> None: ...

    # ===== scan_items =====

    @abstractmethod
    async def upsert_scan_item(
        self, scan_id: int, item_id: int, fields: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def update_scan_item_with_retry(
        self, scan_id: int, item_id: int, set_fields: dict[str, Any]
    ) -> None: ...

    @abstractmethod
    async def find_scan_items(self, scan_id: int) -> list[dict[str, Any]]: ...

    # ===== scan_logs =====

    @abstractmethod
    async def insert_scan_log(self, log: dict[str, Any]) -> None: ...
