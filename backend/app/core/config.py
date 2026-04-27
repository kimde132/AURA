"""애플리케이션 환경 설정 모듈.

`.env` 파일의 값을 `pydantic-settings.BaseSettings`로 로드하여
타입이 검증된 단일 `settings` 객체로 제공한다.
인프라/유스케이스 레이어는 이 객체를 통해서만 환경값을 참조한다.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 앱 메타
    APP_NAME: str = "smart-inventory-backend"
    DEBUG: bool = True

    # DB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MYSQL_URL: str = "mysql+aiomysql://user:password@localhost:3306/inventory"
    REDIS_URL: str = "redis://localhost:6379"

    # JWT
    SECRET_KEY: str = "change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # MQTT
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883

    # AWS
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET_NAME: str = ""
    AWS_REGION: str = "ap-northeast-2"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """앱 전역에서 동일 인스턴스를 재사용하기 위한 캐시 접근자."""
    return Settings()


settings = get_settings()
