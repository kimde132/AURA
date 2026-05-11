"""인증 도메인 Response 모델.

POST /auth/login, /auth/logout, PATCH /auth/password 의 요청 바디는
라우터(api/v1/auth.py) 내부에 인라인으로 정의되어 있다 (LoginRequest 등).
본 모듈은 GET /auth/me 응답 스키마만 다룬다.
"""
from __future__ import annotations

from pydantic import BaseModel


# ---------- GET /auth/me ----------


class UserMe(BaseModel):
    """현재 로그인한 사용자 정보."""
    user_id: str
    name: str
    email: str
    role: str


class AccessScope(BaseModel):
    """사용자의 데이터 접근 범위."""
    site_id: str
    zone_ids: list[str]


class MeResponse(BaseModel):
    user: UserMe
    access_scope: AccessScope
