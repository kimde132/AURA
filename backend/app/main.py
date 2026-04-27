"""FastAPI 앱 진입점.

- CORS 미들웨어 등록 (개발 환경 기준 전체 허용)
- lifespan 이벤트로 인프라(DB/Redis/MQTT) 연결 및 해제 처리 (스켈레톤)
- 헬스체크 엔드포인트 제공 (GET /)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # TODO: MongoDB / MySQL / Redis / MQTT 연결 초기화
    yield
    # TODO: 연결 해제 및 리소스 정리


app = FastAPI(
    title=settings.APP_NAME,
    description="AI 비전 기반 지능형 재고 자율 운영 시스템 백엔드 API",
    version="0.1.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# 개발 환경 CORS - 운영 배포 시 화이트리스트로 제한 필요
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["health"])
async def health_check() -> dict[str, str]:
    """서비스 기동 여부 확인용 헬스체크."""
    return {"status": "ok", "service": "smart-inventory-backend"}
