"""관리자 도메인 Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AdminRepositoryInterface(ABC):
    # ===== users =====

    @abstractmethod
    async def find_users(self, site_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def get_user_by_id(self, user_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def get_user_by_username(self, username: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def insert_user(self, user: dict[str, Any]) -> None: ...

    @abstractmethod
    async def update_user(self, user_id: str, fields: dict[str, Any]) -> int: ...

    @abstractmethod
    async def update_user_password(
        self, user_id: str, password_hash: str, is_first_login: bool
    ) -> int: ...

    @abstractmethod
    async def update_last_login(self, user_id: str) -> None: ...

    # ===== zones =====

    @abstractmethod
    async def find_zones_by_site(self, site_id: str) -> list[dict[str, Any]]: ...

    # ===== zone_permissions =====

    @abstractmethod
    async def find_user_zone_permissions(self, user_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_zone_permissions_by_user_ids(
        self, user_ids: list[str]
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def insert_zone_permission(
        self, user_id: str, zone_id: str, granted_by: str
    ) -> None: ...

    @abstractmethod
    async def delete_zone_permission(self, user_id: str, zone_id: str) -> int: ...

    # ===== skus =====

    @abstractmethod
    async def find_skus(
        self, site_id: str, keyword: str | None = None, skip: int = 0, limit: int = 20
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_skus(self, site_id: str, keyword: str | None = None) -> int: ...

    @abstractmethod
    async def insert_sku(self, sku: dict[str, Any]) -> None: ...

    @abstractmethod
    async def update_sku(self, sku_id: str, fields: dict[str, Any]) -> int: ...

    # ===== capacity_settings =====

    @abstractmethod
    async def find_capacity_settings(
        self, site_id: str, sku_id: str | None = None
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def upsert_capacity(
        self,
        site_id: str,
        sku_id: str,
        section_id: int | None,
        standard_qty: int,
        updated_by: str,
    ) -> None: ...

    # ===== alert_settings =====

    @abstractmethod
    async def find_alert_settings(self, site_id: str) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def update_alert_setting(
        self,
        site_id: str,
        alert_type: str,
        threshold_value: int,
        is_active: bool,
        updated_by: str,
    ) -> int: ...

    # ===== password_reset_requests =====

    @abstractmethod
    async def get_user_by_username_or_email(self, identifier: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def find_pending_reset_request_by_user_id(self, user_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def insert_password_reset_request(self, data: dict[str, Any]) -> None: ...

    @abstractmethod
    async def find_password_reset_requests(
        self, status: str, skip: int, limit: int
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_password_reset_requests(self, status: str) -> int: ...

    @abstractmethod
    async def get_password_reset_request_by_id(self, request_id: str) -> dict[str, Any] | None: ...

    @abstractmethod
    async def complete_password_reset_request(
        self, request_id: str, completed_by: str
    ) -> int: ...

    # ===== sections (FE Q-6) =====

    @abstractmethod
    async def find_section_master_by_id(self, section_id: int) -> dict[str, Any] | None: ...

    @abstractmethod
    async def find_section_masters(
        self, site_id: str, zone_id: str | None = None
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def insert_section_master(self, payload: dict[str, Any]) -> int: ...

    @abstractmethod
    async def upsert_plotter_section(
        self, plotter_id: str, section_id: int, section_no: int, priority: int = 1
    ) -> None: ...

    @abstractmethod
    async def update_section_master(self, section_id: int, fields: dict[str, Any]) -> bool: ...

    @abstractmethod
    async def section_exists(self, section_id: int) -> bool: ...

    @abstractmethod
    async def delete_section_master(self, section_id: int) -> int: ...
