"""내부 수신 API.

Device Control API 전용. 외부 클라이언트 접근 금지.
현재는 네트워크 단계 신뢰만 가정 (별도 인증 미구현 — 추후 API key/mTLS 도입 필요).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.alert_jobs import check_expiry_alerts, check_stock_alerts
from app.core.deps import get_mongo_db, get_mysql_session
from app.models.common import SuccessResponse
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.scan_repo import ScanRepository
from app.services.internal_service import InternalService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> InternalService:
    return InternalService(
        inventory_repo=InventoryRepository(db, session),
        scan_repo=ScanRepository(db),
    )


@router.post(
    "/scan/result",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
)
async def post_scan_result(
    payload: dict[str, Any],
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).process_scan_result(payload)
    return SuccessResponse(data=data)


@router.post("/scan/item-update", response_model=SuccessResponse)
async def post_scan_item_update(
    payload: dict[str, Any],
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).update_scan_item(payload)
    return SuccessResponse(data=data)


# ===== 개발용 수동 트리거 (배포 전 제거) =====


@router.post("/trigger/expiry-check", response_model=SuccessResponse)
async def trigger_expiry_check(request: Request):
    """개발용 유통기한 체크 수동 트리거. 배포 전 제거."""
    await check_expiry_alerts(request.app)
    return SuccessResponse(data={"status": "ok"})


@router.post("/trigger/stock-check", response_model=SuccessResponse)
async def trigger_stock_check(request: Request):
    """개발용 재고 체크 수동 트리거. 배포 전 제거."""
    await check_stock_alerts(request.app)
    return SuccessResponse(data={"status": "ok"})
