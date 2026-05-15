import csv
import json
import time
from pathlib import Path
from typing import Any, Optional

from config import settings
from config.thresholds import (
    FRAME_SECTION_SCORE_THRESHOLD,
    POSE_VISIBILITY_THRESHOLD,
    SHOULDER_SCORING_VISIBILITY_THRESHOLD,
    WRIST_SCORING_VISIBILITY_THRESHOLD,
)


KEY_LANDMARKS = (
    "left_wrist",
    "right_wrist",
    "left_elbow",
    "right_elbow",
    "left_shoulder",
    "right_shoulder",
)

MISSING_LANDMARKS = (
    "left_wrist",
    "right_wrist",
    "left_elbow",
    "right_elbow",
)


class PredictionLogger:
    FIELDNAMES = [
        "frame_idx",
        "timestamp_sec",
        "wall_elapsed_sec",
        "video_mode",
        "person_detected",
        "pose_detected",
        "yolo_inference_executed",
        "pose_inference_executed",
        "pose_tracking_reused",
        "draw_pose_available",
        "draw_reused_pose",
        "draw_landmark_count",
        "draw_visible_landmark_count",
        "target_yolo_fps",
        "target_pose_fps",
        "actual_display_fps",
        "actual_processing_fps",
        "yolo_inference_ms",
        "pose_inference_ms",
        "pose_draw_ms",
        "section_scoring_ms",
        "prediction_logging_ms",
        "total_frame_process_ms",
        "api_enqueued",
        "motion_detected",
        "left_wrist_visibility",
        "right_wrist_visibility",
        "left_elbow_visibility",
        "right_elbow_visibility",
        "left_shoulder_visibility",
        "right_shoulder_visibility",
        "left_wrist_missing",
        "right_wrist_missing",
        "left_elbow_missing",
        "right_elbow_missing",
        "left_wrist_memory_reused",
        "right_wrist_memory_reused",
        "section_score",
        "score_below_threshold",
        "pose_missing_reason",
        "candidate_sections",
        "pose_candidate_sections",
        "vlm_candidate_sections",
        "final_candidate_sections",
        "vlm_search_strategy",
        "vlm_occlusion_level",
        "vlm_confidence",
        "vlm_fallback_used",
        "overlap_sections",
        "overlap_area_fallback_used",
        "top_section",
        "section_scores",
        "fallback_used",
        "vlm_called",
        "processing_time_ms",
        "fps",
        "skipped_frames",
        "is_frame_skipped",
        "skipped_from_frame",
        "skipped_to_frame",
    ]

    def __init__(
        self,
        run_dir: Path,
        *,
        flush_every: int = 30,
        debug_enabled: bool = settings.DEBUG,
    ) -> None:
        self.run_dir = run_dir
        self.path = run_dir / "prediction_log.csv"
        self.summary_path = run_dir / "prediction_debug_summary.json"
        self.flush_every = flush_every
        self.debug_enabled = debug_enabled
        self.rows_since_flush = 0
        self.stats = self._empty_stats()
        self.last_wall_elapsed_sec: float | None = None
        self.file = self.path.open("w", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.file, fieldnames=self.FIELDNAMES)
        self.writer.writeheader()

    def write_frame(
        self,
        *,
        frame_idx: int,
        timestamp_sec: float,
        wall_elapsed_sec: float,
        video_mode: str,
        result: dict[str, Any],
        processing_time_ms: float,
        skipped_frames: int = 0,
        skipped_from_frame: Optional[int] = None,
        skipped_to_frame: Optional[int] = None,
    ) -> None:
        logging_start = time.perf_counter()
        pose = result.get("pose") or {}
        motion_trigger = result.get("motion_trigger") or {}
        section_update = result.get("section_update") or {}
        event = result.get("event") or {}

        top_section = section_update.get("top_section")
        candidate_sections = event.get("candidate_sections") or []
        pose_candidate_sections = event.get("pose_candidate_sections") or []
        vlm_candidate_sections = event.get("vlm_candidate_sections") or []
        final_candidate_sections = event.get("final_candidate_sections") or []
        overlap_sections = event.get("overlap_sections") or []
        section_scores = section_update.get("section_scores") or []
        pose_detected = bool(pose.get("pose_detected"))
        section_score = self._section_score(section_scores, top_section)
        score_below_threshold = (
            section_score < FRAME_SECTION_SCORE_THRESHOLD
            if section_score is not None
            else None
        )
        visibility_values = self._visibility_values(pose) if self.debug_enabled else {}
        missing_values = self._missing_values(visibility_values) if self.debug_enabled else {}
        wrist_memory_reused = section_update.get("wrist_memory_reused") or {}
        pose_missing_reason = (
            self._pose_missing_reason(
                pose_detected=pose_detected,
                target_pose_fps=result.get("target_pose_fps"),
                section_score=section_score,
                missing_values=missing_values,
                visibility_values=visibility_values,
                wrist_memory_reused=wrist_memory_reused,
                section_update=section_update,
                top_section=top_section,
            )
            if self.debug_enabled
            else ""
        )

        row = {
            "frame_idx": frame_idx,
            "timestamp_sec": round(timestamp_sec, 6),
            "wall_elapsed_sec": round(wall_elapsed_sec, 6),
            "video_mode": video_mode,
            "person_detected": result.get("detection") is not None,
            "pose_detected": pose_detected,
            "yolo_inference_executed": int(bool(result.get("yolo_inference_executed"))),
            "pose_inference_executed": int(bool(result.get("pose_inference_executed"))),
            "pose_tracking_reused": int(bool(result.get("pose_tracking_reused"))),
            "draw_pose_available": int(bool(result.get("draw_pose_available"))),
            "draw_reused_pose": int(bool(result.get("draw_reused_pose"))),
            "draw_landmark_count": result.get("draw_landmark_count") or 0,
            "draw_visible_landmark_count": result.get("draw_visible_landmark_count") or 0,
            "target_yolo_fps": result.get("target_yolo_fps") or "",
            "target_pose_fps": result.get("target_pose_fps") or "",
            "actual_display_fps": "",
            "actual_processing_fps": self._format_float(
                1000.0 / result["total_frame_process_ms"]
                if result.get("total_frame_process_ms")
                else None
            ),
            "yolo_inference_ms": self._format_float(result.get("yolo_inference_ms")),
            "pose_inference_ms": self._format_float(result.get("pose_inference_ms")),
            "pose_draw_ms": self._format_float(result.get("pose_draw_ms")),
            "section_scoring_ms": self._format_float(result.get("section_scoring_ms")),
            "prediction_logging_ms": "",
            "total_frame_process_ms": self._format_float(result.get("total_frame_process_ms")),
            "api_enqueued": result.get("api_enqueued") or 0,
            "motion_detected": bool(pose.get("motion_detected") or motion_trigger.get("triggered")),
            "left_wrist_visibility": self._format_float(visibility_values.get("left_wrist")),
            "right_wrist_visibility": self._format_float(visibility_values.get("right_wrist")),
            "left_elbow_visibility": self._format_float(visibility_values.get("left_elbow")),
            "right_elbow_visibility": self._format_float(visibility_values.get("right_elbow")),
            "left_shoulder_visibility": self._format_float(visibility_values.get("left_shoulder")),
            "right_shoulder_visibility": self._format_float(visibility_values.get("right_shoulder")),
            "left_wrist_missing": self._format_bool(missing_values.get("left_wrist")),
            "right_wrist_missing": self._format_bool(missing_values.get("right_wrist")),
            "left_elbow_missing": self._format_bool(missing_values.get("left_elbow")),
            "right_elbow_missing": self._format_bool(missing_values.get("right_elbow")),
            "left_wrist_memory_reused": self._format_bool(wrist_memory_reused.get("left_wrist")),
            "right_wrist_memory_reused": self._format_bool(wrist_memory_reused.get("right_wrist")),
            "section_score": self._format_float(section_score),
            "score_below_threshold": self._format_bool(score_below_threshold),
            "pose_missing_reason": pose_missing_reason,
            "candidate_sections": self._json(candidate_sections),
            "pose_candidate_sections": self._json(pose_candidate_sections),
            "vlm_candidate_sections": self._json(vlm_candidate_sections),
            "final_candidate_sections": self._json(final_candidate_sections),
            "vlm_search_strategy": event.get("vlm_search_strategy") or "",
            "vlm_occlusion_level": event.get("vlm_occlusion_level") or "",
            "vlm_confidence": event.get("vlm_confidence") if event.get("vlm_confidence") is not None else "",
            "vlm_fallback_used": event.get("vlm_fallback_used") if event.get("vlm_fallback_used") is not None else "",
            "overlap_sections": self._json(overlap_sections),
            "overlap_area_fallback_used": (
                event.get("overlap_area_fallback_used")
                if event.get("overlap_area_fallback_used") is not None
                else ""
            ),
            "top_section": self._json(top_section),
            "section_scores": self._json(section_scores),
            # TODO: Wire actual fallback path when candidate/VLM fallback logic is implemented explicitly.
            "fallback_used": result.get("fallback_used"),
            "vlm_called": bool(result.get("vlm_called")),
            "processing_time_ms": round(processing_time_ms, 3),
            "fps": round(float(result.get("total_fps") or 0.0), 3),
            "skipped_frames": skipped_frames,
            "is_frame_skipped": skipped_frames > 0,
            "skipped_from_frame": "" if skipped_from_frame is None else skipped_from_frame,
            "skipped_to_frame": "" if skipped_to_frame is None else skipped_to_frame,
        }
        if self.last_wall_elapsed_sec is not None:
            wall_delta = wall_elapsed_sec - self.last_wall_elapsed_sec
            if wall_delta > 0:
                row["actual_display_fps"] = self._format_float(1.0 / wall_delta)
        self.last_wall_elapsed_sec = wall_elapsed_sec
        row["prediction_logging_ms"] = self._format_float((time.perf_counter() - logging_start) * 1000.0)
        self.writer.writerow(row)
        if self.debug_enabled:
            self._update_stats(
                pose_detected=pose_detected,
                target_pose_fps=result.get("target_pose_fps"),
                visibility_values=visibility_values,
                missing_values=missing_values,
                section_score=section_score,
                score_below_threshold=score_below_threshold,
                pose_tracking_reused=bool(result.get("pose_tracking_reused")),
                wrist_memory_reused=wrist_memory_reused,
                event=event,
                final_candidate_sections=final_candidate_sections,
                pose_missing_reason=pose_missing_reason,
            )
        self.rows_since_flush += 1

        if self.rows_since_flush >= self.flush_every:
            self.file.flush()
            self.rows_since_flush = 0

    def close(self) -> None:
        if self.debug_enabled:
            with self.summary_path.open("w", encoding="utf-8") as file:
                json.dump(self._summary(), file, ensure_ascii=False, indent=2)
                file.write("\n")
        self.file.flush()
        self.file.close()

    @staticmethod
    def _empty_stats() -> dict[str, Any]:
        return {
            "total_frames": 0,
            "pose_enabled_frames": 0,
            "pose_detected_frames": 0,
            "pose_missing_frames": 0,
            "pose_tracking_reused_frames": 0,
            "landmark_missing_counts": {
                f"{name}_missing_count": 0
                for name in MISSING_LANDMARKS
            },
            "visibility": {
                "wrist": {"count": 0, "sum": 0.0, "min": None, "max": None},
                "elbow": {"count": 0, "sum": 0.0, "min": None, "max": None},
            },
            "section_score_zero_count": 0,
            "section_score_below_threshold_count": 0,
            "candidate_empty_event_count": 0,
            "candidate_missing_frame_count": 0,
            "wrist_memory_reuse_count": 0,
            "pose_missing_reasons": {},
        }

    @staticmethod
    def _visibility_values(pose: dict[str, Any]) -> dict[str, float]:
        values = {}
        for name in KEY_LANDMARKS:
            point = pose.get(name) or {}
            if "visibility" in point:
                values[name] = float(point.get("visibility") or 0.0)
        return values

    @staticmethod
    def _missing_values(visibility_values: dict[str, float]) -> dict[str, bool]:
        values = {}
        for name in MISSING_LANDMARKS:
            if name not in visibility_values:
                continue
            threshold = (
                WRIST_SCORING_VISIBILITY_THRESHOLD
                if "wrist" in name
                else POSE_VISIBILITY_THRESHOLD
            )
            values[name] = visibility_values.get(name, 0.0) < threshold
        return values

    @staticmethod
    def _section_score(section_scores: list, top_section: Optional[Any]) -> float | None:
        if top_section:
            return float(top_section.get("score", 0.0) or 0.0)
        if section_scores:
            return max(float(section.get("score", 0.0) or 0.0) for section in section_scores)
        return None

    @staticmethod
    def _pose_enabled(target_pose_fps: Any) -> bool:
        try:
            return float(target_pose_fps or 0.0) > 0
        except (TypeError, ValueError):
            return False

    def _pose_missing_reason(
        self,
        *,
        pose_detected: bool,
        target_pose_fps: Any,
        section_score: float | None,
        missing_values: dict[str, bool],
        visibility_values: dict[str, float],
        wrist_memory_reused: dict[str, bool],
        section_update: dict,
        top_section: Optional[Any],
    ) -> str:
        if not self._pose_enabled(target_pose_fps):
            return "roi_outside"
        if not pose_detected:
            return "pose_not_detected"

        any_wrist_low = missing_values.get("left_wrist") or missing_values.get("right_wrist")
        elbows_low = missing_values.get("left_elbow") and missing_values.get("right_elbow")
        any_shoulder_low = (
            visibility_values.get("left_shoulder", 1.0) < SHOULDER_SCORING_VISIBILITY_THRESHOLD
            or visibility_values.get("right_shoulder", 1.0) < SHOULDER_SCORING_VISIBILITY_THRESHOLD
        )

        if section_score is not None and section_score < FRAME_SECTION_SCORE_THRESHOLD and any_wrist_low:
            return "wrist_low_visibility"
        if section_score is not None and section_score < FRAME_SECTION_SCORE_THRESHOLD and any_shoulder_low:
            return "shoulder_low_visibility"
        if section_score is not None and section_score < FRAME_SECTION_SCORE_THRESHOLD:
            return "score_below_threshold"
        if top_section is None:
            return "no_candidate"
        if elbows_low:
            return "elbow_low_visibility"
        if wrist_memory_reused.get("left_wrist") or wrist_memory_reused.get("right_wrist"):
            return "wrist_memory_reused"
        return ""

    def _update_stats(
        self,
        *,
        pose_detected: bool,
        target_pose_fps: Any,
        visibility_values: dict[str, float],
        missing_values: dict[str, bool],
        section_score: float | None,
        score_below_threshold: bool | None,
        pose_tracking_reused: bool,
        wrist_memory_reused: dict[str, bool],
        event: dict,
        final_candidate_sections: list,
        pose_missing_reason: str,
    ) -> None:
        self.stats["total_frames"] += 1
        if self._pose_enabled(target_pose_fps):
            self.stats["pose_enabled_frames"] += 1
        if pose_detected:
            self.stats["pose_detected_frames"] += 1
        else:
            self.stats["pose_missing_frames"] += 1
        if pose_tracking_reused:
            self.stats["pose_tracking_reused_frames"] += 1

        if pose_missing_reason:
            reasons = self.stats["pose_missing_reasons"]
            reasons[pose_missing_reason] = reasons.get(pose_missing_reason, 0) + 1

        for name, is_missing in missing_values.items():
            if is_missing:
                key = f"{name}_missing_count"
                self.stats["landmark_missing_counts"][key] += 1

        for group, names in {
            "wrist": ("left_wrist", "right_wrist"),
            "elbow": ("left_elbow", "right_elbow"),
        }.items():
            for name in names:
                if name in visibility_values:
                    self._add_visibility(group, visibility_values[name])

        if section_score == 0:
            self.stats["section_score_zero_count"] += 1
        if score_below_threshold:
            self.stats["section_score_below_threshold_count"] += 1
            self.stats["candidate_missing_frame_count"] += 1
        self.stats["wrist_memory_reuse_count"] += sum(
            1 for reused in wrist_memory_reused.values() if reused
        )

        if event and not final_candidate_sections:
            self.stats["candidate_empty_event_count"] += 1

    def _add_visibility(self, group: str, value: float) -> None:
        stats = self.stats["visibility"][group]
        stats["count"] += 1
        stats["sum"] += value
        stats["min"] = value if stats["min"] is None else min(stats["min"], value)
        stats["max"] = value if stats["max"] is None else max(stats["max"], value)

    def _summary(self) -> dict[str, Any]:
        visibility_summary = {}
        for group, stats in self.stats["visibility"].items():
            count = stats["count"]
            visibility_summary[f"{group}_visibility"] = {
                "avg": round(stats["sum"] / count, 6) if count else None,
                "min": stats["min"],
                "max": stats["max"],
            }

        landmark_counts = {}
        for name in MISSING_LANDMARKS:
            key = f"{name}_missing_count"
            landmark_counts[key] = self.stats["landmark_missing_counts"].get(key, 0)

        return {
            "total_frames": self.stats["total_frames"],
            "pose_enabled_frames": self.stats["pose_enabled_frames"],
            "pose_detected_frames": self.stats["pose_detected_frames"],
            "pose_missing_frames": self.stats["pose_missing_frames"],
            "pose_tracking_reused_frames": self.stats["pose_tracking_reused_frames"],
            **landmark_counts,
            **visibility_summary,
            "section_score_zero_count": self.stats["section_score_zero_count"],
            "section_score_below_threshold_count": self.stats["section_score_below_threshold_count"],
            "candidate_empty_event_count": self.stats["candidate_empty_event_count"],
            "candidate_missing_frame_count": self.stats["candidate_missing_frame_count"],
            "wrist_memory_reuse_count": self.stats["wrist_memory_reuse_count"],
            "pose_missing_reasons": self.stats["pose_missing_reasons"],
        }

    @staticmethod
    def _format_float(value: Any) -> str:
        if value is None:
            return ""
        return str(round(float(value), 6))

    @staticmethod
    def _format_bool(value: Any) -> str:
        if value is None:
            return ""
        return str(bool(value)).lower()

    @staticmethod
    def _json(value: Optional[Any]) -> str:
        if value is None:
            return ""
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
