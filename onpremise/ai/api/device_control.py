from __future__ import annotations

import time
import queue
import re
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import requests

from config.calibration_loader import load_calibration
from config.settings import (
    CAMERA_ID,
    DEVICE_CONTROL_TIMEOUT,
    DEVICE_CONTROL_URL,
    ENABLE_DEVICE_CONTROL_API,
    SETTINGS_SYNC_URL,
    SITE_ID,
)
from utils.logger import get_logger


logger = get_logger(__name__)

ACCESS_EVENT_TYPES = {"PLOTTER_ENTER", "PLOTTER_EXIT"}
DEFAULT_CAMERA_RESOLUTION = {"width": 640, "height": 480}
SECTION_CODE_PATTERN = re.compile(r"^S-(\d+)$")


@dataclass
class SettingsSyncCache:
    timezone_name: str = "UTC"
    delay_sec: float = 0.0
    section_mappings: dict[str, int] = field(default_factory=dict)


@dataclass
class DeviceControlRequest:
    endpoint: str
    url: str
    payload: dict


class DeviceControlClient:
    def __init__(
        self,
        *,
        base_url: str = DEVICE_CONTROL_URL,
        timeout: float = DEVICE_CONTROL_TIMEOUT,
        camera_id: str = CAMERA_ID,
        site_id: str = SITE_ID,
        settings_sync_url: str = SETTINGS_SYNC_URL,
        enabled: bool | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.camera_id = camera_id
        self.site_id = site_id
        self.settings_sync_url = settings_sync_url
        self.enabled = ENABLE_DEVICE_CONTROL_API if enabled is None else enabled
        self.session = session or requests.Session()
        self.settings_cache = SettingsSyncCache()
        self._last_failure_log_at: dict[str, float] = {}
        self.api_call_count = 0
        self.api_call_total_ms = 0.0
        self.api_enqueue_count = 0
        self.api_sent_count = 0
        self.api_failed_count = 0
        self.api_skipped_count = 0
        self.api_queue_max_size = 0
        self._queue: queue.Queue[DeviceControlRequest | None] = queue.Queue()
        self._worker_thread: threading.Thread | None = None
        self._worker_stop = threading.Event()
        self._worker_lock = threading.Lock()

    def sync_settings(self, calibration: dict | None = None) -> bool:
        if not self.enabled:
            logger.info("Device Control API disabled; skipping settings-sync HTTP request.")
            return False

        payload = {
            "site_id": self.site_id,
            "camera_id": self.camera_id,
            "calibration": self._calibration_for_settings_sync(
                calibration if calibration is not None else load_calibration()
            ),
        }
        response = self._post(self.settings_sync_url, payload, endpoint="settings-sync")
        if response is None:
            logger.warning("settings-sync failed; continuing with cached/default settings.")
            return False

        try:
            body = response.json()
        except ValueError:
            logger.warning("settings-sync returned non-JSON response; continuing with cached/default settings.")
            return False

        settings_data = self._settings_sync_data(body)
        mappings = self._parse_section_mappings(settings_data.get("section_mappings"))
        if not mappings:
            logger.warning(
                "settings-sync returned empty section_mappings. MVP fallback will convert "
                "section_code S-N to int N for /scan-queue."
            )
        self.settings_cache = SettingsSyncCache(
            timezone_name=str(settings_data.get("timezone") or "UTC"),
            delay_sec=float(settings_data.get("delay_sec") or 0.0),
            section_mappings=mappings,
        )
        logger.info(
            "settings-sync completed: timezone=%s delay_sec=%s section_mappings=%s",
            self.settings_cache.timezone_name,
            self.settings_cache.delay_sec,
            len(self.settings_cache.section_mappings),
        )
        return True

    @staticmethod
    def _settings_sync_data(body: Any) -> dict:
        if not isinstance(body, dict):
            return {}
        data = body.get("data")
        if isinstance(data, dict):
            return data
        return body

    @staticmethod
    def _calibration_for_settings_sync(calibration: dict) -> dict:
        prepared = {
            "plotters": [
                _region_contract_payload(plotter, include_plotter_id=False)
                for plotter in calibration.get("plotters", [])
                if isinstance(plotter, dict)
            ],
            "sections": [
                _region_contract_payload(section, include_plotter_id=True)
                for section in calibration.get("sections", [])
                if isinstance(section, dict)
            ],
            "camera_resolution": calibration.get("camera_resolution"),
        }
        if not isinstance(prepared.get("camera_resolution"), dict):
            prepared["camera_resolution"] = dict(DEFAULT_CAMERA_RESOLUTION)
        return prepared

    @staticmethod
    def _parse_section_mappings(value: Any) -> dict[str, int]:
        mappings: dict[str, int] = {}
        if not isinstance(value, list):
            return mappings

        for item in value:
            if not isinstance(item, dict):
                continue
            code = str(item.get("section_code") or "").strip()
            section_id = item.get("section_id")
            if not code:
                continue
            try:
                mappings[code] = int(section_id)
            except (TypeError, ValueError):
                logger.warning("Invalid section mapping ignored: section_code=%s section_id=%r", code, section_id)
        return mappings

    def utc_timestamp(self) -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    def send_access_event(
        self,
        *,
        event_type: str,
        plotter_id: str | None,
        current_person_count: int,
    ) -> bool:
        if event_type not in ACCESS_EVENT_TYPES:
            raise ValueError(f"Unsupported access event_type: {event_type}")
        if not plotter_id:
            logger.debug("Skipping %s because plotter_id is not resolved.", event_type)
            return False

        payload = {
            "event_type": event_type,
            "camera_id": self.camera_id,
            "plotter_id": plotter_id,
            "current_person_count": max(0, int(current_person_count)),
            "timestamp": self.utc_timestamp(),
        }
        url = self._endpoint_url("/event/access")
        if not self.enabled:
            self.api_skipped_count += 1
            logger.info(
                "Device Control API disabled; skipping /event/access event_type=%s plotter_id=%s "
                "current_person_count=%s endpoint=%s",
                payload["event_type"],
                payload["plotter_id"],
                payload["current_person_count"],
                url,
            )
            return False
        logger.info(
            "queueing /event/access event_type=%s plotter_id=%s current_person_count=%s timestamp=%s endpoint=%s",
            payload["event_type"],
            payload["plotter_id"],
            payload["current_person_count"],
            payload["timestamp"],
            url,
        )
        return self._enqueue(DeviceControlRequest(endpoint="/event/access", url=url, payload=payload))

    def map_section_codes(self, section_codes: list[str]) -> list[int]:
        """section_code 리스트 → section_id 리스트.

        ADR-030 정합화 (audit F1-2): BE /internal/ai/settings-sync 응답 mapping을
        진실 소스로 사용한다. mapping 누락(미동기 또는 BE 다운) 시 정규식 fallback +
        경고 로그로 운영 가시성 확보.
        """
        cache = self.settings_cache
        be_mapping = cache.section_mappings if cache else None

        section_ids: list[int] = []
        seen: set[int] = set()
        for code in section_codes:
            # 1차: BE mapping 사용
            sid: int | None = be_mapping.get(code) if be_mapping else None
            # 2차: regex fallback + 경고
            if sid is None:
                sid = section_code_to_scan_id(code)
                if sid is not None:
                    logger.warning(
                        "section_code '%s' not in BE mapping — using regex fallback "
                        "(section_id=%d). Refresh via /internal/ai/settings-sync.",
                        code, sid,
                    )
            if sid is None:
                logger.warning("Invalid section_code skipped for scan-queue: %s", code)
                continue
            if sid in seen:
                continue
            seen.add(sid)
            section_ids.append(sid)
        return section_ids

    def send_scan_queue(self, *, section_codes: list[str], plotter_id: str | None) -> bool:
        if not plotter_id:
            logger.warning("Skipping /scan-queue because plotter_id is not resolved.")
            return False

        logger.debug("scan-queue candidate section_codes=%s", section_codes)
        sections = self.map_section_codes(section_codes)
        logger.debug("scan-queue mapped sections=%s", sections)
        if not sections:
            logger.warning("Skipping /scan-queue because mapped sections are empty. section_codes=%s", section_codes)
            return False

        payload = {
            "sections": sections,
            "plotter_id": plotter_id,
        }
        url = self._endpoint_url("/scan-queue")
        if not self.enabled:
            self.api_skipped_count += 1
            logger.info(
                "Device Control API disabled; skipping /scan-queue plotter_id=%s sections=%s endpoint=%s",
                payload["plotter_id"],
                payload["sections"],
                url,
            )
            return False
        logger.info(
            "queueing /scan-queue plotter_id=%s sections=%s endpoint=%s",
            payload["plotter_id"],
            payload["sections"],
            url,
        )
        return self._enqueue(DeviceControlRequest(endpoint="/scan-queue", url=url, payload=payload))

    def start_worker(self) -> bool:
        if not self.enabled:
            logger.info("Device Control API disabled; worker not started.")
            return False
        with self._worker_lock:
            if self._worker_thread is not None and self._worker_thread.is_alive():
                return True
            self._worker_stop.clear()
            self._worker_thread = threading.Thread(
                target=self._worker_loop,
                name="device-control-api-worker",
                daemon=True,
            )
            self._worker_thread.start()
        logger.info("Device Control API worker started.")
        return True

    def stop_worker(self, *, flush_timeout: float = 5.0) -> None:
        deadline = time.monotonic() + max(0.0, flush_timeout)
        while self._queue.unfinished_tasks and time.monotonic() < deadline:
            time.sleep(0.05)

        remaining = self._queue.qsize()
        if remaining:
            logger.warning("Device Control API queue not fully drained before shutdown: remaining=%s", remaining)

        with self._worker_lock:
            thread = self._worker_thread
            if thread is None:
                return
            self._worker_stop.set()
            self._queue.put(None)
        thread.join(timeout=1.0)
        if thread.is_alive():
            logger.warning("Device Control API worker did not stop within timeout.")
        else:
            logger.info("Device Control API worker stopped.")
        with self._worker_lock:
            if self._worker_thread is thread:
                self._worker_thread = None

    @property
    def api_worker_enabled(self) -> bool:
        return bool(self._worker_thread is not None and self._worker_thread.is_alive())

    @property
    def api_queue_remaining_on_shutdown(self) -> int:
        return self._queue.qsize()

    def stats(self) -> dict[str, int | float | bool]:
        return {
            "api_enqueue_count": self.api_enqueue_count,
            "api_sent_count": self.api_sent_count,
            "api_failed_count": self.api_failed_count,
            "api_skipped_count": self.api_skipped_count,
            "api_queue_max_size": self.api_queue_max_size,
            "api_queue_remaining_on_shutdown": self.api_queue_remaining_on_shutdown,
            "api_call_total_ms": self.api_call_total_ms,
            "api_worker_enabled": self.api_worker_enabled,
        }

    def _enqueue(self, request: DeviceControlRequest) -> bool:
        if not self.enabled:
            self.api_skipped_count += 1
            return False
        self.start_worker()
        self._queue.put(request)
        self.api_enqueue_count += 1
        self.api_queue_max_size = max(self.api_queue_max_size, self._queue.qsize())
        return True

    def _worker_loop(self) -> None:
        while True:
            try:
                request = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                if request is None:
                    return
                response = self._post(request.url, request.payload, endpoint=request.endpoint)
                if response is None:
                    self.api_failed_count += 1
                else:
                    self.api_sent_count += 1
            except Exception:
                self.api_failed_count += 1
                logger.exception("Unexpected Device Control API worker error.")
            finally:
                self._queue.task_done()

    def _endpoint_url(self, endpoint: str) -> str:
        return f"{self.base_url}/{endpoint.lstrip('/')}"

    def _post_bool(self, url: str, payload: dict, *, endpoint: str) -> bool:
        return self._post(url, payload, endpoint=endpoint) is not None

    def _post(self, url: str, payload: dict, *, endpoint: str) -> requests.Response | None:
        if not self.enabled:
            logger.info(
                "Device Control API disabled; skipping HTTP request endpoint=%s request_url=%s payload=%s",
                endpoint,
                url,
                self._payload_summary(payload),
            )
            return None

        started_at = time.perf_counter()
        try:
            response = self.session.post(url, json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            self._record_api_call_duration(started_at)
            self._log_failure(endpoint, payload, request_url=url, error=str(exc))
            return None
        self._record_api_call_duration(started_at)

        if response.status_code >= 400:
            self._log_failure(
                endpoint,
                payload,
                request_url=url,
                status_code=response.status_code,
                response_body=response.text,
            )
            return None
        logger.debug(
            "[%s] success status_code=%s response=%s",
            self._success_log_label(endpoint),
            response.status_code,
            self._truncate(response.text),
        )
        return response

    def _record_api_call_duration(self, started_at: float) -> None:
        self.api_call_count += 1
        self.api_call_total_ms += (time.perf_counter() - started_at) * 1000.0

    def _log_failure(
        self,
        endpoint: str,
        payload: dict,
        *,
        request_url: str | None = None,
        error: str | None = None,
        status_code: int | None = None,
        response_body: str | None = None,
    ) -> None:
        now = time.monotonic()
        last_logged_at = self._last_failure_log_at.get(endpoint, 0.0)
        if now - last_logged_at < 10.0:
            logger.debug("API failure suppressed for endpoint=%s", endpoint)
            return
        self._last_failure_log_at[endpoint] = now

        logger.warning(
            "API request failed endpoint=%s request_url=%s payload=%s status_code=%s response_body=%s error=%s",
            endpoint,
            request_url,
            self._payload_summary(payload),
            status_code,
            self._truncate(response_body),
            error,
        )

    @staticmethod
    def _payload_summary(payload: dict) -> dict:
        summary = dict(payload)
        calibration = summary.get("calibration")
        if isinstance(calibration, dict):
            camera_resolution = calibration.get("camera_resolution")
            summary["calibration"] = {
                "site_id": summary.get("site_id"),
                "camera_id": summary.get("camera_id"),
                "plotters": len(calibration.get("plotters") or []),
                "sections": len(calibration.get("sections") or []),
                "plotter_ids": [
                    plotter.get("id")
                    for plotter in calibration.get("plotters", [])
                    if isinstance(plotter, dict)
                ],
                "section_ids": [
                    section.get("id")
                    for section in calibration.get("sections", [])
                    if isinstance(section, dict)
                ],
                "has_camera_resolution": isinstance(camera_resolution, dict),
                "camera_resolution": camera_resolution if isinstance(camera_resolution, dict) else None,
            }
        return summary

    @staticmethod
    def _truncate(value: str | None, limit: int = 500) -> str | None:
        if value is None or len(value) <= limit:
            return value
        return value[:limit] + "...(truncated)"

    @staticmethod
    def _success_log_label(endpoint: str) -> str:
        if endpoint == "/scan-queue":
            return endpoint
        return endpoint.lstrip("/")


def section_code_to_scan_id(section_code: str) -> int | None:
    """
    Temporary MVP conversion: assumes DB section_id equals the numeric suffix
    of section_code, e.g. S-1 -> 1. If DB PKs diverge from section numbers,
    switch scan-queue conversion back to settings_cache.section_mappings.
    """
    if not isinstance(section_code, str):
        return None
    match = SECTION_CODE_PATTERN.fullmatch(section_code.strip())
    if match is None:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def build_scan_sections(section_codes: list[str]) -> list[int]:
    section_ids: list[int] = []
    seen: set[int] = set()
    for section_code in section_codes:
        section_id = section_code_to_scan_id(section_code)
        if section_id is None:
            logger.warning("Invalid section_code skipped for scan-queue: %s", section_code)
            continue
        if section_id in seen:
            continue
        seen.add(section_id)
        section_ids.append(section_id)
    return section_ids


def section_code_to_section_id(section_code: str) -> int | None:
    return section_code_to_scan_id(section_code)


def _region_contract_payload(region: dict, *, include_plotter_id: bool) -> dict:
    payload = {
        "id": region.get("id"),
        "type": region.get("type"),
        "points": region.get("points"),
    }
    if include_plotter_id:
        payload["plotter_id"] = region.get("plotter_id")
    return payload


device_control_client = DeviceControlClient()
