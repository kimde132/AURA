"""공통 응답 래퍼 모델.

라우터는 도메인 데이터(`*Response`)를 `data` 필드에 담아 `SuccessResponse`로 반환한다.
실패 시 FastAPI 예외 핸들러가 `ErrorResponse`로 직렬화한다.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class SuccessResponse(BaseModel):
    success: bool = True
    data: Any = None
    message: str | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    data: None = None
    message: str
