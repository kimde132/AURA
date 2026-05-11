"""DI: DEVICE_MOCK_MODE 토글에 따라 Mock/Real 구현 주입."""
from __future__ import annotations

from typing import Any

from fastapi import Request

from app.core.config import Settings
from app.services.motion_service import MotionService
from app.services.plotter_service import PlotterService


async def build_services(settings: Settings) -> dict[str, Any]:
    if settings.DEVICE_MOCK_MODE:
        from app.mock.analysis_server_mock import AnalysisServerMock
        from app.mock.jetson_client_mock import JetsonClientMock
        from app.mock.mqtt_publisher_mock import MqttPublisherMock

        mqtt = MqttPublisherMock()
        await mqtt.connect()
        jetson = JetsonClientMock(mqtt)
        analysis = AnalysisServerMock()
    else:
        # 실제 구현체는 후속 작업.
        # 인터페이스 시그니처는 동일하므로 여기서만 분기 추가하면 된다.
        raise NotImplementedError(
            "Real MQTT/Jetson/AnalysisServer clients are not implemented yet. "
            "Set DEVICE_MOCK_MODE=true."
        )

    plotter_service = PlotterService(jetson)
    motion_service = MotionService(jetson, analysis, settings)

    return {
        "mqtt": mqtt,
        "jetson": jetson,
        "analysis": analysis,
        "plotter_service": plotter_service,
        "motion_service": motion_service,
    }


async def dispose_services(services: dict[str, Any]) -> None:
    motion = services.get("motion_service")
    if motion is not None:
        await motion.shutdown()
    mqtt = services.get("mqtt")
    if mqtt is not None:
        await mqtt.disconnect()


def get_motion_service(request: Request) -> MotionService:
    return request.app.state.services["motion_service"]


def get_plotter_service(request: Request) -> PlotterService:
    return request.app.state.services["plotter_service"]
