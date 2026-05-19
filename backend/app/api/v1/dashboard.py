"""대시보드 KPI 카드·위젯 API."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    get_current_user,
    get_language,
    get_mongo_db,
    get_mysql_session,
)
from app.models.common import SuccessResponse
from app.models.inventory import (
    CapacityKpiResponse,
    FlowKpiResponse,
    TopItemsResponse,
    ValidityKpiResponse,
    ValidityListResponse,
)
from app.repositories.admin_repo import AdminRepository
from app.repositories.alerts_repo import AlertsRepository
from app.repositories.expiry_repo import ExpiryRepository
from app.repositories.inventory_repo import InventoryRepository
from app.services.dashboard_service import DashboardService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> DashboardService:
    return DashboardService(
        inventory_repo=InventoryRepository(db, session),
        expiry_repo=ExpiryRepository(db),
        alerts_repo=AlertsRepository(db),
        admin_repo=AdminRepository(session),
    )


@router.get("/inbound", response_model=SuccessResponse[FlowKpiResponse])
async def get_inbound(
    zone_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    compare_to: Literal["prev_day", "prev_week", "prev_month", "prev_period"] | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_inbound(
        site_id=user["site_id"], zone_id=zone_id,
        start_date=start_date, end_date=end_date, compare_to=compare_to,
    )
    return SuccessResponse(data=data)


@router.get("/outbound", response_model=SuccessResponse[FlowKpiResponse])
async def get_outbound(
    zone_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    compare_to: Literal["prev_day", "prev_week", "prev_month", "prev_period"] | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_outbound(
        site_id=user["site_id"], zone_id=zone_id,
        start_date=start_date, end_date=end_date, compare_to=compare_to,
    )
    return SuccessResponse(data=data)


@router.get("/validity", response_model=SuccessResponse[ValidityKpiResponse])
async def get_validity(
    zone_id: str | None = None,
    compare_to: Literal["prev_day", "prev_week", "prev_month", "prev_period"] | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_validity(
        site_id=user["site_id"], zone_id=zone_id, compare_to=compare_to,
    )
    return SuccessResponse(data=data)


@router.get("/capacity", response_model=SuccessResponse[CapacityKpiResponse])
async def get_capacity(
    zone_id: str | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
    lang: str = Depends(get_language),
):
    data = await _service(db, session).get_capacity(
        site_id=user["site_id"], zone_id=zone_id, lang=lang,
    )
    return SuccessResponse(data=data)


@router.get("/top-items", response_model=SuccessResponse[TopItemsResponse])
async def get_top_items(
    zone_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = 5,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
    lang: str = Depends(get_language),
):
    data = await _service(db, session).get_top_items(
        site_id=user["site_id"], zone_id=zone_id,
        start_date=start_date, end_date=end_date, limit=limit, lang=lang,
    )
    return SuccessResponse(data=data)


@router.get("/validity-list", response_model=SuccessResponse[ValidityListResponse])
async def get_validity_list(
    zone_id: str | None = None,
    limit: int = 5,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
    lang: str = Depends(get_language),
):
    data = await _service(db, session).get_validity_list(
        site_id=user["site_id"], zone_id=zone_id, limit=limit, lang=lang,
    )
    return SuccessResponse(data=data)
