"""AI 모니터링 도메인 Response 모델."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


# ---------- GET /monitoring/scan-logs ----------

class ScanLogItem(BaseModel):
    scan_id: int
    section_id: str
    zone_id: str
    failure_reason: str
    confidence: float
    retry_count: int
    raw_ocr_text: str | None = None
    failure_image_url: str | None = None
    created_at: datetime


class ScanLogsResponse(BaseModel):
    items: list[ScanLogItem]
    total_count: int


# ---------- GET /monitoring/ocr-accuracy ----------

class OcrDistributionBucket(BaseModel):
    range: str
    count: int


class OcrAccuracyTrendPoint(BaseModel):
    date: date
    success_rate: float


class OcrAccuracyResponse(BaseModel):
    avg_confidence: float
    success_rate: float
    failure_count: int
    distribution: list[OcrDistributionBucket]
    trend: list[OcrAccuracyTrendPoint]


# ---------- GET /monitoring/motion-logs ----------

class MotionLogItem(BaseModel):
    log_id: str
    zone_id: str
    log_type: Literal["false_positive", "false_negative", "low_confidence"]
    detection_confidence: float
    motion_pattern: str | None = None
    failure_clip_url: str | None = None
    created_at: datetime


class MotionLogsResponse(BaseModel):
    items: list[MotionLogItem]
    total_count: int


# ---------- GET /monitoring/metrics ----------

MetricType = Literal["fps", "latency", "detection_accuracy", "barcode_accuracy", "gpu_usage"]


class MetricTrendPoint(BaseModel):
    timestamp: datetime
    value: float
    is_below_threshold: bool


class MetricsResponse(BaseModel):
    metric_type: MetricType
    component: str | None = None
    avg_value: float
    min_value: float
    max_value: float
    threshold: float
    below_threshold_count: int
    trend: list[MetricTrendPoint]


# ---------- GET /monitoring/device-status ----------

class DeviceStatusItem(BaseModel):
    component: str
    name: str
    status: str
    temperature_c: float | None = None
    memory_usage_pct: float | None = None
    last_heartbeat_at: datetime


class DeviceStatusResponse(BaseModel):
    devices: list[DeviceStatusItem]


# ---------- GET /monitoring/system-logs ----------

class SystemLogItem(BaseModel):
    log_id: str
    category: Literal["ai_inference", "system_hardware"]
    log_type: str
    message: str
    component: str | None = None
    created_at: datetime


class SystemLogsResponse(BaseModel):
    items: list[SystemLogItem]
    total_count: int
