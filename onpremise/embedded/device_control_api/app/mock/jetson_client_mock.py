"""Mock Jetson client — MQTT 발행은 Mock 으로 통과시키고 더미 응답 반환."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.services.interfaces.jetson_client_interface import JetsonClientInterface
from app.services.interfaces.mqtt_publisher_interface import MqttPublisherInterface

log = logging.getLogger(__name__)


# JPEG SOI + JFIF APP0 + 패딩 + EOI. 엄격한 디코더에서는 손상으로 인식할 수 있으나
# Mock 모드 placeholder 로 충분하다. base64 / grayscale 아님.
_MOCK_JPEG: bytes = (
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    + b"\x00" * 32
    + b"\xff\xd9"
)


class JetsonClientMock(JetsonClientInterface):
    def __init__(self, mqtt: MqttPublisherInterface):
        self._mqtt = mqtt
        self._x = 0
        self._y = 0

    async def home(self) -> bool:
        log.info("[mock] jetson homing")
        await self._mqtt.publish("plotter/cmd", {"action": "homing", "param": {}})
        await asyncio.sleep(0.05)
        self._x, self._y = 0, 0
        return True

    async def set_home(self) -> bool:
        log.info("[mock] jetson set_home — position register reset to (0,0)")
        await self._mqtt.publish("plotter/cmd", {"action": "set_home", "param": {}})
        await asyncio.sleep(0.05)
        self._x, self._y = 0, 0
        return True

    async def stop(self) -> bool:
        log.info("[mock] jetson stop")
        await self._mqtt.publish("plotter/cmd", {"action": "stop", "param": {}})
        await asyncio.sleep(0.05)
        return True

    async def move(self, direction: str, distance_mm: int) -> bool:
        log.info("[mock] jetson move dir=%s dist=%s", direction, distance_mm)
        await self._mqtt.publish("plotter/cmd", {
            "action": "goto_xy",
            "param": {"dir": direction, "dist": distance_mm},
        })
        await asyncio.sleep(0.05)
        return True

    async def set_position(self, position: str) -> bool:
        log.info("[mock] jetson set_position position=%s", position)
        await self._mqtt.publish("plotter/cmd", {
            "action": "goto_sec",
            "param": {"type": "SECTION", "num": position},
        })
        await asyncio.sleep(0.05)
        return True

    async def move_z(self, direction: str, distance_mm: float) -> bool:
        log.info("[mock] jetson move_z dir=%s dist=%s", direction, distance_mm)
        await self._mqtt.publish("plotter/cmd", {
            "action": "move_z",
            "param": {"dir": direction, "dist": distance_mm},
        })
        await asyncio.sleep(0.05)
        return True

    async def z_home(self) -> bool:
        log.info("[mock] jetson z_home — Z축 원점 복귀")
        await self._mqtt.publish("plotter/cmd", {"action": "z_home", "param": {}})
        await asyncio.sleep(0.05)
        return True

    async def get_position(self) -> dict[str, Any]:
        return {"p_x": self._x, "p_y": self._y, "bool": True}

    async def shot_image(self) -> bytes:
        log.info("[mock] jetson shot_image")
        await self._mqtt.publish("plotter/cmd", {"action": "snap", "param": {}})
        await asyncio.sleep(0.1)
        return _MOCK_JPEG
