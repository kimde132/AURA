import os
import time
import json
import uuid

import cv2

from api.event_client import post_event_access
from api.settings_sync import now_utc_iso, resolve_plotter_id
from config.settings import LOG_SECTION_SCORE, POSE_ACTIVE_FPS, YOLO_ACTIVE_FPS, YOLO_IDLE_FPS
from config.thresholds import FRAME_SECTION_SCORE_THRESHOLD
from detectors.person_detector import PersonDetector
from detectors.pose_estimator import PoseEstimator
from logic.approach_judge import ApproachJudge
from logic.candidate_estimator import CandidateEstimator
from logic.exit_judge import ExitJudge
from logic.motion_trigger import MotionTrigger
from logic.overlap_sections import compute_overlap_sections
from logic.roi_checker import ROIChecker
from logic.section_manager import SectionManager
from models.schemas import Detection
from monitoring.metrics import (
    ai_frame_process_seconds,
    candidate_filtered_count,
    candidate_raw_count,
    candidate_score_gap,
    candidate_score_gap_cut_applied,
    candidate_section_count,
    current_top_section_frame_score,
    final_candidate_section_count,
    final_top_section_score,
    finalized_event_count,
    overlap_area_fallback_used,
    overlap_area_strategy_used,
    overlap_candidate_section_count,
    pending_event_count,
    pending_vlm_tasks,
    person_detected_total,
    person_not_detected_total,
    pose_candidate_section_count,
    pose_active as pose_active_metric,
    pose_active_inference_total,
    pose_inference_total,
    pose_inference_seconds,
    processed_frames_total,
    roi_person_present,
    target_pose_fps as target_pose_fps_metric,
    target_yolo_fps as target_yolo_fps_metric,
    vlm_candidate_section_count,
    yolo_active_inference_total,
    yolo_active_mode,
    yolo_idle_inference_total,
    yolo_idle_mode,
    yolo_inference_total,
    yolo_inference_seconds,
)
from tools.vlm import setup_model
from utils.logger import log
from utils.video_recorder import VideoRecorder
from utils.vlm_task import get_pending_vlm_task_count, run_vlm_analysis, vlm_queue
from utils.vlm_result import normalize_section_list
import threading


