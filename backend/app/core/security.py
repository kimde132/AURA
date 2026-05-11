"""인증·인가 유틸리티.

JWT 발급/검증과 비밀번호 해싱/검증 기능을 제공한다.
설정은 core.config.settings에서 가져온다.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(data: dict[str, Any]) -> dict[str, Any]:
    """JWT access token 발급. settings.JWT_EXPIRE(초) 후 만료.

    payload에 `jti`(uuid4)와 `exp`를 부여한다.
    Returns: {"access_token": str, "jti": str, "exp": datetime}
        — jti/exp는 호출자가 logout blacklist 등록에 사용 (외부 응답에는 노출 X).
    """
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(seconds=settings.JWT_EXPIRE)
    jti = str(uuid.uuid4())
    payload["exp"] = expire
    payload["jti"] = jti
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return {"access_token": token, "jti": jti, "exp": expire}


def verify_token(token: str) -> dict[str, Any]:
    """JWT 검증 후 payload 반환. 실패 시 ValueError 발생."""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as exc:
        raise ValueError("토큰이 유효하지 않습니다.") from exc


def hash_password(password: str) -> str:
    """bcrypt로 비밀번호 해싱."""
    return _pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """평문과 해시 비교."""
    return _pwd_context.verify(plain, hashed)
