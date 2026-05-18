"""Mock 모드 상태 관리 (메모리 기반).

DCA 재시작 시 초기화됨 (Mock OFF).
scan_id별 call_count로 시나리오 단계 제어.
"""
from __future__ import annotations

_state: dict = {
    "enabled": False,
    "scenario": "SCENARIO_1",
    "call_count": {},   # scan_id(int) → 누적 호출 횟수
}


def is_mock_enabled() -> bool:
    return _state["enabled"]


def set_mock(enabled: bool, scenario: str | None = None) -> None:
    _state["enabled"] = enabled
    if scenario:
        _state["scenario"] = scenario
    _state["call_count"] = {}


def get_scenario() -> str:
    return _state["scenario"]


def increment_call(scan_id: int) -> int:
    _state["call_count"][scan_id] = _state["call_count"].get(scan_id, 0) + 1
    return _state["call_count"][scan_id]


def get_state() -> dict:
    return {
        "enabled": _state["enabled"],
        "scenario": _state["scenario"],
    }
