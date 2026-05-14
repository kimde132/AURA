"""기업 분석 서버 호출용 플로터 제어 엔드포인트.

POST /move          — 현재 위치 기준 미세 이동
POST /set-position  — 기준점 이동 (HOME / SECTION)
GET  /get-position  — 현재 위치 조회
POST /shot-image    — 촬영 후 JPEG 바이너리 반환
"""
from __future__ import annotations

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.core.deps import get_plotter_service

router = APIRouter(tags=["plotter"])


class MoveRequest(BaseModel):
    direction: str
    distance_mm: int


class MoveZRequest(BaseModel):
    direction: str   # "+z" or "-z"
    distance_mm: float


class SetPositionRequest(BaseModel):
    # "HOME", "SECTION:<num>", 또는 section_id 자체
    position: str


@router.post("/stop")
async def post_stop(request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.stop()


@router.post("/move")
async def post_move(payload: MoveRequest, request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.move(payload.direction, payload.distance_mm)


@router.post("/move-z")
async def post_move_z(payload: MoveZRequest, request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.move_z(payload.direction, payload.distance_mm)


@router.post("/set-position")
async def post_set_position(payload: SetPositionRequest, request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.set_position(payload.position)


@router.get("/get-position")
async def get_position(request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.get_position()


@router.post("/shot-image")
async def post_shot_image(request: Request) -> Response:
    service = get_plotter_service(request)
    jpeg = await service.shot_image()
    return Response(content=jpeg, media_type="image/jpeg")
