"""인증 API."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_mysql_session, get_redis
from app.models.auth import LoginResponse, MeResponse, PasswordResetRequestResponse
from app.models.common import SuccessResponse
from app.repositories.admin_repo import AdminRepository
from app.services.auth_service import AuthService

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class PasswordResetRequestCreate(BaseModel):
    username_or_email: str


@router.post("/login", response_model=SuccessResponse[LoginResponse])
async def login(
    req: LoginRequest,
    session: AsyncSession = Depends(get_mysql_session),
    redis: Redis = Depends(get_redis),
):
    service = AuthService(AdminRepository(session), redis)
    try:
        data = await service.login(req.username, req.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    return SuccessResponse(data=data)


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_mysql_session),
    redis: Redis = Depends(get_redis),
):
    service = AuthService(AdminRepository(session), redis)
    exp_ts = user.get("exp")
    exp_dt = (
        datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        if isinstance(exp_ts, (int, float))
        else None
    )
    await service.logout(user["sub"], jti=user.get("jti"), exp=exp_dt)
    return SuccessResponse(data=None)


@router.patch("/password", response_model=SuccessResponse)
async def change_password(
    req: ChangePasswordRequest,
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_mysql_session),
    redis: Redis = Depends(get_redis),
):
    service = AuthService(AdminRepository(session), redis)
    try:
        await service.change_password(user["sub"], req.current_password, req.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return SuccessResponse(data=None)


@router.post(
    "/password-reset-requests",
    response_model=SuccessResponse[PasswordResetRequestResponse],
)
async def create_password_reset_request(
    req: PasswordResetRequestCreate,
    session: AsyncSession = Depends(get_mysql_session),
    redis: Redis = Depends(get_redis),
):
    service = AuthService(AdminRepository(session), redis)
    data = await service.create_password_reset_request(req.username_or_email)
    return SuccessResponse(data=data)


@router.get("/me", response_model=SuccessResponse[MeResponse])
async def get_me(
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_mysql_session),
    redis: Redis = Depends(get_redis),
):
    service = AuthService(AdminRepository(session), redis)
    try:
        data = await service.get_me(user["sub"])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)
