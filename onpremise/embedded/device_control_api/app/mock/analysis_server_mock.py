"""Mock 기업 분석 서버 — next_action=None 으로 1회 스캔에 종료."""
from __future__ import annotations

import logging
from typing import Any

from app.services.interfaces.analysis_server_interface import AnalysisServerInterface

log = logging.getLogger(__name__)


class AnalysisServerMock(AnalysisServerInterface):
    async def analyze(self, image: bytes, section_id: str) -> dict[str, Any]:
        log.info(
            "[mock] analysis_server analyze section=%s image_bytes=%d",
            section_id, len(image),
        )
        return {
            "slot_results": [],
            "slot_depth": [],
            "next_action": None,
            "next_action_mm": None,
        }
