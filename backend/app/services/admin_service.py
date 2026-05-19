"""관리자 서비스 - 사용자·SKU·권한·Capacity·Section 관리."""
from __future__ import annotations

import secrets
import uuid
from typing import Any

from fastapi import HTTPException, status

from app.core.security import hash_password
from app.models.admin import (
    AdminUserItem,
    AdminUsersResponse,
    CapacitySettingItem,
    CapacitySettingsResponse,
    CreateSectionAdminRequest,
    CreateSkuResponse,
    CreateUserResponse,
    ResetPasswordResponse,
    ResetRequestItem,
    ResetRequestResponse,
    ResetRequestsResponse,
    SectionAdminItem,
    SectionAdminListResponse,
    SkuItem,
    SkusResponse,
    UpdateSectionAdminRequest,
    UserPermissionsResponse,
    ZonePermission,
)
from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.services.interfaces.admin_service_interface import AdminServiceInterface


_PLOTTER_FIELDS = {"section_no", "plotter_id", "priority"}


class AdminService(AdminServiceInterface):
    def __init__(self, repo: AdminRepositoryInterface):
        self.repo = repo

    # ===== users =====

    def _to_admin_user_item(
        self, row: dict[str, Any], permissions: list[ZonePermission]
    ) -> AdminUserItem:
        return AdminUserItem(
            user_id=row["user_id"],
            username=row["username"],
            display_name=row.get("display_name"),
            email=row["email"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            last_login_at=row.get("last_login_at"),
            created_at=row["created_at"],
            zone_permissions=permissions,
        )

    async def list_users(self, site_id: str) -> AdminUsersResponse:
        users = await self.repo.find_users(site_id)
        user_ids = [u["user_id"] for u in users]
        perm_rows = await self.repo.find_zone_permissions_by_user_ids(user_ids)

        perm_map: dict[str, list[ZonePermission]] = {u["user_id"]: [] for u in users}
        for row in perm_rows:
            uid = row["user_id"]
            if uid in perm_map:
                perm_map[uid].append(
                    ZonePermission(zone_id=row["zone_id"], zone_name=row["zone_name"])
                )

        items = [self._to_admin_user_item(u, perm_map.get(u["user_id"], [])) for u in users]
        return AdminUsersResponse(items=items)

    async def create_user(
        self,
        username: str,
        email: str,
        role: str,
        site_id: str,
        created_by: str,
    ) -> CreateUserResponse:
        existing = await self.repo.get_user_by_username(username)
        if existing:
            raise ValueError("이미 존재하는 사용자명입니다.")

        temp_password = secrets.token_urlsafe(8)
        user_id = str(uuid.uuid4())
        await self.repo.insert_user({
            "user_id": user_id,
            "site_id": site_id,
            "username": username,
            "email": email,
            "password_hash": hash_password(temp_password),
            "role": role,
            "is_active": True,
            "is_first_login": True,
            "created_by": created_by,
        })
        await self.repo.session.commit()
        return CreateUserResponse(
            user_id=user_id,
            username=username,
            temporary_password=temp_password,
        )

    async def reset_password(self, user_id: str) -> ResetPasswordResponse:
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("사용자를 찾을 수 없습니다.")
        temp_password = secrets.token_urlsafe(8)
        await self.repo.update_user_password(user_id, hash_password(temp_password), True)
        await self.repo.session.commit()
        return ResetPasswordResponse(
            user_id=user_id,
            username=user["username"],
            temporary_password=temp_password,
        )

    async def update_user(self, user_id: str, fields: dict[str, Any]) -> None:
        clean = {k: v for k, v in fields.items() if v is not None}
        if not clean:
            return
        rows = await self.repo.update_user(user_id, clean)
        await self.repo.session.commit()
        if rows == 0:
            raise ValueError("사용자를 찾을 수 없습니다.")

    # ===== zone_permissions =====

    async def get_user_permissions(self, user_id: str) -> UserPermissionsResponse:
        zones = await self.repo.find_user_zone_permissions(user_id)
        return UserPermissionsResponse(
            user_id=user_id,
            zone_permissions=[
                ZonePermission(zone_id=z["zone_id"], zone_name=z["zone_name"]) for z in zones
            ],
        )

    async def grant_zone_permissions(
        self, user_id: str, zone_ids: list[str], granted_by: str
    ) -> None:
        for zone_id in zone_ids:
            await self.repo.insert_zone_permission(user_id, zone_id, granted_by)
        await self.repo.session.commit()

    async def revoke_zone_permission(self, user_id: str, zone_id: str) -> None:
        rows = await self.repo.delete_zone_permission(user_id, zone_id)
        await self.repo.session.commit()
        if rows == 0:
            raise ValueError("권한을 찾을 수 없습니다.")

    # ===== skus =====

    def _to_sku_item(self, row: dict[str, Any]) -> SkuItem:
        return SkuItem(
            sku_id=row["sku_id"],
            sku_code=row["sku_code"],
            sku_name=row["sku_name"],
            category=row.get("category"),
            unit=row.get("unit"),
            width_mm=float(row["width_mm"]) if row.get("width_mm") is not None else None,
            depth_mm=float(row["depth_mm"]) if row.get("depth_mm") is not None else None,
            height_mm=float(row["height_mm"]) if row.get("height_mm") is not None else None,
            safety_stock=int(row["safety_stock"]),
            is_active=bool(row["is_active"]),
        )

    async def list_skus(
        self, site_id: str, keyword: str | None = None, page: int = 1, limit: int = 20
    ) -> SkusResponse:
        skip = max(page - 1, 0) * limit
        items = await self.repo.find_skus(site_id, keyword=keyword, skip=skip, limit=limit)
        total = await self.repo.count_skus(site_id, keyword=keyword)
        return SkusResponse(
            items=[self._to_sku_item(r) for r in items],
            total_count=total,
        )

    async def create_sku(self, site_id: str, sku_data: dict[str, Any]) -> CreateSkuResponse:
        sku_id = str(uuid.uuid4())
        await self.repo.insert_sku({
            "sku_id": sku_id,
            "site_id": site_id,
            "sku_code": sku_data["sku_code"],
            "sku_name": sku_data["sku_name"],
            "category": sku_data.get("category"),
            "unit": sku_data.get("unit"),
            "width_mm": sku_data.get("width_mm"),
            "depth_mm": sku_data.get("depth_mm"),
            "height_mm": sku_data.get("height_mm"),
            "safety_stock": sku_data.get("safety_stock", 0),
        })
        await self.repo.session.commit()
        return CreateSkuResponse(sku_id=sku_id, sku_name=sku_data["sku_name"])

    # ===== capacity =====

    def _to_capacity_item(self, row: dict[str, Any]) -> CapacitySettingItem:
        return CapacitySettingItem(
            sku_id=row["sku_id"],
            sku_name=row["sku_name"],
            section_id=row.get("section_id"),
            standard_qty=int(row["standard_qty"]),
            updated_at=row["updated_at"],
        )

    async def list_capacity_settings(
        self, site_id: str, sku_id: str | None = None
    ) -> CapacitySettingsResponse:
        items = await self.repo.find_capacity_settings(site_id, sku_id=sku_id)
        return CapacitySettingsResponse(items=[self._to_capacity_item(r) for r in items])

    async def update_capacity(
        self,
        site_id: str,
        sku_id: str,
        section_id: int | None,
        standard_qty: int,
        updated_by: str,
    ) -> None:
        await self.repo.upsert_capacity(site_id, sku_id, section_id, standard_qty, updated_by)
        await self.repo.session.commit()

    # ===== password_reset_requests =====

    @staticmethod
    def _fmt_dt(dt: Any) -> str | None:
        if dt is None:
            return None
        if hasattr(dt, "strftime"):
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        return str(dt)

    def _to_reset_request_item(self, row: dict[str, Any]) -> ResetRequestItem:
        return ResetRequestItem(
            request_id=row["request_id"],
            user_id=row.get("user_id"),
            username_or_email=row["username_or_email"],
            display_name=row.get("display_name"),
            status=row["status"],
            requested_at=self._fmt_dt(row.get("requested_at")),
            completed_at=self._fmt_dt(row.get("completed_at")),
            completed_by=row.get("completed_by"),
        )

    async def list_password_reset_requests(
        self, status: str, page: int, limit: int
    ) -> ResetRequestsResponse:
        skip = max(page - 1, 0) * limit
        items = await self.repo.find_password_reset_requests(status, skip, limit)
        total = await self.repo.count_password_reset_requests(status)
        return ResetRequestsResponse(
            items=[self._to_reset_request_item(r) for r in items],
            total_count=total,
        )

    async def complete_password_reset_request(
        self, request_id: str, completed_by: str
    ) -> ResetRequestResponse:
        req = await self.repo.get_password_reset_request_by_id(request_id)
        if req is None:
            raise ValueError("not_found")
        if req["status"] == "completed":
            raise ValueError("already_completed")

        await self.repo.complete_password_reset_request(request_id, completed_by)
        await self.repo.session.commit()

        updated = await self.repo.get_password_reset_request_by_id(request_id)
        return ResetRequestResponse(
            request_id=request_id,
            status="completed",
            completed_at=self._fmt_dt(updated["completed_at"]) if updated else None,
        )

    # ===== sections (FE Q-6, ADR-015 정규화 후) =====

    def _to_section_item(self, row: dict[str, Any]) -> SectionAdminItem:
        """admin_repo의 JOIN dict → SectionAdminItem 변환."""
        return SectionAdminItem(
            section_id=row["section_id"],
            section_name=row["section_name"],
            section_code=row["section_code"],
            zone_id=row["zone_id"],
            section_no=row.get("section_no"),
            plotter_id=row.get("plotter_id"),
            priority=row.get("priority"),
            x_mm=float(row["x_mm"]) if row.get("x_mm") is not None else None,
            y_mm=float(row["y_mm"]) if row.get("y_mm") is not None else None,
            z_mm=float(row["z_mm"]) if row.get("z_mm") is not None else None,
            camera_id=row.get("camera_id"),
            last_scanned_at=row.get("last_scanned_at"),
            is_active=bool(row.get("is_active", True)),
            created_at=row["created_at"],
            updated_at=row.get("updated_at"),
        )

    async def list_sections(
        self, site_id: str, zone_id: str | None = None
    ) -> SectionAdminListResponse:
        rows = await self.repo.find_section_masters(site_id, zone_id=zone_id)
        return SectionAdminListResponse(items=[self._to_section_item(r) for r in rows])

    async def get_section(self, section_id: int) -> SectionAdminItem:
        row = await self.repo.find_section_master_by_id(section_id)
        if row is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"section_id={section_id} not found",
            )
        return self._to_section_item(row)

    async def create_section(
        self, payload: CreateSectionAdminRequest
    ) -> SectionAdminItem:
        # section_code 자동 생성 (S-{section_no}, Q-6 c-1)
        section_code = payload.section_code or f"S-{payload.section_no}"
        section_id = await self.repo.insert_section_master({
            "section_name": payload.section_name,
            "section_code": section_code,
            "zone_id": payload.zone_id,
            "x_mm": payload.x_mm,
            "y_mm": payload.y_mm,
            "z_mm": payload.z_mm,
            "camera_id": payload.camera_id,
        })
        # plotter_id 옵셔널 (Q-6 d): 지정 시 plotter_sections INSERT
        if payload.plotter_id is not None:
            await self.repo.upsert_plotter_section(
                plotter_id=payload.plotter_id,
                section_id=section_id,
                section_no=payload.section_no,
                priority=payload.priority,
            )
        await self.repo.session.commit()

        row = await self.repo.find_section_master_by_id(section_id)
        return self._to_section_item(row)  # type: ignore[arg-type]

    async def update_section(
        self, section_id: int, payload: UpdateSectionAdminRequest
    ) -> SectionAdminItem:
        if not await self.repo.section_exists(section_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"section_id={section_id} not found",
            )

        data = payload.model_dump(exclude_unset=True)
        # sections 필드 / plotter_sections 필드 분리
        section_update = {k: v for k, v in data.items() if k not in _PLOTTER_FIELDS}
        plotter_update = {k: v for k, v in data.items() if k in _PLOTTER_FIELDS}

        if section_update:
            await self.repo.update_section_master(section_id, section_update)

        if plotter_update.get("plotter_id") and plotter_update.get("section_no") is not None:
            await self.repo.upsert_plotter_section(
                plotter_id=plotter_update["plotter_id"],
                section_id=section_id,
                section_no=plotter_update["section_no"],
                priority=plotter_update.get("priority", 1),
            )

        await self.repo.session.commit()
        row = await self.repo.find_section_master_by_id(section_id)
        return self._to_section_item(row)  # type: ignore[arg-type]

    async def delete_section(self, section_id: int) -> None:
        rowcount = await self.repo.delete_section_master(section_id)
        if rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"section_id={section_id} not found",
            )
        await self.repo.session.commit()
