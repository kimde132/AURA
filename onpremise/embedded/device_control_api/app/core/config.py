"""Device Control API 환경 설정.

운영(온프레미스): MQTT 브로커/Jetson/분석 서버 실제 호스트
개발(EC2 또는 로컬): Mock 모드로 단독 실행 가능

`.env` 파일에서 값을 읽고, 없으면 docker-compose 기준 기본값 사용.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "aura-device-control-api"
    DEBUG: bool = True

    # MQTT 브로커 (compose 내부에서는 "mosquitto", 온프레미스에서는 실제 호스트)
    MQTT_BROKER_HOST: str = "mosquitto"
    MQTT_BROKER_PORT: int = 1883
    MQTT_PLOTTER_ID: str = "plotter-1"
    MQTT_RESPONSE_TIMEOUT: float = 10.0
    MQTT_USERNAME: str = "s302"
    MQTT_PASSWORD: str = "1"

    # Mock 토글: true 면 MQTT/Jetson/분석서버 Mock 구현체 주입
    DEVICE_MOCK_MODE: bool = True

    # 클라우드 백엔드 — 스캔 결과 POST 대상
    BACKEND_URL: str = "http://backend:8000"
    SITE_ID: str = "site-001"

    # 고정 카메라 장치 식별자 — /events/access relay 시 camera_id 필드에 사용
    CAMERA_ID: str = "fixed-camera-01"

    # 기업 분석 서버 (SSS) — Mock/Real 토글 및 Base URL
    ANALYSIS_MOCK_MODE: bool = True
    SSS_MODE: str = "gpu"              # "enterprise" | "gpu" (analysis_server_real.py URL 자동 선택)
    SSS_BASE_URL: str = "http://paymentinapp.iptime.org:9000"  # SSS_MODE 미매칭 시 폴백

    # ADR-014 딜레이 정책
    DELAY_SECONDS: float = 5.0
    NOISE_DELTA_THRESHOLD: int = 1

    # Redis — person_count 캐시 (ADR-029)
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379

    # MySQL — sections 마스터 데이터 (Section CRUD API)
    MYSQL_HOST: str = "mysql"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "aura"
    MYSQL_PASSWORD: str = "aura_pass"
    MYSQL_DB: str = "aura"

    # JWT — Section CRUD 엔드포인트 인증
    # 빈 문자열이면 인증 스킵 (개발/Mock 환경). 운영 시 클라우드 백엔드 SECRET_KEY와 일치 필요.
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
