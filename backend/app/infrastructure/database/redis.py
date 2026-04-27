"""Redis 비동기 클라이언트.

aioredis는 redis-py 4.2+로 통합되어 `redis.asyncio` 경로로 제공된다.
구역 캐시 / 중복 이벤트 차단 용도.
"""
from __future__ import annotations

from redis.asyncio import Redis, from_url

from app.core.config import settings


_client: Redis | None = None


async def connect() -> None:
    """앱 기동 시 1회 호출하여 클라이언트 생성."""
    global _client
    _client = from_url(settings.REDIS_URL, decode_responses=True)


async def disconnect() -> None:
    """앱 종료 시 연결 정리."""
    global _client
    if _client is not None:
        await _client.close()
        _client = None


def get_redis() -> Redis:
    """Redis 클라이언트 반환. connect() 이후에만 호출 가능."""
    if _client is None:
        raise RuntimeError("Redis가 아직 연결되지 않았습니다.")
    return _client
