"""Mock 시나리오 정의 (6개).

call_count: scan_id별 누적 호출 횟수 (overview + retry 합산).
"""
from __future__ import annotations

from app.models.analysis import AnalysisItem, AnalysisResponse

_BARCODE = "20763000091136"
_EXPIRY  = "2028-08-28"


def _confirmed(item_id: int, quantity: int = 1) -> AnalysisItem:
    return AnalysisItem(
        item_id=item_id,
        barcode=_BARCODE,
        expiry_date=_EXPIRY,
        read_success=True,
        read_method="barcode",
        quantity=quantity,
        save_status="CONFIRMED",
    )


def _pending(item_id: int) -> AnalysisItem:
    return AnalysisItem(
        item_id=item_id,
        barcode=_BARCODE,
        expiry_date=_EXPIRY,
        read_success=True,
        read_method="barcode",
        quantity=1,
        save_status="PENDING",
        column_status="CLIPPED_COLUMN",
        is_clipped_right=True,
        needs_retry=True,
    )


def _retry_item(item_id: int) -> AnalysisItem:
    return AnalysisItem(
        item_id=item_id,
        read_success=False,
        read_method="contour",
        quantity=1,
        save_status="RETRY_REQUIRED",
        needs_retry=True,
    )


def _resp(scan_id: int, section_id: int, mode: str, **kwargs) -> AnalysisResponse:
    return AnalysisResponse(
        scan_id=scan_id,
        section_id=section_id,
        mode=mode,
        frame_id=kwargs.pop("frame_id", 0),
        next_action=kwargs.pop("next_action", "SECTION_FINISH"),
        next_action_mm=kwargs.pop("next_action_mm", 0.0),
        **kwargs,
    )


def get_mock_response(
    scenario: str,
    mode: str,
    call_count: int,
    scan_id: int = 0,
    section_id: int = 0,
) -> AnalysisResponse:
    """시나리오 + 호출 순서(call_count)로 다음 응답 반환."""
    fn = _SCENARIO_MAP.get(scenario, _scenario_1)
    return fn(mode, call_count, scan_id, section_id)


# ── 시나리오 구현 ─────────────────────────────────────────────────────────

def _scenario_1(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """즉시 성공 — overview 1회로 3개 confirmed."""
    items = [_confirmed(1), _confirmed(2), _confirmed(3)]
    return _resp(
        scan_id, section_id, "overview",
        next_action="SECTION_FINISH",
        confirmed_items=items,
        confirmed_count=3,
        detected_item_count=3,
        read_success_count=3,
        items=items,
    )


def _scenario_2(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """RETRY → SECTION_FINISH."""
    if call_count == 1:
        # overview: RETRY 1개
        retry = [_retry_item(1)]
        return _resp(
            scan_id, section_id, "overview",
            next_action="RETRY",
            retry_target_ids=[1],
            retry_items=retry,
            retry_count=1,
            detected_item_count=1,
            read_fail_count=1,
            items=retry,
        )
    # retry: SECTION_FINISH
    item = _confirmed(1)
    return _resp(
        scan_id, section_id, "retry",
        next_action="SECTION_FINISH",
        confirmed_items=[item],
        confirmed_count=1,
        read_success_count=1,
        detected_item_count=1,
        items=[item],
    )


def _scenario_3(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """MOVE_UP_SECTION → SECTION_FINISH."""
    if call_count == 1:
        return _resp(
            scan_id, section_id, "overview",
            next_action="MOVE_UP_SECTION",
            next_action_mm=140.0,
            detected_item_count=0,
        )
    items = [_confirmed(1), _confirmed(2)]
    return _resp(
        scan_id, section_id, "overview",
        next_action="SECTION_FINISH",
        confirmed_items=items,
        confirmed_count=2,
        detected_item_count=2,
        read_success_count=2,
        items=items,
    )


def _scenario_4(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """MOVE_FRONT → RETRY → SECTION_FINISH."""
    if call_count == 1:
        return _resp(
            scan_id, section_id, "overview",
            next_action="MOVE_FRONT",
            next_action_mm=30.0,
            detected_item_count=0,
        )
    if call_count == 2:
        retry = [_retry_item(1)]
        return _resp(
            scan_id, section_id, "overview",
            next_action="RETRY",
            retry_target_ids=[1],
            retry_items=retry,
            retry_count=1,
            detected_item_count=1,
            read_fail_count=1,
            items=retry,
        )
    return _resp(
        scan_id, section_id, "retry",
        next_action="SECTION_FINISH",
        detected_item_count=0,
    )


def _scenario_5(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """일부 성공 일부 PENDING (클리핑)."""
    confirmed = [_confirmed(1), _confirmed(2)]
    pending = [_pending(3)]
    all_items = confirmed + pending
    return _resp(
        scan_id, section_id, "overview",
        next_action="SECTION_FINISH",
        confirmed_items=confirmed,
        pending_items=pending,
        confirmed_count=2,
        pending_count=1,
        detected_item_count=3,
        read_success_count=3,
        items=all_items,
    )


def _scenario_6(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """전량 실패 → MAX_RETRY 도달."""
    if call_count == 1:
        retry = [_retry_item(1), _retry_item(2), _retry_item(3)]
        return _resp(
            scan_id, section_id, "overview",
            next_action="RETRY",
            retry_target_ids=[1, 2, 3],
            retry_items=retry,
            retry_count=3,
            detected_item_count=3,
            read_fail_count=3,
            items=retry,
        )
    if call_count <= 3:
        return _resp(
            scan_id, section_id, "retry",
            next_action="RETRY",
            retry_count=3,
            read_fail_count=3,
        )
    return _resp(
        scan_id, section_id, "retry",
        next_action="SECTION_FINISH",
        detected_item_count=0,
        confirmed_count=0,
    )


_SCENARIO_MAP = {
    "SCENARIO_1": _scenario_1,
    "SCENARIO_2": _scenario_2,
    "SCENARIO_3": _scenario_3,
    "SCENARIO_4": _scenario_4,
    "SCENARIO_5": _scenario_5,
    "SCENARIO_6": _scenario_6,
}
