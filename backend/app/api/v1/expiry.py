"""유통기한·FEFO API."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_mongo_db, get_mysql_session
from app.models.common import SuccessResponse
from app.models.expiry import (
    ExpiryBatchesResponse,
    FefoByZoneResponse,
    FefoComplianceResponse,
    FefoViolationsResponse,
    RiskItemsResponse,
)
from app.repositories.expiry_repo import ExpiryRepository
from app.repositories.inventory_repo import InventoryRepository
from app.services.expiry_service import ExpiryService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> ExpiryService:
    return ExpiryService(
        expiry_repo=ExpiryRepository(db),
        inventory_repo=InventoryRepository(db, session),
    )


@router.get("/batches", response_model=SuccessResponse[ExpiryBatchesResponse])
async def get_batches(
    zone_id: str | None = None,
    sku_id: str | None = None,
    status: Literal["normal", "warning", "critical", "expired"] | None = None,
    sort: Literal["expiry_asc", "expiry_desc"] = "expiry_asc",
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_batches(
        site_id=user["site_id"], zone_id=zone_id, sku_id=sku_id,
        status=status, sort=sort, page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.get("/risk-items", response_model=SuccessResponse[RiskItemsResponse])
async def get_risk_items(
    zone_id: str | None = None,
    status: Literal["warning", "critical", "expired"] | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_risk_items(
        site_id=user["site_id"], zone_id=zone_id, status=status,
    )
    return SuccessResponse(data=data)


@router.get("/fefo/compliance", response_model=SuccessResponse[FefoComplianceResponse])
async def get_fefo_compliance(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    zone_id: str | None = None,
    period: Literal["daily", "weekly", "monthly"] = "daily",
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_fefo_compliance(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
        zone_id=zone_id, period=period,
    )
    return SuccessResponse(data=data)


@router.get("/fefo/violations", response_model=SuccessResponse[FefoViolationsResponse])
async def get_fefo_violations(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    zone_id: str | None = None,
    sku_id: str | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_fefo_violations(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
        zone_id=zone_id, sku_id=sku_id, page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.get("/fefo/by-zone", response_model=SuccessResponse[FefoByZoneResponse])
async def get_fefo_by_zone(
    zone_id: str = Query(...),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_fefo_by_zone(
        site_id=user["site_id"], zone_id=zone_id,
        start_date=start_date, end_date=end_date,
    )
    return SuccessResponse(data=data)
