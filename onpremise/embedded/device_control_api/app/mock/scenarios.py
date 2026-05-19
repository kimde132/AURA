"""Mock 시나리오 정의 (데모용 3개, ADR-046 갱신 2026-05-19).

call_count: scan_id별 누적 호출 횟수 (overview + retry 합산).
mode: "overview" | "retry"

시나리오:
  1. 즉시 성공 — overview 1회로 3개 confirmed, SECTION_FINISH (재고 수량 증가 시연)
  2. retry 흐름 — overview(MOVE_RIGHT) → retry(MOVE_FRONT) → overview(SECTION_FINISH 모두 성공)
  3. 멀티 섹션 데모 — section_id별 다른 SKU·아이템 반환, 각 호출 SECTION_FINISH 즉시
"""
from __future__ import annotations

from app.models.analysis import AnalysisItem, AnalysisResponse


def _confirmed(
    item_id: int,
    barcode: str = "(01)08801234567001(17)280828(10)001(20)01",
    expiry_date: str = "2028-08-28",
) -> AnalysisItem:
    return AnalysisItem(
        item_id=item_id,
        barcode=barcode,
        expiry_date=expiry_date,
        read_success=True,
        read_method="barcode",
        quantity=1,
        save_status="CONFIRMED",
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


# ── 시나리오 1: 즉시 성공 (재고 증가 시연) ──────────────────────────────

def _scenario_1(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """overview 1회로 3개 confirmed → SECTION_FINISH."""
    items = [_confirmed(1), _confirmed(2), _confirmed(3)]
    return _resp(
        scan_id, section_id, "overview",
        next_action="SECTION_FINISH",
        confirmed_items=items,
        confirmed_count=3,
        detected_item_count=3,
        read_success_count=3,
        read_fail_count=0,
        items=items,
    )


# ── 시나리오 2: retry 흐름 (XY 이동 + Z 전진 + 성공) ───────────────────

def _scenario_2(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """call_count 단계 제어:
      1) overview: MOVE_RIGHT(20mm) + retry_target_ids=[1] (item1 실패, item2/3 성공)
      2) retry:    MOVE_FRONT(15mm) — Z 전진 후 다음 메인 루프 진입
      3) overview: SECTION_FINISH (이번엔 item1까지 성공, 3개 모두 confirmed)
    """
    if call_count == 1:
        item1 = _retry_item(1)
        item2 = _confirmed(2)
        item3 = _confirmed(3)
        return _resp(
            scan_id, section_id, "overview",
            next_action="MOVE_RIGHT",
            next_action_mm=20.0,
            retry_target_ids=[1],
            confirmed_items=[item2, item3],
            retry_items=[item1],
            confirmed_count=2,
            retry_count=1,
            read_success_count=2,
            read_fail_count=1,
            detected_item_count=3,
            items=[item1, item2, item3],
        )
    if call_count == 2:
        # analyze_retry 호출 — Z 전진 명령
        return _resp(
            scan_id, section_id, "retry",
            next_action="MOVE_FRONT",
            next_action_mm=15.0,
            target_item_id=1,
            retry_target_ids=[],
            detected_item_count=1,
            read_fail_count=1,
            items=[],
        )
    # call_count >= 3: 재촬영 후 overview 재진입 → 모두 성공
    items = [_confirmed(1), _confirmed(2), _confirmed(3)]
    return _resp(
        scan_id, section_id, "overview",
        next_action="SECTION_FINISH",
        confirmed_items=items,
        confirmed_count=3,
        read_success_count=3,
        read_fail_count=0,
        detected_item_count=3,
        items=items,
    )


# ── 시나리오 3: 멀티 섹션 데모 ─────────────────────────────────────────

def _scenario_3(mode: str, call_count: int, scan_id: int, section_id: int) -> AnalysisResponse:
    """section_id별 다른 SKU·아이템 반환 → SECTION_FINISH 즉시.

    데모 운영자가 두 섹션을 차례로 등록(/scan-queue 두 번 호출)하면
    각 섹션이 다른 데이터로 SECTION_FINISH 응답. 두 섹션 처리 후
    수동 home 호출로 데모 마무리.

    DCA의 sections 배열 자동 순회 및 마지막 home 자동 복귀는 본 시나리오
    범위 밖 (별도 plan/작업).
    """
    if section_id == 1:
        items = [
            _confirmed(1, "(01)08801234567001(17)280828(10)001(20)01", "2028-08-28"),
            _confirmed(2, "(01)08801234567001(17)280828(10)001(20)01", "2028-08-28"),
        ]
    elif section_id == 2:
        items = [
            _confirmed(1, "(01)08801234567002(17)270630(10)002(20)01", "2027-06-30"),
            _confirmed(2, "(01)08801234567002(17)270630(10)002(20)01", "2027-06-30"),
            _confirmed(3, "(01)08801234567003(17)271231(10)003(20)01", "2027-12-31"),
        ]
    else:
        items = [_confirmed(1)]
    return _resp(
        scan_id, section_id, "overview",
        next_action="SECTION_FINISH",
        confirmed_items=items,
        confirmed_count=len(items),
        read_success_count=len(items),
        read_fail_count=0,
        detected_item_count=len(items),
        items=items,
    )


_SCENARIO_MAP = {
    "SCENARIO_1": _scenario_1,
    "SCENARIO_2": _scenario_2,
    "SCENARIO_3": _scenario_3,
}
