"""DI: DEVICE_MOCK_MODE 토글에 따라 Mock/Real 구현 주입."""
from __future__ import annotations

from typing import Any

from fastapi import Request

from app.core.config import Settings
from app.services.motion_service import MotionService
from app.services.plotter_service import PlotterService


async def build_services(settings: Settings) -> dict[str, Any]:
    from app.mock.site_config_mock import SiteConfigMock
    from app.repositories.scan_repo_memory import ScanRepositoryMemory

    scan_repo = ScanRepositoryMemory()
    site_config = SiteConfigMock()

    if settings.ANALYSIS_MOCK_MODE:
        from app.mock.analysis_server_mock import AnalysisServerMock
        analysis = AnalysisServerMock()
    else:
        import logging
        logging.getLogger(__name__).info(
            "ANALYSIS_MOCK_MODE=false — AnalysisServerReal 사용 SSS_BASE_URL=%s",
            settings.SSS_BASE_URL,
        )
        from app.real.analysis_server_real import AnalysisServerReal
        analysis = AnalysisServerReal(settings.SSS_BASE_URL)

    if settings.DEVICE_MOCK_MODE:
        from app.mock.jetson_client_mock import JetsonClientMock
        from app.mock.mqtt_publisher_mock import MqttPublisherMock

        mqtt = MqttPublisherMock()
        await mqtt.connect()
        jetson = JetsonClientMock(mqtt)
    else:
        import logging
        logging.getLogger(__name__).info(
            "DEVICE_MOCK_MODE=false — MQTT + Jetson Real"
        )
        from app.real.jetson_client_real import JetsonClientReal
        from app.real.mqtt_publisher_real import MqttPublisherReal

        mqtt = MqttPublisherReal(
            settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT,
        )
        await mqtt.connect()
        jetson = JetsonClientReal(
            mqtt,
            plotter_id=settings.MQTT_PLOTTER_ID,
            timeout=settings.MQTT_RESPONSE_TIMEOUT,
        )

    plotter_service = PlotterService(jetson)
    motion_service = MotionService(jetson, analysis, settings, scan_repo, site_config)

    return {
        "mqtt": mqtt,
        "jetson": jetson,
        "analysis": analysis,
        "scan_repo": scan_repo,
        "site_config": site_config,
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
