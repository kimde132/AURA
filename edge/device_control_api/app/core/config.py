"""Device Control API 환경 설정.

운영(온프레미스): MQTT 브로커/Jetson/분석 서버 실제 호스트
개발(EC2 또는 로컬): Mock 모드로 단독 실행 가능

`.env` 파일에서 값을 읽고, 없으면 docker-compose 기준 기본값 사용.
"""
from __future__ import annotations

import os
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# PLOTTER_MOCK_MODE 일 때 settle sec 자동 0 — mock 은 안정화 대기 의미 없음.
# 운영(real plotter) 에선 흔들림 방지 위해 default 값 유지.
_PLOTTER_MOCK = os.getenv("PLOTTER_MOCK_MODE", "false").lower() in {"true", "1", "yes"}


class Settings(BaseSettings):
    APP_NAME: str = "aura-device-control-api"
    DEBUG: bool = True

    # MQTT 브로커 (compose 내부에서는 "mosquitto", 온프레미스에서는 실제 호스트)
    MQTT_BROKER_HOST: str = "mosquitto"
    MQTT_BROKER_PORT: int = 1883
    MQTT_PLOTTER_ID: str = "plotter-1"
    MQTT_RESPONSE_TIMEOUT: float = 10.0
    # 인증 — 운영 환경 .env 로 반드시 강제. 빈 값이면 mqtt_publisher 가
    # username_pw_set 호출을 건너뛰고 익명 연결 시도 (브로커가 require_auth=true 면 거절).
    # 평문 default 를 코드에 두지 않는다 (credential 노출 방지).
    MQTT_USERNAME: str = ""
    MQTT_PASSWORD: str = ""

    # 클라우드 백엔드 — 스캔 결과 POST 대상
    BACKEND_URL: str = "http://backend:8000"
    SITE_ID: str = "site-001"
    ZONE_ID: str = "zone-A"

    # 고정 카메라 장치 식별자 — /events/access relay 시 camera_id 필드에 사용
    CAMERA_ID: str = "fixed-camera-01"

    # 분석 서버 (SSS) — enterprise 운영 메인
    SSS_BASE_URL: str = "http://your-sss-host.example.com:9000"

    DELAY_SECONDS: float = 5.0
    NOISE_DELTA_THRESHOLD: int = 1

    # Z 이동 후 모터 안정화 대기 (sec) — 임베팀 흔들림 보고로 도입.
    # Jetson move_z 응답은 PWM 송출 완료 시점이라 물리적 안정화 보증 없음.
    # 임시값 3.0초. 실측 후 .env로 튜닝 가능 (Z_SETTLE_SEC=...).
    # PLOTTER_MOCK_MODE=true → 안정화 의미 없으니 자동 0 (.env override 가능).
    Z_SETTLE_SEC: float = 0.0 if _PLOTTER_MOCK else 3.0

    # 스캔 루프 안정화·정책 상수 (dca_magic_numbers_to_env plan 적용)
    # PLOTTER_MOCK_MODE=true → 모두 자동 0 (mock 환경 BE 응답 지연 제거).
    XY_SETTLE_SEC: float = 0.0 if _PLOTTER_MOCK else 5.0       # goto_sec 후 XY 이동 안정화
    Z_HOME_SETTLE_SEC: float = 0.0 if _PLOTTER_MOCK else 2.0   # z_home 후 안정화 (snap 직후)
    XY_MOVE_SETTLE_SEC: float = 0.0 if _PLOTTER_MOCK else 5.0  # XY move() 후 재촬영 전 안정화
    OVERVIEW_Z_MM: float = 30.0          # overview 촬영 Z 높이 (mm)
    SCAN_MAX_ITERATIONS: int = 20        # next_action 분기 루프 최대
    BACKEND_UPLOAD_TIMEOUT_SEC: float = 5.0  # BE 이미지 업로드 타임아웃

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

    @model_validator(mode="after")
    def _force_zero_settle_on_mock(self) -> "Settings":
        """PLOTTER_MOCK_MODE=true 면 .env 의 SETTLE 값도 강제 0 (override).
        mock 환경엔 안정화 대기 의미 없으므로 BE alert 도착 지연 제거.
        """
        if _PLOTTER_MOCK:
            self.XY_SETTLE_SEC = 0.0
            self.Z_SETTLE_SEC = 0.0
            self.Z_HOME_SETTLE_SEC = 0.0
            self.XY_MOVE_SETTLE_SEC = 0.0
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
