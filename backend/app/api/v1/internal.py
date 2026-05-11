"""내부 수신 API.

Device Control API 전용. 외부 클라이언트 접근 금지.
현재는 네트워크 단계 신뢰만 가정 (별도 인증 미구현 — 추후 API key/mTLS 도입 필요).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_mongo_db, get_mysql_session
from app.models.common import SuccessResponse
from app.models.internal import ScanResultRequest
from app.repositories.alerts_repo import AlertsRepository
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.scan_repo import ScanRepository
from app.services.internal_service import InternalService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> InternalService:
    return InternalService(
        inventory_repo=InventoryRepository(db, session),
        scan_repo=ScanRepository(db),
        alerts_repo=AlertsRepository(db),
    )


@router.post(
    "/scan/result",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
)
async def post_scan_result(
    payload: ScanResultRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).process_scan_result(payload.model_dump())
    return SuccessResponse(data=data)


@router.post("/scan/item-update", response_model=SuccessResponse)
async def post_scan_item_update(
    payload: dict[str, Any],
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).update_scan_item(payload)
    return SuccessResponse(data=data)
