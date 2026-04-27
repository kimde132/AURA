"""유통기한 유스케이스 서비스."""
from app.domain.expiry.ports import ExpiryRepository


class ExpiryService:
    """OCR 인식 결과 등록 / 만료 임박 알림 등을 담당."""

    def __init__(self, repository: ExpiryRepository) -> None:
        self._repo = repository

    # TODO: 유스케이스 메서드 정의 예정
