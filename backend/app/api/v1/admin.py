"""관리자 API. super_admin / ops_manager 전용."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_mysql_session, require_roles
from app.models.admin import (
    AdminUsersResponse,
    CapacitySettingsResponse,
    CreateSectionAdminRequest,
    CreateSkuRequest,
    CreateSkuResponse,
    CreateUserRequest,
    CreateUserResponse,
    GrantZonePermissionsRequest,
    ResetPasswordResponse,
    ResetRequestResponse,
    ResetRequestsResponse,
    SectionAdminItem,
    SectionAdminListResponse,
    SkusResponse,
    UpdateCapacityRequest,
    UpdateSectionAdminRequest,
    UpdateUserRequest,
    UserPermissionsResponse,
)
from app.models.common import SuccessResponse
from app.repositories.admin_repo import AdminRepository
from app.services.admin_service import AdminService

router = APIRouter()

_authz = require_roles("super_admin", "ops_manager")


# ===== debug — 알림 잡 수동 트리거 (시연·운영 점검용) =====

@router.post("/alerts/trigger-stock", response_model=SuccessResponse)
async def trigger_stock_alerts(
    request: Request,
    user: dict = Depends(_authz),
):
    """재고 알림 잡(check_stock_alerts) 수동 트리거.

    cron(매일 00:05 UTC) fallback과 reconcile fire-and-forget을 보완하는 디버그용.
    시연 직전 즉시 상태 동기화 또는 운영 점검 시 사용.
    super_admin / ops_manager 전용.
    """
    from app.core.alert_jobs import check_stock_alerts
    await check_stock_alerts(request.app)
    return SuccessResponse(data={"triggered": "stock"})


@router.post("/alerts/trigger-expiry", response_model=SuccessResponse)
async def trigger_expiry_alerts(
    request: Request,
    user: dict = Depends(_authz),
):
    """유통기한 알림 잡(check_expiry_alerts) 수동 트리거. 디버그용."""
    from app.core.alert_jobs import check_expiry_alerts
    await check_expiry_alerts(request.app)
    return SuccessResponse(data={"triggered": "expiry"})


def _service(session: AsyncSession) -> AdminService:
    return AdminService(AdminRepository(session))


# ===== users =====

@router.get("/users", response_model=SuccessResponse[AdminUsersResponse])
async def list_users(
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).list_users(site_id=user["site_id"])
    return SuccessResponse(data=data)


@router.post(
    "/users",
    response_model=SuccessResponse[CreateUserResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    req: CreateUserRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(session).create_user(
            username=req.username, email=req.email, role=req.role,
            site_id=req.site_id, created_by=user["sub"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return SuccessResponse(data=data)


@router.post(
    "/users/{user_id}/reset-password",
    response_model=SuccessResponse[ResetPasswordResponse],
)
async def reset_password(
    user_id: str,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(session).reset_password(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=data)


@router.patch("/users/{user_id}", response_model=SuccessResponse)
async def update_user(
    user_id: str,
    req: UpdateUserRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        await _service(session).update_user(user_id, req.model_dump(exclude_none=True))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=None)


# ===== zone_permissions =====

@router.get(
    "/users/{user_id}/permissions",
    response_model=SuccessResponse[UserPermissionsResponse],
)
async def get_user_permissions(
    user_id: str,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).get_user_permissions(user_id)
    return SuccessResponse(data=data)


@router.post(
    "/users/{user_id}/permissions",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
)
async def grant_permissions(
    user_id: str,
    req: GrantZonePermissionsRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    await _service(session).grant_zone_permissions(user_id, req.zone_ids, granted_by=user["sub"])
    return SuccessResponse(data=None)


@router.delete("/users/{user_id}/permissions/{zone_id}", response_model=SuccessResponse)
async def revoke_permission(
    user_id: str,
    zone_id: str,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        await _service(session).revoke_zone_permission(user_id, zone_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return SuccessResponse(data=None)


# ===== skus =====

@router.get("/skus", response_model=SuccessResponse[SkusResponse])
async def list_skus(
    keyword: str | None = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).list_skus(
        site_id=user["site_id"], keyword=keyword, page=page, limit=limit,
    )
    return SuccessResponse(data=data)


@router.post(
    "/skus",
    response_model=SuccessResponse[CreateSkuResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_sku(
    req: CreateSkuRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).create_sku(
        site_id=user["site_id"], sku_data=req.model_dump(),
    )
    return SuccessResponse(data=data)


# ===== password_reset_requests =====

@router.get(
    "/users/password-reset-requests",
    response_model=SuccessResponse[ResetRequestsResponse],
)
async def list_password_reset_requests(
    status: str = "pending",
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).list_password_reset_requests(status, page, limit)
    return SuccessResponse(data=data)


@router.patch(
    "/users/password-reset-requests/{request_id}",
    response_model=SuccessResponse[ResetRequestResponse],
)
async def complete_password_reset_request(
    request_id: str,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    try:
        data = await _service(session).complete_password_reset_request(
            request_id, completed_by=user["sub"]
        )
    except ValueError as exc:
        if str(exc) == "not_found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="요청을 찾을 수 없습니다.")
        if str(exc) == "already_completed":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="이미 처리된 요청입니다.")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return SuccessResponse(data=data)


# ===== capacity_settings =====

@router.get(
    "/capacity-settings",
    response_model=SuccessResponse[CapacitySettingsResponse],
)
async def list_capacity_settings(
    sku_id: str | None = None,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).list_capacity_settings(
        site_id=user["site_id"], sku_id=sku_id,
    )
    return SuccessResponse(data=data)


@router.patch("/capacity-settings", response_model=SuccessResponse)
async def update_capacity_setting(
    req: UpdateCapacityRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    await _service(session).update_capacity(
        site_id=user["site_id"],
        sku_id=req.sku_id, section_id=req.section_id, standard_qty=req.standard_qty,
        updated_by=user["sub"],
    )
    return SuccessResponse(data=None)


# ===== sections (FE Q-6) =====
# BaseModel + Generic 응답 명시 — 본 PR이 BaseModel 전환의 첫 endpoint (전반 plan 별도).
# 정규화된 sections + plotter_sections를 평탄 응답으로 노출.

@router.get(
    "/sections",
    response_model=SuccessResponse[SectionAdminListResponse],
)
async def admin_list_sections(
    zone_id: str | None = None,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).list_sections(site_id=user["site_id"], zone_id=zone_id)
    return SuccessResponse(data=data)


@router.get(
    "/sections/{section_id}",
    response_model=SuccessResponse[SectionAdminItem],
)
async def admin_get_section(
    section_id: int,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).get_section(section_id)
    return SuccessResponse(data=data)


@router.post(
    "/sections",
    response_model=SuccessResponse[SectionAdminItem],
    status_code=status.HTTP_201_CREATED,
)
async def admin_create_section(
    req: CreateSectionAdminRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).create_section(req)
    return SuccessResponse(data=data)


@router.put(
    "/sections/{section_id}",
    response_model=SuccessResponse[SectionAdminItem],
)
async def admin_update_section(
    section_id: int,
    req: UpdateSectionAdminRequest,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    data = await _service(session).update_section(section_id, req)
    return SuccessResponse(data=data)


@router.delete(
    "/sections/{section_id}",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
)
async def admin_delete_section(
    section_id: int,
    user: dict = Depends(_authz),
    session: AsyncSession = Depends(get_mysql_session),
):
    await _service(session).delete_section(section_id)
    return SuccessResponse(data={"section_id": section_id, "deleted": True})
