"""기업 분석 서버 호출용 플로터 제어 서비스.

JetsonClient 인터페이스를 그대로 위임하되,
position == "HOME" 같은 키워드 처리는 본 레이어에서 수행한다.
"""
from __future__ import annotations

from typing import Any

from app.services.interfaces.jetson_client_interface import JetsonClientInterface


class PlotterService:
    def __init__(self, jetson: JetsonClientInterface):
        self.jetson = jetson

    async def stop(self) -> dict[str, Any]:
        ok_stop = await self.jetson.stop()
        ok_home = await self.jetson.home()
        return {"success": ok_stop and ok_home, "stopped": ok_stop, "homed": ok_home}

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
            ok = await self.jetson.set_position(f"SECTION:{section_no}")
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
        return await self.jetson.shot_image()
