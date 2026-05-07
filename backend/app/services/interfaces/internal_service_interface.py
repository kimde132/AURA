"""내부 수신 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class InternalServiceInterface(ABC):
    @abstractmethod
    async def process_scan_result(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    @abstractmethod
    async def update_scan_item(self, payload: dict[str, Any]) -> dict[str, Any]: ...
