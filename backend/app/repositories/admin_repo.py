"""관리자 도메인 Repository.

MySQL users, zone_permissions, skus, capacity_settings, alert_settings CRUD.
인증·권한 검사 로직은 service/deps에서 처리하며 여기서는 데이터 접근만 담당한다.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.interfaces.admin_repo_interface import AdminRepositoryInterface


class AdminRepository(AdminRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    # ===== users =====

    async def find_users(self, site_id: str) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT user_id, username, display_name, email, role, is_active,
                       last_login_at, created_at
                FROM users
                WHERE site_id = :site_id
                ORDER BY created_at DESC
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT u.user_id, u.site_id, s.site_name,
                       s.region_id, r.region_name,
                       r.customer_id, c.customer_name,
                       u.username, u.display_name, u.email,
                       u.password_hash, u.role, u.is_active, u.is_first_login,
                       u.last_login_at, u.created_at
                FROM users u
                LEFT JOIN sites s ON s.site_id = u.site_id
                LEFT JOIN regions r ON r.region_id = s.region_id
                LEFT JOIN customers c ON c.customer_id = r.customer_id
                WHERE u.user_id = :user_id
            """),
            {"user_id": user_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT user_id, site_id, username, email, password_hash, role,
                       is_active, is_first_login, last_login_at
                FROM users WHERE username = :username
            """),
            {"username": username},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def insert_user(self, user: dict[str, Any]) -> None:
        await self.session.execute(
            text("""
                INSERT INTO users
                  (user_id, site_id, username, email, password_hash, role,
                   is_active, is_first_login, created_by)
                VALUES
                  (:user_id, :site_id, :username, :email, :password_hash, :role,
                   :is_active, :is_first_login, :created_by)
            """),
            user,
        )

    async def update_user(self, user_id: str, fields: dict[str, Any]) -> int:
        if not fields:
            return 0
        assignments = ", ".join(f"{k} = :{k}" for k in fields)
        params = {**fields, "user_id": user_id}
        result = await self.session.execute(
            text(f"UPDATE users SET {assignments} WHERE user_id = :user_id"),
            params,
        )
        return result.rowcount

    async def update_user_password(
        self, user_id: str, password_hash: str, is_first_login: bool
    ) -> int:
        result = await self.session.execute(
            text("""
                UPDATE users
                SET password_hash = :password_hash, is_first_login = :is_first_login
                WHERE user_id = :user_id
            """),
            {
                "user_id": user_id,
                "password_hash": password_hash,
                "is_first_login": is_first_login,
            },
        )
        return result.rowcount

    async def update_last_login(self, user_id: str) -> None:
        await self.session.execute(
            text("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE user_id = :user_id"),
            {"user_id": user_id},
        )

    # ===== zones =====

    async def find_zones_by_site(self, site_id: str) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("SELECT zone_id FROM zones WHERE site_id = :site_id AND is_active = TRUE"),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    # ===== zone_permissions =====

    async def find_zone_permissions_by_user_ids(
        self, user_ids: list[str]
    ) -> list[dict[str, Any]]:
        if not user_ids:
            return []
        stmt = text("""
            SELECT zp.user_id, zp.zone_id, z.zone_name
            FROM zone_permissions zp
            JOIN zones z ON z.zone_id = zp.zone_id
            WHERE zp.user_id IN :user_ids
        """).bindparams(bindparam("user_ids", expanding=True))
        result = await self.session.execute(stmt, {"user_ids": list(user_ids)})
        return [dict(r) for r in result.mappings().all()]

    async def find_user_zone_permissions(self, user_id: str) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT zp.zone_id, z.zone_name
                FROM zone_permissions zp
                JOIN zones z ON z.zone_id = zp.zone_id
                WHERE zp.user_id = :user_id
            """),
            {"user_id": user_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def insert_zone_permission(
        self, user_id: str, zone_id: str, granted_by: str
    ) -> None:
        await self.session.execute(
            text("""
                INSERT IGNORE INTO zone_permissions (user_id, zone_id, granted_by)
                VALUES (:user_id, :zone_id, :granted_by)
            """),
            {"user_id": user_id, "zone_id": zone_id, "granted_by": granted_by},
        )

    async def delete_zone_permission(self, user_id: str, zone_id: str) -> int:
        result = await self.session.execute(
            text("""
                DELETE FROM zone_permissions
                WHERE user_id = :user_id AND zone_id = :zone_id
            """),
            {"user_id": user_id, "zone_id": zone_id},
        )
        return result.rowcount

    # ===== skus =====

    async def find_skus(
        self, site_id: str, keyword: str | None = None, skip: int = 0, limit: int = 20
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT sku_id, sku_code, sku_name, category, unit,
                   width_mm, depth_mm, height_mm, safety_stock, is_active
            FROM skus
            WHERE site_id = :site_id
        """
        params: dict[str, Any] = {"site_id": site_id, "skip": skip, "limit": limit}
        if keyword:
            sql += " AND sku_name LIKE :kw"
            params["kw"] = f"%{keyword}%"
        sql += " ORDER BY created_at DESC LIMIT :limit OFFSET :skip"
        result = await self.session.execute(text(sql), params)
        return [dict(r) for r in result.mappings().all()]

    async def count_skus(self, site_id: str, keyword: str | None = None) -> int:
        sql = "SELECT COUNT(*) AS n FROM skus WHERE site_id = :site_id"
        params: dict[str, Any] = {"site_id": site_id}
        if keyword:
            sql += " AND sku_name LIKE :kw"
            params["kw"] = f"%{keyword}%"
        result = await self.session.execute(text(sql), params)
        row = result.mappings().first()
        return int(row["n"]) if row else 0

    async def insert_sku(self, sku: dict[str, Any]) -> None:
        await self.session.execute(
            text("""
                INSERT INTO skus
                  (sku_id, site_id, sku_code, sku_name, category, unit,
                   width_mm, depth_mm, height_mm, safety_stock)
                VALUES
                  (:sku_id, :site_id, :sku_code, :sku_name, :category, :unit,
                   :width_mm, :depth_mm, :height_mm, :safety_stock)
            """),
            sku,
        )

    async def update_sku(self, sku_id: str, fields: dict[str, Any]) -> int:
        if not fields:
            return 0
        assignments = ", ".join(f"{k} = :{k}" for k in fields)
        params = {**fields, "sku_id": sku_id}
        result = await self.session.execute(
            text(f"UPDATE skus SET {assignments} WHERE sku_id = :sku_id"),
            params,
        )
        return result.rowcount

    # ===== capacity_settings =====

    async def find_capacity_settings(
        self, site_id: str, sku_id: str | None = None
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT cs.sku_id, s.sku_name, cs.section_id, cs.standard_qty, cs.updated_at
            FROM capacity_settings cs
            JOIN skus s ON s.sku_id = cs.sku_id
            WHERE cs.site_id = :site_id
        """
        params: dict[str, Any] = {"site_id": site_id}
        if sku_id:
            sql += " AND cs.sku_id = :sku_id"
            params["sku_id"] = sku_id
        sql += " ORDER BY cs.updated_at DESC"
        result = await self.session.execute(text(sql), params)
        return [dict(r) for r in result.mappings().all()]

    async def upsert_capacity(
        self,
        site_id: str,
        sku_id: str,
        section_id: int | None,
        standard_qty: int,
        updated_by: str,
    ) -> None:
        await self.session.execute(
            text("""
                INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by)
                VALUES (:site_id, :sku_id, :section_id, :standard_qty, :updated_by)
                ON DUPLICATE KEY UPDATE
                    standard_qty = VALUES(standard_qty),
                    updated_by = VALUES(updated_by)
            """),
            {
                "site_id": site_id,
                "sku_id": sku_id,
                "section_id": section_id,
                "standard_qty": standard_qty,
                "updated_by": updated_by,
            },
        )

    # ===== alert_settings =====

    async def find_alert_settings(self, site_id: str) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT alert_type, threshold_value, threshold_unit, is_active
                FROM alert_settings
                WHERE site_id = :site_id
                ORDER BY alert_type
            """),
            {"site_id": site_id},
        )
        return [dict(r) for r in result.mappings().all()]

    async def update_alert_setting(
        self,
        site_id: str,
        alert_type: str,
        threshold_value: int,
        is_active: bool,
        updated_by: str,
    ) -> int:
        result = await self.session.execute(
            text("""
                UPDATE alert_settings
                SET threshold_value = :threshold_value,
                    is_active = :is_active,
                    updated_by = :updated_by
                WHERE site_id = :site_id AND alert_type = :alert_type
            """),
            {
                "site_id": site_id,
                "alert_type": alert_type,
                "threshold_value": threshold_value,
                "is_active": is_active,
                "updated_by": updated_by,
            },
        )
        return result.rowcount

    # ===== password_reset_requests =====

    async def get_user_by_username_or_email(self, identifier: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT user_id, username, display_name, email
                FROM users
                WHERE username = :identifier OR email = :identifier
                LIMIT 1
            """),
            {"identifier": identifier},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def find_pending_reset_request_by_user_id(self, user_id: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT request_id, requested_at
                FROM password_reset_requests
                WHERE user_id = :user_id AND status = 'pending'
                ORDER BY requested_at DESC
                LIMIT 1
            """),
            {"user_id": user_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def insert_password_reset_request(self, data: dict[str, Any]) -> None:
        await self.session.execute(
            text("""
                INSERT INTO password_reset_requests
                  (request_id, user_id, username_or_email)
                VALUES
                  (:request_id, :user_id, :username_or_email)
            """),
            data,
        )

    async def find_password_reset_requests(
        self, status: str, skip: int, limit: int
    ) -> list[dict[str, Any]]:
        result = await self.session.execute(
            text("""
                SELECT
                    prr.request_id,
                    prr.user_id,
                    prr.username_or_email,
                    u.display_name,
                    prr.status,
                    prr.requested_at,
                    prr.completed_at,
                    prr.completed_by
                FROM password_reset_requests prr
                LEFT JOIN users u ON u.user_id = prr.user_id
                WHERE prr.status = :status
                ORDER BY prr.requested_at DESC
                LIMIT :limit OFFSET :skip
            """),
            {"status": status, "limit": limit, "skip": skip},
        )
        return [dict(r) for r in result.mappings().all()]

    async def count_password_reset_requests(self, status: str) -> int:
        result = await self.session.execute(
            text("""
                SELECT COUNT(*) AS n
                FROM password_reset_requests
                WHERE status = :status
            """),
            {"status": status},
        )
        row = result.mappings().first()
        return int(row["n"]) if row else 0

    async def get_password_reset_request_by_id(self, request_id: str) -> dict[str, Any] | None:
        result = await self.session.execute(
            text("""
                SELECT request_id, user_id, username_or_email,
                       status, requested_at, completed_at, completed_by
                FROM password_reset_requests
                WHERE request_id = :request_id
            """),
            {"request_id": request_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def complete_password_reset_request(
        self, request_id: str, completed_by: str
    ) -> int:
        result = await self.session.execute(
            text("""
                UPDATE password_reset_requests
                SET status = 'completed',
                    completed_at = CURRENT_TIMESTAMP,
                    completed_by = :completed_by
                WHERE request_id = :request_id
            """),
            {"request_id": request_id, "completed_by": completed_by},
        )
        return result.rowcount

    # ===== sections (FE Q-6, ADR-015 정규화 후) =====
    #
    # sections + plotter_sections를 평탄(flat) dict로 반환. plotter_id/section_no/priority는
    # plotter_sections JOIN 결과. LEFT JOIN으로 plotter 매핑 없는 section도 반환됨.

    _SECTION_SELECT = (
        "s.section_id, s.section_name, s.section_code, s.zone_id,"
        " s.x_mm, s.y_mm, s.z_mm, s.camera_id, s.last_scanned_at, s.is_active,"
        " s.created_at, s.updated_at,"
        " ps.section_no, ps.plotter_id, ps.priority"
        " FROM sections s"
        " LEFT JOIN plotter_sections ps ON ps.section_id = s.section_id"
    )

    async def find_section_master_by_id(self, section_id: int) -> dict[str, Any] | None:
        result = await self.session.execute(
            text(
                f"SELECT {self._SECTION_SELECT}"
                " WHERE s.section_id = :id"
                " ORDER BY ps.priority ASC LIMIT 1"
            ),
            {"id": section_id},
        )
        row = result.mappings().first()
        return dict(row) if row else None

    async def find_section_masters(
        self, site_id: str, zone_id: str | None = None
    ) -> list[dict[str, Any]]:
        sql = (
            f"SELECT {self._SECTION_SELECT}"
            " JOIN zones z ON z.zone_id = s.zone_id"
            " WHERE z.site_id = :site_id"
        )
        params: dict[str, Any] = {"site_id": site_id}
        if zone_id is not None:
            sql += " AND s.zone_id = :zone_id"
            params["zone_id"] = zone_id
        sql += " ORDER BY s.zone_id, ps.section_no, s.section_id"
        result = await self.session.execute(text(sql), params)
        return [dict(r) for r in result.mappings().all()]

    async def insert_section_master(self, payload: dict[str, Any]) -> int:
        await self.session.execute(
            text(
                "INSERT INTO sections (section_name, section_code, zone_id, x_mm, y_mm, z_mm, camera_id)"
                " VALUES (:section_name, :section_code, :zone_id, :x_mm, :y_mm, :z_mm, :camera_id)"
            ),
            {
                "section_name": payload["section_name"],
                "section_code": payload["section_code"],
                "zone_id": payload["zone_id"],
                "x_mm": payload.get("x_mm"),
                "y_mm": payload.get("y_mm"),
                "z_mm": payload.get("z_mm"),
                "camera_id": payload.get("camera_id"),
            },
        )
        row = (await self.session.execute(text("SELECT LAST_INSERT_ID() AS id"))).mappings().first()
        return int(row["id"])

    async def upsert_plotter_section(
        self, plotter_id: str, section_id: int, section_no: int, priority: int = 1
    ) -> None:
        await self.session.execute(
            text(
                "INSERT INTO plotter_sections (plotter_id, section_id, section_no, priority)"
                " VALUES (:pid, :sid, :sno, :pri)"
                " ON DUPLICATE KEY UPDATE section_no = VALUES(section_no),"
                " priority = VALUES(priority)"
            ),
            {"pid": plotter_id, "sid": section_id, "sno": section_no, "pri": priority},
        )

    async def update_section_master(self, section_id: int, fields: dict[str, Any]) -> bool:
        if not fields:
            return True
        set_clause = ", ".join(f"{k} = :{k}" for k in fields)
        params = {**fields, "_id": section_id}
        result = await self.session.execute(
            text(f"UPDATE sections SET {set_clause} WHERE section_id = :_id"),
            params,
        )
        return result.rowcount > 0

    async def section_exists(self, section_id: int) -> bool:
        row = (await self.session.execute(
            text("SELECT 1 AS x FROM sections WHERE section_id = :id"),
            {"id": section_id},
        )).first()
        return row is not None

    async def delete_section_master(self, section_id: int) -> int:
        # FK 제약 회피: plotter_sections 먼저 삭제
        await self.session.execute(
            text("DELETE FROM plotter_sections WHERE section_id = :id"),
            {"id": section_id},
        )
        result = await self.session.execute(
            text("DELETE FROM sections WHERE section_id = :id"),
            {"id": section_id},
        )
        return result.rowcount
