"""알림 API."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_mongo_db, get_mysql_session
from app.models.alerts import (
    AlertSettingUpdateRequest,
    AlertSettingsResponse,
    AlertStatusUpdateRequest,
    AlertsListResponse,
)
from app.models.common import SuccessResponse
from app.repositories.admin_repo import AdminRepository
from app.repositories.alerts_repo import AlertsRepository
from app.services.alerts_service import AlertsService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> AlertsService:
    return AlertsService(AlertsRepository(db), AdminRepository(session))


@router.get("", response_model=SuccessResponse[AlertsListResponse])
async def list_alerts(
    status: Literal["pending", "in_process", "completed", "cancelled"] | None = None,
    alert_type: str | None = None,
    severity: Literal["info", "warning", "critical"] | None = None,
    sku_id: str | None = None,
    section_id: int | None = None,
    zone_id: str | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_alerts(
        site_id=user["site_id"], status=status, alert_type=alert_type,
        severity=severity, sku_id=sku_id, section_id=section_id, zone_id=zone_id,
        page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.patch("/{alert_id}", response_model=SuccessResponse)
async def update_alert(
    alert_id: str,
    req: AlertStatusUpdateRequest,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        await _service(db, session).update_alert_status(alert_id, req.status)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=None)


@router.get("/settings", response_model=SuccessResponse[AlertSettingsResponse])
async def list_settings(
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_settings(user["site_id"])
    return SuccessResponse(data=data)


@router.patch("/settings/{alert_type}", response_model=SuccessResponse)
async def update_setting(
    alert_type: str,
    req: AlertSettingUpdateRequest,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        await _service(db, session).update_settings(
            site_id=user["site_id"], alert_type=alert_type,
            threshold_value=req.threshold_value, is_active=req.is_active,
            updated_by=user["sub"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=None)
