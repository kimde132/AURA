"""Device Control API 진입점 (ADR-029 / ADR-039 / ADR-047).

POST /event/access  — AI 서버 인원 감지 이벤트 수신 (PLOTTER_ENTER / PLOTTER_EXIT)
POST /scan-queue    — AI 서버 스캔 트리거 → DCA 주도 루프 (ADR-039)
POST /shot-image    — 외부 클라이언트(대시보드) 수동 촬영 (인원 캐시 기준 즉시 실행 또는 큐 대기)
POST /move          — 외부 클라이언트(대시보드) 수동 이동
POST /set-position  — 외부 클라이언트(대시보드) 기준점 이동 (HOME / SECTION / CUSTOM)
"""
from __future__ import annotations

# .env 를 os.environ 으로 명시 로드 — pydantic-settings 는 Settings 인스턴스로만 읽고
# os.environ 에 propagate 하지 않음. 모듈 load-time 의 os.getenv() flag
# (SSS_DEMO_STUB, PLOTTER_MOCK_MODE 등) 가 .env 값을 보려면 *모든 import 이전* 에 실행.
from dotenv import load_dotenv  # noqa: E402
load_dotenv()  # noqa: E402

from contextlib import asynccontextmanager  # noqa: E402

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from app.api.v1.router import router as v1_router  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.deps import build_services, dispose_services  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    services = await build_services(settings)
    app.state.services = services
    try:
        yield
    finally:
        await dispose_services(services)


app = FastAPI(title="AURA Device Control API", lifespan=lifespan)

# CORS — SimPage(#/sim) 가 DCA 의 /event/access · /scan-queue 를 직접 호출 (vision 대체).
# production 에선 vision pipeline 이 같은 host 에서 호출하지만, sim/local 검증에선 FE
# (다른 origin) 에서 호출하므로 전체 허용. 운영 외부 노출 endpoint 가 아님.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router)


@app.exception_handler(TimeoutError)
async def mqtt_timeout_handler(_request: Request, exc: TimeoutError) -> JSONResponse:
    return JSONResponse(
        status_code=504,
        content={"success": False, "message": str(exc)},
    )


@app.get("/")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "mode": "live"}
