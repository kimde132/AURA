"""알림 서비스."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.repositories.interfaces.alerts_repo_interface import AlertsRepositoryInterface
from app.services.interfaces.alerts_service_interface import AlertsServiceInterface


class AlertsService(AlertsServiceInterface):
    def __init__(
        self,
        alerts_repo: AlertsRepositoryInterface,
        admin_repo: AdminRepositoryInterface,
    ):
        self.alerts_repo = alerts_repo
        self.admin_repo = admin_repo

    async def get_alerts(
        self,
        site_id: str,
        status: str | None = None,
        alert_type: str | None = None,
        severity: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> dict[str, Any]:
        skip = max(page - 1, 0) * limit
        items = await self.alerts_repo.find_alerts(
            site_id, status=status, alert_type=alert_type, severity=severity,
            skip=skip, limit=limit,
        )
        total = await self.alerts_repo.count_alerts(
            site_id, status=status, alert_type=alert_type, severity=severity,
        )
        unread = await self.alerts_repo.count_unread(site_id)
        return {"unread_count": unread, "items": items, "total_count": total}

    async def update_alert_status(self, alert_id: str, status: str) -> None:
        read_at = datetime.now(timezone.utc) if status == "read" else None
        ok = await self.alerts_repo.update_alert_status(alert_id, status, read_at)
        if not ok:
            raise ValueError("알림을 찾을 수 없습니다.")

    async def get_settings(self, site_id: str) -> dict[str, Any]:
        items = await self.admin_repo.find_alert_settings(site_id)
        return {"items": items}

    async def update_settings(
        self,
        site_id: str,
        alert_type: str,
        threshold_value: int,
        is_active: bool,
        updated_by: str,
    ) -> None:
        rows = await self.admin_repo.update_alert_setting(
            site_id, alert_type, threshold_value, is_active, updated_by
        )
        await self.admin_repo.session.commit()
        if rows == 0:
            raise ValueError("해당 알림 설정이 존재하지 않습니다.")
