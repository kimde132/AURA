"""Mock MQTT publisher — 발행 내용을 로그로만 출력."""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.services.interfaces.mqtt_publisher_interface import MqttPublisherInterface

log = logging.getLogger(__name__)


class MqttPublisherMock(MqttPublisherInterface):
    async def connect(self) -> None:
        log.info("[mock] mqtt connect")

    async def disconnect(self) -> None:
        log.info("[mock] mqtt disconnect")

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        log.info("[mock] mqtt publish topic=%s payload=%s", topic, payload)

    def set_response_callback(
        self, callback: Callable[[dict[str, Any]], None]
    ) -> None:
        pass  # Mock은 응답 없음 — JetsonClientMock이 즉시 더미 응답 반환
