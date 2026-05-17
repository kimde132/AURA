"""POST /analyze/overview, POST /analyze/retry 엔드포인트."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models.analysis import AnalysisResponse
from app.services import analyze_service

router = APIRouter(prefix="/analyze", tags=["analyze"])


@router.post("/overview", response_model=AnalysisResponse)
async def post_analyze_overview(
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
) -> AnalysisResponse:
    image_data = await image.read()
    if not image_data:
        raise HTTPException(status_code=400, detail="이미지 데이터가 비어있습니다.")
    return analyze_service.analyze_overview(
        image_data=image_data,
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
    )


@router.post("/retry", response_model=AnalysisResponse)
async def post_analyze_retry(
    image: UploadFile = File(...),
    scan_id: int = Form(...),
    section_id: int = Form(...),
    target_item_id: int = Form(...),
    retry_count: int = Form(...),
    frame_id: int = Form(0),
    zone_id: str = Form(""),
    x_mm: Optional[float] = Form(None),
    y_mm: Optional[float] = Form(None),
    z_mm: Optional[float] = Form(None),
    camera_id: Optional[str] = Form(None),
    calibration_id: Optional[str] = Form(None),
    overview_x_mm: Optional[float] = Form(None),
    overview_y_mm: Optional[float] = Form(None),
    overview_z_mm: Optional[float] = Form(None),
) -> AnalysisResponse:
    image_data = await image.read()
    if not image_data:
        raise HTTPException(status_code=400, detail="이미지 데이터가 비어있습니다.")
    return analyze_service.analyze_retry(
        image_data=image_data,
        scan_id=scan_id,
        section_id=section_id,
        retry_count=retry_count,
        frame_id=frame_id,
        target_item_id=target_item_id,
    )
