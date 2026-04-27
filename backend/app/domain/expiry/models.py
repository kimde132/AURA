"""유통기한 도메인 모델."""
from pydantic import BaseModel


# TODO: ExpiryRecord, ExpiryPolicy 등 정의 예정
class ExpiryRecord(BaseModel):
    """OCR로 인식된 유통기한 기록."""

    pass
