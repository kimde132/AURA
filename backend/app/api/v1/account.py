"""계정 API 라우터."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/me")
async def get_me() -> dict:
    # TODO: AccountService 및 인증 의존성과 연결
    return {"user": None}
