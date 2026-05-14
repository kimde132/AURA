"""Section CRUD API (S14P31S302-558).

POST   /sections               — 섹션 생성  (JWT 필요)
GET    /sections               — 섹션 목록  (zone_id 필터)
GET    /sections/{section_id}  — 단일 섹션
PUT    /sections/{section_id}  — 섹션 수정
DELETE /sections/{section_id}  — 섹션 삭제

JWT 검증: settings.JWT_SECRET 가 비어 있으면 스킵 (개발/Mock 환경).
"""
from __future__ import annotations

import logging
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.models.section import SectionCreate, SectionResponse, SectionUpdate
from app.services.section_service import SectionService

log = logging.getLogger(__name__)

router = APIRouter(prefix="/sections", tags=["sections"])

_bearer = HTTPBearer(auto_error=False)


def _verify_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer)
    ],
) -> None:
    if not settings.JWT_SECRET:
        return  # 개발/Mock 모드: 인증 스킵

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        from jose import JWTError, jwt  # python-jose[cryptography] 필요
        jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


_Auth = Annotated[None, Depends(_verify_token)]


def _get_svc(request: Request) -> SectionService:
    svc = request.app.state.services.get("section_service")
    if svc is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SectionService unavailable (MySQL disconnected)",
        )
    return svc


_Svc = Annotated[SectionService, Depends(_get_svc)]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_section(
    _: _Auth,
    payload: SectionCreate,
    svc: _Svc,
) -> dict:
    section = await svc.create_section(payload)
    return {"success": True, "data": section.model_dump(), "message": None}


@router.get("")
async def list_sections(
    _: _Auth,
    svc: _Svc,
    zone_id: Optional[str] = None,
) -> dict:
    sections = await svc.get_sections(zone_id)
    return {"success": True, "data": [s.model_dump() for s in sections], "message": None}


@router.get("/{section_id}")
async def get_section(
    _: _Auth,
    section_id: int,
    svc: _Svc,
) -> dict:
    section = await svc.get_section(section_id)
    return {"success": True, "data": section.model_dump(), "message": None}


@router.put("/{section_id}")
async def update_section(
    _: _Auth,
    section_id: int,
    payload: SectionUpdate,
    svc: _Svc,
) -> dict:
    section = await svc.update_section(section_id, payload)
    return {"success": True, "data": section.model_dump(), "message": None}


@router.delete("/{section_id}")
async def delete_section(
    _: _Auth,
    section_id: int,
    svc: _Svc,
) -> dict:
    await svc.delete_section(section_id)
    return {"success": True, "data": None, "message": "deleted"}
