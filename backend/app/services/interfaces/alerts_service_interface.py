"""알림 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.alerts import AlertSettingsResponse, AlertsListResponse


class AlertsServiceInterface(ABC):
    @abstractmethod
    async def get_alerts(
        self,
        site_id: str,
        status: str | None = None,
        alert_type: str | None = None,
        severity: str | None = None,
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> AlertsListResponse: ...

    @abstractmethod
    async def update_alert_status(self, alert_id: str, status: str) -> None: ...

    @abstractmethod
    async def get_settings(self, site_id: str) -> AlertSettingsResponse: ...

    @abstractmethod
    async def update_settings(
        self,
        site_id: str,
        alert_type: str,
        threshold_value: int,
        is_active: bool,
        updated_by: str,
    ) -> None: ...
