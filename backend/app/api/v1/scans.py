"""POST /scans — 운영자 수동 스캔 트리거 (ADR-039).

흐름:
  1. JWT 검증 + role 권한 확인 (super_admin / ops_manager / field_manager)
  2. field_manager 인 경우 section.zone_id가 JWT zone_id와 일치하는지 검증
  3. scan_id 생성 (BE 책임 — ms timestamp)
  4. DCA POST /scan-queue 호출 (scan_id 외부 주입, trigger_source="manual")
  5. accepted Socket.io emit + scan_sessions doc 적재
  6. {scan_id, section_id, status:"accepted"} 응답

자동 흐름(AI 서버 → DCA 직접)은 본 라우터를 거치지 않는다.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone as dt_tz
from typing import Any, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user, get_mongo_db, get_mysql_session
from app.core.socketio import sio
from app.models.common import SuccessResponse
from app.repositories.scan_repo import ScanRepository

log = logging.getLogger(__name__)

router = APIRouter(prefix="/scans", tags=["scans"])

_MANUAL_TRIGGER_ROLES = frozenset({"super_admin", "ops_manager", "field_manager"})


class ManualScanRequest(BaseModel):
    section_id: int


class ManualScanResponseData(BaseModel):
    scan_id: int
    section_id: int
    status: str  # "accepted"


async def _resolve_section(
    section_id: int, session: AsyncSession
) -> dict[str, Any]:
    # plotter_id는 plotter_sections JOIN으로 (sections 정규화 ADR-015 후)
    row = (
        await session.execute(
            text(
                "SELECT s.section_id, s.zone_id, ps.plotter_id"
                " FROM sections s"
                " LEFT JOIN plotter_sections ps ON ps.section_id = s.section_id"
                " WHERE s.section_id = :id"
                " ORDER BY ps.priority ASC LIMIT 1"
            ),
            {"id": section_id},
        )
    ).mappings().first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"section_id={section_id} not found",
        )
    return dict(row)


def _enforce_permission(user: dict, section: dict[str, Any]) -> None:
    role = user.get("role")
    if role not in _MANUAL_TRIGGER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="수동 스캔 트리거 권한이 없습니다.",
        )
    # field_manager: JWT zone_id가 대상 section의 zone_id와 일치해야 한다.
    # super_admin / ops_manager: zone 제한 없음.
    if role == "field_manager":
        user_zone = user.get("zone_id")
        if user_zone and user_zone != section.get("zone_id"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="해당 zone에 대한 권한이 없습니다.",
            )


async def _call_dca_scan_queue(payload: dict[str, Any]) -> None:
    url = f"{settings.DCA_URL.rstrip('/')}/scan-queue"
    async with httpx.AsyncClient(timeout=settings.DCA_TIMEOUT) as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            log.info(
                "DCA /scan-queue 호출 완료 scan_id=%s status=%s",
                payload.get("scan_id"), resp.status_code,
            )
        except httpx.TimeoutException as exc:
            log.error("DCA /scan-queue timeout: %s", url)
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="DCA 응답 timeout",
            ) from exc
        except httpx.HTTPError as exc:
            log.exception("DCA /scan-queue 호출 실패")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"DCA 호출 실패: {exc}",
            ) from exc


@router.post(
    "",
    response_model=SuccessResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def post_manual_scan(
    payload: ManualScanRequest,
    user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    section = await _resolve_section(payload.section_id, session)
    _enforce_permission(user, section)

    scan_id = int(time.time() * 1000)
    plotter_id: Optional[str] = section.get("plotter_id")
    zone_id: Optional[str] = section.get("zone_id")

    if not plotter_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"section_id={payload.section_id}에 plotter_id가 매핑되지 않았습니다.",
        )

    now = datetime.now(dt_tz.utc)

    # scan_sessions doc 선적재 (DCA push 도착 전이라도 트래킹 가능)
    repo = ScanRepository(db)
    await repo.push_scan_state(
        scan_id,
        entry={"status": "accepted", "ts": now, "source": "be_manual"},
        session_fields={
            "status": "accepted",
            "section_id": payload.section_id,
            "zone_id": zone_id,
            "plotter_id": plotter_id,
            "trigger_source": "manual",
            "created_at": now,
            "updated_at": now,
        },
    )

    # Socket.io accepted emit — DCA가 같은 status를 다시 보내도 멱등 처리됨
    try:
        await sio.emit(
            "scan_state",
            {
                "scan_id": scan_id,
                "section_id": payload.section_id,
                "plotter_id": plotter_id,
                "zone_id": zone_id,
                "status": "accepted",
                "trigger_source": "manual",
                "ts": now.isoformat(),
            },
        )
    except Exception:
        log.exception("scan_state(accepted) emit 실패 scan_id=%s", scan_id)

    await _call_dca_scan_queue({
        "scan_id": scan_id,
        "sections": [payload.section_id],
        "plotter_id": plotter_id,
        "zone_id": zone_id or "",
        "trigger_source": "manual",
    })

    return SuccessResponse(
        data=ManualScanResponseData(
            scan_id=scan_id,
            section_id=payload.section_id,
            status="accepted",
        ).model_dump()
    )
