"""Device Control API 진입점 (ADR-029 / ADR-039 / ADR-047).

POST /event/access  — AI 서버 인원 감지 이벤트 수신 (PLOTTER_ENTER / PLOTTER_EXIT)
POST /scan-queue    — AI 서버 스캔 트리거 → DCA 주도 루프 (ADR-039)
POST /shot-image    — 외부 클라이언트(대시보드) 수동 촬영 (인원 캐시 기준 즉시 실행 또는 큐 대기)
POST /move          — 외부 클라이언트(대시보드) 수동 이동
POST /set-position  — 외부 클라이언트(대시보드) 기준점 이동 (HOME / SECTION / CUSTOM)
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
