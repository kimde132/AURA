"""v1 통합 라우터."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import motion, plotter

router = APIRouter()
router.include_router(motion.router)
router.include_router(plotter.router)
