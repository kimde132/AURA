"""Section MySQL 저장소.

app.state.db_pool (aiomysql.Pool) 을 생성자로 주입받아 사용한다.
각 메서드는 pool.acquire() 로 커넥션을 개당 acquire/release 한다.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from app.models.section import SectionCreate, SectionResponse, SectionUpdate
from app.repositories.interfaces.section_repo_interface import SectionRepositoryInterface

log = logging.getLogger(__name__)

_COLS = (
    "section_id, section_name, section_no, zone_id, plotter_id, "
    "x_mm, y_mm, z_mm, camera_id, created_at, updated_at"
)


def _row(row: tuple[Any, ...]) -> SectionResponse:
    return SectionResponse(
        section_id=row[0],
        section_name=row[1],
        section_no=row[2],
        zone_id=row[3],
        plotter_id=row[4],
        x_mm=float(row[5]) if row[5] is not None else None,
        y_mm=float(row[6]) if row[6] is not None else None,
        z_mm=float(row[7]) if row[7] is not None else None,
        camera_id=row[8],
        created_at=row[9],
        updated_at=row[10],
    )


class SectionRepositoryMySQL(SectionRepositoryInterface):
    def __init__(self, pool: Any) -> None:  # aiomysql.Pool
        self._pool = pool

    async def create_section(self, data: SectionCreate) -> SectionResponse:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO sections
                      (section_name, section_no, zone_id, plotter_id,
                       x_mm, y_mm, z_mm, camera_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (data.section_name, data.section_no, data.zone_id, data.plotter_id,
                     data.x_mm, data.y_mm, data.z_mm, data.camera_id),
                )
                new_id: int = cur.lastrowid
                await conn.commit()

        result = await self.find_section_by_id(new_id)
        assert result is not None
        return result

    async def find_section_by_id(self, section_id: int) -> Optional[SectionResponse]:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"SELECT {_COLS} FROM sections WHERE section_id = %s",
                    (section_id,),
                )
                row = await cur.fetchone()
        return _row(row) if row else None

    async def find_section_by_no(
        self, section_no: int, plotter_id: str
    ) -> Optional[SectionResponse]:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"SELECT {_COLS} FROM sections WHERE section_no = %s AND plotter_id = %s",
                    (section_no, plotter_id),
                )
                row = await cur.fetchone()
        return _row(row) if row else None

    async def find_all_sections(
        self, zone_id: Optional[str] = None
    ) -> list[SectionResponse]:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                if zone_id:
                    await cur.execute(
                        f"SELECT {_COLS} FROM sections WHERE zone_id = %s ORDER BY section_no",
                        (zone_id,),
                    )
                else:
                    await cur.execute(
                        f"SELECT {_COLS} FROM sections ORDER BY zone_id, section_no"
                    )
                rows = await cur.fetchall()
        return [_row(r) for r in rows]

    async def update_section(
        self, section_id: int, data: SectionUpdate
    ) -> Optional[SectionResponse]:
        fields = data.model_dump(exclude_unset=True)
        if not fields:
            return await self.find_section_by_id(section_id)

        set_clause = ", ".join(f"{k} = %s" for k in fields)
        values = list(fields.values()) + [section_id]

        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"UPDATE sections SET {set_clause} WHERE section_id = %s",
                    values,
                )
                await conn.commit()

        return await self.find_section_by_id(section_id)

    async def delete_section(self, section_id: int) -> bool:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "DELETE FROM sections WHERE section_id = %s",
                    (section_id,),
                )
                affected: int = cur.rowcount
                await conn.commit()
        return affected > 0

    async def find_section_by_mapping(
        self, camera_id: str, plotter_id: str
    ) -> Optional[SectionResponse]:
        s_cols = ", ".join(f"s.{c.strip()}" for c in _COLS.split(","))
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"""
                    SELECT {s_cols}
                    FROM sections s
                    JOIN camera_roi_mappings crm ON crm.section_id = s.section_id
                    WHERE crm.camera_id = %s AND s.plotter_id = %s
                    LIMIT 1
                    """,
                    (camera_id, plotter_id),
                )
                row = await cur.fetchone()
        return _row(row) if row else None
