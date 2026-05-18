"""v1 라우터 집계.

device_control_api의 AnalysisServerReal이 /analyze/overview, /analyze/retry 로 호출하므로
버전 prefix 없이 루트에 마운트한다.
"""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.analyze import router as analyze_router

router = APIRouter()
router.include_router(analyze_router)
