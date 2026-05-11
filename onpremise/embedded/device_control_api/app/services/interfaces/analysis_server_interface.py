"""기업 분석 서버 호출 인터페이스 (이미지 → 슬롯 분석 결과)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AnalysisServerInterface(ABC):
    @abstractmethod
    async def analyze(self, image: bytes, section_id: str) -> dict[str, Any]:
        """JPEG 이미지를 분석 서버에 보내고 결과 페이로드 반환.

        반환 형식 (분석 서버 측 합의 후 확정):
          {
            "slot_results": [...],      # SlotResult 배열
            "slot_depth":   [...],      # SlotDepth 배열
            "next_action":  str | None, # 추가 이동 방향 (None 이면 종료)
            "next_action_mm": int | None,
          }
        """
        ...
