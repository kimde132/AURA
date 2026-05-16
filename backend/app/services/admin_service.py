"""관리자 서비스 - 사용자·SKU·권한·Capacity 관리."""
from __future__ import annotations

import secrets
import uuid
from typing import Any

from app.core.security import hash_password
from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface
from app.services.interfaces.admin_service_interface import AdminServiceInterface


class AdminService(AdminServiceInterface):
    def __init__(self, repo: AdminRepositoryInterface):
        self.repo = repo

    # ===== users =====

    async def list_users(self, site_id: str) -> dict[str, Any]:
        users = await self.repo.find_users(site_id)
        user_ids = [u["user_id"] for u in users]
        perm_rows = await self.repo.find_zone_permissions_by_user_ids(user_ids)

        perm_map: dict[str, list[dict[str, Any]]] = {u["user_id"]: [] for u in users}
        for row in perm_rows:
            uid = row["user_id"]
            if uid in perm_map:
                perm_map[uid].append({"zone_id": row["zone_id"], "zone_name": row["zone_name"]})

        for u in users:
            u["zone_permissions"] = perm_map.get(u["user_id"], [])

        return {"items": users}

    async def create_user(
        self,
        username: str,
        email: str,
        role: str,
        site_id: str,
        created_by: str,
    ) -> dict[str, Any]:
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
        return {
            "user_id": user_id,
            "username": username,
            "temporary_password": temp_password,
        }

    async def reset_password(self, user_id: str) -> dict[str, Any]:
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("사용자를 찾을 수 없습니다.")
        temp_password = secrets.token_urlsafe(8)
        await self.repo.update_user_password(user_id, hash_password(temp_password), True)
        await self.repo.session.commit()
        return {
            "user_id": user_id,
            "username": user["username"],
            "temporary_password": temp_password,
        }

    async def update_user(self, user_id: str, fields: dict[str, Any]) -> None:
        clean = {k: v for k, v in fields.items() if v is not None}
        if not clean:
            return
        rows = await self.repo.update_user(user_id, clean)
        await self.repo.session.commit()
        if rows == 0:
            raise ValueError("사용자를 찾을 수 없습니다.")

    # ===== zone_permissions =====

    async def get_user_permissions(self, user_id: str) -> dict[str, Any]:
        zones = await self.repo.find_user_zone_permissions(user_id)
        return {"user_id": user_id, "zone_permissions": zones}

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

    async def list_skus(
        self, site_id: str, keyword: str | None = None, page: int = 1, limit: int = 20
    ) -> dict[str, Any]:
        skip = max(page - 1, 0) * limit
        items = await self.repo.find_skus(site_id, keyword=keyword, skip=skip, limit=limit)
        total = await self.repo.count_skus(site_id, keyword=keyword)
        return {"items": items, "total_count": total}

    async def create_sku(self, site_id: str, sku_data: dict[str, Any]) -> dict[str, Any]:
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
        return {"sku_id": sku_id, "sku_name": sku_data["sku_name"]}

    # ===== capacity =====

    async def list_capacity_settings(
        self, site_id: str, sku_id: str | None = None
    ) -> dict[str, Any]:
        items = await self.repo.find_capacity_settings(site_id, sku_id=sku_id)
        return {"items": items}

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

    async def list_password_reset_requests(
        self, status: str, page: int, limit: int
    ) -> dict[str, Any]:
        skip = max(page - 1, 0) * limit
        items = await self.repo.find_password_reset_requests(status, skip, limit)
        total = await self.repo.count_password_reset_requests(status)

        def _fmt(dt: Any) -> str | None:
            if dt is None:
                return None
            if hasattr(dt, "strftime"):
                return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            return str(dt)

        for item in items:
            item["requested_at"] = _fmt(item.get("requested_at"))
            item["completed_at"] = _fmt(item.get("completed_at"))

        return {"items": items, "total_count": total}

    async def complete_password_reset_request(
        self, request_id: str, completed_by: str
    ) -> dict[str, Any]:
        req = await self.repo.get_password_reset_request_by_id(request_id)
        if req is None:
            raise ValueError("not_found")
        if req["status"] == "completed":
            raise ValueError("already_completed")

        await self.repo.complete_password_reset_request(request_id, completed_by)
        await self.repo.session.commit()

        updated = await self.repo.get_password_reset_request_by_id(request_id)
        completed_at = updated["completed_at"]
        if hasattr(completed_at, "strftime"):
            completed_at = completed_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            completed_at = str(completed_at)

        return {
            "request_id": request_id,
            "status": "completed",
            "completed_at": completed_at,
        }
