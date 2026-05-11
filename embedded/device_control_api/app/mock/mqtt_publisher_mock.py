"""Mock MQTT publisher — 발행 내용을 로그로만 출력."""
from __future__ import annotations

import logging
from typing import Any

from app.services.interfaces.mqtt_publisher_interface import MqttPublisherInterface

log = logging.getLogger(__name__)


class MqttPublisherMock(MqttPublisherInterface):
    async def connect(self) -> None:
        log.info("[mock] mqtt connect")

    async def disconnect(self) -> None:
        log.info("[mock] mqtt disconnect")

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        log.info("[mock] mqtt publish topic=%s payload=%s", topic, payload)
