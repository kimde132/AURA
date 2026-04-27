"""재고 도메인 API 라우터."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def list_skus() -> dict:
    # TODO: InventoryService와 연결하여 실제 목록 반환
    return {"items": [], "total": 0}
