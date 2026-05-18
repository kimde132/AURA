"""SSS 분석 서버 환경 설정."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "sss-analysis-server"
    DEBUG: bool = False
    LOG_LEVEL: str = "info"

    # 탐지 임계값
    BARCODE_CONFIDENCE_THRESHOLD: float = 0.7
    RETRY_COUNT_LIMIT: int = 3
    CONTOUR_FALLBACK_CONFIDENCE: float = 0.35
    BARCODE_SUCCESS_CONFIDENCE: float = 0.92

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
