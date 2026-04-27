"""운영 통계/발주 저장소 어댑터 (MySQL 기반 예정)."""
from app.domain.operation.ports import OperationRepository


class MySQLOperationRepository(OperationRepository):
    """MySQL로 집계/발주 이력 영속화."""

    # TODO: ABC 메서드 구현 예정
    pass
