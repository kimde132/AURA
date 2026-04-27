"""MySQL 비동기 엔진/세션 (SQLAlchemy async)."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


async def connect() -> None:
    """앱 기동 시 1회 호출 - 엔진 및 세션 팩토리 생성."""
    global _engine, _session_factory
    _engine = create_async_engine(settings.MYSQL_URL, future=True, echo=False)
    _session_factory = async_sessionmaker(
        _engine, expire_on_commit=False, class_=AsyncSession
    )


async def disconnect() -> None:
    """앱 종료 시 엔진 dispose."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _session_factory = None


def get_session() -> AsyncSession:
    """새 세션 발급. 호출자가 컨텍스트 매니저로 라이프사이클을 관리한다."""
    if _session_factory is None:
        raise RuntimeError("MySQL이 아직 연결되지 않았습니다.")
    return _session_factory()
