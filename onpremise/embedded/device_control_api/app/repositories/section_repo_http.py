"""Section HTTP 저장소 (ADR-047).

MySQL 직접 접근 대신 클라우드 백엔드 /api/v1/internal/sections/* 를 호출한다.
"""
from __future__ import annotations

import logging
from typing import Optional

import httpx

from app.models.section import SectionCreate, SectionResponse, SectionUpdate
from app.repositories.interfaces.section_repo_interface import SectionRepositoryInterface

log = logging.getLogger(__name__)

_TIMEOUT = 5.0


class SectionRepositoryHttp(SectionRepositoryInterface):
    def __init__(self, base_url: str) -> None:
        self._base = base_url.rstrip("/") + "/api/v1/internal/sections"

    async def find_section_by_id(self, section_id: int) -> Optional[SectionResponse]:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(f"{self._base}/{section_id}")
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return SectionResponse.model_validate(r.json())

    async def find_section_by_no(
        self, section_no: int, plotter_id: str
    ) -> Optional[SectionResponse]:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(
                f"{self._base}/by-no",
                params={"section_no": section_no, "plotter_id": plotter_id},
            )
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return SectionResponse.model_validate(r.json())

    async def find_section_by_mapping(
        self, camera_id: str, plotter_id: str
    ) -> Optional[SectionResponse]:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(
                f"{self._base}/by-mapping",
                params={"camera_id": camera_id, "plotter_id": plotter_id},
            )
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return SectionResponse.model_validate(r.json())

    async def find_all_sections(
        self, zone_id: Optional[str] = None
    ) -> list[SectionResponse]:
        params = {"zone_id": zone_id} if zone_id else {}
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(self._base, params=params)
        r.raise_for_status()
        return [SectionResponse.model_validate(item) for item in r.json()]

    async def create_section(self, data: SectionCreate) -> SectionResponse:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.post(self._base, json=data.model_dump())
        r.raise_for_status()
        return SectionResponse.model_validate(r.json())

    async def update_section(
        self, section_id: int, data: SectionUpdate
    ) -> Optional[SectionResponse]:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.put(
                f"{self._base}/{section_id}",
                json=data.model_dump(exclude_unset=True),
            )
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return SectionResponse.model_validate(r.json())

    async def delete_section(self, section_id: int) -> bool:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.delete(f"{self._base}/{section_id}")
        if r.status_code == 404:
            return False
        r.raise_for_status()
        return True
