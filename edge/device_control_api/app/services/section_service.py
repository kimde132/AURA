"""Section 비즈니스 로직."""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import HTTPException, status

from app.models.section import SectionCreate, SectionResponse, SectionUpdate
from app.repositories.interfaces.section_repo_interface import SectionRepositoryInterface

log = logging.getLogger(__name__)


class SectionService:
    def __init__(self, repo: SectionRepositoryInterface) -> None:
        self._repo = repo

    async def create_section(self, data: SectionCreate) -> SectionResponse:
        if data.plotter_id:
            conflict = await self._repo.find_section_by_no(data.section_no, data.plotter_id)
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"section_no={data.section_no} already exists "
                        f"for plotter_id={data.plotter_id}"
                    ),
                )
        return await self._repo.create_section(data)

    async def get_section(self, section_id: int) -> SectionResponse:
        section = await self._repo.find_section_by_id(section_id)
        if section is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"section_id={section_id} not found",
            )
        return section

    async def get_section_by_no(self, section_no: int, plotter_id: str) -> SectionResponse:
        """MQTT goto_sec.num + plotter_id 매핑 조회 (내부 전용)."""
        section = await self._repo.find_section_by_no(section_no, plotter_id)
        if section is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"section_no={section_no} plotter_id={plotter_id} not found",
            )
        return section

    async def get_sections(self, zone_id: Optional[str] = None) -> list[SectionResponse]:
        return await self._repo.find_all_sections(zone_id)

    async def update_section(self, section_id: int, data: SectionUpdate) -> SectionResponse:
        await self.get_section(section_id)  # 404 선행 확인
        result = await self._repo.update_section(section_id, data)
        assert result is not None
        return result

    async def delete_section(self, section_id: int) -> None:
        await self.get_section(section_id)  # 404 선행 확인
        await self._repo.delete_section(section_id)

    async def find_section_by_mapping(
        self, camera_id: str, plotter_id: str
    ) -> Optional[SectionResponse]:
        """camera_roi_mappings lookup — (camera_id, plotter_id) → section_id(int) 매핑용."""
        return await self._repo.find_section_by_mapping(camera_id, plotter_id)
