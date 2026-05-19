"""AI 모니터링 서비스."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from app.models.monitoring import (
    DeviceStatusItem,
    DeviceStatusResponse,
    MetricsResponse,
    MetricTrendPoint,
    MotionLogItem,
    MotionLogsResponse,
    OcrAccuracyResponse,
    OcrAccuracyTrendPoint,
    OcrDistributionBucket,
    ScanLogItem,
    ScanLogsResponse,
    SystemLogItem,
    SystemLogsResponse,
)
from app.repositories.interfaces.monitoring_repo_interface import (
    MonitoringRepositoryInterface,
)
from app.services.interfaces.monitoring_service_interface import (
    MonitoringServiceInterface,
)


_OCR_BUCKETS = [("0.9-1.0", 0.9, 1.0001), ("0.8-0.9", 0.8, 0.9), ("0.0-0.8", 0.0, 0.8)]


class MonitoringService(MonitoringServiceInterface):
    def __init__(self, repo: MonitoringRepositoryInterface):
        self.repo = repo

    async def get_scan_logs(
        self,
        site_id: str,
        failure_reason: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ScanLogsResponse:
        skip = max(page - 1, 0) * limit
        items = await self.repo.find_scan_logs(
            site_id, failure_reason=failure_reason, zone_id=zone_id,
            start_date=start_date, end_date=end_date, skip=skip, limit=limit,
        )
        total = await self.repo.count_scan_logs(
            site_id, failure_reason=failure_reason, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
        )
        return ScanLogsResponse(
            items=[ScanLogItem(
                scan_id=int(it["scan_id"]),
                section_id=int(it["section_id"]),
                zone_id=it["zone_id"],
                failure_reason=it.get("failure_reason", ""),
                confidence=float(it.get("confidence") or 0.0),
                retry_count=int(it.get("retry_count") or 0),
                raw_ocr_text=it.get("raw_ocr_text"),
                failure_image_url=it.get("failure_image_url"),
                created_at=it["created_at"],
            ) for it in items],
            total_count=total,
        )

    async def get_ocr_accuracy(
        self,
        site_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> OcrAccuracyResponse:
        metrics = await self.repo.find_detection_metrics(
            site_id, metric_type="barcode_accuracy",
            start_date=start_date, end_date=end_date,
        )
        values = [float(m["value"]) for m in metrics if m.get("value") is not None]
        avg_conf = round(sum(values) / len(values), 4) if values else 0.0

        # 분포 (값이 0~1 또는 0~100 모두 가능 → 0~1로 정규화)
        normalized = [v if v <= 1.0 else v / 100.0 for v in values]
        distribution: list[OcrDistributionBucket] = []
        for label, low, high in _OCR_BUCKETS:
            count = sum(1 for v in normalized if low <= v < high)
            distribution.append(OcrDistributionBucket(range=label, count=count))

        # 일별 trend
        per_day: dict[str, list[float]] = defaultdict(list)
        for m, v in zip(metrics, normalized):
            d = m["measured_at"].date().isoformat() if hasattr(m["measured_at"], "date") else str(m["measured_at"])[:10]
            per_day[d].append(v)
        trend = [
            OcrAccuracyTrendPoint(date=d, success_rate=round(sum(vs) / len(vs) * 100, 2))
            for d, vs in sorted(per_day.items())
        ]

        failure_count = await self.repo.count_scan_logs(
            site_id, start_date=start_date, end_date=end_date,
        )
        success_rate = round(
            (len(values) - failure_count) / len(values) * 100, 2
        ) if values else 0.0
        return OcrAccuracyResponse(
            avg_confidence=avg_conf,
            success_rate=max(success_rate, 0.0),
            failure_count=failure_count,
            distribution=distribution,
            trend=trend,
        )

    async def get_motion_logs(
        self,
        site_id: str,
        log_type: str | None = None,
        zone_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> MotionLogsResponse:
        skip = max(page - 1, 0) * limit
        items = await self.repo.find_motion_logs(
            site_id, log_type=log_type, zone_id=zone_id,
            start_date=start_date, end_date=end_date, skip=skip, limit=limit,
        )
        total = await self.repo.count_motion_logs(
            site_id, log_type=log_type, zone_id=zone_id,
            start_date=start_date, end_date=end_date,
        )
        return MotionLogsResponse(
            items=[MotionLogItem(
                log_id=str(it.get("log_id") or it.get("_id", "")),
                zone_id=it.get("zone_id", ""),
                log_type=it["log_type"],
                detection_confidence=float(it.get("detection_confidence") or 0.0),
                motion_pattern=it.get("motion_pattern"),
                failure_clip_url=it.get("failure_clip_url"),
                created_at=it["created_at"],
            ) for it in items],
            total_count=total,
        )

    async def get_metrics(
        self,
        site_id: str,
        metric_type: str,
        start_date: datetime,
        end_date: datetime,
        component: str | None = None,
    ) -> MetricsResponse:
        summary = await self.repo.aggregate_metric_summary(
            site_id, metric_type, component=component,
            start_date=start_date, end_date=end_date,
        )
        rows = await self.repo.find_detection_metrics(
            site_id, metric_type, component=component,
            start_date=start_date, end_date=end_date,
        )
        if not summary:
            summary = {"avg_value": 0, "min_value": 0, "max_value": 0,
                       "below_threshold_count": 0, "threshold": 0}
        trend = [
            MetricTrendPoint(
                timestamp=r["measured_at"],
                value=float(r["value"]),
                is_below_threshold=bool(r.get("is_below_threshold", False)),
            )
            for r in rows
        ]
        return MetricsResponse(
            metric_type=metric_type,
            component=component,
            avg_value=float(summary.get("avg_value") or 0),
            min_value=float(summary.get("min_value") or 0),
            max_value=float(summary.get("max_value") or 0),
            threshold=float(summary.get("threshold") or 0),
            below_threshold_count=int(summary.get("below_threshold_count") or 0),
            trend=trend,
        )

    async def get_device_status(self, site_id: str) -> DeviceStatusResponse:
        rows = await self.repo.find_latest_metric_per_component(site_id)
        devices: list[DeviceStatusItem] = []
        for r in rows:
            comp = r.get("_id") or "unknown"
            devices.append(DeviceStatusItem(
                component=comp,
                name=comp,
                status="online" if not r.get("is_below_threshold") else "warning",
                temperature_c=None,
                memory_usage_pct=None,
                last_heartbeat_at=r["measured_at"],
            ))
        return DeviceStatusResponse(devices=devices)

    async def get_system_logs(
        self,
        site_id: str,
        category: str | None = None,
        keyword: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> SystemLogsResponse:
        skip = max(page - 1, 0) * limit
        rows = await self.repo.find_threshold_breaches(
            site_id, keyword=keyword,
            start_date=start_date, end_date=end_date, skip=skip, limit=limit,
        )
        total = await self.repo.count_threshold_breaches(
            site_id, start_date=start_date, end_date=end_date,
        )
        items = [
            SystemLogItem(
                log_id=str(r.get("_id", "")),
                category=category or "ai_inference",
                log_type=f"{r.get('metric_type')}_low",
                message=f"{r.get('metric_type')} {r.get('value')} below threshold {r.get('threshold')}",
                component=r.get("component"),
                created_at=r["measured_at"],
            )
            for r in rows
        ]
        return SystemLogsResponse(items=items, total_count=total)
