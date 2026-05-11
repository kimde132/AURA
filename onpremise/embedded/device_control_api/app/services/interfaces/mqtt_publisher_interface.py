"""MQTT 발행 인터페이스 (ADR-016 결정 4)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable


class MqttPublisherInterface(ABC):
    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def disconnect(self) -> None: ...

    @abstractmethod
    async def publish(self, topic: str, payload: dict[str, Any]) -> None: ...

    @abstractmethod
    def set_response_callback(
        self, callback: Callable[[dict[str, Any]], None]
    ) -> None: ...
