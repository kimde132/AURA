"""인증 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from app.models.auth import LoginResponse, MeResponse, PasswordResetRequestResponse


class AuthServiceInterface(ABC):
    @abstractmethod
    async def login(self, username: str, password: str) -> LoginResponse: ...

    @abstractmethod
    async def logout(
        self,
        user_id: str,
        jti: str | None = None,
        exp: datetime | None = None,
    ) -> None: ...

    @abstractmethod
    async def change_password(
        self, user_id: str, current_password: str, new_password: str
    ) -> None: ...

    @abstractmethod
    async def get_me(self, user_id: str) -> MeResponse: ...

    @abstractmethod
    async def create_password_reset_request(
        self, username_or_email: str
    ) -> PasswordResetRequestResponse: ...
