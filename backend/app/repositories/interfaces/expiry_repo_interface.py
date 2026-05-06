"""유통기한 도메인 Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class ExpiryRepositoryInterface(ABC):
    @abstractmethod
    async def find_unwound_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        sku_id: str | None = None,
        expiry_before: datetime | None = None,
        expiry_after: datetime | None = None,
        sort: str = "asc",
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_unwound_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        sku_id: str | None = None,
        expiry_before: datetime | None = None,
        expiry_after: datetime | None = None,
    ) -> int: ...

    @abstractmethod
    async def count_by_expiry_buckets(
        self,
        site_id: str,
        bucket_thresholds: list[tuple[str, datetime | None, datetime | None]],
        zone_id: str | None = None,
    ) -> dict[str, int]: ...
