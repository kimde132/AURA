import time
import json
import uuid

import cv2

from api.device_control import DeviceControlClient, device_control_client
from config.settings import LOG_SECTION_SCORE, POSE_ACTIVE_FPS, YOLO_ACTIVE_FPS, YOLO_IDLE_FPS
from config.thresholds import FRAME_SECTION_SCORE_THRESHOLD
from detectors.person_detector import PersonDetector
from detectors.pose_estimator import PoseEstimator
from logic.approach_judge import ApproachJudge
from logic.candidate_estimator import CandidateEstimator
from logic.exit_judge import ExitJudge
from logic.motion_trigger import MotionTrigger
from logic.overlap_sections import compute_overlap_sections
from logic.plotter_checker import PlotterChecker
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
    plotter_person_present,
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
from utils.logger import get_logger
from utils.video_recorder import VideoRecorder
from utils.vlm_task import get_pending_vlm_task_count, run_vlm_analysis, vlm_queue
from utils.vlm_result import normalize_section_list
import os
import threading


logger = get_logger(__name__)


class AIPipeline:
    DEFAULT_RECORDER_FPS = 5
    PENDING_EVENT_TIMEOUT_SECONDS = 120

    def __init__(
        self,
        run_dir: str | None = None,
        *,
        video_name: str = "camera",
        source_video_path: str = "camera",
        device_client: DeviceControlClient | None = None,
    ) -> None:
        self.person_detector = PersonDetector()
        self.pose_estimator = PoseEstimator()
        self.plotter_checker = PlotterChecker()
        self.section_manager = SectionManager()
        self.approach_judge = ApproachJudge()
        self.exit_judge = ExitJudge()
        self.candidate_estimator = CandidateEstimator()
        self.motion_trigger = MotionTrigger()

        # 이번 단계는 사람 1명 기준 상태만 관리합니다.
        self.plotter_state = "outside"
        self.entered_at: float | None = None
        self.exit_candidate_started_at: float | None = None
        self.exit_candidate_reason: str | None = None
        self.session_approach_confirmed = False
        self.approach_section: str | None = None

        # VLM 및 녹화 관련 설정
        logger.info("Loading VLM analysis model (Cosmos).")
        try:
            self.vlm_model, self.vlm_processor = setup_model()
        except Exception:
            logger.exception("Failed to load VLM analysis model.")
            raise
        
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
        self.last_person_bbox_in_plotter = None
        # TODO(multi-session): split state by person_id and plotter_id for simultaneous access.
        self.active_plotter_id: str | None = None
        self.last_no_section_plotter_id: str | None = None
        self.video_name = video_name or "camera"
        self.source_video_path = source_video_path or self.video_name
        self.event_index_counter = 0
        self.device_client = device_client or device_control_client
        self.scan_queue_sent_event_ids: set[str] = set()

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
        return YOLO_ACTIVE_FPS if self.plotter_state in {"inside", "approach_confirmed"} else YOLO_IDLE_FPS

    def _log_inference_policy_if_changed(self, target_yolo_fps: int, pose_enabled: bool) -> None:
        if self.last_logged_yolo_target != target_yolo_fps:
            logger.debug("YOLO inference FPS target: %s", target_yolo_fps)
            self.last_logged_yolo_target = target_yolo_fps

        if self.last_logged_pose_enabled != pose_enabled:
            if pose_enabled:
                logger.debug("Pose inference FPS target: %s", POSE_ACTIVE_FPS)
            else:
                logger.debug("Pose inference disabled outside plotter")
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
        previous_state = self.plotter_state
        plotter_id = self.active_plotter_id
        self.plotter_state = "outside"
        self.active_plotter_id = None
        self.entered_at = None
        self._reset_exit_candidate()

        return {
            "event_type": "EXIT",
            "plotter_id": plotter_id,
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

    def _all_section_labels(self, plotter_id: str | None = None) -> list[str]:
        return normalize_section_list(
            [section.get("id") for section in self.section_manager.get_sections(plotter_id)]
        )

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
            logger.warning("[VLM] Completed event ignored because pending event was not found: %s", event_id)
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
            logger.warning("[VLM] Fallback used for event=%s reason=%s", pending["event_id"], fallback_reason)
        elif vlm_fallback_used:
            logger.warning("[VLM] Fallback used for event=%s", pending["event_id"])

        self._save_final_event_result(final_event)
        self._send_scan_queue_for_event(final_event)
        finalized_event_count.inc()
        logger.info(
            "[VLM] Finalized event=%s sections=%s",
            pending["event_id"],
            self._format_candidate_ids(final_candidate_sections),
        )

    def pending_event_size(self) -> int:
        with self.pending_events_lock:
            return len(self.pending_events)

    def wait_for_pending_vlm_tasks(self, timeout: float = 300.0, poll_interval: float = 1.0) -> bool:
        deadline = time.monotonic() + timeout
        logger.info("[VLM] Waiting for pending VLM tasks before shutdown.")

        while True:
            pending_tasks = get_pending_vlm_task_count()
            queued_tasks = vlm_queue.qsize()
            pending_events = self.pending_event_size()
            pending_vlm_tasks.set(pending_tasks)
            pending_event_count.set(pending_events)

            if pending_tasks == 0 and pending_events == 0:
                logger.info("[VLM] Pending VLM tasks drained. Final event results are saved.")
                return True

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                logger.warning(
                    "[VLM] Timeout while waiting for pending VLM tasks. "
                    f"remaining_queue={queued_tasks}, pending_tasks={pending_tasks}, "
                    f"pending_events={pending_events}"
                )
                return False

            logger.debug(
                "[VLM] Drain status: "
                f"remaining_queue={queued_tasks}, pending_tasks={pending_tasks}, "
                f"pending_events={pending_events}, timeout_remaining={remaining:.1f}s"
            )
            time.sleep(poll_interval if remaining > poll_interval else remaining)

    def _save_final_event_result(self, event_info: dict) -> None:
        os.makedirs(self.results_dir, exist_ok=True)
        event_id = event_info.get("event_id") or self._new_event_id()
        result_path = os.path.join(self.results_dir, f"{event_id}_final_event.json")
        try:
            with open(result_path, "w", encoding="utf-8") as f:
                json.dump(event_info, f, ensure_ascii=False, indent=2)
                f.write("\n")
        except Exception:
            logger.exception("Failed to save final_event: %s", result_path)
            raise
        logger.info("final_event saved: %s", result_path)

    def _send_scan_queue_for_event(self, event_info: dict) -> None:
        final_candidate_sections = event_info.get("final_candidate_sections") or []
        if not final_candidate_sections:
            return
        event_id = event_info.get("event_id")
        if event_id and event_id in self.scan_queue_sent_event_ids:
            logger.info("scan-queue already sent for event_id=%s; skipping duplicate.", event_id)
            return

        logger.info(
            "Final sections ready; queueing scan-queue event_id=%s sections=%s",
            event_id,
            self._format_candidate_ids(final_candidate_sections),
        )
        self.device_client.send_scan_queue(
            section_codes=list(final_candidate_sections),
            plotter_id=event_info.get("plotter_id"),
        )
        if event_id:
            self.scan_queue_sent_event_ids.add(event_id)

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
            "plotter_overlap_zero": "plotter 겹침 없음",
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

        if self.plotter_state == "approach_confirmed":
            color = (255, 0, 0)
        elif self.plotter_state == "inside":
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
            f"Plotter State: {self.plotter_state.upper()}",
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
        pose_tracking_reused = False
        pose_draw_result = {
            "draw_pose_available": False,
            "draw_reused_pose": False,
            "draw_landmark_count": 0,
            "draw_visible_landmark_count": 0,
        }
        yolo_inference_ms = 0.0
        pose_inference_ms = 0.0
        pose_draw_ms = 0.0
        section_scoring_ms = 0.0
        api_enqueued = 0
        yolo_interval = self._fps_interval(target_yolo_fps)

        if now - self.last_yolo_inference_time >= yolo_interval:
            yolo_start = time.perf_counter()
            with yolo_inference_seconds.time():
                detections = self.person_detector.detect(frame)
            yolo_duration = time.perf_counter() - yolo_start
            yolo_inference_ms = yolo_duration * 1000.0
            self.last_yolo_inference_time = now
            self.last_yolo_duration = yolo_duration
            self.last_detections = detections
            yolo_inference_executed = True
        else:
            detections = self.last_detections
            yolo_duration = self.last_yolo_duration

        primary_detection = self._select_primary_detection(detections)
        plotter_person_counts = self.plotter_checker.count_persons_by_plotter(
            [detection.bbox for detection in detections]
        )

        if primary_detection is not None:
            person_detected_total.inc()
        else:
            person_not_detected_total.inc()
        overlap_ratio = 0.0
        is_inside = False
        active_plotter = None
        if primary_detection is not None:
            active_plotter, overlap_ratio = self.plotter_checker.select_active_plotter(primary_detection.bbox)
            is_inside = active_plotter is not None
            if is_inside:
                if (
                    self.active_plotter_id is not None
                    and active_plotter["id"] != self.active_plotter_id
                    and self.plotter_state in {"inside", "approach_confirmed"}
                ):
                    logger.warning(
                        "Active plotter switched during a single-session flow: %s -> %s",
                        self.active_plotter_id,
                        active_plotter["id"],
                    )
                self.active_plotter_id = active_plotter["id"]
                self.last_person_bbox_in_plotter = primary_detection.bbox
            elif self.plotter_state == "outside":
                self.active_plotter_id = None
        elif self.plotter_state == "outside":
            self.active_plotter_id = None

        pose_enabled = is_inside
        target_yolo_fps = YOLO_ACTIVE_FPS if is_inside else YOLO_IDLE_FPS
        target_pose_fps = POSE_ACTIVE_FPS if pose_enabled else 0
        plotter_person_present.set(1 if is_inside else 0)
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
            pose_inference_ms = pose_duration * 1000.0
            self.last_pose_inference_time = now
            self.last_pose_duration = pose_duration
            self.last_pose_result = pose_result
            pose_inference_executed = True
        elif pose_enabled:
            pose_result = self.last_pose_result
            pose_duration = self.last_pose_duration
            pose_tracking_reused = True
        else:
            pose_result = {"pose_detected": False, "motion_detected": False}
            pose_duration = 0.0
            self.last_pose_inference_time = 0.0
            self.last_pose_duration = 0.0
            self.last_pose_result = pose_result

        if pose_enabled and pose_result.get("pose_detected"):
            pose_draw_start = time.perf_counter()
            pose_draw_result = self.pose_estimator.draw_pose(frame, pose_result)
            pose_draw_ms = (time.perf_counter() - pose_draw_start) * 1000.0
            pose_draw_result["draw_reused_pose"] = bool(pose_tracking_reused)

        event_info: dict | None = None
        event: str | None = None
        vlm_called = False
        vlm_video_path: str | None = None
        dwell_time = self._current_dwell_time(now)
        is_active_state = self.plotter_state in {"inside", "approach_confirmed"}

        is_exit_candidate, exit_reason = self.exit_judge.is_exit_candidate(
            plotter_overlap=overlap_ratio,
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
                        logger.debug("[VLM] Analysis requested: person_id=session_primary video=%s", video_path)
                        vlm_video_path = video_path
                    else:
                        self.recorder.cleanup()
                    self.recorder = None
        else:
            self._reset_exit_candidate()
            self.plotter_state, self.entered_at, dwell_time, event = self.approach_judge.update_state(
                current_state=self.plotter_state,
                is_inside=is_inside,
                entered_at=self.entered_at,
                now=now,
            )
            
            if event == "ENTER":
                # [VLM 통합] 세션 시작 시 녹화기 초기화
                self.recorder = VideoRecorder("primary", self.recordings_dir, fps=self.recorder_fps)

            if event in {"ENTER", "APPROACH_CONFIRMED"}:
                event_info = {
                    "event_type": event,
                    "plotter_id": self.active_plotter_id,
                }

        if event == "EXIT" and event_info is not None:
            logger.info(
                "PLOTTER EXIT: state=outside reason=%s",
                self._exit_reason_label(event_info["exit_reason"]),
            )
        elif event is not None:
            logger.info("PLOTTER %s: state=%s", event, self.plotter_state)

        if event == "ENTER":
            self.candidate_estimator.start_session(now)
            self.motion_trigger.reset()
            self._reset_session_context()
            self.last_no_section_plotter_id = None
            self._record_completed_candidate_metrics([])
            current_top_section_frame_score.set(0)
            pose_candidate_section_count.set(0)
            vlm_candidate_section_count.set(0)
            final_candidate_section_count.set(0)
            logger.info("Session started: candidate accumulation started.")

        if event == "APPROACH_CONFIRMED":
            self.session_approach_confirmed = True
            if event_info is not None:
                plotter_id = event_info.get("plotter_id")
                if self.device_client.send_access_event(
                    event_type="PLOTTER_ENTER",
                    plotter_id=plotter_id,
                    current_person_count=plotter_person_counts.get(plotter_id, 0),
                ):
                    api_enqueued += 1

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
                self.last_person_bbox_in_plotter,
                self._section_bbox_map(self.section_manager.get_sections(event_info.get("plotter_id"))),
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
                    all_sections=self._all_section_labels(event_info.get("plotter_id")),
                    overlap_sections=overlap_sections,
                    event_metadata={
                        "event_id": event_id,
                        "event_index": event_info["event_index"],
                        "plotter_id": event_info.get("plotter_id"),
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
            logger.info(
                "Session ended: candidate_sections=%s VLM finalization pending; scan-queue deferred.",
                self._format_candidate_ids(confirmed_candidate_sections),
            )
            if event_info["approach_confirmed"]:
                plotter_id = event_info.get("plotter_id")
                if self.device_client.send_access_event(
                    event_type="PLOTTER_EXIT",
                    plotter_id=plotter_id,
                    current_person_count=plotter_person_counts.get(plotter_id, 0),
                ):
                    api_enqueued += 1
            self._reset_session_context()
        elif (
            self.candidate_estimator.session_active
            and self.plotter_state in {"inside", "approach_confirmed"}
        ):
            sections = self.section_manager.get_sections(self.active_plotter_id)
            if not sections and self.last_no_section_plotter_id != self.active_plotter_id:
                logger.warning("No sections configured for active_plotter_id=%s", self.active_plotter_id)
                self.last_no_section_plotter_id = self.active_plotter_id
            section_scoring_start = time.perf_counter()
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
            section_scoring_ms = (time.perf_counter() - section_scoring_start) * 1000.0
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
                logger.debug(
                    "섹션 점수: "
                    f"top={top_section['section_id']} score={top_section['score']:.2f}"
                )

            if motion_trigger_result["triggered"]:
                logger.debug(
                    "손 뻗기 감지: "
                    f"section={motion_trigger_result['target_section_id']} "
                    f"hand={motion_trigger_result['used_hand']} "
                    f"confidence={motion_trigger_result['confidence']:.2f}"
                )

                if self.plotter_state == "inside":
                    self.plotter_state = "approach_confirmed"
                    self.session_approach_confirmed = True
                    self.approach_section = motion_trigger_result["target_section_id"]
                    event_info = {
                        "event_type": "APPROACH_CONFIRMED",
                        "plotter_id": self.active_plotter_id,
                        "reason": "reach_motion",
                        "section_id": motion_trigger_result["target_section_id"],
                        "confidence": motion_trigger_result["confidence"],
                    }
                    plotter_id = event_info.get("plotter_id")
                    if self.device_client.send_access_event(
                        event_type="PLOTTER_ENTER",
                        plotter_id=plotter_id,
                        current_person_count=plotter_person_counts.get(plotter_id, 0),
                    ):
                        api_enqueued += 1
                    logger.info(
                        "접근 확정(APPROACH_CONFIRMED): "
                        f"이유=손 뻗기 모션 section={motion_trigger_result['target_section_id']}"
                    )

        # 가이드라인(plotter 및 섹션 Grid) 먼저 그리기
        self.plotter_checker.draw_plotters(frame)
        self.section_manager.draw_sections(frame)

        # [VLM 통합] 가이드라인이 포함된 프레임을 녹화 (단, 사람 박스는 제외하여 시야 방해 최소화)
        if self.recorder and self.plotter_state in {"inside", "approach_confirmed"}:
            self.recorder.add_frame(frame)
        self._draw_detection(frame, primary_detection, dwell_time, overlap_ratio)

        total_duration = time.perf_counter() - total_start
        ai_frame_process_seconds.observe(total_duration)
        processed_frames_total.inc()
        return {
            "frame": frame,
            "detection": primary_detection,
            "pose": pose_result,
            "plotter_state": self.plotter_state,
            "active_plotter_id": self.active_plotter_id,
            "dwell_time": dwell_time,
            "overlap_ratio": overlap_ratio,
            "event": event_info,
            "section_update": section_update,
            "motion_trigger": motion_trigger_result,
            "fallback_used": None,
            "vlm_called": vlm_called,
            "yolo_inference_executed": yolo_inference_executed,
            "pose_inference_executed": pose_inference_executed,
            "pose_tracking_reused": pose_tracking_reused,
            **pose_draw_result,
            "target_yolo_fps": target_yolo_fps,
            "target_pose_fps": target_pose_fps,
            "yolo_inference_ms": yolo_inference_ms,
            "pose_inference_ms": pose_inference_ms,
            "pose_draw_ms": pose_draw_ms,
            "section_scoring_ms": section_scoring_ms,
            "total_frame_process_ms": total_duration * 1000.0,
            "api_enqueued": api_enqueued,
            "yolo_fps": self._duration_to_fps(yolo_duration),
            "mediapipe_fps": self._duration_to_fps(pose_duration),
            "total_fps": self._duration_to_fps(total_duration),
        }

    def close(self) -> None:
        self.pose_estimator.close()
