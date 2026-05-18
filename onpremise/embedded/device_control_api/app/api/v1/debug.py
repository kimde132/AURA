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
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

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
