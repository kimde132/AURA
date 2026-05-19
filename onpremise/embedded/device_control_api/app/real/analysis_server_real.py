"""Section Scan Server (SSS) Real 클라이언트 (ADR-039).

SSS_MODE 환경변수로 local/enterprise 전환:
  local:      http://52.78.20.134:9000  (GPU EC2, 실질 운영)
  enterprise: http://paymentinapp.iptime.org:9000 (기업, 불안정)
SSS_BASE_URL 직접 지정 시 SSS_MODE 무시.

analyze_overview → POST {base_url}/analyze/overview  (multipart/form-data)
analyze_retry    → POST {base_url}/analyze/retry     (multipart/form-data)

scan_id: 인터페이스 str 타입 그대로 전달 (SSS 수신 필드에 맞게 str로 전송)
section_id: int → str 변환 후 전달
None 값인 선택 필드는 form에 포함하지 않음 (SSS 선택 필드 생략)
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import httpx

from app.core.mock_state import get_scenario, increment_call, is_mock_enabled
from app.mock.scenarios import get_mock_response
from app.models.analysis import AnalysisResponse
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface

log = logging.getLogger(__name__)

_OVERVIEW_PATH = "/analyze/overview"
_RETRY_PATH = "/analyze/retry"
_HTTP_TIMEOUT = 60.0

_SSS_MODE_URLS: dict[str, str] = {
    "local":      "http://52.78.20.134:9000",
    "enterprise": "http://paymentinapp.iptime.org:9000",
}


def resolve_sss_url(mode: str, override_url: str = "") -> str:
    """SSS_MODE 환경변수로 서버 전환. SSS_BASE_URL 직접 지정 시 우선."""
    if override_url:
        return override_url
    url = _SSS_MODE_URLS.get(mode)
    if not url:
        log.warning("알 수 없는 SSS_MODE=%s — local 기본값 사용", mode)
        url = _SSS_MODE_URLS["local"]
    return url

class AnalysisServerReal(AnalysisServerInterface):
    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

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
        if is_mock_enabled():
            try:
                sid = int(scan_id)
            except (TypeError, ValueError):
                sid = hash(scan_id) % 100000
            call_count = increment_call(sid)
            log.info("Mock analyze_overview scan_id=%s call_count=%d", scan_id, call_count)
            return get_mock_response(get_scenario(), "overview", call_count, scan_id=sid, section_id=section_id)

        url = f"{self._base_url}{_OVERVIEW_PATH}"
        data: dict[str, Any] = {
            "scan_id": scan_id,
            "section_id": str(section_id),
            "frame_id": str(frame_id),
        }
        if x_mm is not None:
            data["x_mm"] = str(x_mm)
        if y_mm is not None:
            data["y_mm"] = str(y_mm)
        if z_mm is not None:
            data["z_mm"] = str(z_mm)
        if camera_id is not None:
            data["camera_id"] = camera_id
        if calibration_id is not None:
            data["calibration_id"] = calibration_id

        files = {"image": ("image.jpg", image_data, "image/jpeg")}

        log.info(
            "SSS analyze_overview scan_id=%s section_id=%d frame_id=%d "
            "x_mm=%s y_mm=%s z_mm=%s camera_id=%s",
            scan_id, section_id, frame_id, x_mm, y_mm, z_mm, camera_id,
        )
        return await self._post(url, data, files)

    async def analyze_retry(
        self,
        scan_id: str,
        section_id: int,
        target_item_id: int,
        retry_count: int,
        image_data: bytes,
        frame_id: int = 0,
        x_mm: Optional[float] = None,
        y_mm: Optional[float] = None,
        z_mm: Optional[float] = None,
        camera_id: Optional[str] = None,
        calibration_id: Optional[str] = None,
        overview_x_mm: Optional[float] = None,
        overview_y_mm: Optional[float] = None,
        overview_z_mm: Optional[float] = None,
    ) -> AnalysisResponse:
        if is_mock_enabled():
            try:
                sid = int(scan_id)
            except (TypeError, ValueError):
                sid = hash(scan_id) % 100000
            call_count = increment_call(sid)
            log.info("Mock analyze_retry scan_id=%s call_count=%d", scan_id, call_count)
            return get_mock_response(get_scenario(), "retry", call_count, scan_id=sid, section_id=section_id)

        url = f"{self._base_url}{_RETRY_PATH}"
        data: dict[str, Any] = {
            "scan_id": scan_id,
            "section_id": str(section_id),
            "target_item_id": str(target_item_id),
            "retry_count": str(retry_count),
            "frame_id": str(frame_id),
        }
        if x_mm is not None:
            data["x_mm"] = str(x_mm)
        if y_mm is not None:
            data["y_mm"] = str(y_mm)
        if z_mm is not None:
            data["z_mm"] = str(z_mm)
        if camera_id is not None:
            data["camera_id"] = camera_id
        if calibration_id is not None:
            data["calibration_id"] = calibration_id
        if overview_x_mm is not None:
            data["overview_x_mm"] = str(overview_x_mm)
        if overview_y_mm is not None:
            data["overview_y_mm"] = str(overview_y_mm)
        if overview_z_mm is not None:
            data["overview_z_mm"] = str(overview_z_mm)

        files = {"image": ("image.jpg", image_data, "image/jpeg")}

        log.info(
            "SSS analyze_retry scan_id=%s section_id=%d item_id=%d attempt=%d "
            "overview_x=%s overview_y=%s",
            scan_id, section_id, target_item_id, retry_count, overview_x_mm, overview_y_mm,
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
