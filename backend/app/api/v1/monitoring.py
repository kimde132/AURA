"""AI 모니터링 API. ai_monitor 역할 전용."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.deps import get_mongo_db, require_roles
from app.models.common import SuccessResponse
from app.models.monitoring import (
    DeviceStatusResponse,
    MetricsResponse,
    MotionLogsResponse,
    OcrAccuracyResponse,
    ScanLogsResponse,
    SystemLogsResponse,
)
from app.repositories.monitoring_repo import MonitoringRepository
from app.services.monitoring_service import MonitoringService

router = APIRouter()

_authz = require_roles("ai_monitor", "super_admin")


def _service(db: AsyncIOMotorDatabase) -> MonitoringService:
    return MonitoringService(MonitoringRepository(db))


@router.get("/scan-logs", response_model=SuccessResponse[ScanLogsResponse])
async def get_scan_logs(
    failure_reason: str | None = None,
    zone_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(_authz),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    data = await _service(db).get_scan_logs(
        site_id=user["site_id"], failure_reason=failure_reason, zone_id=zone_id,
        start_date=start_date, end_date=end_date, page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.get("/ocr-accuracy", response_model=SuccessResponse[OcrAccuracyResponse])
async def get_ocr_accuracy(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    period: Literal["hourly", "daily"] = "daily",
    user: dict = Depends(_authz),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    data = await _service(db).get_ocr_accuracy(
        site_id=user["site_id"], start_date=start_date, end_date=end_date,
    )
    return SuccessResponse(data=data)


@router.get("/motion-logs", response_model=SuccessResponse[MotionLogsResponse])
async def get_motion_logs(
    log_type: Literal["false_positive", "false_negative", "low_confidence"] | None = None,
    zone_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(_authz),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    data = await _service(db).get_motion_logs(
        site_id=user["site_id"], log_type=log_type, zone_id=zone_id,
        start_date=start_date, end_date=end_date, page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.get("/metrics", response_model=SuccessResponse[MetricsResponse])
async def get_metrics(
    metric_type: Literal["fps", "latency", "detection_accuracy", "barcode_accuracy", "gpu_usage"] = Query(...),
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    component: str | None = None,
    period: Literal["minutely", "hourly", "daily"] = "hourly",
    user: dict = Depends(_authz),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    data = await _service(db).get_metrics(
        site_id=user["site_id"], metric_type=metric_type,
        start_date=start_date, end_date=end_date, component=component,
    )
    return SuccessResponse(data=data)


@router.get("/device-status", response_model=SuccessResponse[DeviceStatusResponse])
async def get_device_status(
    user: dict = Depends(_authz),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    data = await _service(db).get_device_status(site_id=user["site_id"])
    return SuccessResponse(data=data)


@router.get("/system-logs", response_model=SuccessResponse[SystemLogsResponse])
async def get_system_logs(
    category: Literal["ai_inference", "system_hardware"] | None = None,
    keyword: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(_authz),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db),
):
    data = await _service(db).get_system_logs(
        site_id=user["site_id"], category=category, keyword=keyword,
        start_date=start_date, end_date=end_date, page=page, limit=limit,
    )
    return SuccessResponse(data=data)
