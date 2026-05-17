"""SSS (Section Scan Server) FastAPI 진입점.

POST /analyze/overview  — 선반 구역 전체 이미지 바코드 분석
POST /analyze/retry     — 단일 아이템 재촬영 바코드 분석
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.router import router
from app.core.config import settings

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title="SSS — Section Scan Server",
    description="바코드 인식 기반 선반 재고 분석 서버",
    version="1.0.0",
)
app.include_router(router)


@app.exception_handler(Exception)
async def generic_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logging.getLogger(__name__).exception("처리되지 않은 예외: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"success": False, "detail": str(exc)},
    )


@app.get("/")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.APP_NAME}
