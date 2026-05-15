"""기업 분석 서버 forward 엔드포인트 (ADR-029).

POST /analyze/overview — 기업이 보낸 이미지 + 컨텍스트를 SSS에 forward.
                         SECTION_FINISH 시 scan_items 집계 → POST /internal/scan/result.
POST /analyze/retry   — 동일 구조. 기업 주도 retry 처리.

요청: multipart/form-data (image 파일 + 메타 Form 필드)
응답: SSS 응답 JSON 그대로 반환.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, Request, UploadFile

from app.core.deps import get_motion_service

router = APIRouter(prefix="/analyze", tags=["analyze"])


@router.post("/overview")
async def post_analyze_overview(
    request: Request,
    image: UploadFile = File(...),
    scan_id: int = Form(...),
    section_id: int = Form(...),
    frame_id: int = Form(0),
    zone_id: str = Form(""),
    x_mm: Optional[float] = Form(None),
    y_mm: Optional[float] = Form(None),
    z_mm: Optional[float] = Form(None),
    camera_id: Optional[str] = Form(None),
    calibration_id: Optional[str] = Form(None),
) -> dict:
    image_data = await image.read()
    motion_svc = get_motion_service(request)
    response = await motion_svc.execute_analyze_overview(
        image_data=image_data,
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        zone_id=zone_id,
        x_mm=x_mm,
        y_mm=y_mm,
        z_mm=z_mm,
        camera_id=camera_id,
        calibration_id=calibration_id,
    )
    return response.model_dump()


@router.post("/retry")
async def post_analyze_retry(
    request: Request,
    image: UploadFile = File(...),
    scan_id: int = Form(...),
    section_id: int = Form(...),
    target_item_id: int = Form(...),
    retry_count: int = Form(...),
    zone_id: str = Form(""),
    x_mm: Optional[float] = Form(None),
    y_mm: Optional[float] = Form(None),
    z_mm: Optional[float] = Form(None),
    camera_id: Optional[str] = Form(None),
    calibration_id: Optional[str] = Form(None),
    overview_x_mm: Optional[float] = Form(None),
    overview_y_mm: Optional[float] = Form(None),
    overview_z_mm: Optional[float] = Form(None),
) -> dict:
    image_data = await image.read()
    motion_svc = get_motion_service(request)
    response = await motion_svc.execute_analyze_retry(
        image_data=image_data,
        scan_id=scan_id,
        section_id=section_id,
        target_item_id=target_item_id,
        retry_count=retry_count,
        zone_id=zone_id,
        x_mm=x_mm,
        y_mm=y_mm,
        z_mm=z_mm,
        camera_id=camera_id,
        calibration_id=calibration_id,
        overview_x_mm=overview_x_mm,
        overview_y_mm=overview_y_mm,
        overview_z_mm=overview_z_mm,
    )
    return response.model_dump()
