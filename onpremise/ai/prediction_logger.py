import csv
import json
from pathlib import Path
from typing import Any, Optional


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
        "target_yolo_fps",
        "target_pose_fps",
        "motion_detected",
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

    def __init__(self, run_dir: Path, *, flush_every: int = 30) -> None:
        self.path = run_dir / "prediction_log.csv"
        self.flush_every = flush_every
        self.rows_since_flush = 0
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

        row = {
            "frame_idx": frame_idx,
            "timestamp_sec": round(timestamp_sec, 6),
            "wall_elapsed_sec": round(wall_elapsed_sec, 6),
            "video_mode": video_mode,
            "person_detected": result.get("detection") is not None,
            "pose_detected": bool(pose.get("pose_detected")),
            "yolo_inference_executed": int(bool(result.get("yolo_inference_executed"))),
            "pose_inference_executed": int(bool(result.get("pose_inference_executed"))),
            "target_yolo_fps": result.get("target_yolo_fps") or "",
            "target_pose_fps": result.get("target_pose_fps") or "",
            "motion_detected": bool(pose.get("motion_detected") or motion_trigger.get("triggered")),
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
        self.writer.writerow(row)
        self.rows_since_flush += 1

        if self.rows_since_flush >= self.flush_every:
            self.file.flush()
            self.rows_since_flush = 0

    def close(self) -> None:
        self.file.flush()
        self.file.close()

    @staticmethod
    def _json(value: Optional[Any]) -> str:
        if value is None:
            return ""
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
