"""인증 서비스 - 로그인·로그아웃·비밀번호 변경."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from redis.asyncio import Redis

from app.core.config import settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.auth import (
    AccessScope,
    LoginResponse,
    MeResponse,
    PasswordResetRequestResponse,
    UserMe,
)
from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.services.interfaces.auth_service_interface import AuthServiceInterface


class AuthService(AuthServiceInterface):
    def __init__(self, repo: AdminRepositoryInterface, redis: Redis):
        self.repo = repo
        self.redis = redis

    async def login(self, username: str, password: str) -> LoginResponse:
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

        return LoginResponse(
            access_token=tokeninfo["access_token"],
            token_type="bearer",
            expires_in=settings.JWT_EXPIRE,
            is_first_login=bool(user.get("is_first_login")),
        )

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

    async def get_me(self, user_id: str) -> MeResponse:
        """현재 로그인 사용자 + 4단계 계층 접근 범위 반환.

        계층: customers → regions → sites(warehouses) → zones
        zone_permissions 행이 없으면 zone_ids=null (소속 warehouse 전체 접근으로 간주).
        """
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("사용자를 찾을 수 없습니다.")
        if user["role"] == "super_admin":
            all_zones = await self.repo.find_zones_by_site(user["site_id"])
            zone_ids = [z["zone_id"] for z in all_zones] if all_zones else None
        else:
            perms = await self.repo.find_user_zone_permissions(user_id)
            zone_ids = [p["zone_id"] for p in perms] if perms else None

        customer_id = user.get("customer_id")
        region_id = user.get("region_id")
        site_id = user.get("site_id")

        customer_name = user.get("customer_name")
        region_name = user.get("region_name")
        site_name = user.get("site_name")

        return MeResponse(
            user=UserMe(
                user_id=user["user_id"],
                name=user.get("display_name") or user["username"],
                email=user["email"],
                role=user["role"],
            ),
            access_scope=AccessScope(
                site_id=site_id,
                site_name=site_name,
                customer_ids=[customer_id] if customer_id else None,
                customer_names=[customer_name] if customer_name else None,
                region_ids=[region_id] if region_id else None,
                region_names=[region_name] if region_name else None,
                warehouse_ids=[site_id] if site_id else None,
                warehouse_names=[site_name] if site_name else None,
                zone_ids=zone_ids,
            ),
        )

    async def create_password_reset_request(
        self, username_or_email: str
    ) -> PasswordResetRequestResponse:
        """비밀번호 리셋 요청 생성.

        계정 존재 여부를 노출하지 않기 위해 사용자가 없어도 동일한 성공 응답 반환.
        """
        now = datetime.now(timezone.utc)
        fake_response = PasswordResetRequestResponse(
            request_id=str(uuid.uuid4()),
            submitted_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        )

        user = await self.repo.get_user_by_username_or_email(username_or_email)
        if user is None:
            return fake_response

        user_id = user["user_id"]
        existing = await self.repo.find_pending_reset_request_by_user_id(user_id)
        if existing:
            requested_at = existing["requested_at"]
            if hasattr(requested_at, "strftime"):
                submitted_at = requested_at.strftime("%Y-%m-%dT%H:%M:%SZ")
            else:
                submitted_at = str(requested_at)
            return PasswordResetRequestResponse(
                request_id=existing["request_id"],
                submitted_at=submitted_at,
            )

        request_id = str(uuid.uuid4())
        await self.repo.insert_password_reset_request({
            "request_id": request_id,
            "user_id": user_id,
            "username_or_email": username_or_email,
        })
        await self.repo.session.commit()

        return PasswordResetRequestResponse(
            request_id=request_id,
            submitted_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
