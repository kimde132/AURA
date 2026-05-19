"""AI 모니터링 서비스 인터페이스."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from app.models.monitoring import (
    DeviceStatusResponse,
    MetricsResponse,
    MotionLogsResponse,
    OcrAccuracyResponse,
    ScanLogsResponse,
    SystemLogsResponse,
)


class MonitoringServiceInterface(ABC):
    @abstractmethod
    async def get_scan_logs(
        self,
        site_id: str,
        failure_reason: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ScanLogsResponse: ...

    @abstractmethod
    async def get_ocr_accuracy(
        self, site_id: str, start_date: datetime, end_date: datetime
    ) -> OcrAccuracyResponse: ...

    @abstractmethod
    async def get_motion_logs(
        self,
        site_id: str,
        log_type: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> MotionLogsResponse: ...

    @abstractmethod
    async def get_metrics(
        self,
        site_id: str,
        metric_type: str,
        start_date: datetime,
        end_date: datetime,
        component: str | None = None,
    ) -> MetricsResponse: ...

    @abstractmethod
    async def get_device_status(self, site_id: str) -> DeviceStatusResponse: ...

    @abstractmethod
    async def get_system_logs(
        self,
        site_id: str,
        category: str | None = None,
        keyword: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> SystemLogsResponse: ...
