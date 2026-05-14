"""기업 分析 서버 호출 인터페이스 (이미지 → 감지 결과)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from app.models.analysis import AnalysisResponse


class AnalysisServerInterface(ABC):
    @abstractmethod
    async def analyze_overview(
        self,
        scan_id: str,
        section_id: int,
        frame_id: int,
        image_data: bytes,
        x_mm: Optional[float] = None,
        y_mm: Optional[float] = None,
        z_mm: Optional[float] = None,
        camera_id: Optional[str] = None,
        calibration_id: Optional[str] = None,
    ) -> AnalysisResponse:
        """Overview 촬영 이미지 분석.

        next_action: SECTION_FINISH | RETRY | NEXT_AREA | MOVE_*
        """
        ...

    @abstractmethod
    async def analyze_retry(
        self,
        scan_id: str,
        section_id: int,
        target_item_id: int,
        retry_count: int,
        image_data: bytes,
        x_mm: Optional[float] = None,
        y_mm: Optional[float] = None,
        z_mm: Optional[float] = None,
        camera_id: Optional[str] = None,
        calibration_id: Optional[str] = None,
        overview_x_mm: Optional[float] = None,
        overview_y_mm: Optional[float] = None,
        overview_z_mm: Optional[float] = None,
    ) -> AnalysisResponse:
        """특정 item_id 재촬영 분析.

        overview_z_mm: p_z 신뢰도 낮으므로 항상 None 전달.
        """
        ...
