import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from config import settings, thresholds


RUN_TIMESTAMP_FORMAT = "%Y-%m-%d_%H-%M-%S"
YOLOX_MODEL_NAME = "yolox-s"
YOLOX_CHECKPOINT_NAME = "yolox_s.pth"
YOLOX_NMS_THRESHOLD = 0.45
POSE_NUM_POSES = 1
POSE_MIN_DETECTION_CONFIDENCE = 0.5
POSE_MIN_PRESENCE_CONFIDENCE = 0.5
POSE_MIN_TRACKING_CONFIDENCE = 0.5
POSE_OUTPUT_SEGMENTATION_MASKS = False
VLM_MODEL_ID = "nvidia/Cosmos-Reason2-2B"
VLM_MAX_FRAMES = 16
VLM_MAX_NEW_TOKENS = 512


def create_run_dir(base_dir: str, source: str, video_path: Optional[str]) -> Path:
    timestamp = datetime.now().strftime(RUN_TIMESTAMP_FORMAT)
    label = _run_label(source, video_path)
    run_dir = Path(base_dir) / "logs" / "runs" / f"{timestamp}_{label}"
    suffix = 1
    while run_dir.exists():
        run_dir = Path(base_dir) / "logs" / "runs" / f"{timestamp}_{label}_{suffix}"
        suffix += 1

    run_dir.mkdir(parents=True)
    (run_dir / "results").mkdir()
    (run_dir / "recordings").mkdir()
    return run_dir


def write_run_config(
    run_dir: Path,
    *,
    args: Any,
    input_fps: float,
    fps_limit: Optional[float],
    recorder_fps: int,
) -> Path:
    started_at = datetime.now().astimezone()
    config = {
        "run": {
            "started_at": started_at.isoformat(timespec="seconds"),
            "run_dir": str(run_dir),
        },
        "input": {
            "source": args.source,
            "video_path": args.video_path,
            "video_mode": args.video_mode,
            "camera_index": args.camera_index,
            "realtime_playback": args.realtime_playback,
            "source_fps": input_fps,
        },
        "fps": {
            "limit": fps_limit,
            "realtime_playback_limit": input_fps if args.source == "video" and args.realtime_playback else None,
            "recorder_fps": recorder_fps,
        },
        "yolo": {
            "model_name": YOLOX_MODEL_NAME,
            "checkpoint_name": YOLOX_CHECKPOINT_NAME,
            "confidence_threshold": thresholds.YOLO_CONFIDENCE_THRESHOLD,
            "nms_threshold": YOLOX_NMS_THRESHOLD,
        },
        "mediapipe_pose": {
            "model_path": settings.POSE_LANDMARKER_MODEL_PATH,
            "visibility_threshold": thresholds.POSE_VISIBILITY_THRESHOLD,
            "wrist_scoring_visibility_threshold": thresholds.WRIST_SCORING_VISIBILITY_THRESHOLD,
            "shoulder_scoring_visibility_threshold": thresholds.SHOULDER_SCORING_VISIBILITY_THRESHOLD,
            "wrist_memory_max_missing_frames": thresholds.WRIST_MEMORY_MAX_MISSING_FRAMES,
            "num_poses": POSE_NUM_POSES,
            "min_pose_detection_confidence": POSE_MIN_DETECTION_CONFIDENCE,
            "min_pose_presence_confidence": POSE_MIN_PRESENCE_CONFIDENCE,
            "min_tracking_confidence": POSE_MIN_TRACKING_CONFIDENCE,
            "output_segmentation_masks": POSE_OUTPUT_SEGMENTATION_MASKS,
            # TODO: If MediaPipe options become CLI/configurable later, collect them from that single source.
        },
        "plotter_and_session": {
            "plotter_overlap_threshold": thresholds.PLOTTER_OVERLAP_THRESHOLD,
            "exit_overlap_threshold": thresholds.EXIT_OVERLAP_THRESHOLD,
            "approach_dwell_seconds": thresholds.APPROACH_DWELL_SECONDS,
            "exit_dwell_seconds": thresholds.EXIT_DWELL_SECONDS,
        },
        "candidate_section": {
            "top_n_candidates": thresholds.TOP_N_CANDIDATES,
            "frame_section_score_threshold": thresholds.FRAME_SECTION_SCORE_THRESHOLD,
            "reach_section_score_threshold": thresholds.REACH_SECTION_SCORE_THRESHOLD,
            "candidate_section_top_k": thresholds.CANDIDATE_SECTION_TOP_K,
            "final_section_score_threshold": thresholds.FINAL_SECTION_SCORE_THRESHOLD,
            "candidate_score_gap_threshold": thresholds.CANDIDATE_SCORE_GAP_THRESHOLD,
            "max_candidate_sections": thresholds.MAX_CANDIDATE_SECTIONS,
            "min_continuous_reach_seconds": thresholds.MIN_CONTINUOUS_REACH_SECONDS,
            "min_total_reach_seconds": thresholds.MIN_TOTAL_REACH_SECONDS,
            "min_section_hit_count": thresholds.MIN_SECTION_HIT_COUNT,
            "wrist_inside_section_score": thresholds.WRIST_INSIDE_SECTION_SCORE,
            "wrist_distance_score_weight": thresholds.WRIST_DISTANCE_SCORE_WEIGHT,
            "arm_direction_score_weight": thresholds.ARM_DIRECTION_SCORE_WEIGHT,
            "arm_direction_cosine_threshold": thresholds.ARM_DIRECTION_COSINE_THRESHOLD,
        },
        "vlm": {
            "enabled": True,
            "model_id": VLM_MODEL_ID,
            "max_frames": VLM_MAX_FRAMES,
            "max_new_tokens": VLM_MAX_NEW_TOKENS,
            # TODO: Make VLM enable/disable and model id explicit CLI/config options for evaluation runs.
        },
        "settings": {
            "debug": settings.DEBUG,
            "log_section_score": settings.LOG_SECTION_SCORE,
            "external_api_url": settings.EXTERNAL_API_URL,
            "api_timeout_seconds": settings.API_TIMEOUT_SECONDS,
            "ocr_confidence_threshold": thresholds.OCR_CONFIDENCE_THRESHOLD,
        },
    }

    config_path = run_dir / "run_config.json"
    with config_path.open("w", encoding="utf-8") as file:
        json.dump(config, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return config_path


def _run_label(source: str, video_path: Optional[str]) -> str:
    if source == "video" and video_path:
        return _sanitize_label(Path(video_path).stem)
    return source


def _sanitize_label(label: str) -> str:
    sanitized = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in label)
    return sanitized.strip("_") or "run"
