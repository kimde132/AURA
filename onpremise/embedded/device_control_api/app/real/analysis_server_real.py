"""Section Scan Server (SSS) Real 클라이언트.

Base URL: http://paymentinapp.iptime.org:9000
인증: 없음

analyze_overview → POST {base_url}/analyze/overview  (multipart/form-data)
analyze_retry    → POST {base_url}/analyze/retry     (multipart/form-data)

scan_id: 인터페이스 str 타입 그대로 전달 (SSS 수신 필드에 맞게 str로 전송)
depth 관련 필드: 일절 전송 안 함
image_roi 필드: 제거됨 (sections 테이블에 미도입 확정)
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

from app.models.analysis import AnalysisResponse
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface

log = logging.getLogger(__name__)

_OVERVIEW_PATH = "/analyze/overview"
_RETRY_PATH = "/analyze/retry"
_HTTP_TIMEOUT = 60.0


class AnalysisServerReal(AnalysisServerInterface):
    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def analyze_overview(
        self,
        scan_id: str,
        section_id: str,
        frame_id: int,
        image_data: bytes,
    ) -> AnalysisResponse:
        url = f"{self._base_url}{_OVERVIEW_PATH}"
        data: dict[str, Any] = {
            "scan_id": scan_id,
            "section_id": section_id,
            "frame_id": str(frame_id),
        }
        files = {"image": ("image.jpg", image_data, "image/jpeg")}

        log.info(
            "SSS analyze_overview scan_id=%s section_id=%s frame_id=%d",
            scan_id, section_id, frame_id,
        )
        return await self._post(url, data, files)

    async def analyze_retry(
        self,
        scan_id: str,
        section_id: str,
        target_item_id: int,
        retry_count: int,
        image_data: bytes,
    ) -> AnalysisResponse:
        url = f"{self._base_url}{_RETRY_PATH}"
        data: dict[str, Any] = {
            "scan_id": scan_id,
            "section_id": section_id,
            "target_item_id": str(target_item_id),
            "retry_count": str(retry_count),
        }
        files = {"image": ("image.jpg", image_data, "image/jpeg")}

        log.info(
            "SSS analyze_retry scan_id=%s section_id=%s item_id=%d attempt=%d",
            scan_id, section_id, target_item_id, retry_count,
        )
        return await self._post(url, data, files)

    async def _post(
        self,
        url: str,
        data: dict[str, Any],
        files: dict,
    ) -> AnalysisResponse:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT) as client:
            resp = await client.post(url, data=data, files=files)

        log.debug("SSS response status=%d body=%.300s", resp.status_code, resp.text)

        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            log.error("SSS HTTP error status=%d body=%s", resp.status_code, resp.text[:500])
            raise RuntimeError(f"SSS 응답 오류 status={resp.status_code}") from e

        try:
            payload = resp.json()
            return AnalysisResponse(**payload)
        except Exception as e:
            log.error("SSS 응답 파싱 실패 body=%.500s error=%s", resp.text, e)
            raise RuntimeError(f"SSS 응답 파싱 오류: {e}") from e
