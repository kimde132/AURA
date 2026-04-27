"""유통기한 도메인 포트(인터페이스)."""
from abc import ABC, abstractmethod


class ExpiryRepository(ABC):
    """유통기한 영속성 추상 인터페이스."""

    # TODO: save_record, find_expiring_within 등 메서드 시그니처 정의 예정
    pass
