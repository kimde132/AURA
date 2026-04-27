"""MongoDB 비동기 클라이언트 (Motor 기반).

설정값은 `app.core.config.settings.MONGODB_URL`에서 조립된 값을 사용한다.
연결 실패가 앱 부팅을 막지 않도록 lifespan에서 try/except로 감싸 호출한다.
"""
from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings


_client: AsyncIOMotorClient | None = None


async def connect() -> None:
    """앱 기동 시 1회 호출하여 클라이언트 생성."""
    global _client
    _client = AsyncIOMotorClient(settings.MONGODB_URL)


async def disconnect() -> None:
    """앱 종료 시 연결 정리."""
    global _client
    if _client is not None:
        _client.close()
        _client = None


def get_database() -> AsyncIOMotorDatabase:
    """애플리케이션 DB 핸들 반환. connect() 이후에만 호출 가능."""
    if _client is None:
        raise RuntimeError("MongoDB가 아직 연결되지 않았습니다.")
    return _client[settings.MONGODB_DATABASE]
