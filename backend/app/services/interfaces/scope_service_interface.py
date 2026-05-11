"""스코프(zones) 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ScopeServiceInterface(ABC):

    @abstractmethod
    async def get_zones(self, site_id: str) -> dict[str, Any]: ...
