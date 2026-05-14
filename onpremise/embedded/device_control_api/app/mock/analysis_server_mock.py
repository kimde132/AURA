"""Mock 기업 분석 서버.

analyze_overview: 3회 순환 (MOVE_RIGHT → RETRY → SECTION_FINISH)
analyze_retry:    항상 OCR 성공 응답 반환
"""
from __future__ import annotations

import logging

from app.models.analysis import AnalysisItem, AnalysisResponse
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface

log = logging.getLogger(__name__)

_MOCK_ITEMS = [
    AnalysisItem(
        item_id=1,
        barcode="8801234567890",
        read_success=True,
        read_method="barcode",
        save_status="CONFIRMED",
        column_status="SAFE_COLUMN",
    ),
    AnalysisItem(
        item_id=2,
        barcode=None,
        read_success=False,
        reason="read_failed",
        save_status="CONFIRMED",
        column_status="SAFE_COLUMN",
    ),
    AnalysisItem(
        item_id=3,
        barcode="8809876543210",
        read_success=True,
        read_method="barcode",
        save_status="CONFIRMED",
        column_status="SAFE_COLUMN",
    ),
]


class AnalysisServerMock(AnalysisServerInterface):
    def __init__(self) -> None:
        self._overview_count = 0

    async def analyze_overview(
        self,
        scan_id: str,
        section_id: str,
        frame_id: int,
        image_data: bytes,
    ) -> AnalysisResponse:
        self._overview_count += 1
        cycle = self._overview_count % 3  # 1 → MOVE_RIGHT, 2 → RETRY, 0 → SECTION_FINISH
        log.info(
            "[mock] analyze_overview scan_id=%s frame=%d cycle=%d",
            scan_id, frame_id, cycle,
        )

        if cycle == 1:
            return AnalysisResponse(
                scan_id=self._overview_count,
                mode="overview",
                section_id=section_id,
                frame_id=frame_id,
                next_action="MOVE_RIGHT",
                next_action_mm=200.0,
                items=_MOCK_ITEMS,
                confirmed_items=_MOCK_ITEMS,
                detected_item_count=3,
                read_success_count=2,
                read_fail_count=1,
            )
        elif cycle == 2:
            return AnalysisResponse(
                scan_id=self._overview_count,
                mode="overview",
                section_id=section_id,
                frame_id=frame_id,
                next_action="RETRY",
                retry_target_ids=[2],
                items=_MOCK_ITEMS,
                confirmed_items=_MOCK_ITEMS,
                detected_item_count=3,
                read_success_count=2,
                read_fail_count=1,
            )
        else:  # cycle == 0 → SECTION_FINISH
            return AnalysisResponse(
                scan_id=self._overview_count,
                mode="overview",
                section_id=section_id,
                frame_id=frame_id,
                next_action="SECTION_FINISH",
                items=_MOCK_ITEMS,
                confirmed_items=_MOCK_ITEMS,
                detected_item_count=3,
                read_success_count=3,
                read_fail_count=0,
            )

    async def analyze_retry(
        self,
        scan_id: str,
        section_id: str,
        target_item_id: int,
        retry_count: int,
        image_data: bytes,
    ) -> AnalysisResponse:
        log.info(
            "[mock] analyze_retry scan_id=%s target=%d attempt=%d",
            scan_id, target_item_id, retry_count,
        )
        return AnalysisResponse(
            scan_id=0,
            mode="retry",
            section_id=section_id,
            frame_id=0,
            target_item_id=target_item_id,
            next_action="MOVE_BACK",
            next_action_mm=30.0,
            read_success=True,
            item=AnalysisItem(
                item_id=target_item_id,
                barcode="8805555555555",
                read_success=True,
                read_method="ocr",
            ),
        )
