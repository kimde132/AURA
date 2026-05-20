"""애플리케이션 환경 설정 모듈.

`.env` 파일의 *컴포넌트 변수* (USER/PWD/HOST/PORT/DB)를 읽어
DB 연결 URL을 동적으로 조립한다. 비밀번호는 SSOT 원칙에 따라
한 곳에만 적고, FastAPI 앱과 docker-compose의 DB 컨테이너가
동일한 변수를 공유한다.
"""
from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 앱 메타
    APP_NAME: str = "smart-inventory-backend"
    DEBUG: bool = True

    # MongoDB - docker-compose가 사용하는 MONGO_INITDB_* 변수와 공유
    MONGO_INITDB_ROOT_USERNAME: str = "admin"
    MONGO_INITDB_ROOT_PASSWORD: str = "changeme"
    MONGODB_HOST: str = "localhost"          # docker 배포 시 "mongodb"로 오버라이드
    MONGODB_PORT: int = 27017
    MONGODB_DATABASE: str = "aura"

    # MySQL - docker-compose의 MYSQL_* 변수와 공유
    MYSQL_USER: str = "aura"
    MYSQL_PASSWORD: str = "aura_pass"
    MYSQL_ROOT_PASSWORD: str = "changeme"
    MYSQL_HOST: str = "localhost"            # docker 배포 시 "mysql"로 오버라이드
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "aura"

    # Redis
    REDIS_HOST: str = "localhost"            # docker 배포 시 "redis"로 오버라이드
    REDIS_PORT: int = 6379

    # JWT
    JWT_SECRET: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE: int = 3600                   # 단위: 초

    # MQTT
    MQTT_BROKER_HOST: str = "localhost"      # docker 배포 시 "mosquitto"로 오버라이드
    MQTT_BROKER_PORT: int = 1883

    # DCA (Device Control API) — ADR-039 수동 스캔 트리거 호출 대상
    DCA_URL: str = "http://device_control:8001"
    DCA_TIMEOUT: float = 5.0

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

    # ---- 조립된 연결 URL (인프라 레이어가 사용) ----

    @property
    def MONGODB_URL(self) -> str:
        user = quote_plus(self.MONGO_INITDB_ROOT_USERNAME)
        pwd = quote_plus(self.MONGO_INITDB_ROOT_PASSWORD)
        return f"mongodb://{user}:{pwd}@{self.MONGODB_HOST}:{self.MONGODB_PORT}"

    @property
    def MYSQL_URL(self) -> str:
        user = quote_plus(self.MYSQL_USER)
        pwd = quote_plus(self.MYSQL_PASSWORD)
        # charset=utf8mb4 명시 — FE 한글 mojibake 방지 (한글 컬럼·sku_name·section_name 등)
        return (
            f"mysql+aiomysql://{user}:{pwd}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            f"?charset=utf8mb4"
        )

    @property
    def REDIS_URL(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """앱 전역에서 동일 인스턴스를 재사용하기 위한 캐시 접근자."""
    return Settings()


settings = get_settings()
