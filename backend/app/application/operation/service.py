"""운영 유스케이스 서비스."""
from app.domain.operation.ports import OperationRepository


class OperationService:
    """집계/통계/발주 추천 등을 담당."""

    def __init__(self, repository: OperationRepository) -> None:
        self._repo = repository

    # TODO: 유스케이스 메서드 정의 예정
