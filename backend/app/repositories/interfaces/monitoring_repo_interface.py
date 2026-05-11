"""AI 모니터링 도메인 Repository 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class MonitoringRepositoryInterface(ABC):
    # ===== scan_logs =====

    @abstractmethod
    async def find_scan_logs(
        self,
        site_id: str,
        failure_reason: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_scan_logs(
        self,
        site_id: str,
        failure_reason: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int: ...

    # ===== motion_logs =====

    @abstractmethod
    async def find_motion_logs(
        self,
        site_id: str,
        log_type: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_motion_logs(
        self,
        site_id: str,
        log_type: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int: ...

    # ===== detection_metrics =====

    @abstractmethod
    async def find_detection_metrics(
        self,
        site_id: str,
        metric_type: str,
        component: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def aggregate_metric_summary(
        self,
        site_id: str,
        metric_type: str,
        component: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any] | None: ...

    @abstractmethod
    async def find_latest_metric_per_component(
        self, site_id: str
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def find_threshold_breaches(
        self,
        site_id: str,
        component: str | None = None,
        keyword: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def count_threshold_breaches(
        self,
        site_id: str,
        component: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> int: ...
