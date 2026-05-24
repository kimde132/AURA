"""DB 연결 통합 모듈 - MongoDB / MySQL / Redis 비동기 클라이언트.

연결 상태는 `app.state`에 바인딩한다.
- 모듈 전역 변수를 사용하지 않으므로 다중 앱 인스턴스 / 테스트 격리에 유리.
- lifespan에서 connect_* / disconnect_* 호출.
- 라우터/서비스에서는 `core.deps`의 의존성을 통해 핸들을 얻는다 (request.app.state 경유).
"""
from __future__ import annotations

from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient
from redis.asyncio import from_url as _redis_from_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


# ---------- MongoDB ----------

async def connect_mongo(app: FastAPI) -> None:
    """MongoDB 클라이언트를 app.state에 바인딩.

    tz_aware=True: BSON Date 를 timezone-aware datetime (UTC) 로 반환.
    누락 시 FastAPI 직렬화에서 timezone 정보 빠져 FE 가 naive 를 local 로 잘못 parse
    (created_at 등이 KST-UTC 차이만큼 어긋남).
    """
    app.state.mongo_client = AsyncIOMotorClient(settings.MONGODB_URL, tz_aware=True)


async def disconnect_mongo(app: FastAPI) -> None:
    """MongoDB 클라이언트 정리."""
    client = getattr(app.state, "mongo_client", None)
    if client is not None:
        client.close()
        app.state.mongo_client = None


# ---------- MySQL ----------

async def connect_mysql(app: FastAPI) -> None:
    """MySQL 엔진 + 세션 팩토리를 app.state에 바인딩."""
    engine = create_async_engine(settings.MYSQL_URL, future=True, echo=False)
    app.state.mysql_engine = engine
    app.state.mysql_session_factory = async_sessionmaker(
        engine, expire_on_commit=False, class_=AsyncSession
    )


async def disconnect_mysql(app: FastAPI) -> None:
    """MySQL 엔진 dispose."""
    engine = getattr(app.state, "mysql_engine", None)
    if engine is not None:
        await engine.dispose()
    app.state.mysql_engine = None
    app.state.mysql_session_factory = None


# ---------- Redis ----------

async def connect_redis(app: FastAPI) -> None:
    """Redis 클라이언트를 app.state에 바인딩."""
    app.state.redis = _redis_from_url(settings.REDIS_URL, decode_responses=True)


async def disconnect_redis(app: FastAPI) -> None:
    """Redis 클라이언트 정리."""
    client = getattr(app.state, "redis", None)
    if client is not None:
        await client.close()
        app.state.redis = None
