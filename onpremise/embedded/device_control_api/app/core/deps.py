"""DI: DEVICE_MOCK_MODE 토글에 따라 Mock/Real 구현 주입 (ADR-029)."""
from __future__ import annotations

import logging
from typing import Any

from fastapi import Request

from app.core.config import Settings
from app.services.motion_service import MotionService
from app.services.plotter_service import PlotterService
from app.services.queue_service import QueueService

log = logging.getLogger(__name__)


async def _build_mysql_pool(settings: Settings) -> Any | None:
    """aiomysql 풀 생성. 연결 실패 시 None 반환 (SectionService 비활성화)."""
    try:
        import aiomysql
        pool = await aiomysql.create_pool(
            host=settings.MYSQL_HOST,
            port=settings.MYSQL_PORT,
            user=settings.MYSQL_USER,
            password=settings.MYSQL_PASSWORD,
            db=settings.MYSQL_DB,
            autocommit=False,
            minsize=1,
            maxsize=5,
            connect_timeout=5,
        )
        log.info("MySQL pool connected host=%s db=%s", settings.MYSQL_HOST, settings.MYSQL_DB)
        return pool
    except Exception as exc:
        log.warning("MySQL 연결 실패 — SectionService 비활성화: %s", exc)
        return None


async def build_services(settings: Settings) -> dict[str, Any]:
    from app.mock.site_config_mock import SiteConfigMock
    from app.repositories.scan_repo_memory import ScanRepositoryMemory

    scan_repo = ScanRepositoryMemory()
    site_config = SiteConfigMock()

    if settings.ANALYSIS_MOCK_MODE:
        from app.mock.analysis_server_mock import AnalysisServerMock
        analysis = AnalysisServerMock()
    else:
        from app.real.analysis_server_real import AnalysisServerReal, resolve_sss_url
        sss_url = resolve_sss_url(settings.SSS_MODE, settings.SSS_BASE_URL)
        log.info("ANALYSIS_MOCK_MODE=false — AnalysisServerReal SSS_MODE=%s url=%s", settings.SSS_MODE, sss_url)
        analysis = AnalysisServerReal(sss_url)

    if settings.DEVICE_MOCK_MODE:
        from app.mock.jetson_client_mock import JetsonClientMock
        from app.mock.mqtt_publisher_mock import MqttPublisherMock

        mqtt = MqttPublisherMock()
        await mqtt.connect()
        jetson = JetsonClientMock(mqtt)
    else:
        log.info("DEVICE_MOCK_MODE=false — MQTT + Jetson Real")
        from app.real.jetson_client_real import JetsonClientReal
        from app.real.mqtt_publisher_real import MqttPublisherReal

        mqtt = MqttPublisherReal(
            settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT,
            username=settings.MQTT_USERNAME,
            password=settings.MQTT_PASSWORD,
        )
        await mqtt.connect()
        jetson = JetsonClientReal(
            mqtt,
            plotter_id=settings.MQTT_PLOTTER_ID,
            timeout=settings.MQTT_RESPONSE_TIMEOUT,
        )

    queue_service = QueueService(mock_mode=settings.DEVICE_MOCK_MODE)
    await queue_service.connect(settings.REDIS_HOST, settings.REDIS_PORT)

    # MySQL + SectionService — sections.py CRUD 용
    db_pool = await _build_mysql_pool(settings)
    section_service = None
    if db_pool is not None:
        from app.repositories.section_repo_mysql import SectionRepositoryMySQL
        from app.services.section_service import SectionService
        section_service = SectionService(SectionRepositoryMySQL(db_pool))

    plotter_service = PlotterService(jetson)
    motion_service = MotionService(
        jetson=jetson,
        analysis=analysis,
        queue_service=queue_service,
        settings=settings,
        scan_repo=scan_repo,
        site_config=site_config,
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
        "db_pool": db_pool,
        "section_service": section_service,
    }


async def dispose_services(services: dict[str, Any]) -> None:
    motion = services.get("motion_service")
    if motion is not None:
        await motion.shutdown()
    queue = services.get("queue_service")
    if queue is not None:
        await queue.disconnect()
    mqtt = services.get("mqtt")
    if mqtt is not None:
        await mqtt.disconnect()
    db_pool = services.get("db_pool")
    if db_pool is not None:
        db_pool.close()
        await db_pool.wait_closed()
        log.info("MySQL pool closed")


def get_motion_service(request: Request) -> MotionService:
    return request.app.state.services["motion_service"]


def get_plotter_service(request: Request) -> PlotterService:
    return request.app.state.services["plotter_service"]


def get_queue_service(request: Request) -> QueueService:
    return request.app.state.services["queue_service"]