class AIPipeline:
    DEFAULT_RECORDER_FPS = 5
    PENDING_EVENT_TIMEOUT_SECONDS = 120

    def __init__(
        self,
        run_dir: str | None = None,
        *,
        video_name: str = "camera",
        source_video_path: str = "camera",
    ) -> None:
        self.person_detector = PersonDetector()
        self.pose_estimator = PoseEstimator()
        self.roi_checker = ROIChecker()
        self.section_manager = SectionManager()
        self.approach_judge = ApproachJudge()
        self.exit_judge = ExitJudge()
        self.candidate_estimator = CandidateEstimator()
        self.motion_trigger = MotionTrigger()

        # 이번 단계는 사람 1명 기준 상태만 관리합니다.
        self.roi_state = "outside"
        self.entered_at: float | None = None
        self.exit_candidate_started_at: float | None = None
        self.exit_candidate_reason: str | None = None
        self.session_approach_confirmed = False
        self.approach_section: str | None = None

        # VLM 및 녹화 관련 설정
        log("[*] VLM 분석 모델(Cosmos)을 로드하고 있습니다. 잠시만 기다려 주세요...")
        self.vlm_model, self.vlm_processor = setup_model()
        
        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if run_dir is None:
            self.recordings_dir = os.path.join(self.base_dir, "recordings")
            self.results_dir = os.path.join(self.base_dir, "results")
        else:
            self.recordings_dir = os.path.join(run_dir, "recordings")
            self.results_dir = os.path.join(run_dir, "results")
        self.recorder: VideoRecorder | None = None
        self.recorder_fps = self.DEFAULT_RECORDER_FPS
        self.last_yolo_inference_time = 0.0
        self.last_pose_inference_time = 0.0
        self.last_yolo_duration = 0.0
        self.last_pose_duration = 0.0
        self.last_detections: list[Detection] = []
        self.last_pose_result: dict = {"pose_detected": False, "motion_detected": False}
        self.last_logged_yolo_target: int | None = None
        self.last_logged_pose_enabled: bool | None = None
        self.pending_events: dict[str, dict] = {}
        self.pending_events_lock = threading.Lock()
        self.last_person_bbox_in_roi = None
        self.video_name = video_name or "camera"
        self.source_video_path = source_video_path or self.video_name
        self.event_index_counter = 0
        self._session_plotter_id: str | None = None

    @staticmethod
    def _duration_to_fps(duration: float) -> float:
        if duration <= 0:
            return 0.0
        return 1.0 / duration

    @staticmethod
    def _fps_interval(fps: float) -> float:
        if fps <= 0:
            return float("inf")
        return 1.0 / fps

    def _target_yolo_fps(self) -> int:
        return YOLO_ACTIVE_FPS if self.roi_state in {"inside", "approach_confirmed"} else YOLO_IDLE_FPS

    def _log_inference_policy_if_changed(self, target_yolo_fps: int, pose_enabled: bool) -> None:
        if self.last_logged_yolo_target != target_yolo_fps:
            log(f"YOLO inference FPS target: {target_yolo_fps}")
            self.last_logged_yolo_target = target_yolo_fps

        if self.last_logged_pose_enabled != pose_enabled:
            if pose_enabled:
                log(f"Pose inference FPS target: {POSE_ACTIVE_FPS}")
            else:
                log("Pose inference disabled outside ROI")
            self.last_logged_pose_enabled = pose_enabled

    def _select_primary_detection(self, detections: list[Detection]) -> Detection | None:
        if not detections:
            return None

        # 여러 사람이 보이면 화면에서 가장 크게 잡힌 사람 1명을 기준으로 사용합니다.
        return max(detections, key=lambda detection: detection.bbox.width * detection.bbox.height)

    def _reset_exit_candidate(self) -> None:
        self.exit_candidate_started_at = None
        self.exit_candidate_reason = None

    def _current_dwell_time(self, now: float) -> float:
        if self.entered_at is None:
            return 0.0
        return max(0.0, now - self.entered_at)

    def _update_exit_candidate(self, reason: str, now: float) -> float:
        if self.exit_candidate_started_at is None or self.exit_candidate_reason != reason:
            self.exit_candidate_started_at = now
            self.exit_candidate_reason = reason

        return max(0.0, now - self.exit_candidate_started_at)

    def _confirm_exit(self, reason: str, exit_duration: float) -> dict:
        previous_state = self.roi_state
        self.roi_state = "outside"
        self.entered_at = None
        self._reset_exit_candidate()

        return {
            "event_type": "EXIT",
            "previous_state": previous_state,
            "exit_reason": reason,
            "exit_duration": exit_duration,
            "approach_confirmed": self.session_approach_confirmed,
            "approach_section": self.approach_section,
        }

    def _reset_session_context(self) -> None:
        self.session_approach_confirmed = False
        self.approach_section = None

    @staticmethod
    def _new_event_id() -> str:
        return f"event_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}"

    @staticmethod
    def _format_candidate_ids(candidate_sections: list[dict]) -> str:
        labels = []
        for candidate in candidate_sections:
            if isinstance(candidate, dict):
                labels.append(str(candidate.get("section_id") or candidate.get("id") or candidate.get("section")))
            else:
                labels.append(str(candidate))
        return "[" + ", ".join(labels) + "]"

    @staticmethod
    def _candidate_score(candidate) -> float:
        if isinstance(candidate, dict):
            return float(candidate.get("score", 0.0) or 0.0)

        return float(getattr(candidate, "score", 0.0) or 0.0)

    @staticmethod
    def _candidate_sections_to_labels(candidate_sections: list) -> list[str]:
        values = []
        for candidate in candidate_sections:
            if isinstance(candidate, dict):
                values.append(candidate.get("section_id") or candidate.get("id") or candidate.get("section"))
            else:
                values.append(candidate)
        return normalize_section_list(values)

    def _all_section_labels(self) -> list[str]:
        return normalize_section_list([section.get("id") for section in self.section_manager.get_sections()])

    @staticmethod
    def _section_bbox_map(sections: list[dict]) -> dict[str, list[int]]:
        return {
            section["id"]: section["bbox"]
            for section in sections
            if isinstance(section, dict) and section.get("id") and section.get("bbox")
        }

    def _store_pending_event(
        self,
        *,
        event_id: str,
        event_info: dict,
        pose_candidate_dicts: list,
        pose_candidate_sections: list[str],
        video_path: str | None,
        now: float,
    ) -> None:
        with self.pending_events_lock:
            self.pending_events[event_id] = {
                "event_id": event_id,
                "event_info": dict(event_info),
                "pose_candidate_dicts": list(pose_candidate_dicts),
                "pose_candidate_sections": list(pose_candidate_sections),
                "video_path": video_path,
                "created_at": now,
                "status": "pending_vlm",
            }
            pending_event_count.set(len(self.pending_events))

    def _cleanup_pending_events(self, now: float) -> None:
        expired_event_ids = []
        with self.pending_events_lock:
            for event_id, pending in self.pending_events.items():
                age = now - float(pending.get("created_at", now))
                if age >= self.PENDING_EVENT_TIMEOUT_SECONDS:
                    expired_event_ids.append(event_id)
            expired_events = [self.pending_events.pop(event_id) for event_id in expired_event_ids]
            pending_event_count.set(len(self.pending_events))

        for pending in expired_events:
            self._finalize_pending_event(
                pending,
                merge_result=None,
                fallback_reason="VLM analysis timed out.",
            )

    def _handle_vlm_complete(self, event_id: str, merge_result: dict) -> None:
        with self.pending_events_lock:
            pending = self.pending_events.pop(event_id, None)
            pending_event_count.set(len(self.pending_events))

        if pending is None:
            log(f"[VLM] Completed event ignored because pending event was not found: {event_id}")
            return

        self._finalize_pending_event(pending, merge_result=merge_result)

    def _finalize_pending_event(
        self,
        pending: dict,
        *,
        merge_result: dict | None,
        fallback_reason: str | None = None,
    ) -> None:
        pose_candidate_sections = pending["pose_candidate_sections"]
        pose_candidate_dicts = pending["pose_candidate_dicts"]
        if merge_result is None:
            vlm_result = {
                "action": "None",
                "candidate_sections": [],
                "occlusion_level": "low",
                "search_strategy": "ignore",
                "confidence": 0.0,
                "reason": fallback_reason or "VLM analysis failed.",
            }
            vlm_candidate_sections = []
            final_candidate_sections = list(pose_candidate_sections)
            merge_strategy = "ignore"
            vlm_fallback_used = True
            vlm_used_for_final_candidates = False
            overlap_sections = []
            overlap_fallback_used = False
        else:
            vlm_result = merge_result.get("vlm_result") or {}
            vlm_candidate_sections = merge_result.get("vlm_candidate_sections") or []
            final_candidate_sections = merge_result.get("final_candidate_sections") or pose_candidate_sections
            merge_strategy = merge_result.get("merge_strategy") or vlm_result.get("search_strategy", "ignore")
            vlm_fallback_used = bool(merge_result.get("vlm_fallback_used"))
            vlm_used_for_final_candidates = bool(merge_result.get("vlm_used_for_final_candidates"))
            overlap_sections = merge_result.get("overlap_sections") or []
            overlap_fallback_used = bool(merge_result.get("overlap_area_fallback_used"))

        pose_candidate_section_count.set(len(pose_candidate_sections))
        vlm_candidate_section_count.set(len(vlm_candidate_sections))
        overlap_candidate_section_count.set(len(overlap_sections))
        overlap_area_strategy_used.set(1 if merge_strategy == "scan_overlap_area" else 0)
        overlap_area_fallback_used.set(1 if overlap_fallback_used else 0)
        self._record_completed_candidate_metrics(final_candidate_sections, score_candidates=pose_candidate_dicts)

        final_event = dict(pending["event_info"])
        final_event["vlm_status"] = "completed"
        final_event["pose_candidate_sections"] = pose_candidate_sections
        final_event["vlm_candidate_sections"] = vlm_candidate_sections
        final_event["final_candidate_sections"] = final_candidate_sections
        final_event["candidate_sections"] = final_candidate_sections
        final_event["vlm_result"] = vlm_result
        final_event["vlm_search_strategy"] = merge_strategy
        final_event["vlm_occlusion_level"] = vlm_result.get("occlusion_level")
        final_event["vlm_confidence"] = vlm_result.get("confidence")
        final_event["vlm_fallback_used"] = vlm_fallback_used
        final_event["vlm_used_for_final_candidates"] = vlm_used_for_final_candidates
        final_event["overlap_sections"] = overlap_sections
        final_event["overlap_area_fallback_used"] = overlap_fallback_used
        if fallback_reason:
            final_event["vlm_fallback_reason"] = fallback_reason

        self._save_final_event_result(final_event)
        finalized_event_count.inc()
        log(f"[VLM] Finalized event={pending['event_id']} sections={self._format_candidate_ids(final_candidate_sections)}")

    def pending_event_size(self) -> int:
        with self.pending_events_lock:
            return len(self.pending_events)

    def wait_for_pending_vlm_tasks(self, timeout: float = 300.0, poll_interval: float = 1.0) -> bool:
        deadline = time.monotonic() + timeout
        log("[VLM] Waiting for pending VLM tasks before shutdown...")

        while True:
            pending_tasks = get_pending_vlm_task_count()
            queued_tasks = vlm_queue.qsize()
            pending_events = self.pending_event_size()
            pending_vlm_tasks.set(pending_tasks)
            pending_event_count.set(pending_events)

            if pending_tasks == 0 and pending_events == 0:
                log("[VLM] Pending VLM tasks drained. Final event results are saved.")
                return True

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                log(
                    "[VLM] Timeout while waiting for pending VLM tasks. "
                    f"remaining_queue={queued_tasks}, pending_tasks={pending_tasks}, "
                    f"pending_events={pending_events}"
                )
                return False

            log(
                "[VLM] Drain status: "
                f"remaining_queue={queued_tasks}, pending_tasks={pending_tasks}, "
                f"pending_events={pending_events}, timeout_remaining={remaining:.1f}s"
            )
            time.sleep(poll_interval if remaining > poll_interval else remaining)

    def _save_final_event_result(self, event_info: dict) -> None:
        os.makedirs(self.results_dir, exist_ok=True)
        event_id = event_info.get("event_id") or self._new_event_id()
        result_path = os.path.join(self.results_dir, f"{event_id}_final_event.json")
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(event_info, f, ensure_ascii=False, indent=2)
            f.write("\n")

    def _record_completed_candidate_metrics(self, candidates: list, score_candidates: list | None = None) -> None:
        stats = getattr(self.candidate_estimator, "last_finish_stats", {}) or {}
        candidate_raw_count.set(int(stats.get("raw_count", len(candidates))))
        candidate_filtered_count.set(int(stats.get("filtered_count", len(candidates))))
        candidate_score_gap_cut_applied.set(int(stats.get("score_gap_cut_applied", 0)) if candidates else 0)
        candidate_section_count.set(len(candidates))
        final_candidate_section_count.set(len(candidates))

        if not candidates:
            final_top_section_score.set(0)
            candidate_score_gap.set(0)
            return

        score_candidates = score_candidates if score_candidates is not None else candidates
        scores = sorted(
            (self._candidate_score(candidate) for candidate in score_candidates),
            reverse=True,
        )
        if not scores:
            final_top_section_score.set(0)
            candidate_score_gap.set(0)
            return

        final_top_section_score.set(scores[0])

        if len(scores) >= 2:
            candidate_score_gap.set(scores[0] - scores[1])
        else:
            candidate_score_gap.set(scores[0])

    @staticmethod
    def _event_label(event: str) -> str:
        labels = {
            "ENTER": "진입(ENTER)",
            "APPROACH_CONFIRMED": "접근 확정(APPROACH_CONFIRMED)",
            "EXIT": "이탈(EXIT)",
        }
        return labels.get(event, event)

    @staticmethod
    def _exit_reason_label(reason: str) -> str:
        labels = {
            "roi_overlap_zero": "ROI 겹침 없음",
            "person_disappeared": "사람 감지 안 됨",
        }
        return labels.get(reason, reason)

    def _draw_state_panel(self, frame, dwell_time: float, overlap_ratio: float) -> None:
        return

    def _draw_detection(
        self,
        frame,
        detection: Detection | None,
        dwell_time: float,
        overlap_ratio: float,
    ) -> None:
        if detection is None:
            self._draw_state_panel(frame, dwell_time, overlap_ratio)
            return

        bbox = detection.bbox
        top_left = (bbox.x, bbox.y)
        bottom_right = (bbox.x + bbox.width, bbox.y + bbox.height)

        if self.roi_state == "approach_confirmed":
            color = (255, 0, 0)
        elif self.roi_state == "inside":
            color = (0, 255, 0)
        else:
            color = (0, 0, 255)

        cv2.rectangle(frame, top_left, bottom_right, color, 2)
        cv2.putText(
            frame,
            f"{detection.class_name} {detection.confidence:.2f}",
            (bbox.x, max(20, bbox.y - 70)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        cv2.putText(
            frame,
            f"ROI State: {self.roi_state.upper()}",
            (bbox.x, max(20, bbox.y - 50)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        cv2.putText(
            frame,
            f"Dwell: {dwell_time:.2f}s",
            (bbox.x, max(20, bbox.y - 30)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        cv2.putText(
            frame,
            f"Overlap Ratio: {overlap_ratio:.2f}",
            (bbox.x, max(20, bbox.y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )

        self._draw_state_panel(frame, dwell_time, overlap_ratio)

    def process_frame(self, frame):
        total_start = time.perf_counter()
        now = time.time()
        self._cleanup_pending_events(now)

        target_yolo_fps = self._target_yolo_fps()
        yolo_inference_executed = False
        pose_inference_executed = False
        yolo_interval = self._fps_interval(target_yolo_fps)

        if now - self.last_yolo_inference_time >= yolo_interval:
            yolo_start = time.perf_counter()
            with yolo_inference_seconds.time():
                detections = self.person_detector.detect(frame)
            yolo_duration = time.perf_counter() - yolo_start
            self.last_yolo_inference_time = now
            self.last_yolo_duration = yolo_duration
            self.last_detections = detections
            yolo_inference_executed = True
        else:
            detections = self.last_detections
            yolo_duration = self.last_yolo_duration

        primary_detection = self._select_primary_detection(detections)

        if primary_detection is not None:
            person_detected_total.inc()
        else:
            person_not_detected_total.inc()
        overlap_ratio = 0.0
        is_inside = False
        if primary_detection is not None:
            overlap_ratio = self.roi_checker.calculate_overlap_ratio(primary_detection.bbox)
            is_inside = self.roi_checker.is_inside(primary_detection.bbox)
            if is_inside:
                self.last_person_bbox_in_roi = primary_detection.bbox

        pose_enabled = is_inside
        target_yolo_fps = YOLO_ACTIVE_FPS if is_inside else YOLO_IDLE_FPS
        target_pose_fps = POSE_ACTIVE_FPS if pose_enabled else 0
        roi_person_present.set(1 if is_inside else 0)
        yolo_idle_mode.set(0 if is_inside else 1)
        yolo_active_mode.set(1 if is_inside else 0)
        pose_active_metric.set(1 if pose_enabled else 0)
        target_yolo_fps_metric.set(target_yolo_fps)
        target_pose_fps_metric.set(target_pose_fps)
        self._log_inference_policy_if_changed(target_yolo_fps, pose_enabled)

        if yolo_inference_executed:
            yolo_inference_total.inc()
            if is_inside:
                yolo_active_inference_total.inc()
            else:
                yolo_idle_inference_total.inc()

        if pose_enabled and now - self.last_pose_inference_time >= self._fps_interval(POSE_ACTIVE_FPS):
            pose_start = time.perf_counter()
            with pose_inference_seconds.time():
                pose_result = self.pose_estimator.estimate(frame)
            pose_inference_total.inc()
            pose_active_inference_total.inc()
            pose_duration = time.perf_counter() - pose_start
            self.last_pose_inference_time = now
            self.last_pose_duration = pose_duration
            self.last_pose_result = pose_result
            pose_inference_executed = True
        elif pose_enabled:
            pose_result = self.last_pose_result
            pose_duration = self.last_pose_duration
        else:
            pose_result = {"pose_detected": False, "motion_detected": False}
            pose_duration = 0.0
            self.last_pose_inference_time = 0.0
            self.last_pose_duration = 0.0
            self.last_pose_result = pose_result

        event_info: dict | None = None
        event: str | None = None
        vlm_called = False
        vlm_video_path: str | None = None
        dwell_time = self._current_dwell_time(now)
        is_active_state = self.roi_state in {"inside", "approach_confirmed"}

        is_exit_candidate, exit_reason = self.exit_judge.is_exit_candidate(
            roi_overlap=overlap_ratio,
            detection_missing=primary_detection is None,
        )

        if is_active_state and is_exit_candidate and exit_reason is not None:
            exit_duration = self._update_exit_candidate(exit_reason, now)

            if self.exit_judge.is_exited(exit_duration):
                event_info = self._confirm_exit(exit_reason, exit_duration)
                event = "EXIT"
                dwell_time = 0.0

                # [VLM 통합] 이탈 시 녹화 종료 및 분석 트리거
                if self.recorder:
                    if event_info["approach_confirmed"]:
                        video_path = self.recorder.save()
                        log(f" >> [VLM] 분석 시작: ID=session_primary, Video={video_path}")
                        vlm_video_path = video_path
                    else:
                        self.recorder.cleanup()
                    self.recorder = None
        else:
            self._reset_exit_candidate()
            self.roi_state, self.entered_at, dwell_time, event = self.approach_judge.update_state(
                current_state=self.roi_state,
                is_inside=is_inside,
                entered_at=self.entered_at,
                now=now,
            )
            
            if event == "ENTER":
                # [VLM 통합] 세션 시작 시 녹화기 초기화
                self.recorder = VideoRecorder("primary", self.recordings_dir, fps=self.recorder_fps)

                # plotter_id 결정 + PLOTTER_ENTER 전송
                camera_id = os.environ.get("CAMERA_ID", "camera-001")
                cx = primary_detection.bbox.x + primary_detection.bbox.width / 2 if primary_detection else 0.0
                cy = primary_detection.bbox.y + primary_detection.bbox.height / 2 if primary_detection else 0.0
                plotter_id = resolve_plotter_id(cx, cy) or os.environ.get("DEFAULT_PLOTTER_ID", "plotter-001")
                self._session_plotter_id = plotter_id
                post_event_access(
                    event_type="PLOTTER_ENTER",
                    plotter_id=plotter_id,
                    current_person_count=1,
                    camera_id=camera_id,
                    timestamp=now_utc_iso(),
                )

            if event in {"ENTER", "APPROACH_CONFIRMED"}:
                event_info = {"event_type": event}

        if event == "EXIT" and event_info is not None:
            # PLOTTER_EXIT 전송
            camera_id = os.environ.get("CAMERA_ID", "camera-001")
            plotter_id = self._session_plotter_id or os.environ.get("DEFAULT_PLOTTER_ID", "plotter-001")
            post_event_access(
                event_type="PLOTTER_EXIT",
                plotter_id=plotter_id,
                current_person_count=0,
                camera_id=camera_id,
                timestamp=now_utc_iso(),
            )
            self._session_plotter_id = None

            log(
                "이탈(EXIT): ROI 상태가 outside로 변경되었습니다. "
                f"이유={self._exit_reason_label(event_info['exit_reason'])}"
            )
        elif event is not None:
            log(f"{self._event_label(event)}: ROI 상태가 {self.roi_state}로 변경되었습니다.")

        if event == "ENTER":
            self.candidate_estimator.start_session(now)
            self.motion_trigger.reset()
            self._reset_session_context()
            self._record_completed_candidate_metrics([])
            current_top_section_frame_score.set(0)
            pose_candidate_section_count.set(0)
            vlm_candidate_section_count.set(0)
            final_candidate_section_count.set(0)
            log("세션 시작: section 후보 누적을 시작합니다.")

        if event == "APPROACH_CONFIRMED":
            self.session_approach_confirmed = True

        section_update: dict | None = None
        motion_trigger_result = {
            "triggered": False,
            "trigger_type": None,
            "confidence": 0.0,
            "target_section_id": None,
            "used_hand": None,
            "reason": [],
        }

        if event == "EXIT" and event_info is not None:
            candidate_sections = self.candidate_estimator.finish_session()
            self.motion_trigger.reset()
            event_id = self._new_event_id()
            self.event_index_counter += 1
            event_info["event_id"] = event_id
            event_info["event_index"] = self.event_index_counter
            pose_candidate_dicts = (
                candidate_sections if event_info["approach_confirmed"] else []
            )
            pose_candidate_sections = self._candidate_sections_to_labels(pose_candidate_dicts)
            final_candidate_sections = list(pose_candidate_sections)
            vlm_candidate_sections = []
            overlap_sections = compute_overlap_sections(
                self.last_person_bbox_in_roi,
                self._section_bbox_map(self.section_manager.get_sections()),
            )
            vlm_result = {
                "action": "None",
                "candidate_sections": [],
                "occlusion_level": "low",
                "search_strategy": "ignore",
                "confidence": 0.0,
                "reason": "VLM was not called.",
            }
            merge_strategy = "ignore"
            vlm_fallback_used = False
            vlm_used_for_final_candidates = False
            current_top_section_frame_score.set(0)
            overlap_candidate_section_count.set(len(overlap_sections))
            overlap_area_strategy_used.set(0)
            overlap_area_fallback_used.set(0)
            event_info["video_name"] = self.video_name
            event_info["source_video_path"] = self.source_video_path
            if vlm_video_path:
                self._store_pending_event(
                    event_id=event_id,
                    event_info=event_info,
                    pose_candidate_dicts=pose_candidate_dicts,
                    pose_candidate_sections=pose_candidate_sections,
                    video_path=vlm_video_path,
                    now=now,
                )
                run_vlm_analysis(
                    self.vlm_model,
                    self.vlm_processor,
                    vlm_video_path,
                    "primary",
                    self.results_dir,
                    pose_candidates=pose_candidate_sections,
                    all_sections=self._all_section_labels(),
                    overlap_sections=overlap_sections,
                    event_metadata={
                        "event_id": event_id,
                        "event_index": event_info["event_index"],
                        "video_name": self.video_name,
                        "source_video_path": self.source_video_path,
                    },
                    event_id=event_id,
                    on_complete=self._handle_vlm_complete,
                )
                vlm_called = True
            pose_candidate_section_count.set(len(pose_candidate_sections))
            vlm_candidate_section_count.set(len(vlm_candidate_sections))
            self._record_completed_candidate_metrics(final_candidate_sections, score_candidates=pose_candidate_dicts)

            event_info["vlm_status"] = "pending" if vlm_video_path else "not_called"
            event_info["pose_candidate_sections"] = pose_candidate_sections
            event_info["vlm_candidate_sections"] = vlm_candidate_sections
            event_info["final_candidate_sections"] = final_candidate_sections
            event_info["candidate_sections"] = final_candidate_sections
            event_info["vlm_result"] = vlm_result
            event_info["vlm_search_strategy"] = merge_strategy
            event_info["vlm_occlusion_level"] = vlm_result.get("occlusion_level")
            event_info["vlm_confidence"] = vlm_result.get("confidence")
            event_info["vlm_fallback_used"] = vlm_fallback_used
            event_info["vlm_used_for_final_candidates"] = vlm_used_for_final_candidates
            confirmed_candidate_sections = final_candidate_sections
            log(f"세션 종료: 후보 sections={self._format_candidate_ids(confirmed_candidate_sections)}")
            self._reset_session_context()
        elif (
            self.candidate_estimator.session_active
            and self.roi_state in {"inside", "approach_confirmed"}
        ):
            sections = self.section_manager.get_sections()
            motion_trigger_result = self.motion_trigger.update(
                pose_result=pose_result,
                sections=sections,
                now=now,
            )
            section_update = self.candidate_estimator.update_session(
                pose_result=pose_result,
                sections=sections,
                now=now,
            )
            top_section = section_update.get("top_section")
            if top_section is not None:
                current_top_section_frame_score.set(self._candidate_score(top_section))
            else:
                current_top_section_frame_score.set(0)
            if (
                LOG_SECTION_SCORE
                and top_section is not None
                and top_section["score"] >= FRAME_SECTION_SCORE_THRESHOLD
            ):
                log(
                    "섹션 점수: "
                    f"top={top_section['section_id']} score={top_section['score']:.2f}"
                )

            if motion_trigger_result["triggered"]:
                log(
                    "손 뻗기 감지: "
                    f"section={motion_trigger_result['target_section_id']} "
                    f"hand={motion_trigger_result['used_hand']} "
                    f"confidence={motion_trigger_result['confidence']:.2f}"
                )

                if self.roi_state == "inside":
                    self.roi_state = "approach_confirmed"
                    self.session_approach_confirmed = True
                    self.approach_section = motion_trigger_result["target_section_id"]
                    event_info = {
                        "event_type": "APPROACH_CONFIRMED",
                        "reason": "reach_motion",
                        "section_id": motion_trigger_result["target_section_id"],
                        "confidence": motion_trigger_result["confidence"],
                    }
                    log(
                        "접근 확정(APPROACH_CONFIRMED): "
                        f"이유=손 뻗기 모션 section={motion_trigger_result['target_section_id']}"
                    )

        # 가이드라인(ROI 및 섹션 Grid) 먼저 그리기
        self.roi_checker.draw_roi(frame)
        self.section_manager.draw_sections(frame)

        # [VLM 통합] 가이드라인이 포함된 프레임을 녹화 (단, 사람 박스는 제외하여 시야 방해 최소화)
        if self.recorder and self.roi_state in {"inside", "approach_confirmed"}:
            self.recorder.add_frame(frame)
        self._draw_detection(frame, primary_detection, dwell_time, overlap_ratio)

        total_duration = time.perf_counter() - total_start
        ai_frame_process_seconds.observe(total_duration)
        processed_frames_total.inc()
        return {
            "frame": frame,
            "detection": primary_detection,
            "pose": pose_result,
            "roi_state": self.roi_state,
            "dwell_time": dwell_time,
            "overlap_ratio": overlap_ratio,
            "event": event_info,
            "section_update": section_update,
            "motion_trigger": motion_trigger_result,
            "fallback_used": None,
            "vlm_called": vlm_called,
            "yolo_inference_executed": yolo_inference_executed,
            "pose_inference_executed": pose_inference_executed,
            "target_yolo_fps": target_yolo_fps,
            "target_pose_fps": target_pose_fps,
            "yolo_fps": self._duration_to_fps(yolo_duration),
            "mediapipe_fps": self._duration_to_fps(pose_duration),
            "total_fps": self._duration_to_fps(total_duration),
        }

    def close(self) -> None:
        self.pose_estimator.close()
