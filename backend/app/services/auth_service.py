"""인증 서비스 - 로그인·로그아웃·비밀번호 변경."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from redis.asyncio import Redis

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.services.interfaces.auth_service_interface import AuthServiceInterface


class AuthService(AuthServiceInterface):
    def __init__(self, repo: AdminRepositoryInterface, redis: Redis):
        self.repo = repo
        self.redis = redis

    async def login(self, username: str, password: str) -> dict[str, Any]:
        user = await self.repo.get_user_by_username(username)
        if not user or not user.get("is_active"):
            raise ValueError("아이디 또는 비밀번호가 올바르지 않습니다.")
        if not verify_password(password, user["password_hash"]):
            raise ValueError("아이디 또는 비밀번호가 올바르지 않습니다.")

        tokeninfo = create_access_token({
            "sub": user["user_id"],
            "site_id": user["site_id"],
            "role": user["role"],
        })
        await self.repo.update_last_login(user["user_id"])
        await self.repo.session.commit()

        return {
            "access_token": tokeninfo["access_token"],
            "token_type": "bearer",
            "expires_in": settings.JWT_EXPIRE,
            "is_first_login": bool(user.get("is_first_login")),
        }

    async def logout(
        self,
        user_id: str,
        jti: str | None = None,
        exp: datetime | None = None,
    ) -> None:
        """JWT를 Redis blacklist에 등록하여 무효화.

        jti 또는 exp가 없으면(구토큰) 스킵 — 하위 호환.
        TTL은 토큰 만료 시점까지로 잡아 자연 정리되도록 한다.
        """
        if not jti or exp is None:
            return None
        ttl = int((exp - datetime.now(timezone.utc)).total_seconds())
        if ttl <= 0:
            return None
        await self.redis.setex(f"jwt:blacklist:{jti}", ttl, "1")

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

    async def get_me(self, user_id: str) -> dict[str, Any]:
        """현재 로그인 사용자 + 접근 가능 zone 목록 반환."""
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("사용자를 찾을 수 없습니다.")
        perms = await self.repo.find_user_zone_permissions(user_id)
        return {
            "user": {
                "user_id": user["user_id"],
                # display_name 우선, 없으면 username 으로 fallback
                "name": user.get("display_name") or user["username"],
                "email": user["email"],
                "role": user["role"],
            },
            "access_scope": {
                "site_id": user["site_id"],
                "zone_ids": [p["zone_id"] for p in perms],
            },
        }
