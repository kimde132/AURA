"""인증 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AuthServiceInterface(ABC):
    @abstractmethod
    async def login(self, username: str, password: str) -> dict[str, Any]: ...

    @abstractmethod
    async def logout(self, user_id: str) -> None: ...

    @abstractmethod
    async def change_password(
        self, user_id: str, current_password: str, new_password: str
    ) -> None: ...
