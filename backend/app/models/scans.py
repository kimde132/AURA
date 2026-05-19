"""스캔 트리거 도메인 Request/Response 모델 (ADR-039 운영자 수동 스캔)."""
from __future__ import annotations

from pydantic import BaseModel


# ---------- POST /scans ----------

class ManualScanRequest(BaseModel):
    section_id: int


class ManualScanResponseData(BaseModel):
    scan_id: int
    section_id: int
    status: str   # "accepted"
