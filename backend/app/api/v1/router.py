"""API v1 라우터 진입점.

각 도메인 라우터를 prefix와 tags로 모아 단일 APIRouter로 노출한다.
"""
from fastapi import APIRouter

from app.api.v1 import account, expiry, inventory, operation

api_router = APIRouter()
api_router.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
api_router.include_router(expiry.router, prefix="/expiry", tags=["expiry"])
api_router.include_router(operation.router, prefix="/operation", tags=["operation"])
api_router.include_router(account.router, prefix="/account", tags=["account"])
