"""Jetson(플로터) 명령 인터페이스.

내부적으로 MQTT 토픽 발행 + 응답 수신을 캡슐화한다 (embedded/docs/mqtt_api.md).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class JetsonClientInterface(ABC):
    @abstractmethod
    async def home(self) -> bool: ...

    @abstractmethod
    async def set_home(self) -> bool: ...

    @abstractmethod
    async def stop(self) -> bool: ...

    @abstractmethod
    async def move(self, direction: str, distance_mm: int) -> bool: ...

    @abstractmethod
    async def move_z(self, direction: str, distance_mm: float) -> bool: ...

    @abstractmethod
    async def z_home(self) -> bool: ...

    @abstractmethod
    async def set_position(self, position: str) -> bool: ...

    @abstractmethod
    async def get_position(self) -> dict[str, Any]: ...

    @abstractmethod
    async def shot_image(self) -> bytes: ...
