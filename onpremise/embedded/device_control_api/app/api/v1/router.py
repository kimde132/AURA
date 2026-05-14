"""v1 통합 라우터."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import internal, motion, plotter, sections

router = APIRouter()
router.include_router(motion.router)
router.include_router(plotter.router)
router.include_router(internal.router)
router.include_router(sections.router)
