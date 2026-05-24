"""외부 클라이언트용 수동 플로터 제어 엔드포인트 (ADR-029 / ADR-031).

호출 주체: 프론트 대시보드(현재) / 기업 SSS(미래 SSS 주도 전환 시).
DCA 주도 스캔 루프(scan_queue.py)와는 별도 경로 — 캘리브레이션 / 수동 운영 / 테스트용.

POST /shot-image   — 인원 캐시 확인 후 즉시 촬영 또는 큐 대기, JPEG 바이너리 반환
POST /move         — 이동 (LEFT/RIGHT/UP/DOWN/FRONT/BACK 또는 MQTT 방향 +x/-x/+y/-y/+z/-z)
POST /set-position — 기준점 이동 (HOME | SECTION | CUSTOM)
GET  /get-position — 현재 위치 조회
POST /stop         — 즉시 정지 + HOME
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.deps import get_plotter_service, get_queue_service

router = APIRouter(tags=["plotter"])

# enterprise SSS → MQTT direction 변환
_ENTERPRISE_DIR_MAP: dict[str, str] = {
    "LEFT":  "-x",
    "RIGHT": "+x",
    "UP":    "+y",
    "DOWN":  "-y",
    "FRONT": "-z",
    "BACK":  "+z",
}


class MoveRequest(BaseModel):
    direction: str   # enterprise: LEFT/RIGHT/UP/DOWN/FRONT/BACK 또는 MQTT: +x/-x/+y/-y/+z/-z
    distance_mm: float


class SetPositionRequest(BaseModel):
    position_type: str          # HOME | SECTION | CUSTOM
    section_id: int | None = None   # SECTION 시 필수 (ADR-030 INT)
    section_no: int | None = None   # SECTION 시 필수 (goto_sec.num)


@router.post("/stop")
async def post_stop(request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.stop()


@router.post("/move")
async def post_move(payload: MoveRequest, request: Request) -> dict:
    queue_svc = get_queue_service(request)
    plotter_svc = get_plotter_service(request)

    direction = _ENTERPRISE_DIR_MAP.get(payload.direction.upper(), payload.direction)

    if direction in ("+z", "-z"):
        return await plotter_svc.move_z(direction, payload.distance_mm)

    async def _do():
        return await plotter_svc.move(direction, int(payload.distance_mm))

    return await queue_svc.enqueue_or_execute(settings.MQTT_PLOTTER_ID, _do)


@router.post("/set-position")
async def post_set_position(payload: SetPositionRequest, request: Request) -> dict:
    queue_svc = get_queue_service(request)
    plotter_svc = get_plotter_service(request)

    x_mm: float | None = None
    y_mm: float | None = None
    z_mm: float | None = None

    if payload.position_type.upper() == "SECTION":
        if payload.section_id is None or payload.section_no is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="section_id and section_no are required for SECTION position_type",
            )
        section_svc = request.app.state.services.get("section_service")
        if section_svc is not None:
            try:
                sec = await section_svc.get_section(payload.section_id)
                x_mm, y_mm, z_mm = sec.x_mm, sec.y_mm, sec.z_mm
            except Exception:
                pass  # 좌표 없이 section_no 기준으로 진행

    async def _do():
        return await plotter_svc.set_position_by_type(
            position_type=payload.position_type,
            section_no=payload.section_no,
            section_id=payload.section_id,
            x_mm=x_mm,
            y_mm=y_mm,
            z_mm=z_mm,
        )

    return await queue_svc.enqueue_or_execute(settings.MQTT_PLOTTER_ID, _do)


@router.get("/get-position")
async def get_position(request: Request) -> dict:
    service = get_plotter_service(request)
    return await service.get_position()


@router.post("/shot-image")
async def post_shot_image(request: Request) -> Response:
    queue_svc = get_queue_service(request)
    plotter_svc = get_plotter_service(request)

    async def _do():
        return await plotter_svc.shot_image()

    jpeg = await queue_svc.enqueue_or_execute(settings.MQTT_PLOTTER_ID, _do)
    return Response(content=jpeg, media_type="image/jpeg")
