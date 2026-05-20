"""FastAPI 앱 진입점.

- CORS 미들웨어 등록 (개발 환경 기준 전체 허용)
- lifespan에서 인프라(MongoDB/MySQL/Redis) 연결을 시도하되 실패해도 앱이 죽지 않도록 격리
- /api/v1 라우터 등록
- 헬스체크 엔드포인트 제공 (GET /)
"""
import logging
from contextlib import asynccontextmanager

import socketio as _sio_lib
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core import database
from app.core.alert_jobs import check_expiry_alerts, check_stock_alerts
from app.core.changestream import start_change_streams
from app.core.config import settings
from app.core.scheduler import scheduler
from app.core.socketio import sio

logger = logging.getLogger(__name__)


class _HealthCheckLogFilter(logging.Filter):
    """uvicorn access log에서 헬스체크(GET /) 라인을 숨김.

    nginx healthcheck/외부 모니터링 폴링이 access log를 도배해 운영 로그 가독성을 해치므로
    `GET / HTTP/...` 패턴만 차단한다. /api/v1/* 등 일반 요청은 영향 없음.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:
            return True
        return '"GET / HTTP' not in msg


logging.getLogger("uvicorn.access").addFilter(_HealthCheckLogFilter())


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 인프라 연결 - 개별 실패가 앱 부팅을 막지 않도록 각각 격리
    for name, connector in (
        ("MongoDB", database.connect_mongo),
        ("MySQL", database.connect_mysql),
        ("Redis", database.connect_redis),
    ):
        try:
            await connector(app)
        except Exception as exc:  # noqa: BLE001 - 부팅 단계에서는 모든 예외를 흡수
            logger.warning("%s 연결 실패 (앱은 계속 기동): %s", name, exc)

    # Change Stream 구독 시작 - MongoDB 연결 실패 시 스킵
    cs_tasks: list = []
    mongo_client = getattr(app.state, "mongo_client", None)
    if mongo_client is not None:
        try:
            db = mongo_client[settings.MONGODB_DATABASE]
            cs_tasks = await start_change_streams(db, sio)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Change Stream 시작 실패 (앱은 계속 기동): %s", exc)

    # 알림 스케줄러 시작 - UTC 자정에 트리거 후 잡 내부에서 site별 timezone 처리
    try:
        scheduler.add_job(
            check_expiry_alerts,
            CronTrigger(hour=0, minute=0, timezone="UTC"),
            args=[app],
            id="expiry_alerts",
            replace_existing=True,
        )
        scheduler.add_job(
            check_stock_alerts,
            CronTrigger(hour=0, minute=5, timezone="UTC"),
            args=[app],
            id="stock_alerts",
            replace_existing=True,
        )
        scheduler.start()
        logger.info("알림 스케줄러 시작 (expiry_alerts, stock_alerts)")
    except Exception as exc:  # noqa: BLE001
        logger.warning("스케줄러 시작 실패 (앱은 계속 기동): %s", exc)

    yield

    # 스케줄러 종료
    try:
        if scheduler.running:
            scheduler.shutdown(wait=False)
    except Exception as exc:  # noqa: BLE001
        logger.warning("스케줄러 종료 실패: %s", exc)

    # Change Stream 종료
    for task in cs_tasks:
        task.cancel()

    for name, disconnector in (
        ("MongoDB", database.disconnect_mongo),
        ("MySQL", database.disconnect_mysql),
        ("Redis", database.disconnect_redis),
    ):
        try:
            await disconnector(app)
        except Exception as exc:  # noqa: BLE001
            logger.warning("%s 연결 해제 실패: %s", name, exc)


app = FastAPI(
    title=settings.APP_NAME,
    description="AI 비전 기반 지능형 재고 자율 운영 시스템 백엔드 API",
    version="0.1.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    openapi_url="/api/v1/openapi.json",
)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=settings.APP_NAME,
        version="0.1.0",
        description="AI 비전 기반 지능형 재고 자율 운영 시스템 백엔드 API",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"]["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# 개발 환경 CORS - 운영 배포 시 화이트리스트로 제한 필요
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """500 에러를 ExceptionMiddleware 안에서 처리 → CORSMiddleware가 헤더를 추가할 수 있도록."""
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["health"])
async def health_check() -> dict[str, str]:
    """서비스 기동 여부 확인용 헬스체크."""
    return {"status": "ok", "service": settings.APP_NAME}


# Socket.io ASGI 앱 마운트 - uvicorn은 socket_app을 실행해야 함
# (Dockerfile CMD: uvicorn app.main:socket_app)
socket_app = _sio_lib.ASGIApp(sio, other_asgi_app=app)
