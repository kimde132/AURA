"""Device Control API /event/access 클라이언트 (ADR-027/033)."""
from __future__ import annotations

import os

import requests

from utils.logger import log


def post_event_access(
    *,
    event_type: str,
    plotter_id: str,
    current_person_count: int,
    camera_id: str,
    timestamp: str,
) -> None:
    """PLOTTER_ENTER / PLOTTER_EXIT 이벤트를 Device Control API로 전송.

    실패 시 로그만 남기고 계속 진행 (장비 제어에 영향 없도록).
    """
    base_url = os.environ.get("DEVICE_CONTROL_URL", "http://localhost:8001").rstrip("/")
    url = f"{base_url}/event/access"
    timeout = float(os.environ.get("DEVICE_CONTROL_TIMEOUT", "3.0"))

    payload = {
        "event_type": event_type,
        "camera_id": camera_id,
        "plotter_id": plotter_id,
        "current_person_count": current_person_count,
        "timestamp": timestamp,
    }

    try:
        resp = requests.post(url, json=payload, timeout=timeout)
        resp.raise_for_status()
        log(
            "[event/access] %s plotter=%s count=%d",
            event_type, plotter_id, current_person_count,
        )
    except Exception as exc:
        log(f"[event/access] 전송 실패 (계속 진행): {exc}")
