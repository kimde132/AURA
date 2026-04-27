"""MQTT 클라이언트 (paho-mqtt 기반).

Mosquitto 브로커에 연결하여 Raspberry Pi와 양방향 메시지를 주고받는다.
설정값은 `app.core.config.settings.MQTT_BROKER_HOST/PORT`에서 읽는다.
"""
from __future__ import annotations

from app.core.config import settings


class MQTTClient:
    """MQTT 연결/구독/발행 책임을 가진 어댑터."""

    def __init__(self) -> None:
        self._host = settings.MQTT_BROKER_HOST
        self._port = settings.MQTT_BROKER_PORT
        # TODO: paho-mqtt 클라이언트 인스턴스 생성

    async def connect(self) -> None:
        # TODO: 브로커 연결 및 구독 토픽 등록
        pass

    async def disconnect(self) -> None:
        # TODO: 연결 해제 및 리소스 정리
        pass

    async def publish(self, topic: str, payload: bytes | str) -> None:
        # TODO: 메시지 발행
        pass
