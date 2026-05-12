"""기업 분석 서버 호출 인터페이스 (이미지 → 감지 결과)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.analysis import AnalysisResponse


class AnalysisServerInterface(ABC):
    @abstractmethod
    async def analyze_overview(
        self,
        scan_id: str,
        section_id: str,
        frame_id: int,
        image_data: bytes,
    ) -> AnalysisResponse:
        """Overview 촬영 이미지 분석.

        반환: AnalysisResponse (mode="overview")
        next_action: SECTION_FINISH | RETRY | NEXT_AREA | MOVE_*
        """
        ...

    @abstractmethod
    async def analyze_retry(
        self,
        scan_id: str,
        section_id: str,
        target_item_id: int,
        retry_count: int,
        image_data: bytes,
    ) -> AnalysisResponse:
        """특정 item_id 재촬영 분석.

        반환: AnalysisResponse (mode="retry")
        read_success / item 필드 중심
        """
        ...
