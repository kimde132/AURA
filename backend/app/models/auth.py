"""인증 도메인 Response 모델.

POST /auth/login, /auth/logout, PATCH /auth/password 의 요청 바디는
라우터(api/v1/auth.py) 내부에 인라인으로 정의되어 있다 (LoginRequest 등).
"""
from __future__ import annotations

from pydantic import BaseModel


# ---------- POST /auth/login ----------

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    is_first_login: bool


# ---------- POST /auth/password-reset-requests ----------

class PasswordResetRequestResponse(BaseModel):
    request_id: str
    submitted_at: str   # ISO8601 'Z' 포맷 string (service 측 strftime 적용)


# ---------- GET /auth/me ----------

class UserMe(BaseModel):
    """현재 로그인한 사용자 정보."""
    user_id: str
    name: str
    email: str
    role: str


class AccessScope(BaseModel):
    """사용자의 데이터 접근 범위 (4단계 계층: customers → regions → sites → zones)."""
    site_id: str | None = None
    site_name: str | None = None
    customer_ids: list[str] | None = None
    customer_names: list[str] | None = None
    region_ids: list[str] | None = None
    region_names: list[str] | None = None
    warehouse_ids: list[str] | None = None
    warehouse_names: list[str] | None = None
    zone_ids: list[str] | None = None


class MeResponse(BaseModel):
    user: UserMe
    access_scope: AccessScope
