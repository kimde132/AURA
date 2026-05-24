"""POST /events/access — 현장 장비(고정 카메라 등)의 Zone 접근 이벤트 수신.

인증 불필요 (Device-to-Backend 내부 통신, 네트워크 신뢰 가정).
TODO: 향후 API Key 방식 인증 도입 예정.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_mongo_db, get_mysql_session
from app.core.socketio import sio
from app.models.events import ZoneAccessEventRequest, ZoneAccessEventResponse
from app.repositories.events_repo import EventsRepository
from app.services.events_service import EventsService

log = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


@router.post(
    "/access",
    response_model=ZoneAccessEventResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ZoneAccessEventResponse},
        500: {"model": ZoneAccessEventResponse},
    },
)
async def post_zone_access_event(
    payload: ZoneAccessEventRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
) -> ZoneAccessEventResponse | JSONResponse:
    try:
        log.info(
            "[zone_access] %s plotter=%s camera=%s",
            payload.event_type, payload.plotter_id or "(none)", payload.camera_id,
        )
        service = EventsService(EventsRepository(db, session))
        result = await service.handle_access_event(payload.model_dump())

        await sio.emit(
            "zone_access",
            {
                "event_type": payload.event_type,
                "zone_id": result["zone_id"],
                "section_id": result["section_id"],
                "plotter_id": payload.plotter_id,
                "timestamp": payload.timestamp.isoformat(),
            },
            room=f"site_{result['site_id']}",
        )

        return ZoneAccessEventResponse(success=True, message="event received")

    except ValueError as exc:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"success": False, "message": str(exc)},
        )
    except HTTPException:
        raise
    except Exception:
        log.exception("zone access event 처리 실패")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "message": "server error"},
        )
