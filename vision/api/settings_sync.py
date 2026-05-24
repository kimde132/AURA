"""settings-sync 클라이언트 (ADR-027/034).

AI 서버 기동 시 + calibration.json 변경 시 SSAFY 백엔드로 calibration 전송,
수신한 timezone / delay_sec / section_mappings 를 모듈 캐시에 보관한다.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from utils.logger import log


_cache: dict = {
    "timezone": "Asia/Seoul",
    "delay_sec": 5,
    "section_mappings": [],
    "calibration": {},
}
_cache_lock = threading.Lock()


# ── 경로/환경 변수 헬퍼 ──────────────────────────────────────────────────────

def _calibration_path() -> Path:
    env_path = os.environ.get("CALIBRATION_PATH")
    if env_path:
        return Path(env_path)
    return Path(__file__).resolve().parents[1] / "config" / "calibration.json"


def _load_calibration_json() -> dict:
    path = _calibration_path()
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        log(f"[settings-sync] calibration.json 읽기 실패: {exc}")
        return {}


# ── 동기화 ────────────────────────────────────────────────────────────────────

def sync() -> bool:
    """settings-sync 1회 호출. 실패 시 로그만 남기고 False 반환."""
    url = os.environ.get("SETTINGS_SYNC_URL", "")
    if not url:
        log("[settings-sync] SETTINGS_SYNC_URL 미설정 — 건너뜀")
        return False

    site_id = os.environ.get("SITE_ID", "site-001")
    camera_id = os.environ.get("CAMERA_ID", "camera-001")
    calibration = _load_calibration_json()

    payload = {
        "site_id": site_id,
        "camera_id": camera_id,
        "calibration": calibration,
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        with _cache_lock:
            _cache["timezone"] = data.get("timezone", "Asia/Seoul")
            _cache["delay_sec"] = data.get("delay_sec", 5)
            _cache["section_mappings"] = data.get("section_mappings", [])
            _cache["calibration"] = calibration
        log(
            "[settings-sync] 완료: timezone=%s delay_sec=%s sections=%d",
            _cache["timezone"], _cache["delay_sec"], len(_cache["section_mappings"]),
        )
        return True
    except Exception as exc:
        log(f"[settings-sync] 실패 (계속 진행): {exc}")
        return False


# ── calibration.json 변경 감시 ───────────────────────────────────────────────

def watch_calibration(interval_seconds: float = 5.0) -> None:
    """calibration.json mtime 변경 시 settings-sync 재호출하는 데몬 스레드 시작."""
    path = _calibration_path()
    last_mtime: float = path.stat().st_mtime if path.exists() else 0.0

    def _watcher() -> None:
        nonlocal last_mtime
        while True:
            time.sleep(interval_seconds)
            try:
                current_mtime = path.stat().st_mtime if path.exists() else 0.0
                if current_mtime != last_mtime:
                    last_mtime = current_mtime
                    log("[settings-sync] calibration.json 변경 감지 — 재동기화")
                    sync()
            except Exception as exc:
                log(f"[settings-sync] watcher 오류: {exc}")

    t = threading.Thread(target=_watcher, daemon=True, name="calibration-watcher")
    t.start()


# ── 캐시 조회 ─────────────────────────────────────────────────────────────────

def get_cached() -> dict:
    with _cache_lock:
        return dict(_cache)


def now_utc_iso() -> str:
    """현재 시각을 UTC ISO 8601 형식으로 반환."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── plotter_id 결정 ──────────────────────────────────────────────────────────

def resolve_plotter_id(cx: float, cy: float) -> str | None:
    """BBox 중심(cx, cy)이 포함된 plotter 폴리곤의 id 반환.

    calibration.json의 plotters[].points 폴리곤 기준.
    어느 폴리곤에도 속하지 않으면 None 반환.
    """
    with _cache_lock:
        calibration = _cache.get("calibration", {})
    plotters = calibration.get("plotters", [])
    for plotter in plotters:
        points = plotter.get("points", [])
        if _point_in_polygon(cx, cy, points):
            return plotter.get("id")
    return None


def _point_in_polygon(x: float, y: float, points: list) -> bool:
    """Ray casting algorithm — 점이 다각형 내부인지 판정."""
    n = len(points)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = float(points[i][0]), float(points[i][1])
        xj, yj = float(points[j][0]), float(points[j][1])
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside
