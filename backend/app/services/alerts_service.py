"""알림 서비스."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.alerts import (
    AlertItem,
    AlertSetting,
    AlertSettingsResponse,
    AlertsListResponse,
)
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
        sku_id: str | None = None,
        section_id: int | None = None,
        zone_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> AlertsListResponse:
        skip = max(page - 1, 0) * limit
        items = await self.alerts_repo.find_alerts(
            site_id, status=status, alert_type=alert_type, severity=severity,
            sku_id=sku_id, section_id=section_id, zone_id=zone_id,
            skip=skip, limit=limit,
        )
        total = await self.alerts_repo.count_alerts(
            site_id, status=status, alert_type=alert_type, severity=severity,
            sku_id=sku_id, section_id=section_id, zone_id=zone_id,
        )
        pending = await self.alerts_repo.count_pending(site_id)
        in_process = await self.alerts_repo.count_in_process(site_id)
        critical = await self.alerts_repo.count_critical(site_id)
        return AlertsListResponse(
            pending_count=pending,
            in_process_count=in_process,
            critical_count=critical,
            items=[AlertItem(
                alert_id=item["alert_id"],
                alert_type=item["alert_type"],
                severity=item["severity"],
                title=item["title"],
                message=item["message"],
                target=item.get("target") or {},
                status=item["status"],
                created_at=item["created_at"],
            ) for item in items],
            total_count=total,
        )

    async def update_alert_status(self, alert_id: str, status: str) -> None:
        # in_process 진입 시점을 read_at 으로 기록 (담당자 확인 시점 추적용)
        read_at = (
            datetime.now(timezone.utc)
            if status in ("in_process", "completed")
            else None
        )
        ok = await self.alerts_repo.update_alert_status(alert_id, status, read_at)
        if not ok:
            raise ValueError("알림을 찾을 수 없습니다.")

    async def get_settings(self, site_id: str) -> AlertSettingsResponse:
        items = await self.admin_repo.find_alert_settings(site_id)
        return AlertSettingsResponse(items=[AlertSetting(
            alert_type=i["alert_type"],
            threshold_value=int(i["threshold_value"]),
            threshold_unit=i.get("threshold_unit") or "",
            is_active=bool(i["is_active"]),
        ) for i in items])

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
