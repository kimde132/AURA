"""재고 도메인 모델 - 순수 비즈니스 엔티티."""
from pydantic import BaseModel


# TODO: SKU, Stock, StockMovement 등 도메인 모델 정의 예정
class SKU(BaseModel):
    """상품 식별 단위 (Stock Keeping Unit)."""

    pass
