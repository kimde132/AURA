"""인증 서비스 - 로그인·로그아웃·비밀번호 변경."""
from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.services.interfaces.auth_service_interface import AuthServiceInterface


class AuthService(AuthServiceInterface):
    def __init__(self, repo: AdminRepositoryInterface):
        self.repo = repo

    async def login(self, username: str, password: str) -> dict[str, Any]:
        user = await self.repo.get_user_by_username(username)
        if not user or not user.get("is_active"):
            raise ValueError("아이디 또는 비밀번호가 올바르지 않습니다.")
        if not verify_password(password, user["password_hash"]):
            raise ValueError("아이디 또는 비밀번호가 올바르지 않습니다.")

        token = create_access_token({
            "sub": user["user_id"],
            "site_id": user["site_id"],
            "role": user["role"],
        })
        await self.repo.update_last_login(user["user_id"])
        await self.repo.session.commit()

        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": settings.JWT_EXPIRE,
            "is_first_login": bool(user.get("is_first_login")),
        }

    async def logout(self, user_id: str) -> None:
        """현재 무상태 JWT 사용 - blacklist 미구현. 추후 Redis로 무효화 추가."""
        return None

    async def change_password(
        self, user_id: str, current_password: str, new_password: str
    ) -> None:
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("사용자를 찾을 수 없습니다.")
        if not verify_password(current_password, user["password_hash"]):
            raise ValueError("현재 비밀번호가 일치하지 않습니다.")

        await self.repo.update_user_password(
            user_id, hash_password(new_password), is_first_login=False
        )
        await self.repo.session.commit()
