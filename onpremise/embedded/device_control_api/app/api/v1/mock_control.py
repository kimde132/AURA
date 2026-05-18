"""Mock 모드 제어 API.

GET  /mock/state    → 현재 Mock 상태 반환
POST /mock/enable   → Mock ON (시나리오 지정 가능)
POST /mock/disable  → Mock OFF
GET  /mock-control  → Mock 제어 웹 페이지
"""
from __future__ import annotations

import os

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.core.mock_state import get_state, set_mock

router = APIRouter(tags=["debug"])

_HTML_PATH = os.path.join(os.path.dirname(__file__), "../../static/mock_control.html")


class MockEnableRequest(BaseModel):
    scenario: str = "SCENARIO_1"


@router.get("/mock/state")
async def get_mock_state() -> dict:
    return get_state()


@router.post("/mock/enable")
async def enable_mock(body: MockEnableRequest) -> dict:
    set_mock(enabled=True, scenario=body.scenario)
    return {"enabled": True, "scenario": body.scenario}


@router.post("/mock/disable")
async def disable_mock() -> dict:
    set_mock(enabled=False)
    return {"enabled": False}


@router.get("/mock-control", response_class=HTMLResponse)
async def mock_control_page() -> HTMLResponse:
    with open(_HTML_PATH, encoding="utf-8") as f:
        return HTMLResponse(content=f.read())
