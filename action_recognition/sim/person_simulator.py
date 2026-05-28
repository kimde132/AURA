"""사람 측 simulator — action_recognition 대체.

실 action_recognition (action_recognition/pipeline + api/device_control) 없이 DCA HTTP API 를 그대로 호출해
가상 시연 흐름을 재현. 4단계 state machine:

    1. PLOTTER_ENTER — POST /event/access  (YOLO+pose 가 사람 진입 즉시 발사)
    2. dwell         — 사람이 zone 안에서 박스 픽업 (대기, 시각화 용)
    3. PLOTTER_EXIT  — POST /event/access  (YOLO+pose 가 사람 이탈 즉시 발사)
    4. scan-queue    — POST /scan-queue    (관절 분석 compute 지연 모사 — ENTER/EXIT 둘 다
                                            끝난 뒤 늦게 도착하는 게 production 실제 순서)

production 순서를 정확히 모사하기 때문에 DCA 의 queue+drain edge-case 경로는 발동하지
않고 /event/access 가 스캔 완료를 기다리지 않음 (각 HTTP 호출 모두 즉시 202 반환).

설계: docs/plan/virtual_demo_simulators.md §3

두 가지 실행 모드:
    A. CLI one-shot   — `python person_simulator.py --section 1`
    B. HTTP server    — `python person_simulator.py serve` 후 `POST /sim/run {section_id:1}`

기본 endpoint:
    DCA: http://localhost:8801  (Windows 로컬 default — docs/runbooks/local_setup.md 정합)
    plotter_id: plotter-001
    camera_id: camera-001
"""

# 'from __future__ import annotations' 제거.
# FastAPI 가 endpoint signature 의 BaseModel 타입을 body 로 인식하려면
# annotation 이 runtime 에 evaluate 돼야 함. lazy(string) annotation 이면
# req:RunRequest 를 query 로 오인 → 422.

import argparse
import logging
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("person_sim")


@dataclass
class SimConfig:
    dca_url: str = "http://localhost:8801"
    plotter_id: str = "plotter-001"
    camera_id: str = "camera-001"
    section_id: int = 1
    dwell_sec: float = 2.0          # ENTER → EXIT 사이 (사람이 zone 안에서 액션)
    post_exit_sec: float = 1.5      # EXIT → scan-queue 사이 (관절 분석 compute lag 모사)
    # 각 HTTP 호출은 production 순서대로면 모두 202 즉시 반환.
    # 30s 는 네트워크/DCA 응답 지연 safety net.
    http_timeout_sec: float = 30.0


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def post_access_event(
    cfg: SimConfig,
    *,
    event_type: str,
    current_person_count: int,
) -> dict:
    """POST DCA /event/access — action_recognition/api/device_control.py 의 send_access_event 정합.

    NOTE: DCA 는 /api/v1 prefix 없이 라우터 mount (motion router prefix=/event).
    """
    assert event_type in {"PLOTTER_ENTER", "PLOTTER_EXIT"}
    url = f"{cfg.dca_url.rstrip('/')}/event/access"
    payload = {
        "event_type": event_type,
        "camera_id": cfg.camera_id,
        "plotter_id": cfg.plotter_id,
        "current_person_count": current_person_count,
        "timestamp": _utc_now(),
    }
    log.info("→ POST /event/access  event_type=%s plotter_id=%s count=%d",
             event_type, cfg.plotter_id, current_person_count)
    r = httpx.post(url, json=payload, timeout=cfg.http_timeout_sec)
    r.raise_for_status()
    return r.json() if r.headers.get("content-type", "").startswith("application/json") else {"status": r.status_code}


def post_scan_queue(cfg: SimConfig, sections: list) -> dict:
    """POST DCA /scan-queue — action_recognition/api/device_control.py 의 send_scan_queue 정합.

    NOTE: DCA 는 /api/v1 prefix 없이 라우터 mount (scan_queue router prefix 없음).
    """
    url = f"{cfg.dca_url.rstrip('/')}/scan-queue"
    payload = {
        "sections": sections,
        "plotter_id": cfg.plotter_id,
        "scan_id": None,
        "trigger_source": "access",
    }
    log.info("→ POST /scan-queue  sections=%s plotter_id=%s", sections, cfg.plotter_id)
    r = httpx.post(url, json=payload, timeout=cfg.http_timeout_sec)
    r.raise_for_status()
    return r.json() if r.headers.get("content-type", "").startswith("application/json") else {"status": r.status_code}


