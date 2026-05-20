"""BE 클라이언트 — 스캔 이미지 업로드 fire-and-forget.

motion_service.execute_analyze_overview / execute_analyze_retry 진입 직후
asyncio.create_task로 발사. 실패해도 스캔 흐름과 SSS 호출에 영향 없음.

plan: docs/plan/scan_image_upload_dca.md
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

import httpx

log = logging.getLogger(__name__)


class BackendClient:
    def __init__(self, base_url: str, site_id: str, timeout: float = 5.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._site_id = site_id
        self._timeout = timeout

    async def upload_scan_image(
        self,
        *,
        scan_id: int,
        section_id: int,
        frame_id: int,
        image_data: bytes,
        captured_at: Optional[datetime] = None,
    ) -> None:
        """BE POST /internal/scan/{scan_id}/image (multipart/form-data).

        - file: JPEG 바이너리
        - site_id / section_id / frame_id / captured_at: form 필드
        - section_id는 SSS와 동일하게 string으로 전송 (plan §2-4)

        fire-and-forget 보조: HTTP 오류·예외 시 WARN 로깅만 하고 반환.
        """
        url = f"{self._base_url}/api/v1/internal/scan/{scan_id}/image"
        captured_at_iso = (captured_at or datetime.now(timezone.utc)).isoformat()
        data = {
            "site_id": self._site_id,
            "section_id": str(section_id),
            "frame_id": str(frame_id),
            "captured_at": captured_at_iso,
        }
        files = {"file": ("image.jpg", image_data, "image/jpeg")}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(url, data=data, files=files)
                if resp.status_code >= 400:
                    log.warning(
                        "scan image upload failed scan_id=%d section_id=%d frame_id=%d status=%d body=%.200s",
                        scan_id, section_id, frame_id, resp.status_code, resp.text,
                    )
                else:
                    log.debug(
                        "scan image upload ok scan_id=%d section_id=%d frame_id=%d",
                        scan_id, section_id, frame_id,
                    )
        except Exception:
            log.warning(
                "scan image upload exception scan_id=%d section_id=%d frame_id=%d",
                scan_id, section_id, frame_id, exc_info=True,
            )
