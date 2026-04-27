"""운영 통계 API 라우터."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def get_summary() -> dict:
    # TODO: OperationService와 연결하여 실제 집계 반환
    return {"summary": {}}
