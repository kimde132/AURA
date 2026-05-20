"""DI: 운영 클라이언트(MQTT/Jetson/Analysis) 주입 (ADR-029, ADR-047).

mock 분기 폐기 — Real 구현만 사용. SSS는 ADR-039에 따라 enterprise/local 모드 전환.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import Request

from app.clients.analysis_server import AnalysisServer, resolve_sss_url
from app.clients.jetson_client import JetsonClient
from app.clients.mqtt_publisher import MqttPublisher
from app.core.config import Settings
from app.repositories.scan_repo_memory import ScanRepositoryMemory
from app.repositories.section_repo_http import SectionRepositoryHttp
from app.services.backend_client import BackendClient
from app.services.motion_service import MotionService
from app.services.plotter_service import PlotterService
from app.services.queue_service import QueueService
from app.services.section_service import SectionService
from app.services.site_config import SiteConfig

log = logging.getLogger(__name__)


async def build_services(settings: Settings) -> dict[str, Any]:
    scan_repo = ScanRepositoryMemory()
    site_config = SiteConfig()

    sss_url = resolve_sss_url(settings.SSS_MODE, settings.SSS_BASE_URL)
    log.info("AnalysisServer mode=%s url=%s", settings.SSS_MODE, sss_url)
    analysis = AnalysisServer(sss_url)

    mqtt = MqttPublisher(
        settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT,
        username=settings.MQTT_USERNAME,
        password=settings.MQTT_PASSWORD,
    )
    await mqtt.connect()
    jetson = JetsonClient(
        mqtt,
        plotter_id=settings.MQTT_PLOTTER_ID,
        timeout=settings.MQTT_RESPONSE_TIMEOUT,
    )
    log.info("MQTT + Jetson 클라이언트 준비 완료 plotter_id=%s", settings.MQTT_PLOTTER_ID)

    queue_service = QueueService()

    section_repo = SectionRepositoryHttp(settings.BACKEND_URL)
    section_service = SectionService(section_repo)

    plotter_service = PlotterService(jetson)
    backend_client = BackendClient(
        settings.BACKEND_URL,
        settings.SITE_ID,
        timeout=settings.BACKEND_UPLOAD_TIMEOUT_SEC,
    )
    motion_service = MotionService(
        jetson=jetson,
        analysis=analysis,
        queue_service=queue_service,
        settings=settings,
        scan_repo=scan_repo,
        site_config=site_config,
        backend_client=backend_client,
        section_service=section_service,
    )

    return {
        "mqtt": mqtt,
        "jetson": jetson,
        "analysis": analysis,
        "scan_repo": scan_repo,
        "site_config": site_config,
        "plotter_service": plotter_service,
        "queue_service": queue_service,
        "motion_service": motion_service,
        "section_service": section_service,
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


def get_queue_service(request: Request) -> QueueService:
    return request.app.state.services["queue_service"]
