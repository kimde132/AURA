"""MQTT 클라이언트 (paho-mqtt v2 기반).

Mosquitto 브로커에 연결하여 임베디드(plotter)와 양방향 메시지를 주고받는다.
설정값은 `app.core.config.settings.MQTT_BROKER_HOST/PORT`에서 읽는다.

paho-mqtt는 자체 백그라운드 스레드에서 네트워크 루프를 돌린다 (`loop_start()`).
publish는 thread-safe하므로 asyncio 코루틴에서 그대로 호출해도 된다.
구독/응답 매칭은 이후 단계에서 추가.
"""
from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from app.core.config import settings

logger = logging.getLogger(__name__)


class MQTTClient:
    """MQTT 연결/발행 책임을 가진 어댑터."""

    def __init__(self, host: str, port: int) -> None:
        self._host = host
        self._port = port
        self._client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id=f"backend-{uuid.uuid4().hex[:8]}",
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect

    def _on_connect(self, _client, _userdata, _flags, reason_code, _properties=None) -> None:
        if reason_code == 0:
            logger.info("MQTT 연결 성공: %s:%d", self._host, self._port)
        else:
            logger.warning("MQTT 연결 실패 reason_code=%s", reason_code)

    def _on_disconnect(self, _client, _userdata, _flags, reason_code, _properties=None) -> None:
        logger.info("MQTT 연결 해제 reason_code=%s", reason_code)

    async def connect(self) -> None:
        # connect_async + loop_start: 백그라운드 스레드에서 (재)연결 및 keepalive 처리
        self._client.connect_async(self._host, self._port, keepalive=60)
        self._client.loop_start()

    async def disconnect(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()

    async def publish(self, topic: str, payload: Any, qos: int = 1) -> None:
        if isinstance(payload, (dict, list)):
            data: bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        elif isinstance(payload, str):
            data = payload.encode("utf-8")
        elif isinstance(payload, (bytes, bytearray)):
            data = bytes(payload)
        else:
            raise TypeError(f"지원하지 않는 payload 타입: {type(payload).__name__}")

        info = self._client.publish(topic, data, qos=qos)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish 실패 rc={info.rc}")


_client: MQTTClient | None = None


async def connect() -> None:
    """앱 기동 시 1회 호출하여 클라이언트 생성."""
    global _client
    _client = MQTTClient(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT)
    await _client.connect()


async def disconnect() -> None:
    """앱 종료 시 연결 정리."""
    global _client
    if _client is not None:
        await _client.disconnect()
        _client = None


def get_client() -> MQTTClient:
    """MQTT 클라이언트 반환. connect() 이후에만 호출 가능."""
    if _client is None:
        raise RuntimeError("MQTT가 아직 연결되지 않았습니다.")
    return _client
