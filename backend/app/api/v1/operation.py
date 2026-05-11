"""운영 통계 API 라우터.

현재는 MQTT 통신 검증용 임시 엔드포인트(`/plotter/cmd`)를 포함한다.
응답 매칭(Future registry) 추가 전 단계 — publish만 수행하고 T_ID를 반환.
"""
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_mqtt
from app.infrastructure.mqtt.client import MQTTClient

router = APIRouter()


class PlotterCommand(BaseModel):
    action: str = Field(..., description="mqtt_api.md §4의 action 이름 (goto_xy, home, snap 등)")
    param: dict[str, Any] = Field(default_factory=dict, description="액션 파라미터")
    plotter_id: str = Field(default="plotter-1", description="대상 디바이스 식별자")


@router.get("/")
async def get_summary() -> dict:
    # TODO: OperationService와 연결하여 실제 집계 반환
    return {"summary": {}}


@router.post("/plotter/cmd")
async def send_plotter_cmd(
    cmd: PlotterCommand,
    mqtt: MQTTClient = Depends(get_mqtt),
) -> dict:
    """`plotter/cmd` 토픽으로 명령 발행. 응답(`plotter/res`) 매칭은 다음 단계에서 추가."""
    task_id = f"task-{uuid.uuid4().hex[:12]}"
    payload = {
        "T_ID": task_id,
        "P_ID": cmd.plotter_id,
        "action": cmd.action,
        "param": cmd.param,
    }
    try:
        await mqtt.publish("plotter/cmd", payload)
    except Exception as exc:  # noqa: BLE001 - 외부 시스템 에러를 HTTP로 매핑
        raise HTTPException(status_code=502, detail=f"MQTT publish 실패: {exc}") from exc

    return {"T_ID": task_id, "status": "published", "payload": payload}
