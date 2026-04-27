"""재고 저장소 어댑터 (MongoDB 기반 예정)."""
from app.domain.inventory.ports import InventoryRepository


class MongoInventoryRepository(InventoryRepository):
    """MongoDB로 재고 영속화."""

    # TODO: ABC 메서드 구현 예정
    pass
