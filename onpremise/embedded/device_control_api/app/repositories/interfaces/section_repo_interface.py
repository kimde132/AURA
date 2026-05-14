"""Section 저장소 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from app.models.section import SectionCreate, SectionResponse, SectionUpdate


class SectionRepositoryInterface(ABC):
    @abstractmethod
    async def create_section(self, data: SectionCreate) -> SectionResponse: ...

    @abstractmethod
    async def find_section_by_id(self, section_id: int) -> Optional[SectionResponse]: ...

    @abstractmethod
    async def find_section_by_no(
        self, section_no: int, plotter_id: str
    ) -> Optional[SectionResponse]:
        """goto_sec.num + plotter_id 조합으로 조회 (MQTT 매핑용)."""
        ...

    @abstractmethod
    async def find_all_sections(
        self, zone_id: Optional[str] = None
    ) -> list[SectionResponse]: ...

    @abstractmethod
    async def update_section(
        self, section_id: int, data: SectionUpdate
    ) -> Optional[SectionResponse]: ...

    @abstractmethod
    async def delete_section(self, section_id: int) -> bool: ...
