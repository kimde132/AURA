"""운영 통계 API."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_language, get_mongo_db, get_mysql_session
from app.models.analytics import (
    AnalyticsEventsResponse,
    ConsumptionResponse,
    KpiResponse,
    OutboundFrequencyResponse,
    StatsResponse,
    ZoneAccessResponse,
)
from app.models.common import SuccessResponse
from app.repositories.analytics_repo import AnalyticsRepository
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.monitoring_repo import MonitoringRepository
from app.services.analytics_service import AnalyticsService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> AnalyticsService:
    return AnalyticsService(
        analytics_repo=AnalyticsRepository(db, session),
        inventory_repo=InventoryRepository(db, session),
        monitoring_repo=MonitoringRepository(db),
    )


@router.get("/consumption", response_model=SuccessResponse[ConsumptionResponse])
async def get_consumption(
    year: int = Query(...),
    sku_id: str | None = None,
    zone_id: str | None = None,
    month: int | None = None,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_consumption(
        site_id=user["site_id"], year=year, sku_id=sku_id, month=month, lang=lang,
    )
    return SuccessResponse(data=data)


@router.get(
    "/outbound-frequency",
    response_model=SuccessResponse[OutboundFrequencyResponse],
)
async def get_outbound_frequency(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    zone_id: str | None = None,
    period: Literal["daily", "weekly", "monthly"] = "daily",
    limit: int = 10,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_outbound_frequency(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
        zone_id=zone_id, limit=limit, lang=lang,
    )
    return SuccessResponse(data=data)


@router.get("/zone-access", response_model=SuccessResponse[ZoneAccessResponse])
async def get_zone_access(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    zone_id: str | None = None,
    period: Literal["daily", "weekly", "monthly"] = "daily",
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_zone_access(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
        zone_id=zone_id,
    )
    return SuccessResponse(data=data)


@router.get("/stats", response_model=SuccessResponse[StatsResponse])
async def get_stats(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    period: Literal["daily", "weekly", "monthly"] = "daily",
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_stats(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
    )
    return SuccessResponse(data=data)


@router.get("/events", response_model=SuccessResponse[AnalyticsEventsResponse])
async def get_events(
    category: Literal["inventory", "motion", "system", "user"] | None = None,
    keyword: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    zone_id: str | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_events(
        site_id=user["site_id"], category=category, keyword=keyword,
        start_date=start_date, end_date=end_date, zone_id=zone_id,
        page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.get("/kpi", response_model=SuccessResponse[KpiResponse])
async def get_kpi(
    start_date: date = Query(...),
    end_date: date = Query(...),
    period: Literal["daily", "weekly", "monthly"] = "daily",
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_kpi(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
    )
    return SuccessResponse(data=data)
