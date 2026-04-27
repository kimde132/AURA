"""재고 유스케이스 서비스."""
from app.domain.inventory.ports import InventoryRepository


class InventoryService:
    """재고 조회/입출고 등 유스케이스를 담당."""

    def __init__(self, repository: InventoryRepository) -> None:
        self._repo = repository

    # TODO: 유스케이스 메서드 정의 예정 (list_skus, register_movement 등)
