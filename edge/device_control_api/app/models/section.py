"""Section Pydantic 모델."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class SectionCreate(BaseModel):
    section_name: str
    section_no: int                    # goto_sec.num 매핑용
    zone_id: str
    plotter_id: Optional[str] = None
    x_mm: Optional[float] = None      # DECIMAL(7,1) 대응
    y_mm: Optional[float] = None
    z_mm: Optional[float] = None
    camera_id: Optional[str] = None


class SectionUpdate(BaseModel):
    section_name: Optional[str] = None
    section_no: Optional[int] = None
    plotter_id: Optional[str] = None
    x_mm: Optional[float] = None
    y_mm: Optional[float] = None
    z_mm: Optional[float] = None
    camera_id: Optional[str] = None


class SectionResponse(BaseModel):
    section_id: int                    # AUTO_INCREMENT PK
    section_name: str
    section_no: int
    zone_id: str
    plotter_id: Optional[str]
    x_mm: Optional[float]
    y_mm: Optional[float]
    z_mm: Optional[float]
    camera_id: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}
