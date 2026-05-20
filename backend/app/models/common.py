"""공통 응답 래퍼 모델.

라우터는 도메인 데이터(`*Response`)를 `data` 필드에 담아 `SuccessResponse`로 반환한다.
실패 시 FastAPI 예외 핸들러가 `ErrorResponse`로 직렬화한다.

2026-05-19: Generic[T] 도입. `SuccessResponse[Model]`로 data 타입을 명시할 수 있으며,
기존 비명시 사용처(`response_model=SuccessResponse`)는 `T`가 `Any`로 해결되어 무영향 작동.
"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    message: str | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    data: None = None
    message: str