def run_scenario(cfg: SimConfig) -> None:
    """4단계 state machine 자동 실행 (production 순서: ENTER → EXIT → scan-queue)."""
    log.info("=" * 60)
    log.info("사람 시뮬레이터 시작 — section=%d, dwell=%.1fs, post_exit=%.1fs",
             cfg.section_id, cfg.dwell_sec, cfg.post_exit_sec)
    log.info("=" * 60)

    # Stage 1 — PLOTTER_ENTER (YOLO+pose 진입 감지)
    log.info("[Stage 1/4] PLOTTER_ENTER")
    post_access_event(cfg, event_type="PLOTTER_ENTER", current_person_count=1)

    # Stage 2 — 사람이 zone 안에서 박스 픽업 중 (대기, 시각화 용)
    log.info("[Stage 2/4] zone 내 박스 픽업 dwell — section %d (%.1fs)",
             cfg.section_id, cfg.dwell_sec)
    time.sleep(cfg.dwell_sec)

    # Stage 3 — PLOTTER_EXIT (YOLO+pose 이탈 감지)
    log.info("[Stage 3/4] PLOTTER_EXIT")
    post_access_event(cfg, event_type="PLOTTER_EXIT", current_person_count=0)

    # Stage 4 — 관절 분석 compute lag 모사 후 scan-queue 발사
    log.info("[Stage 4/4] 관절 분석 compute lag (%.1fs) → scan-queue 발사",
             cfg.post_exit_sec)
    time.sleep(cfg.post_exit_sec)
    post_scan_queue(cfg, sections=[cfg.section_id])

    log.info("=" * 60)
    log.info("사람 시뮬레이터 완료 — BE/DCA 흐름 확인하세요.")
    log.info("=" * 60)


# ============================================================
# HTTP server mode — FE 가 trigger 할 수 있게
# ============================================================

def serve(host: str, port: int, cfg: SimConfig) -> None:
    """FastAPI server — POST /sim/run 받으면 background 로 run_scenario 실행."""
    try:
        from fastapi import BackgroundTasks, FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        from pydantic import BaseModel
        import uvicorn
    except ImportError:
        log.error("serve 모드는 fastapi + uvicorn 이 필요합니다. pip install fastapi uvicorn")
        sys.exit(1)

    app = FastAPI(title="Person Simulator", version="0.1")

    # CORS — 로컬 FE (vite 3000 / 5173) 에서 fetch 가능하게.
    # 로컬 dev 전용이므로 모든 origin 허용.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # pydantic v2 + `from __future__ import annotations` 환경에서 union syntax 가
    # string 으로 평가돼 fail 가능. Optional 사용 + Field default 명시로 안전화.
    from typing import Optional

    class RunRequest(BaseModel):
        section_id: int = 1
        dwell_sec: Optional[float] = None

    @app.get("/sim/health")
    def health():
        return {"status": "ok", "default_section": cfg.section_id, "dca_url": cfg.dca_url}

    @app.post("/sim/run")
    def trigger_run(req: RunRequest, bg: BackgroundTasks):
        run_cfg = SimConfig(**{**cfg.__dict__, "section_id": req.section_id,
                               "dwell_sec": req.dwell_sec if req.dwell_sec is not None else cfg.dwell_sec})
        bg.add_task(run_scenario, run_cfg)
        return {"status": "triggered", "section_id": req.section_id}

    log.info("Person simulator HTTP 모드: http://%s:%d  (POST /sim/run {section_id:1})", host, port)
    uvicorn.run(app, host=host, port=port, log_level="info")


def main() -> int:
    parser = argparse.ArgumentParser(description="Person Simulator (vision 대체) — DCA HTTP 실 호출")
    parser.add_argument("mode", nargs="?", default="cli", choices=["cli", "serve"],
                        help="cli: 1회 실행 / serve: HTTP server (default: cli)")
    parser.add_argument("--dca-url", default="http://localhost:8801")
    parser.add_argument("--plotter-id", default="plotter-001")
    parser.add_argument("--camera-id", default="camera-001")
    parser.add_argument("--section", type=int, default=1)
    parser.add_argument("--dwell", type=float, default=2.0,
                        help="ENTER → EXIT 사이 (사람이 zone 안에 머무는 시간)")
    parser.add_argument("--post-exit", type=float, default=1.5,
                        help="EXIT → scan-queue 사이 (관절 분석 compute lag 모사)")
    parser.add_argument("--host", default="0.0.0.0", help="serve 모드 bind host")
    parser.add_argument("--port", type=int, default=9100, help="serve 모드 port")
    args = parser.parse_args()

    cfg = SimConfig(
        dca_url=args.dca_url,
        plotter_id=args.plotter_id,
        camera_id=args.camera_id,
        section_id=args.section,
        dwell_sec=args.dwell,
        post_exit_sec=args.post_exit,
    )

    if args.mode == "cli":
        try:
            run_scenario(cfg)
        except httpx.HTTPError as e:
            log.error("DCA 호출 실패: %s", e)
            return 1
        return 0

    # serve mode
    serve(args.host, args.port, cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
