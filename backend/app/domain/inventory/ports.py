"""재고 도메인 포트(인터페이스).

infrastructure/repositories의 어댑터가 이 ABC를 구현한다.
Hexagonal: domain은 구현체를 모르고 추상에만 의존한다.
"""
from abc import ABC, abstractmethod


class InventoryRepository(ABC):
    """재고 영속성 추상 인터페이스."""

    # TODO: list_skus, get_sku, save_movement 등 메서드 시그니처 정의 예정
    pass
