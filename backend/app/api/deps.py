"""FastAPI 공통 의존성 주입 함수 모음.

DB 세션, 현재 사용자, 권한 검증, 인프라 어댑터 핸들 등 라우터들이 공유하는
의존성을 정의한다.
"""
from app.infrastructure.mqtt import get_client as _get_mqtt_client
from app.infrastructure.mqtt.client import MQTTClient


def get_mqtt() -> MQTTClient:
    """MQTT 클라이언트 의존성. 앱 lifespan에서 connect 완료 이후에 사용 가능."""
    return _get_mqtt_client()


# TODO: get_mongo_db, get_mysql_session, get_redis, get_current_user 등 정의 예정
