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

# Per-section cycle (2026-05-25 v3 narrative — multi-section TSP 가시화).
# v2 (single-section) 호환 유지: section_id=1 cycle 은 v2 그대로.
# (count, [days_from_today per box], barcode) 순서로 cycle 진행. cycle 은 section 별 독립.
#
# section 1 — 타이레놀 (20763000001136). v2 narrative 그대로 (v3 도 동일):
#   index 0 = 3개 정상 (Action 1: 6→3, stock_warning)
#   index 1+ = 5개 (1 critical) (Action 2: 보충 후 expiry_critical 자동)
# section 2 — 판콜에이 (20753000091136). v3 추가:
#   모두 정상 expiry — Action 1 의 multi-section scan 에서 s-2 는 변화 / 알림 없음.
#   "한 곳(s-1)에서만 알림" narrative 와 정합 — TSP planner 발동 evidence 만 제공.
# 기타 section_id 들어오면 fallback to section 1 cycle (legacy 호환).
_DEMO_CYCLES: dict[int, list[tuple[int, list[int], str]]] = {
    1: [
        # Action 1: 3개 꺼냄 → 3개 남음. _classify_stock 의 절대 qty<=3 룰로 critical 발화.
        (3, [180, 180, 180],            "20763000001136"),
        # Action 2: 5개 (1개 critical, 4개 정상) → 5/6 normal + expiry_critical 신규.
        (5, [180, 180, 180, 1, 180],    "20763000001136"),
        (5, [180, 180, 180, 1, 180],    "20763000001136"),
        (5, [180, 180, 180, 1, 180],    "20763000001136"),
    ],
    2: [
        (6, [180, 180, 180, 180, 180, 180], "20753000091136"),
        (6, [180, 180, 180, 180, 180, 180], "20753000091136"),
        (6, [180, 180, 180, 180, 180, 180], "20753000091136"),
        (6, [180, 180, 180, 180, 180, 180], "20753000091136"),
    ],
}
# Per-section call count — 각 section 의 cycle index 추적.
_DEMO_CALL_COUNTS: dict[int, int] = {sid: 0 for sid in _DEMO_CYCLES}


def _expiry_iso(days_from_today: int) -> str:
    """today + delta 를 'YYYY-MM-DD' 로 반환. SSS scan 시점 기준."""
    return (date.today() + timedelta(days=days_from_today)).isoformat()


def _cycle_for(section_id: int) -> list[tuple[int, list[int], str]]:
    """section 별 cycle 반환. 미정의 section 은 section 1 fallback (legacy 호환)."""
    return _DEMO_CYCLES.get(section_id, _DEMO_CYCLES[1])


def _section_state(section_id: int) -> dict:
    """단일 section cycle 상태 — call_count, cycle[], next_count, next_barcode 등."""
    cycle = _cycle_for(section_id)
    call_count = _DEMO_CALL_COUNTS.get(section_id, 0)
    next_idx = call_count % len(cycle)
    next_count, next_days, next_barcode = cycle[next_idx]
    return {
        "section_id": section_id,
        "call_count": call_count,
        "cycle": [c for c, _, _ in cycle],
        "cycle_days": [list(d) for _, d, _ in cycle],
        "cycle_barcodes": [b for _, _, b in cycle],
        "next_count": next_count,
        "next_days": list(next_days),
        "next_barcode": next_barcode,
        "next_index": next_idx,
    }


# ── 시연 cycle 제어 helper (DCA /debug/sss-mock/* 라우터에서 사용) ─────
# 시연자가 박스 꺼냈다 다시 진열해서 cycle 을 정렬하던 hack 을 endpoint 한 줄로 대체.
# 시연 시작 전 cycle 을 원하는 index 로 맞춰두면 첫 액션이 정확한 count 반환.

def mock_cycle_state(section_id: int | None = None) -> dict:
    """mock cycle 상태 반환.

    section_id 미지정: section=1 상태 + 구버전 호환 필드 (v2 client 가 next_count/next_index 파싱).
    section_id 지정: 해당 section 만.
    """
    target = 1 if section_id is None else section_id
    state = _section_state(target)
    return {
        "stub_enabled": _SSS_DEMO_STUB,
        **state,
    }


def mock_cycle_state_all() -> dict:
    """모든 section cycle 상태 반환 (v3 다중 section 시연 확인용)."""
    return {
        "stub_enabled": _SSS_DEMO_STUB,
        "sections": {sid: _section_state(sid) for sid in _DEMO_CYCLES},
    }


def mock_cycle_advance(n: int = 1, section_id: int | None = None) -> dict:
    """cycle 을 n 칸 강제 진행 — 시연 warm-up 용. 음수/0 거부.

    section_id 미지정: section=1 (v2 호환). 지정 시 해당 section 만 진행.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    target = 1 if section_id is None else section_id
    if target not in _DEMO_CALL_COUNTS:
        _DEMO_CALL_COUNTS[target] = 0
    _DEMO_CALL_COUNTS[target] += n
    log.info("[SSS DEMO STUB] section_id=%d cycle advanced by %d → call_count=%d",
             target, n, _DEMO_CALL_COUNTS[target])
    return mock_cycle_state(target)


def mock_cycle_reset(section_id: int | None = None) -> dict:
    """cycle 을 0 으로 리셋.

    section_id 미지정: 모든 section 리셋 (v2 reset 도 안전, 단일 section 만 사용했으므로).
    section_id 지정: 해당 section 만 리셋.
    """
    if section_id is None:
        for sid in _DEMO_CALL_COUNTS:
            _DEMO_CALL_COUNTS[sid] = 0
        log.info("[SSS DEMO STUB] all section cycles reset to 0")
        return mock_cycle_state(1)
    if section_id not in _DEMO_CALL_COUNTS:
        _DEMO_CALL_COUNTS[section_id] = 0
    _DEMO_CALL_COUNTS[section_id] = 0
    log.info("[SSS DEMO STUB] section_id=%d cycle reset to 0", section_id)
    return mock_cycle_state(section_id)


def _demo_mock_response(scan_id: str, section_id: int, frame_id: int, mode: str) -> AnalysisResponse:
    """SSS 다운 우회 mock — section 별 call count cycle 로 v2/v3 시나리오 반복.

    cycle entry = (count, days_from_today per box, barcode). 박스별 expiry 다양화로
    보충 후 scan 응답에 critical 박스 1개가 포함되도록 함 → backend reconcile 시
    expiry_critical 알림 자동 발생. barcode 는 section 별 SKU 매핑에 사용.
    """
    cycle = _cycle_for(section_id)
    if section_id not in _DEMO_CALL_COUNTS:
        _DEMO_CALL_COUNTS[section_id] = 0
    _DEMO_CALL_COUNTS[section_id] += 1
    call_count = _DEMO_CALL_COUNTS[section_id]
    count, days_list, barcode = cycle[(call_count - 1) % len(cycle)]
    expiry_dates = [_expiry_iso(d) for d in days_list]
    log.info(
        "[SSS DEMO STUB] %s section_id=%d call #%d → count=%d barcode=%s expiry=%s frame_id=%d",
        mode, section_id, call_count, count, barcode, expiry_dates, frame_id,
    )
    try:
        sid_int = int(scan_id)
    except (TypeError, ValueError):
        sid_int = 0
    items = [
        AnalysisItem(
            item_id=i + 1,
            barcode=barcode,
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
