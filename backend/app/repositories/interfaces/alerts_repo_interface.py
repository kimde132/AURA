"""알림 도메인 Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class AlertsRepositoryInterface(ABC):
    @abstractmethod
    async def find_alerts(
        self,
        site_id: str,
        status: str | None = None,
        alert_type: str | None = None,
        severity: str | None = None,
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_alerts(
        self,
        site_id: str,
        status: str | None = None,
        alert_type: str | None = None,
        severity: str | None = None,
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
    ) -> int: ...

    @abstractmethod
    async def count_pending(self, site_id: str) -> int: ...

    @abstractmethod
    async def count_in_process(self, site_id: str) -> int: ...

    @abstractmethod
    async def count_critical(self, site_id: str) -> int: ...

    @abstractmethod
    async def get_alert(self, alert_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def update_alert_status(
        self, alert_id: str, status: str, read_at: datetime | None = None
    ) -> bool: ...

    @abstractmethod
    async def insert_alert(self, alert: dict[str, Any]) -> str: ...
