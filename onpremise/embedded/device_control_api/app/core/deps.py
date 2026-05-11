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
        # MQTT 만 Real, Jetson / AnalysisServer 는 후속 작업까지 Mock 유지.
        # JetsonClient Real 은 plotter/res 토픽 구독·응답 매칭 로직 필요,
        # AnalysisServerClient Real 은 기업 분석 서버 HTTP 호출 구현 필요.
        from app.mock.analysis_server_mock import AnalysisServerMock
        from app.mock.jetson_client_mock import JetsonClientMock
        from app.real.mqtt_publisher_real import MqttPublisherReal

        import logging
        logging.getLogger(__name__).warning(
            "DEVICE_MOCK_MODE=false — MQTT 만 Real, Jetson/Analysis 는 Mock 유지"
        )
        mqtt = MqttPublisherReal(
            settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT,
        )
        await mqtt.connect()
        jetson = JetsonClientMock(mqtt)   # TODO: JetsonClientReal (plotter/res 구독)
        analysis = AnalysisServerMock()   # TODO: AnalysisServerReal (HTTP 호출)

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
