"""Real Jetson 클라이언트 — MQTT plotter/cmd 발행 + plotter/res T_ID 매칭.

paho-mqtt 콜백은 paho 백그라운드 스레드에서 실행된다.
asyncio.Future 는 이벤트 루프 스레드에서만 안전하게 조작할 수 있으므로
`loop.call_soon_threadsafe` 를 통해 Future 를 resolve 한다.

액션별 MQTT 매핑 (mqtt_api.md 기준):
  home         → action="homing"      param={}   # (0,0)으로 XY 물리 이동
  set_home     → action="set_home"    param={}   # 현재 위치를 (0,0)으로 소프트 리셋
  move         → action="goto_xy"     param={dir, dist}
  move_z       → action="move_z"      param={dir, dist}
  z_home       → action="z_home"      param={}   # Z축 원점 복귀 (리미트 스위치)
  set_position → action="goto_sec"    param={type, num}
  get_position → action="get_position" param={}
  shot_image   → action="snap"        param={}

snap 흐름:
  1) MQTT snap cmd 발행 → plotter/res 대기 (T_ID 매칭, 10초 타임아웃)
  2) bool=true → image_name 추출 / bool=false → 예외
  3) POST /internal/snap 으로 Jetson 이 이미지 업로드 → Future resolve (30초 타임아웃)
  4) JPEG 바이너리 반환
"""
from __future__ import annotations

import asyncio
import logging
import os
import threading
import uuid
from typing import Any

from app.services.interfaces.jetson_client_interface import JetsonClientInterface
from app.services.interfaces.mqtt_publisher_interface import MqttPublisherInterface

log = logging.getLogger(__name__)

_CMD_TOPIC = "plotter/cmd"
_SNAP_HTTP_TIMEOUT: float = 30.0   # POST /internal/snap 이미지 수신 대기 (초)

# mqtt_api.md §11-2 권장값 기반. goto_sec/goto_xy는 이동 거리에 따라 수십 초 소요.
_ACTION_TIMEOUTS: dict[str, float] = {
    "goto_sec":    60.0,
    "goto_xy":     60.0,
    "homing":      30.0,
    "snap":        10.0,
    "z_home":      12.0,    # plotter 측 z_home_timeout_s_=8.0s + MQTT/serial 마진. 5.0s 였을 때 DCA 가 먼저 timeout → _z_home_safe 가 흡수해서 Z 누적오차 reset 누락 (시연 중 발견).
    "move_z":       5.0,
    "stop":         3.0,
    "set_home":     3.0,
    "get_position": 3.0,
}
_DEFAULT_TIMEOUT: float = 10.0

# Local 검증용 플로터 mock — MQTT round-trip 자체를 우회. SSS_DEMO_STUB 와 동일 패턴.
# true  → _send_and_wait 가 canned success 즉시 반환. 위쪽 sync/async 흐름은 그대로 검증.
# false → 실제 MQTT publish + plotter/res 콜백 대기 (production 기본).
# 한계: paho 콜백 threading + T_ID 매칭 메커니즘은 우회됨 — 그쪽 검증 필요 시 false 로.
_PLOTTER_MOCK_MODE = os.getenv("PLOTTER_MOCK_MODE", "false").lower() in {"true", "1", "yes"}

# 액션별 canned 응답 — JetsonClient 메서드가 res.get(...) 으로 읽는 필드만 채움.
_MOCK_RESPONSES: dict[str, dict[str, Any]] = {
    "homing":       {"bool": True},
    "set_home":     {"bool": True},
    "stop":         {"bool": True},
    "goto_xy":      {"bool": True},
    "goto_sec":     {"bool": True},
    "move_z":       {"bool": True},
    "z_home":       {"bool": True},
    "get_position": {"bool": True, "p_x": 0.0, "p_y": 0.0},
    "snap":         {"bool": True, "image_name": "mock-image", "ext": "jpeg"},
}

# SOI(ffd8) + EOI(ffd9) 만 — 최소 valid JPEG byte sequence. BE 가 binary 로 forward 만
# 하므로 decoder 통과 여부와 무관, 흐름 검증 목적.
_MOCK_JPEG_BYTES: bytes = b"\xff\xd8\xff\xd9"


class MqttTimeoutError(TimeoutError):
    pass


