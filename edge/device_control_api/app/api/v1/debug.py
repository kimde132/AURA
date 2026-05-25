"""POST /debug/action — HW팀 임베디드 디버깅 전용 (tag="debug").

지원 action 목록:
  goto_sec     → params: {"num": "1"}
  goto_xy      → params: {"dir": "+x", "dist": 100.0}
  snap         → params: {}
  z_home       → params: {}
  homing       → params: {}
  stop         → params: {}
  get_position → params: {}
  move_z       → params: {"dir": "+z", "dist": 30.0}
  set_home     → params: {}

GET/POST /debug/sss-mock/* — SSS_DEMO_STUB cycle 제어 (시연 warm-up 용).
  GET  /debug/sss-mock/state                          → section=1 cycle 상태 (v2 호환)
  GET  /debug/sss-mock/state?section_id=N             → section N cycle 상태
  GET  /debug/sss-mock/state-all                      → 모든 section cycle 상태 (v3)
  POST /debug/sss-mock/advance?n=1                    → section=1 n 칸 진행 (v2 호환)
  POST /debug/sss-mock/advance?n=1&section_id=N       → section N n 칸 진행
  POST /debug/sss-mock/reset                          → 모든 section 0 으로 리셋 (v2 안전)
  POST /debug/sss-mock/reset?section_id=N             → section N 만 리셋
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import BaseModel

from app.clients import analysis_server as _sss_mock

router = APIRouter(prefix="/debug", tags=["debug"])

_DEBUG_ACTION_MAP: dict[str, Any] = {
    "goto_sec":      lambda j, p: j.set_position(str(p["num"])),
    "goto_xy":       lambda j, p: j.move(p["dir"], int(p["dist"])),
    "snap":          lambda j, p: j.shot_image(),
    "z_home":        lambda j, p: j.z_home(),
    "homing":        lambda j, p: j.home(),
    "stop":          lambda j, p: j.stop(),
    "get_position":  lambda j, p: j.get_position(),
    "move_z":        lambda j, p: j.move_z(p["dir"], float(p["dist"])),
    "set_home":      lambda j, p: j.set_home(),
}


class DebugActionRequest(BaseModel):
    action: str
    params: dict = {}


@router.post("/action")
async def post_debug_action(payload: DebugActionRequest, request: Request) -> dict:
    handler = _DEBUG_ACTION_MAP.get(payload.action)
    if handler is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"unknown action: {payload.action}",
        )

    jetson = request.app.state.services.get("jetson")
    result = await handler(jetson, payload.params)

    if isinstance(result, bytes):
        result_json: Any = {"bytes_received": len(result)}
    elif isinstance(result, dict):
        result_json = result
    else:
        result_json = {"result": result}

    return {"action": payload.action, "params": payload.params, "result": result_json}


# ── SSS mock cycle 제어 (시연 warm-up 자동화) ─────────────────────────
# v2 시연 시작 직전 cycle 을 원하는 index 로 정렬해서 첫 액션이 정확한
# count 반환하도록. 운영자가 박스 물리적으로 꺼냈다 넣는 hack 대체.

@router.get("/sss-mock/state")
async def get_sss_mock_state(section_id: int | None = Query(None)) -> dict:
    return _sss_mock.mock_cycle_state(section_id)


@router.get("/sss-mock/state-all")
async def get_sss_mock_state_all() -> dict:
    return _sss_mock.mock_cycle_state_all()


@router.post("/sss-mock/advance")
async def post_sss_mock_advance(
    n: int = Query(1, ge=1, le=100),
    section_id: int | None = Query(None),
) -> dict:
    try:
        return _sss_mock.mock_cycle_advance(n, section_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/sss-mock/reset")
async def post_sss_mock_reset(section_id: int | None = Query(None)) -> dict:
    return _sss_mock.mock_cycle_reset(section_id)
