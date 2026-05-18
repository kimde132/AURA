"""v1 통합 라우터."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import analyze, debug, internal, mock_control, motion, plotter, scan_queue, sections

router = APIRouter()
router.include_router(plotter.router)           # tag="plotter"
router.include_router(analyze.router)           # tag="analyze"
router.include_router(motion.router)            # tag="scan"
router.include_router(scan_queue.router)        # tag="scan"
router.include_router(debug.router)             # tag="debug"
router.include_router(sections.router)          # tag="sections"
router.include_router(internal.router)          # tag="internal"
router.include_router(mock_control.router)      # tag="debug"
