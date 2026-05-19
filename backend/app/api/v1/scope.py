"""스코프(zone 리스트 + worst stock_status) API."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_mongo_db, get_mysql_session
from app.models.common import SuccessResponse
from app.models.scope import ZoneScopeResponse
from app.repositories.scope_repo import ScopeRepository
from app.services.scope_service import ScopeService

router = APIRouter()


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> ScopeService:
    return ScopeService(ScopeRepository(db, session))


@router.get("/zones", response_model=SuccessResponse[ZoneScopeResponse])
async def get_zones(
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).get_zones(site_id=user["site_id"])
    return SuccessResponse(data=data)
