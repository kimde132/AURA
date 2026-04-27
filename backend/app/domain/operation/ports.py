"""운영 도메인 포트(인터페이스)."""
from abc import ABC, abstractmethod


class OperationRepository(ABC):
    """운영 통계/발주 영속성 추상 인터페이스."""

    # TODO: aggregate_daily, recommend_orders 등 메서드 시그니처 정의 예정
    pass
