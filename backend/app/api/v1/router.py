"""API v1 라우터 진입점."""
from fastapi import APIRouter

from app.api.v1 import (
    admin,
    alerts,
    analytics,
    auth,
    dashboard,
    demo,
    events,
    expiry,
    internal,
    inventory,
    monitoring,
    scans,
    scope,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(scope.router, prefix="/scope", tags=["scope"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
api_router.include_router(expiry.router, prefix="/expiry", tags=["expiry"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(internal.router, prefix="/internal", tags=["internal"])
api_router.include_router(events.router, tags=["events"])
api_router.include_router(scans.router, tags=["scans"])
api_router.include_router(demo.router)   # /demo/* — sim baseline reset (dev only)
