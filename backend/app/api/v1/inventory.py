"""재고 API."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import (
    get_current_user,
    get_language,
    get_mongo_db,
    get_mysql_session,
)
from app.models.common import SuccessResponse
from app.models.admin import SkusResponse
from app.models.inventory import (
    BatchesResponse,
    EventSnapshotsResponse,
    InboundCreateRequest,
    InboundCreateResponse,
    InventoryEventsResponse,
    ManualAdjustRequest,
    ManualAdjustResponse,
    RefillRequestCreateRequest,
    RefillRequestCreateResponse,
    RefillRequestListResponse,
    SectionDetailResponse,
    StockDetail,
    StockListResponse,
    StockTrendResponse,
    ZoneSectionsResponse,
)
from app.repositories.admin_repo import AdminRepository
from app.repositories.inventory_repo import InventoryRepository
from app.services.admin_service import AdminService
from app.services.inventory_service import InventoryService, OverstockValidationError

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> InventoryService:
    return InventoryService(InventoryRepository(db, session))


@router.get("/stock", response_model=SuccessResponse[StockListResponse])
async def get_stock(
    zone_id: str | None = None,
    section_id: int | None = None,
    search: str | None = None,
    status: str | None = None,
    sort_by: Literal["capacity_rate", "current_qty", "display_name"] = "capacity_rate",
    order: Literal["asc", "desc"] = "asc",
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_stock(
        site_id=user["site_id"], zone_id=zone_id, section_id=section_id,
        search=search, status=status, sort_by=sort_by, order=order,
        page=page, limit=limit, lang=lang,
    )
    return SuccessResponse(data=data)


@router.get("/stock/{sku_id}/trend", response_model=SuccessResponse[StockTrendResponse])
async def get_stock_trend(
    sku_id: str,
    period: Literal["7d", "30d"] = "7d",
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).get_stock_trend(
            site_id=user["site_id"], sku_id=sku_id, period=period,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)


@router.get("/stock/{sku_id}", response_model=SuccessResponse[StockDetail])
async def get_stock_by_sku(
    sku_id: str,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).get_stock_by_sku(
            site_id=user["site_id"], sku_id=sku_id, lang=lang,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)


@router.get("/skus", response_model=SuccessResponse[SkusResponse])
async def list_skus(
    keyword: str | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_mysql_session),
):
    """SKU 목록 조회 — 일반 로그인 사용자 권한.

    SKU 생성·수정은 admin 권한 전용으로 `/admin/skus` 유지.
    """
    svc = AdminService(AdminRepository(session))
    data = await svc.list_skus(
        site_id=user["site_id"], keyword=keyword, page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.get("/batches", response_model=SuccessResponse[BatchesResponse])
async def get_batches(
    zone_id: str | None = None,
    section_id: int | None = None,
    sku_id: str | None = None,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_batches(
        site_id=user["site_id"], zone_id=zone_id, section_id=section_id,
        sku_id=sku_id,
    )
    return SuccessResponse(data=data)


@router.get(
    "/zones/{zone_id}/sections",
    response_model=SuccessResponse[ZoneSectionsResponse],
)
async def get_zone_sections(
    zone_id: str,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_zone_sections(
        site_id=user["site_id"], zone_id=zone_id, lang=lang,
    )
    return SuccessResponse(data=data)


@router.get(
    "/zones/{zone_id}/sections/{section_id}",
    response_model=SuccessResponse[SectionDetailResponse],
)
async def get_zone_section_detail(
    zone_id: str,
    section_id: int,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).get_zone_section_detail(
            site_id=user["site_id"], zone_id=zone_id, section_id=section_id, lang=lang,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)


@router.get(
    "/events/{event_id}/snapshots",
    response_model=SuccessResponse[EventSnapshotsResponse],
)
async def get_event_snapshots(
    event_id: str,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).get_event_snapshots(
            site_id=user["site_id"], event_id=event_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)


@router.get("/events", response_model=SuccessResponse[InventoryEventsResponse])
async def get_events(
    sku_id: str | None = None,
    zone_id: str | None = None,
    section_id: int | None = None,
    event_type: Literal["picking", "replenishment"] | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_events(
        site_id=user["site_id"], sku_id=sku_id, zone_id=zone_id,
        section_id=section_id, event_type=event_type,
        start_date=start_date, end_date=end_date,
        page=page, limit=min(limit, 100),
        lang=lang,
    )
    return SuccessResponse(data=data)


@router.post(
    "/refill-requests",
    response_model=SuccessResponse[RefillRequestCreateResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_refill_requests(
    req: RefillRequestCreateRequest,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).create_refill_requests(
            site_id=user["site_id"],
            items=[i.model_dump() for i in req.items],
            reason=req.reason,
            requested_by=user["sub"],
        )
    except OverstockValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)


@router.get(
    "/refill-requests",
    response_model=SuccessResponse[RefillRequestListResponse],
)
async def list_refill_requests(
    status_filter: str | None = Query(None, alias="status"),
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
    lang: str = Depends(get_language),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    statuses = [s.strip() for s in status_filter.split(",")] if status_filter else None
    data = await _service(db, session).list_refill_requests(
        site_id=user["site_id"],
        statuses=statuses,
        page=page,
        limit=min(limit, 100),
        lang=lang,
    )
    return SuccessResponse(data=data)


@router.post(
    "/manual",
    response_model=SuccessResponse[ManualAdjustResponse],
    status_code=status.HTTP_201_CREATED,
)
async def manual_adjust(
    request: Request,
    req: ManualAdjustRequest,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).manual_adjust(
            site_id=user["site_id"],
            sku_id=req.sku_id, section_id=req.section_id,
            adjusted_qty=req.adjusted_qty, reason=req.reason,
            adjusted_by=user["sub"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    # reconcile 직후 stock 알림 잡 fire-and-forget (시연 즉시 반응)
    from app.core.alert_jobs import check_stock_alerts
    asyncio.create_task(check_stock_alerts(request.app))
    return SuccessResponse(data=data)


@router.post(
    "/inbound",
    response_model=SuccessResponse[InboundCreateResponse],
    status_code=status.HTTP_201_CREATED,
)
async def register_inbound(
    request: Request,
    req: InboundCreateRequest,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(db, session).register_inbound(
            site_id=user["site_id"],
            sku_id=req.sku_id, section_id=req.section_id,
            expiry_date=req.expiry_date, qty=req.qty,
            registered_by=user["sub"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    # 입고 후 stock + expiry 알림 잡 동시 트리거.
    # stock: 회복(normal 복귀) 시 auto-close.
    # expiry: 운영자가 만료 임박/지난 expiry_date 를 잘못 입력한 경우 즉시 발견.
    from app.core.alert_jobs import check_expiry_alerts, check_stock_alerts
    asyncio.create_task(check_stock_alerts(request.app))
    asyncio.create_task(check_expiry_alerts(request.app))
    return SuccessResponse(data=data)
