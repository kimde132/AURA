"""내부 수신 API.

Device Control API / AI 서버 전용. 외부 클라이언트 접근 금지.
현재는 네트워크 단계 신뢰만 가정 (별도 인증 미구현 — 추후 API key/mTLS 도입 필요).
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone as dt_tz
from typing import Any, Optional

import asyncio

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_mongo_db, get_mysql_session
from app.core.socketio import sio
from app.models.common import SuccessResponse
from app.models.internal import (
    AiSettingsSectionMapping,
    AiSettingsSyncResponse,
    InternalSectionResponse,
    ScanImageUploadResponse,
    ScanItemUpdateResponse,
    ScanResultRequest,
    ScanResultResponse,
    ScanStateResponse,
)
from app.repositories.alerts_repo import AlertsRepository
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.scan_repo import ScanRepository
from app.services.internal_service import InternalService
from app.services.s3_service import get_s3_service

log = logging.getLogger(__name__)
router = APIRouter()


class _CalibrationResolution(BaseModel):
    width: int
    height: int


class _CalibrationData(BaseModel):
    plotters: list[dict[str, Any]]
    sections: list[dict[str, Any]]
    camera_resolution: _CalibrationResolution


class AiSettingsSyncRequest(BaseModel):
    site_id: str
    camera_id: str
    calibration: _CalibrationData


def _service(db: AsyncIOMotorDatabase, session: AsyncSession) -> InternalService:
    return InternalService(
        inventory_repo=InventoryRepository(db, session),
        scan_repo=ScanRepository(db),
        alerts_repo=AlertsRepository(db),
    )


@router.post(
    "/scan/result",
    response_model=SuccessResponse[ScanResultResponse],
    status_code=status.HTTP_201_CREATED,
)
async def post_scan_result(
    request: Request,
    payload: ScanResultRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).process_scan_result(payload.model_dump())
    # scan result는 stock(qty)과 expiry(new batch)를 동시에 바꾸는 입력이므로
    # 두 알림 평가를 모두 fire-and-forget. 누락 시 batch가 critical expiry로
    # 들어와도 daily cron 돌기 전까지 expiry_critical 이 안 뜨는 버그가 됨.
    # 운영에선 cron이 fallback.
    from app.core.alert_jobs import check_stock_alerts, check_expiry_alerts
    asyncio.create_task(check_stock_alerts(request.app))
    asyncio.create_task(check_expiry_alerts(request.app))
    return SuccessResponse(data=data)


@router.post(
    "/scan/item-update",
    response_model=SuccessResponse[ScanItemUpdateResponse],
)
async def post_scan_item_update(
    payload: dict[str, Any],
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(db, session).update_scan_item(payload)
    return SuccessResponse(data=data)


@router.post(
    "/scan/{scan_id}/image",
    response_model=SuccessResponse[ScanImageUploadResponse],
    status_code=status.HTTP_201_CREATED,
)
async def upload_scan_image(
    scan_id: int,
    site_id: str = Form(...),
    file: UploadFile = File(...),
    section_id: str | None = Form(None),
    frame_id: int | None = Form(None),
    captured_at: datetime | None = Form(None),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    """DCA가 스캔 촬영 직후 fire-and-forget으로 업로드하는 엔드포인트.

    section_id/frame_id 전송 시 S3 key:
      scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uuid}.{ext}
    미전송 시 하위 호환 key:
      scan-images/{scan_id}/{uuid}.{ext}

    image_assets.s3_url에는 S3 key(경로)를 저장한다.
    section_id는 SSS와 동일하게 string으로 수신 (plan §2-4).
    plan: docs/plan/scan_image_upload_dca.md
    """
    file_bytes = await file.read()
    ext = (file.filename or "image.jpg").rsplit(".", 1)[-1].lower() or "jpg"
    uid = uuid.uuid4().hex
    if section_id is not None and frame_id is not None:
        key = f"scan-images/{scan_id}/section{section_id}/frame{frame_id}_{uid}.{ext}"
    else:
        key = f"scan-images/{scan_id}/{uid}.{ext}"

    s3 = get_s3_service()
    await s3.upload_image(file_bytes, key, content_type=file.content_type or "image/jpeg")

    file_size_kb = len(file_bytes) // 1024 or None
    repo = InventoryRepository(db, session)
    await repo.insert_image_asset(
        site_id=site_id,
        asset_type="scan",
        reference_id=str(scan_id),
        s3_key=key,
        file_size_kb=file_size_kb,
        captured_at=captured_at,
    )
    return SuccessResponse(data=ScanImageUploadResponse(scan_id=scan_id, s3_key=key))


# ---------- DCA 전용 Section 조회 / CRUD (ADR-047 + ADR-015 정규화) ----------
#
# sections 정규화 이후:
#   - sections: zone 단위 마스터 (section_no/plotter_id 컬럼 없음)
#   - plotter_sections: plotter별 section_no + priority
#
# 응답 시그니처는 그대로 유지 (DCA SectionResponse 호환). section_no/plotter_id는
# plotter_sections와 JOIN 결과로 채운다.

_S_COLS = (
    "s.section_id, s.section_name, s.section_code, s.zone_id,"
    " s.x_mm, s.y_mm, s.z_mm, s.camera_id, s.last_scanned_at, s.is_active,"
    " s.created_at, s.updated_at"
)
# audit F1-1: internal API는 DCA 전용 — plotter 매핑이 있는 section만 노출.
# zone-only section은 admin endpoint(/admin/sections)로 관리하고 DCA에는 노출하지 않는다.
# LEFT → INNER JOIN으로 변경하여 DCA SectionResponse.section_no: int 호환 보장.
_SEC_SELECT = (
    f"{_S_COLS}, ps.section_no, ps.plotter_id, ps.priority"
    " FROM sections s"
    " JOIN plotter_sections ps ON ps.section_id = s.section_id"
)

_PLOTTER_FIELDS = {"section_no", "plotter_id", "priority"}


def _sec_row(row: Any) -> dict:
    return {
        "section_id": row["section_id"],
        "section_name": row["section_name"],
        "section_no": row["section_no"],
        "zone_id": row["zone_id"],
        "plotter_id": row["plotter_id"],
        "x_mm": float(row["x_mm"]) if row["x_mm"] is not None else None,
        "y_mm": float(row["y_mm"]) if row["y_mm"] is not None else None,
        "z_mm": float(row["z_mm"]) if row["z_mm"] is not None else None,
        "camera_id": row["camera_id"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


async def _fetch_section(session: AsyncSession, section_id: int) -> Optional[dict]:
    row = (await session.execute(
        text(
            f"SELECT {_SEC_SELECT}"
            " WHERE s.section_id = :id"
            " ORDER BY ps.priority ASC LIMIT 1"
        ),
        {"id": section_id},
    )).mappings().first()
    return _sec_row(row) if row else None


@router.get("/sections/by-no", response_model=InternalSectionResponse)
async def get_section_by_no(
    section_no: int,
    plotter_id: str,
    session: AsyncSession = Depends(get_mysql_session),
):
    row = (await session.execute(
        text(
            f"SELECT {_SEC_SELECT}"
            " WHERE ps.section_no = :no AND ps.plotter_id = :pid"
        ),
        {"no": section_no, "pid": plotter_id},
    )).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail=f"section_no={section_no} plotter_id={plotter_id} not found")
    return _sec_row(row)


@router.get("/sections/by-mapping", response_model=InternalSectionResponse)
async def get_section_by_mapping(
    camera_id: str,
    plotter_id: str,
    session: AsyncSession = Depends(get_mysql_session),
):
    row = (await session.execute(
        text(
            f"SELECT {_S_COLS}, ps.section_no, ps.plotter_id, ps.priority"
            " FROM sections s"
            " JOIN camera_roi_mappings crm ON crm.section_id = s.section_id"
            " JOIN plotter_sections ps ON ps.section_id = s.section_id AND ps.plotter_id = :pid"
            " WHERE crm.camera_id = :cam AND crm.plotter_id = :pid"
            " LIMIT 1"
        ),
        {"cam": camera_id, "pid": plotter_id},
    )).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail=f"mapping not found camera_id={camera_id} plotter_id={plotter_id}")
    return _sec_row(row)


@router.get("/sections/{section_id}", response_model=InternalSectionResponse)
async def get_section_by_id(
    section_id: int,
    session: AsyncSession = Depends(get_mysql_session),
):
    row = await _fetch_section(session, section_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"section_id={section_id} not found")
    return row


@router.get("/sections", response_model=list[InternalSectionResponse])
async def list_sections(
    zone_id: str | None = None,
    session: AsyncSession = Depends(get_mysql_session),
):
    # LEFT JOIN으로 sections + plotter_sections. 다중 plotter 매핑 시 section 중복 가능
    # (운영 단일 plotter 환경에서는 1:1).
    if zone_id:
        rows = (await session.execute(
            text(
                f"SELECT {_SEC_SELECT}"
                " WHERE s.zone_id = :zid"
                " ORDER BY ps.section_no, s.section_id"
            ),
            {"zid": zone_id},
        )).mappings().all()
    else:
        rows = (await session.execute(
            text(
                f"SELECT {_SEC_SELECT}"
                " ORDER BY s.zone_id, ps.section_no, s.section_id"
            ),
        )).mappings().all()
    return [_sec_row(r) for r in rows]


@router.post(
    "/sections",
    response_model=InternalSectionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_section(
    payload: dict,
    session: AsyncSession = Depends(get_mysql_session),
):
    # 1. sections 마스터 INSERT
    await session.execute(
        text(
            "INSERT INTO sections (section_name, section_code, zone_id, x_mm, y_mm, z_mm, camera_id)"
            " VALUES (:section_name, :section_code, :zone_id, :x_mm, :y_mm, :z_mm, :camera_id)"
        ),
        {
            "section_name": payload["section_name"],
            "section_code": payload.get("section_code") or f"S-{payload['section_no']}",
            "zone_id": payload["zone_id"],
            "x_mm": payload.get("x_mm"),
            "y_mm": payload.get("y_mm"),
            "z_mm": payload.get("z_mm"),
            "camera_id": payload.get("camera_id"),
        },
    )
    new_id = (await session.execute(text("SELECT LAST_INSERT_ID() AS id"))).mappings().first()["id"]

    # 2. plotter_id + section_no가 있으면 plotter_sections INSERT
    if payload.get("plotter_id") and payload.get("section_no") is not None:
        await session.execute(
            text(
                "INSERT INTO plotter_sections (plotter_id, section_id, section_no, priority)"
                " VALUES (:pid, :sid, :sno, :pri)"
            ),
            {
                "pid": payload["plotter_id"],
                "sid": new_id,
                "sno": payload["section_no"],
                "pri": payload.get("priority", 1),
            },
        )
    await session.commit()
    return await _fetch_section(session, new_id)


@router.put("/sections/{section_id}", response_model=InternalSectionResponse)
async def update_section(
    section_id: int,
    payload: dict,
    session: AsyncSession = Depends(get_mysql_session),
):
    if not payload:
        row = await _fetch_section(session, section_id)
        if row is None:
            raise HTTPException(status_code=404, detail=f"section_id={section_id} not found")
        return row

    # sections 컬럼 / plotter_sections 컬럼 분리
    section_update = {k: v for k, v in payload.items() if k not in _PLOTTER_FIELDS}
    plotter_update = {k: v for k, v in payload.items() if k in _PLOTTER_FIELDS}

    # sections UPDATE
    if section_update:
        set_clause = ", ".join(f"{k} = :{k}" for k in section_update)
        params = {**section_update, "_id": section_id}
        result = await session.execute(
            text(f"UPDATE sections SET {set_clause} WHERE section_id = :_id"),
            params,
        )
        if result.rowcount == 0:
            # 존재 확인 — section_update가 변동 없으면 rowcount 0이지만 row 자체는 있을 수 있음
            exists = (await session.execute(
                text("SELECT 1 FROM sections WHERE section_id = :id"),
                {"id": section_id},
            )).first()
            if not exists:
                raise HTTPException(status_code=404, detail=f"section_id={section_id} not found")

    # plotter_sections UPSERT (plotter_id + section_no가 있으면)
    if plotter_update.get("plotter_id") and plotter_update.get("section_no") is not None:
        await session.execute(
            text(
                "INSERT INTO plotter_sections (plotter_id, section_id, section_no, priority)"
                " VALUES (:pid, :sid, :sno, :pri)"
                " ON DUPLICATE KEY UPDATE section_no = VALUES(section_no),"
                " priority = VALUES(priority)"
            ),
            {
                "pid": plotter_update["plotter_id"],
                "sid": section_id,
                "sno": plotter_update["section_no"],
                "pri": plotter_update.get("priority", 1),
            },
        )

    await session.commit()
    row = await _fetch_section(session, section_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"section_id={section_id} not found")
    return row


@router.delete("/sections/{section_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_section(
    section_id: int,
    session: AsyncSession = Depends(get_mysql_session),
):
    # plotter_sections FK 제약 때문에 먼저 삭제
    await session.execute(
        text("DELETE FROM plotter_sections WHERE section_id = :id"),
        {"id": section_id},
    )
    result = await session.execute(
        text("DELETE FROM sections WHERE section_id = :id"),
        {"id": section_id},
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"section_id={section_id} not found")
    await session.commit()


# ---------- DCA → BE 스캔 진행 상태 push (ADR-039) ----------


class ScanStateRequest(BaseModel):
    scan_id: int
    section_id: int
    status: str  # accepted | moving | scanning | analyzing | finished | error
    plotter_id: Optional[str] = None
    zone_id: Optional[str] = None
    trigger_source: Optional[str] = None  # manual | access
    current_action: Optional[str] = None
    error_message: Optional[str] = None
    ts: Optional[datetime] = None


@router.post("/scan/state", response_model=SuccessResponse[ScanStateResponse])
async def post_scan_state(
    payload: ScanStateRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    """DCA가 단계별로 push하는 scan 진행 상태 수신.

    - scan_sessions doc의 status_history[]에 push + 최신 status 갱신
    - Socket.io scan_state 이벤트 emit (사이트별 room 분기는 추후 도입)
    """
    log.info(
        "[scan_state] scan_id=%s status=%s section=%s action=%s",
        payload.scan_id, payload.status, payload.section_id,
        payload.current_action or "-",
    )
    now = payload.ts or datetime.now(dt_tz.utc)
    entry = {
        "status": payload.status,
        "ts": now,
    }
    if payload.current_action:
        entry["current_action"] = payload.current_action
    if payload.error_message:
        entry["error_message"] = payload.error_message

    session_fields: dict[str, Any] = {
        "status": payload.status,
        "section_id": payload.section_id,
        "updated_at": now,
    }
    if payload.plotter_id:
        session_fields["plotter_id"] = payload.plotter_id
    if payload.zone_id:
        session_fields["zone_id"] = payload.zone_id
    if payload.trigger_source:
        session_fields["trigger_source"] = payload.trigger_source

    repo = ScanRepository(db)
    await repo.push_scan_state(payload.scan_id, entry, session_fields)

    emit_payload = {
        "scan_id": payload.scan_id,
        "section_id": payload.section_id,
        "plotter_id": payload.plotter_id,
        "zone_id": payload.zone_id,
        "status": payload.status,
        "trigger_source": payload.trigger_source,
        "current_action": payload.current_action,
        "error_message": payload.error_message,
        "ts": now.isoformat(),
    }
    try:
        await sio.emit("scan_state", emit_payload)
    except Exception:
        log.exception("scan_state Socket.io emit 실패 scan_id=%s", payload.scan_id)

    return SuccessResponse(
        data=ScanStateResponse(scan_id=payload.scan_id, status=payload.status)
    )


@router.post(
    "/ai/settings-sync",
    response_model=SuccessResponse[AiSettingsSyncResponse],
)
async def post_ai_settings_sync(
    payload: AiSettingsSyncRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    """AI 서버 calibration push + 설정 응답 (ADR-034 B안).

    AI 서버가 calibration.json을 body에 포함하여 호출.
    MongoDB calibrations 컬렉션에 upsert 후 timezone/section_mappings 반환.
    """
    await db["calibrations"].update_one(
        {"site_id": payload.site_id, "camera_id": payload.camera_id},
        {
            "$set": {
                "site_id": payload.site_id,
                "camera_id": payload.camera_id,
                "plotters": payload.calibration.plotters,
                "sections": payload.calibration.sections,
                "camera_resolution": payload.calibration.camera_resolution.model_dump(),
                "updated_at": datetime.now(dt_tz.utc),
            }
        },
        upsert=True,
    )

    site_row = (
        await session.execute(
            text("SELECT timezone FROM sites WHERE site_id = :site_id"),
            {"site_id": payload.site_id},
        )
    ).mappings().first()
    timezone_str = site_row["timezone"] if site_row else "Asia/Seoul"

    # plotter_sections JOIN으로 section_no 가져옴 (ADR-015 정규화 후)
    section_rows = (
        await session.execute(
            text(
                "SELECT s.section_id, s.section_code, ps.section_no"
                " FROM sections s"
                " LEFT JOIN plotter_sections ps ON ps.section_id = s.section_id"
                " WHERE s.is_active = TRUE"
            )
        )
    ).mappings().all()

    return SuccessResponse(
        data=AiSettingsSyncResponse(
            timezone=timezone_str,
            delay_sec=5,
            section_mappings=[
                AiSettingsSectionMapping(
                    section_code=r["section_code"],
                    section_id=int(r["section_id"]),
                    section_no=r["section_no"],
                )
                for r in section_rows
            ],
        )
    )
