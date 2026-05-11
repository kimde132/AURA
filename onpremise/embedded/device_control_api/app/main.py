"""Device Control API 진입점.

ADR-016 기준 5개 엔드포인트를 노출하며, /motion/event 수신 시
ADR-014 딜레이 정책에 따라 내부 비즈니스 로직이 자동 진행된다.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.core.deps import build_services, dispose_services


@asynccontextmanager
async def lifespan(app: FastAPI):
    services = await build_services(settings)
    app.state.services = services
    try:
        yield
    finally:
        await dispose_services(services)


app = FastAPI(title="AURA Device Control API", lifespan=lifespan)
app.include_router(v1_router)


@app.exception_handler(TimeoutError)
async def mqtt_timeout_handler(_request: Request, exc: TimeoutError) -> JSONResponse:
    return JSONResponse(
        status_code=504,
        content={"success": False, "message": str(exc)},
    )


@app.get("/")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "mode": "mock" if settings.DEVICE_MOCK_MODE else "live"}
