"""관리자 도메인 Request/Response 모델."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


UserRole = Literal["super_admin", "ops_manager", "field_manager", "ai_monitor"]


# ---------- Shared: zone permission entry (used by users / user permissions) ----------

class ZonePermission(BaseModel):
    zone_id: str
    zone_name: str


# ---------- GET /admin/users ----------

class AdminUserItem(BaseModel):
    user_id: str
    username: str
    display_name: str | None = None
    email: str
    role: UserRole
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime
    zone_permissions: list[ZonePermission] = []


class AdminUsersResponse(BaseModel):
    items: list[AdminUserItem]


# ---------- POST /admin/users ----------

class CreateUserRequest(BaseModel):
    username: str
    email: str
    role: UserRole
    site_id: str


class CreateUserResponse(BaseModel):
    user_id: str
    username: str
    temporary_password: str


# ---------- POST /admin/users/{user_id}/reset-password ----------

class ResetPasswordResponse(BaseModel):
    user_id: str
    username: str
    temporary_password: str


# ---------- PATCH /admin/users/{user_id} ----------

class UpdateUserRequest(BaseModel):
    email: str | None = None
    is_active: bool | None = None


# ---------- GET /admin/users/{user_id}/permissions ----------

class UserPermissionsResponse(BaseModel):
    user_id: str
    zone_permissions: list[ZonePermission]


# ---------- POST /admin/users/{user_id}/permissions ----------

class GrantZonePermissionsRequest(BaseModel):
    zone_ids: list[str]


# ---------- GET /admin/skus ----------

class SkuItem(BaseModel):
    sku_id: str
    sku_code: str
    sku_name: str
    category: str | None = None
    unit: str | None = None
    width_mm: float | None = None
    depth_mm: float | None = None
    height_mm: float | None = None
    safety_stock: int
    is_active: bool


class SkusResponse(BaseModel):
    items: list[SkuItem]
    total_count: int


# ---------- POST /admin/skus ----------

class CreateSkuRequest(BaseModel):
    sku_code: str
    sku_name: str
    category: str | None = None
    unit: str | None = None
    width_mm: float | None = None
    depth_mm: float | None = None
    height_mm: float | None = None
    safety_stock: int = 0


class CreateSkuResponse(BaseModel):
    sku_id: str
    sku_name: str


# ---------- GET /admin/capacity-settings ----------

class CapacitySettingItem(BaseModel):
    sku_id: str
    sku_name: str
    section_id: int | None = None      # NULL 이면 SKU 전체 기준
    standard_qty: int
    updated_at: datetime


class CapacitySettingsResponse(BaseModel):
    items: list[CapacitySettingItem]


# ---------- PATCH /admin/capacity-settings ----------

class UpdateCapacityRequest(BaseModel):
    sku_id: str
    section_id: int | None = None      # NULL 이면 SKU 전체 기준
    standard_qty: int


# ---------- /admin/users/password-reset-requests ----------

class ResetRequestItem(BaseModel):
    request_id: str
    user_id: str | None = None
    username_or_email: str
    display_name: str | None = None
    status: str
    requested_at: str | None = None      # ISO8601 'Z' 포맷 string (service에서 strftime 적용)
    completed_at: str | None = None
    completed_by: str | None = None


class ResetRequestsResponse(BaseModel):
    items: list[ResetRequestItem]
    total_count: int


class ResetRequestResponse(BaseModel):
    request_id: str
    status: str
    completed_at: str | None = None


# ---------- /admin/sections (FE Q-6) ----------
# section은 sections + plotter_sections로 정규화되어 있어 (ADR-015) 응답·요청에서
# 두 테이블 필드가 평탄(flat)하게 합쳐진다. payload 시점에 plotter_id/section_no/priority가
# 있으면 plotter_sections에 INSERT, 없으면 sections만.

class SectionAdminItem(BaseModel):
    section_id: int
    section_name: str
    section_code: str
    zone_id: str
    section_no: int | None = None         # plotter_sections JOIN. plotter 매핑 없으면 None
    plotter_id: str | None = None
    priority: int | None = None
    x_mm: float | None = None
    y_mm: float | None = None
    z_mm: float | None = None
    camera_id: str | None = None
    last_scanned_at: datetime | None = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime | None = None


class SectionAdminListResponse(BaseModel):
    items: list[SectionAdminItem]


class CreateSectionAdminRequest(BaseModel):
    section_name: str
    zone_id: str
    section_no: int                       # plotter_sections.section_no. plotter 매핑 시 필수
    plotter_id: str | None = None         # 미지정 시 plotter_sections INSERT 안 함 (zone-only)
    section_code: str | None = None       # 미지정 시 S-{section_no} 자동 생성
    priority: int = 1
    x_mm: float | None = None
    y_mm: float | None = None
    z_mm: float | None = None
    camera_id: str | None = None


class UpdateSectionAdminRequest(BaseModel):
    section_name: str | None = None
    section_code: str | None = None
    section_no: int | None = None
    plotter_id: str | None = None
    priority: int | None = None
    x_mm: float | None = None
    y_mm: float | None = None
    z_mm: float | None = None
    camera_id: str | None = None
