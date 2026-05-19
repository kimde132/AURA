"""관리자 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models.admin import (
    AdminUsersResponse,
    CapacitySettingsResponse,
    CreateSkuResponse,
    CreateUserResponse,
    ResetPasswordResponse,
    ResetRequestResponse,
    ResetRequestsResponse,
    SkusResponse,
    UserPermissionsResponse,
)


class AdminServiceInterface(ABC):
    # ===== users =====

    @abstractmethod
    async def list_users(self, site_id: str) -> AdminUsersResponse: ...

    @abstractmethod
    async def create_user(
        self,
        username: str,
        email: str,
        role: str,
        site_id: str,
        created_by: str,
    ) -> CreateUserResponse: ...

    @abstractmethod
    async def update_user(self, user_id: str, fields: dict[str, Any]) -> None: ...

    @abstractmethod
    async def reset_password(self, user_id: str) -> ResetPasswordResponse: ...

    # ===== zone_permissions =====

    @abstractmethod
    async def get_user_permissions(self, user_id: str) -> UserPermissionsResponse: ...

    @abstractmethod
    async def grant_zone_permissions(
        self, user_id: str, zone_ids: list[str], granted_by: str
    ) -> None: ...

    @abstractmethod
    async def revoke_zone_permission(self, user_id: str, zone_id: str) -> None: ...

    # ===== skus =====

    @abstractmethod
    async def list_skus(
        self,
        site_id: str,
        keyword: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> SkusResponse: ...

    @abstractmethod
    async def create_sku(self, site_id: str, sku_data: dict[str, Any]) -> CreateSkuResponse: ...

    # ===== capacity_settings =====

    @abstractmethod
    async def list_capacity_settings(
        self, site_id: str, sku_id: str | None = None
    ) -> CapacitySettingsResponse: ...

    @abstractmethod
    async def update_capacity(
        self,
        site_id: str,
        sku_id: str,
        section_id: int | None,
        standard_qty: int,
        updated_by: str,
    ) -> None: ...

    # ===== password_reset_requests =====

    @abstractmethod
    async def list_password_reset_requests(
        self, status: str, page: int, limit: int
    ) -> ResetRequestsResponse: ...

    @abstractmethod
    async def complete_password_reset_request(
        self, request_id: str, completed_by: str
    ) -> ResetRequestResponse: ...

    # ===== sections (FE Q-6) =====
    # 반환 타입은 SectionAdminItem / SectionAdminListResponse — 순환 import 회피 위해 forward ref/Any 사용.
    # 실제 구현체는 BaseModel 인스턴스 반환.

    @abstractmethod
    async def list_sections(
        self, site_id: str, zone_id: str | None = None
    ) -> Any: ...

    @abstractmethod
    async def get_section(self, section_id: int) -> Any: ...

    @abstractmethod
    async def create_section(self, payload: Any) -> Any: ...

    @abstractmethod
    async def update_section(self, section_id: int, payload: Any) -> Any: ...

    @abstractmethod
    async def delete_section(self, section_id: int) -> None: ...
