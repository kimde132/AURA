"""Section Scan Server (SSS) 클라이언트 (ADR-039).

운영 enterprise SSS 단일 사용 (http://paymentinapp.iptime.org:9000).
URL은 config.SSS_BASE_URL 한 곳에서 관리. SSS_MODE 토글 박멸 (2026-05-20).

analyze_overview → POST {base_url}/analyze/overview  (multipart/form-data)
analyze_retry    → POST {base_url}/analyze/retry     (multipart/form-data)

scan_id: 인터페이스 str 타입 그대로 전달 (SSS 수신 필드에 맞게 str로 전송)
section_id: int → str 변환 후 전달
None 값인 선택 필드는 form에 포함하지 않음 (SSS 선택 필드 생략)
"""
from __future__ import annotations

import logging
import os
from datetime import date, timedelta
from typing import Any, Optional

import httpx

from app.models.analysis import AnalysisItem, AnalysisResponse
from app.services.interfaces.analysis_server_interface import AnalysisServerInterface

log = logging.getLogger(__name__)

_OVERVIEW_PATH = "/analyze/overview"
_RETRY_PATH = "/analyze/retry"
_HTTP_TIMEOUT = 60.0

# 2026-05-21 시연 임시 — SSS 서버 다운 우회. HTTP 호출 자체 생략하고 mock 응답 즉시 반환.
# 호출 카운트로 detected_item_count 를 cycle 따라 순서 반환. next_action=SECTION_FINISH 고정.
#
# env-driven (default true) — 2026-05-22 hardcoded 플래그에서 승격.
# SSS 복구 후 운영 EC2의 /home/ubuntu/app/.env 에 SSS_DEMO_STUB=false 추가하고 DCA 재시작.
# docs/plan/z_motor_temp_clamp.md 참조.
_SSS_DEMO_STUB = os.getenv("SSS_DEMO_STUB", "true").lower() in {"true", "1", "yes"}
_DEMO_CALL_COUNT = 0
# v2 시연 sequence (narrative: 6 시작 → 3 꺼냄 → 2 보충 → 5 reconcile):
# (count, [days_from_today per box]) 순서로 cycle 진행.
#   index 0 = 3개 정상 expiry      (Action 1 첫 scan: 6→3, stock_warning 발생)
#   index 1 = 기존 3 + 새 2 중 1개 critical(+1d), 1개 정상
#                                  (Action 2 보충 후 scan: expiry_critical 1건 자동 발생)
#   index 2~3 = index 1 반복        (안전 — 추가 scan 들어와도 narrative 일관)
# 'days_from_today' 는 mock 응답 시점에 today + delta 로 ISO 변환 → 시연 환경 시간 변화에
# 자동 추종 (당일 setup 후 다음 날 시연해도 +1 은 여전히 다음 날).
# v2-mock-warmup.sh 가 reset 만 함 (advance 0) → 첫 scan 부터 index 0 반환.
# v1 narrative (4·3 무한반복) 와는 호환 안 됨 — v2 main 시연 promote 후 v1 deprecated.
_DEMO_SCENARIO_CYCLE: list[tuple[int, list[int]]] = [
    (3, [180, 180, 180]),
    (5, [180, 180, 180, 1, 180]),
    (5, [180, 180, 180, 1, 180]),
    (5, [180, 180, 180, 1, 180]),
]


def _expiry_iso(days_from_today: int) -> str:
    """today + delta 를 'YYYY-MM-DD' 로 반환. SSS scan 시점 기준."""
    return (date.today() + timedelta(days=days_from_today)).isoformat()


# ── 시연 cycle 제어 helper (DCA /debug/sss-mock/* 라우터에서 사용) ─────
# 시연자가 박스 꺼냈다 다시 진열해서 cycle 을 정렬하던 hack 을 endpoint 한 줄로 대체.
# 시연 시작 전 cycle 을 원하는 index 로 맞춰두면 첫 액션이 정확한 count 반환.

def mock_cycle_state() -> dict:
    """현재 mock cycle 상태 — call_count, cycle[], next_count 반환."""
    next_idx = _DEMO_CALL_COUNT % len(_DEMO_SCENARIO_CYCLE)
    next_count, next_days = _DEMO_SCENARIO_CYCLE[next_idx]
    return {
        "stub_enabled": _SSS_DEMO_STUB,
        "call_count": _DEMO_CALL_COUNT,
        "cycle": [c for c, _ in _DEMO_SCENARIO_CYCLE],
        "cycle_days": [list(d) for _, d in _DEMO_SCENARIO_CYCLE],
        "next_count": next_count,
        "next_days": list(next_days),
        "next_index": next_idx,
    }


def mock_cycle_advance(n: int = 1) -> dict:
    """cycle 을 n 칸 강제 진행 — 시연 warm-up 용. 음수/0 거부."""
    global _DEMO_CALL_COUNT
    if n < 1:
        raise ValueError("n must be >= 1")
    _DEMO_CALL_COUNT += n
    log.info("[SSS DEMO STUB] cycle advanced by %d → call_count=%d", n, _DEMO_CALL_COUNT)
    return mock_cycle_state()


def mock_cycle_reset() -> dict:
    """cycle 을 처음(0)으로 리셋."""
    global _DEMO_CALL_COUNT
    _DEMO_CALL_COUNT = 0
    log.info("[SSS DEMO STUB] cycle reset to 0")
    return mock_cycle_state()


def _demo_mock_response(scan_id: str, section_id: int, frame_id: int, mode: str) -> AnalysisResponse:
    """SSS 다운 우회 mock — call count cycle로 v2 시나리오 반복.

    cycle entry = (count, days_from_today per box). 박스별 expiry 다양화로
    보충 후 scan 응답에 critical 박스 1개가 포함되도록 함 → backend reconcile 시
    expiry_critical 알림 자동 발생.
    """
    global _DEMO_CALL_COUNT
    _DEMO_CALL_COUNT += 1
    count, days_list = _DEMO_SCENARIO_CYCLE[(_DEMO_CALL_COUNT - 1) % len(_DEMO_SCENARIO_CYCLE)]
    expiry_dates = [_expiry_iso(d) for d in days_list]
    log.info(
        "[SSS DEMO STUB] %s call #%d → count=%d expiry=%s section_id=%d frame_id=%d",
        mode, _DEMO_CALL_COUNT, count, expiry_dates, section_id, frame_id,
    )
    try:
        sid_int = int(scan_id)
    except (TypeError, ValueError):
        sid_int = 0
    items = [
        AnalysisItem(
            item_id=i + 1,
            barcode="20763000001136",
            expiry_date=expiry_dates[i],
            read_success=True,
            read_method="barcode",
            quantity=1,
        )
        for i in range(count)
    ]
    return AnalysisResponse(
        scan_id=sid_int,
        mode=mode,
        section_id=section_id,
        frame_id=frame_id,
        next_action="SECTION_FINISH",
        next_action_mm=0.0,
        detected_item_count=count,
        read_success_count=count,
        read_fail_count=0,
        confirmed_count=count,
        pending_count=0,
        retry_count=0,
        skipped_count=0,
        items=items,
        confirmed_items=items,
    )


class AnalysisServer(AnalysisServerInterface):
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
        # 시연 임시 — SSS 서버 다운 우회. HTTP 호출 생략하고 mock 응답 반환.
        if _SSS_DEMO_STUB:
            return _demo_mock_response(scan_id, section_id, frame_id, "overview")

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
        # 시연 임시 — SSS 다운 우회. retry도 동일 mock 토글.
        if _SSS_DEMO_STUB:
            return _demo_mock_response(scan_id, section_id, frame_id, "retry")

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
