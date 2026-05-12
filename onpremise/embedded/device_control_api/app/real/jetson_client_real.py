"""Real Jetson 클라이언트 — MQTT plotter/cmd 발행 + plotter/res T_ID 매칭.

paho-mqtt 콜백은 paho 백그라운드 스레드에서 실행된다.
asyncio.Future 는 이벤트 루프 스레드에서만 안전하게 조작할 수 있으므로
`loop.call_soon_threadsafe` 를 통해 Future 를 resolve 한다.

액션별 MQTT 매핑 (mqtt_api.md 기준):
  home         → action="home"        param={}
  move         → action="goto_xy"     param={dir, dist}
  set_position → action="goto_sec"    param={type, num}
  get_position → action="get_position" param={}
  shot_image   → action="snap"        param={}

snap 응답은 파일명(image_name, depth_name)만 포함.
이미지 본문 전송 방식은 미확정 (mqtt_api.md §6 TBD) — 현재 b"" 반환.
"""
from __future__ import annotations

import asyncio
import logging
import threading
import uuid
from typing import Any

from app.services.interfaces.jetson_client_interface import JetsonClientInterface
from app.services.interfaces.mqtt_publisher_interface import MqttPublisherInterface

log = logging.getLogger(__name__)

_CMD_TOPIC = "plotter/cmd"


class MqttTimeoutError(TimeoutError):
    pass


class JetsonClientReal(JetsonClientInterface):
    def __init__(
        self,
        mqtt: MqttPublisherInterface,
        plotter_id: str = "plotter-1",
        timeout: float = 10.0,
    ) -> None:
        self._mqtt = mqtt
        self._plotter_id = plotter_id
        self._timeout = timeout
        self._pending: dict[str, asyncio.Future] = {}
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        mqtt.set_response_callback(self._on_response)

    # ----- paho 스레드에서 호출됨 -----

    def _on_response(self, data: dict[str, Any]) -> None:
        t_id = data.get("T_ID")
        if not t_id:
            return
        with self._lock:
            fut = self._pending.pop(t_id, None)
        if fut is None or self._loop is None:
            return
        if not fut.done():
            self._loop.call_soon_threadsafe(fut.set_result, data)

    # ----- 내부 헬퍼 -----

    def _new_tid(self) -> str:
        return f"task-{uuid.uuid4().hex[:8]}"

    async def _send_and_wait(
        self, action: str, param: dict[str, Any]
    ) -> dict[str, Any]:
        if self._loop is None:
            self._loop = asyncio.get_running_loop()

        t_id = self._new_tid()
        fut: asyncio.Future = self._loop.create_future()
        with self._lock:
            self._pending[t_id] = fut

        try:
            await self._mqtt.publish(_CMD_TOPIC, {
                "T_ID": t_id,
                "P_ID": self._plotter_id,
                "action": action,
                "param": param,
            })
            return await asyncio.wait_for(asyncio.shield(fut), timeout=self._timeout)
        except asyncio.TimeoutError:
            with self._lock:
                self._pending.pop(t_id, None)
            raise MqttTimeoutError(
                f"action={action} T_ID={t_id} timed out after {self._timeout}s"
            )

    # ----- JetsonClientInterface 구현 -----

    async def home(self) -> bool:
        res = await self._send_and_wait("home", {})
        return bool(res.get("bool"))

    async def move(self, direction: str, distance_mm: int) -> bool:
        res = await self._send_and_wait("goto_xy", {
            "dir": direction,
            "dist": float(distance_mm),
        })
        return bool(res.get("bool"))

    async def set_position(self, position: str) -> bool:
        res = await self._send_and_wait("goto_sec", {
            "type": "SECTION",
            "num": position,
        })
        return bool(res.get("bool"))

    async def get_position(self) -> dict[str, Any]:
        res = await self._send_and_wait("get_position", {})
        data = res.get("data", {})
        return {
            "p_x": data.get("p_x", 0.0),
            "p_y": data.get("p_y", 0.0),
            "bool": data.get("bool", False),
        }

    async def shot_image(self) -> bytes:
        res = await self._send_and_wait("snap", {})
        log.info(
            "snap: image=%s.%s depth=%s.%s",
            res.get("image_name"), res.get("ext"),
            res.get("depth_name"), res.get("depth_ext"),
        )
        # 이미지 본문 전송 방식 미확정 (mqtt_api.md §6 TBD).
        # 파일명 로그 후 빈 바이트 반환 — 향후 S3/HTTP 전송 구현 시 교체.
        return b""
