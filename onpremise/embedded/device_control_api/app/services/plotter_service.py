"""외부 클라이언트용 수동 플로터 제어 서비스 (대시보드 등).

JetsonClient 인터페이스를 그대로 위임하되,
position == "HOME" 같은 키워드 처리는 본 레이어에서 수행한다.
"""
from __future__ import annotations

import logging
from typing import Any

from app.services.interfaces.jetson_client_interface import JetsonClientInterface

log = logging.getLogger(__name__)


class PlotterService:
    def __init__(self, jetson: JetsonClientInterface):
        self.jetson = jetson

    async def stop(self) -> dict[str, Any]:
        # mqtt_api.md §9-3: stop → z_home → homing 순서 엄수 (z_home이 homing보다 반드시 먼저)
        ok_stop = False
        try:
            ok_stop = await self.jetson.stop()
        except Exception as exc:
            # stop 실패해도 z_home·homing은 반드시 실행
            log.error("stop MQTT 실패: %s", exc)
        try:
            await self.jetson.z_home()
        except Exception as exc:
            log.error("z_home MQTT 실패: %s", exc)
        ok_home = await self.jetson.home()  # home 예외는 호출부로 전파
        return {"success": ok_stop and ok_home, "stopped": ok_stop, "homing_success": ok_home}

    async def move(self, direction: str, distance_mm: int) -> dict[str, Any]:
        ok = await self.jetson.move(direction, distance_mm)
        return {"success": ok, "direction": direction, "distance_mm": distance_mm}

    async def move_z(self, direction: str, distance_mm: float) -> dict[str, Any]:
        ok = await self.jetson.move_z(direction, distance_mm)
        return {"success": ok, "direction": direction, "distance_mm": distance_mm}

    async def set_position_by_type(
        self,
        position_type: str,
        section_no: int | None = None,
        section_id: int | None = None,
        x_mm: float | None = None,
        y_mm: float | None = None,
        z_mm: float | None = None,
    ) -> dict[str, Any]:
        pt = position_type.upper()
        if pt == "HOME":
            ok = await self.jetson.home()
            return {"success": ok, "position_type": "HOME"}
        if pt == "SECTION":
            ok = await self.jetson.set_position(str(section_no))
            # success는 MQTT bool만 기준. x/y/z null은 HW팀 실측 전 정상 케이스.
            return {
                "success": ok,
                "position_type": "SECTION",
                "section_id": section_id,
                "section_no": section_no,
                "x_mm": x_mm,
                "y_mm": y_mm,
                "z_mm": z_mm,
            }
        # CUSTOM — 추후 정의
        return {"success": False, "position_type": pt, "message": "미구현"}

    async def get_position(self) -> dict[str, Any]:
        return await self.jetson.get_position()

    async def shot_image(self) -> bytes:
        jpeg = await self.jetson.shot_image()
        # mqtt_api.md §9-9: snap 직후 z_home 필수 — 누적 오차 리셋
        try:
            await self.jetson.z_home()
        except Exception as exc:
            log.error("snap 후 z_home 실패: %s", exc)
        return jpeg