class JetsonClient(JetsonClientInterface):
    def __init__(
        self,
        mqtt: MqttPublisherInterface,
        plotter_id: str = "plotter-1",
        timeout: float = _DEFAULT_TIMEOUT,
    ) -> None:
        self._mqtt = mqtt
        self._plotter_id = plotter_id
        self._default_timeout = timeout
        self._pending: dict[str, asyncio.Future] = {}       # T_ID → MQTT 응답 Future
        self._image_pending: dict[str, asyncio.Future] = {}  # image_name → JPEG bytes Future
        self._image_buffer: dict[str, bytes] = {}            # 早着 HTTP 이미지 (Future 등록 전 도착분)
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
        return str(uuid.uuid4())

    async def _send_and_wait(
        self, action: str, param: dict[str, Any]
    ) -> dict[str, Any]:
        if self._loop is None:
            self._loop = asyncio.get_running_loop()

        if _PLOTTER_MOCK_MODE:
            # MQTT publish/subscribe + paho callback + T_ID 매칭 우회.
            t_id = self._new_tid()
            resp = dict(_MOCK_RESPONSES.get(action, {"bool": True}))
            resp["T_ID"] = t_id
            log.info("[PLOTTER MOCK] %s T_ID=%s param=%s → bool=%s",
                     action, t_id, param, resp.get("bool"))
            return resp

        timeout = _ACTION_TIMEOUTS.get(action, self._default_timeout)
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
            return await asyncio.wait_for(asyncio.shield(fut), timeout=timeout)
        except asyncio.TimeoutError:
            with self._lock:
                self._pending.pop(t_id, None)
            raise MqttTimeoutError(
                f"action={action} T_ID={t_id} timed out after {timeout}s"
            )

    # ----- JetsonClientInterface 구현 -----

    async def home(self) -> bool:
        res = await self._send_and_wait("homing", {})
        return bool(res.get("bool"))

    async def set_home(self) -> bool:
        res = await self._send_and_wait("set_home", {})
        return bool(res.get("bool"))

    async def stop(self) -> bool:
        res = await self._send_and_wait("stop", {})
        return bool(res.get("bool"))

    async def move(self, direction: str, distance_mm: int) -> bool:
        res = await self._send_and_wait("goto_xy", {
            "dir": direction,
            "dist": float(distance_mm),
        })
        return bool(res.get("bool"))

    async def move_z(self, direction: str, distance_mm: float) -> bool:
        res = await self._send_and_wait("move_z", {
            "dir": direction,
            "dist": float(distance_mm),
        })
        return bool(res.get("bool"))

    async def z_home(self) -> bool:
        res = await self._send_and_wait("z_home", {})
        return bool(res.get("bool"))

    async def set_position(self, position: str) -> bool:
        res = await self._send_and_wait("goto_sec", {
            "type": "SECTION",
            "num": position,
        })
        return bool(res.get("bool"))

    async def get_position(self) -> dict[str, Any]:
        res = await self._send_and_wait("get_position", {})
        return {
            "p_x": res.get("p_x", 0.0),
            "p_y": res.get("p_y", 0.0),
            "bool": res.get("bool", False),
        }

    async def shot_image(self) -> bytes:
        if self._loop is None:
            self._loop = asyncio.get_running_loop()

        # 1) MQTT snap 명령 → plotter/res 대기 (timeout=self._timeout)
        res = await self._send_and_wait("snap", {})
        if not res.get("bool"):
            raise RuntimeError(f"snap MQTT 응답 bool=false: {res}")

        image_name = res.get("image_name")
        if not image_name:
            raise RuntimeError("snap MQTT 응답에 image_name 없음")

        log.info("snap OK image=%s.%s — 이미지 확인", image_name, res.get("ext"))

        if _PLOTTER_MOCK_MODE:
            # HTTP /internal/snap 콜백 우회 — canned bytes 즉시 반환.
            log.info("[PLOTTER MOCK] snap image=%s — canned %d bytes 반환",
                     image_name, len(_MOCK_JPEG_BYTES))
            return _MOCK_JPEG_BYTES

        # 2) ADR-022: Jetson은 HTTP를 MQTT보다 먼저 전송한다.
        #    MQTT 응답 처리 전에 HTTP가 이미 도착해 _image_buffer에 적재됐을 수 있음.
        if image_name in self._image_buffer:
            jpeg = self._image_buffer.pop(image_name)
            log.info("snap image_name=%s 버퍼에서 즉시 반환 (%d bytes)", image_name, len(jpeg))
            return jpeg

        # 3) HTTP가 아직 미도착인 경우 Future를 등록하고 대기
        fut: asyncio.Future[bytes] = self._loop.create_future()
        self._image_pending[image_name] = fut
        try:
            jpeg = await asyncio.wait_for(fut, timeout=_SNAP_HTTP_TIMEOUT)
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"HTTP 이미지 업로드 타임아웃 image_name={image_name}"
            )
        finally:
            self._image_pending.pop(image_name, None)

        return jpeg
