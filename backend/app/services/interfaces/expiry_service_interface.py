"""유통기한 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from app.models.expiry import (
    ExpiryBatchesResponse,
    FefoByZoneResponse,
    FefoComplianceResponse,
    FefoViolationsResponse,
    RiskItemsResponse,
)


class ExpiryServiceInterface(ABC):
    @abstractmethod
    async def get_batches(
        self,
        site_id: str,
        zone_id: str | None = None,
        sku_id: str | None = None,
        status: str | None = None,
        sort: str = "expiry_asc",
        page: int = 1,
        limit: int = 20,
    ) -> ExpiryBatchesResponse: ...

    @abstractmethod
    async def get_risk_items(
        self, site_id: str, zone_id: str | None = None, status: str | None = None
    ) -> RiskItemsResponse: ...

    @abstractmethod
    async def get_fefo_compliance(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        period: str = "daily",
    ) -> FefoComplianceResponse: ...

    @abstractmethod
    async def get_fefo_violations(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
        zone_id: str | None = None,
        sku_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> FefoViolationsResponse: ...

    @abstractmethod
    async def get_fefo_by_zone(
        self,
        site_id: str,
        zone_id: str,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> FefoByZoneResponse: ...
