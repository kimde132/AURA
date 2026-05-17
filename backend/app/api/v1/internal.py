"""내부 수신 API.

Device Control API / AI 서버 전용. 외부 클라이언트 접근 금지.
현재는 네트워크 단계 신뢰만 가정 (별도 인증 미구현 — 추후 API key/mTLS 도입 필요).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone as dt_tz
from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_mongo_db, get_mysql_session
from app.models.common import SuccessResponse
from app.models.internal import ScanResultRequest
from app.repositories.alerts_repo import AlertsRepository
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.scan_repo import ScanRepository
from app.services.internal_service import InternalService
from app.services.s3_service import get_s3_service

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


@router.post(
    "/scan/{scan_id}/image",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_scan_image(
    scan_id: int,
    site_id: str = Form(...),
    file: UploadFile = File(...),
    captured_at: datetime | None = Form(None),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
    session: AsyncSession = Depends(get_mysql_session),
):
    """AI 서버가 스캔 완료 후 캡처 이미지를 업로드하는 엔드포인트.

    S3 key: scan-images/{scan_id}/{uuid}.{ext}
    image_assets.s3_url에는 S3 key(경로)를 저장한다.
    """
    file_bytes = await file.read()
    ext = (file.filename or "image.jpg").rsplit(".", 1)[-1].lower() or "jpg"
    key = f"scan-images/{scan_id}/{uuid.uuid4().hex}.{ext}"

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
    return SuccessResponse(data={"scan_id": scan_id, "s3_key": key})


@router.post("/ai/settings-sync", response_model=SuccessResponse)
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

    section_rows = (
        await session.execute(
            text(
                "SELECT section_id, section_code, section_no"
                " FROM sections"
                " WHERE is_active = TRUE"
            )
        )
    ).mappings().all()

    return SuccessResponse(data={
        "timezone": timezone_str,
        "delay_sec": 5,
        "section_mappings": [
            {
                "section_code": r["section_code"],
                "section_id": r["section_id"],
                "section_no": r["section_no"],
            }
            for r in section_rows
        ],
    })
