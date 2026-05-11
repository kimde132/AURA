"""실제 MQTT 발행 구현체 (paho-mqtt v2 기반).

`MqttPublisherInterface` 의 Real 구현. Mosquitto 브로커에 연결하여
임베디드(plotter Jetson) 와 양방향 메시지를 주고받는다.

paho-mqtt 는 자체 백그라운드 스레드에서 네트워크 루프를 돌린다 (`loop_start()`).
publish 는 thread-safe 하므로 asyncio 코루틴에서 그대로 호출해도 된다.
구독·응답 매칭은 후속 작업에서 추가 (`plotter/res` 토픽).

원본: ad1d5bf `backend/app/infrastructure/mqtt/client.py` 의 MQTTClient.
ADR-016 결정 5 에 따라 device_control_api 로 이전됨.
"""
from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from app.services.interfaces.mqtt_publisher_interface import MqttPublisherInterface

logger = logging.getLogger(__name__)


class MqttPublisherReal(MqttPublisherInterface):
    """MQTT 연결·발행 책임을 가진 어댑터.

    인터페이스 계약상 `publish(topic, payload: dict)` 만 다루지만 내부적으로
    JSON 직렬화(utf-8) + qos=1 로 발행한다.
    """

    def __init__(self, host: str, port: int, *, qos: int = 1) -> None:
        self._host = host
        self._port = port
        self._qos = qos
        self._client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id=f"device-control-{uuid.uuid4().hex[:8]}",
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect

    # ----- paho 콜백 -----

    def _on_connect(
        self, _client, _userdata, _flags, reason_code, _properties=None,
    ) -> None:
        if reason_code == 0:
            logger.info("MQTT 연결 성공: %s:%d", self._host, self._port)
        else:
            logger.warning("MQTT 연결 실패 reason_code=%s", reason_code)

    def _on_disconnect(
        self, _client, _userdata, _flags, reason_code, _properties=None,
    ) -> None:
        logger.info("MQTT 연결 해제 reason_code=%s", reason_code)

    # ----- 인터페이스 구현 -----

    async def connect(self) -> None:
        # connect_async + loop_start: 백그라운드 스레드에서 (재)연결 및 keepalive 처리
        self._client.connect_async(self._host, self._port, keepalive=60)
        self._client.loop_start()

    async def disconnect(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        info = self._client.publish(topic, data, qos=self._qos)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish 실패 rc={info.rc}")
