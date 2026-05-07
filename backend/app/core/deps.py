"""FastAPI 의존성 주입 함수 모음.

- DB 핸들 제공: get_mongo_db / get_mysql_session / get_redis
  → request.app.state에서 lifespan이 바인딩한 클라이언트를 가져옴.
- 인증/인가: get_current_user / require_roles
"""
from __future__ import annotations

from typing import AsyncIterator

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from motor.motor_asyncio import AsyncIOMotorDatabase
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import verify_token

http_bearer = HTTPBearer(auto_error=True)


def get_mongo_db(request: Request) -> AsyncIOMotorDatabase:
    """MongoDB DB 핸들 의존성. lifespan 미연결 시 503."""
    client = getattr(request.app.state, "mongo_client", None)
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB가 아직 연결되지 않았습니다.",
        )
    return client[settings.MONGODB_DATABASE]


async def get_mysql_session(request: Request) -> AsyncIterator[AsyncSession]:
    """MySQL 세션 의존성. 요청 종료 시 close 보장."""
    factory = getattr(request.app.state, "mysql_session_factory", None)
    if factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MySQL이 아직 연결되지 않았습니다.",
        )
    session: AsyncSession = factory()
    try:
        yield session
    finally:
        await session.close()


def get_redis(request: Request) -> Redis:
    """Redis 클라이언트 의존성."""
    client = getattr(request.app.state, "redis", None)
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Redis가 아직 연결되지 않았습니다.",
        )
    return client


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(http_bearer)) -> dict:
    token = credentials.credentials
    """JWT 검증 후 payload(사용자 정보) 반환. 실패 시 401."""
    try:
        payload = verify_token(token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    return payload


def get_language(accept_language: str = Header(default="ko")) -> str:
    """Accept-Language 헤더로 언어 결정. en 포함 시 영어, 기본 한국어."""
    if accept_language and "en" in accept_language.lower():
        return "en"
    return "ko"


def require_roles(*roles: str):
    """역할 기반 접근 제어 의존성 팩토리.

    사용 예:
        @router.get("/admin", dependencies=[Depends(require_roles("super_admin"))])
    """
    async def _checker(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="권한이 없습니다.",
            )
        return user

    return _checker
