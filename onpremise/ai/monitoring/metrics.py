from __future__ import annotations

from threading import Lock

from prometheus_client import Counter, Gauge, Histogram, start_http_server


_metrics_server_started = False
_metrics_server_lock = Lock()

# Runtime metrics.
ai_frame_process_seconds = Histogram(
    "ai_frame_process_seconds",
    "Total AI frame processing latency in seconds.",
)

processed_frames_total = Counter(
    "processed_frames_total",
    "Total number of frames successfully processed by AIPipeline.process_frame().",
)

yolo_inference_seconds = Histogram(
    "yolo_inference_seconds",
    "YOLO person detection inference latency in seconds.",
)

yolo_inference_total = Counter(
    "yolo_inference_total",
    "Total number of actual YOLO inference executions. Skipped frames are not counted.",
)

yolo_idle_inference_total = Counter(
    "yolo_idle_inference_total",
    "Total number of actual YOLO inference executions while no person is present at the plotter.",
)

yolo_active_inference_total = Counter(
    "yolo_active_inference_total",
    "Total number of actual YOLO inference executions while a person is present at the plotter.",
)

pose_inference_seconds = Histogram(
    "pose_inference_seconds",
    "MediaPipe Pose inference latency in seconds.",
)

pose_inference_total = Counter(
    "pose_inference_total",
    "Total number of actual MediaPipe Pose inference executions. Skipped frames are not counted.",
)

pose_active_inference_total = Counter(
    "pose_active_inference_total",
    "Total number of actual MediaPipe Pose inference executions while pose_active is enabled.",
)

plotter_person_present = Gauge(
    "plotter_person_present",
    "Whether a person is currently judged to be inside the plotter. 1 means present, 0 means absent.",
)

yolo_idle_mode = Gauge(
    "yolo_idle_mode",
    "Whether YOLO is currently in idle mode. 1 means plotter outside target mode, 0 means inactive.",
)

yolo_active_mode = Gauge(
    "yolo_active_mode",
    "Whether YOLO is currently in active mode. 1 means plotter inside target mode, 0 means inactive.",
)

pose_active = Gauge(
    "pose_active",
    "Whether MediaPipe Pose is currently an active inference target. 1 means enabled, 0 means disabled.",
)

target_yolo_fps = Gauge(
    "target_yolo_fps",
    "Current target YOLO inference FPS based on plotter state.",
)

target_pose_fps = Gauge(
    "target_pose_fps",
    "Current target MediaPipe Pose inference FPS. Zero means pose inference is disabled.",
)

person_detected_total = Counter(
    "person_detected_total",
    "Total number of processed frames where a person was detected.",
)

person_not_detected_total = Counter(
    "person_not_detected_total",
    "Total number of processed frames where a person was not detected.",
)

candidate_section_count = Gauge(
    "candidate_section_count",
    "Number of candidate sections selected for the current or last completed session.",
)

candidate_raw_count = Gauge(
    "candidate_raw_count",
    "Number of MediaPipe section candidates before final duration/hit and score filtering.",
)

candidate_filtered_count = Gauge(
    "candidate_filtered_count",
    "Number of MediaPipe section candidates after duration/hit and final score filtering.",
)

pose_candidate_section_count = Gauge(
    "pose_candidate_section_count",
    "Number of MediaPipe pose candidate sections before VLM merge.",
)

vlm_candidate_section_count = Gauge(
    "vlm_candidate_section_count",
    "Number of candidate sections returned by VLM before merge expansion.",
)

final_candidate_section_count = Gauge(
    "final_candidate_section_count",
    "Number of final candidate sections after MediaPipe and VLM merge.",
)

overlap_candidate_section_count = Gauge(
    "overlap_candidate_section_count",
    "Number of candidate sections selected from person/section bbox overlap.",
)

overlap_area_strategy_used = Gauge(
    "overlap_area_strategy_used",
    "Whether VLM selected scan_overlap_area for the latest completed merge. 1 means used.",
)

overlap_area_fallback_used = Gauge(
    "overlap_area_fallback_used",
    "Whether scan_overlap_area fell back because no overlap sections were available. 1 means fallback used.",
)

current_top_section_frame_score = Gauge(
    "current_top_section_frame_score",
    "Highest raw MediaPipe section score for the current frame/update.",
)

# Final metrics.
final_top_section_score = Gauge(
    "final_top_section_score",
    "Highest final MediaPipe candidate section average score at session completion.",
)

candidate_score_gap = Gauge(
    "candidate_score_gap",
    "Score gap between the top two candidate sections at session completion.",
)

candidate_score_gap_cut_applied = Gauge(
    "candidate_score_gap_cut_applied",
    "Whether the MediaPipe candidate score gap cut was applied at session completion. 1 means applied.",
)

vlm_request_seconds = Histogram(
    "vlm_request_seconds",
    "VLM analysis latency in seconds.",
)

vlm_success_total = Counter(
    "vlm_success_total",
    "Total number of successful VLM analyses.",
)

vlm_error_total = Counter(
    "vlm_error_total",
    "Total number of failed VLM analyses.",
)

vlm_queue_size = Gauge(
    "vlm_queue_size",
    "Current number of pending VLM analysis tasks.",
)

pending_vlm_tasks = Gauge(
    "pending_vlm_tasks",
    "Current number of queued or in-progress VLM analysis tasks.",
)

pending_event_count = Gauge(
    "pending_event_count",
    "Current number of events waiting for VLM finalization.",
)

finalized_event_count = Counter(
    "finalized_event_count",
    "Total number of finalized event JSON results saved.",
)

ai_pipeline_error_total = Counter(
    "ai_pipeline_error_total",
    "Total number of AI pipeline errors.",
)


def start_metrics_server(port: int = 9101) -> None:
    global _metrics_server_started

    with _metrics_server_lock:
        if _metrics_server_started:
            return

        start_http_server(port)
        _metrics_server_started = True


__all__ = [
    "ai_frame_process_seconds",
    "ai_pipeline_error_total",
    "candidate_filtered_count",
    "candidate_raw_count",
    "candidate_score_gap",
    "candidate_score_gap_cut_applied",
    "candidate_section_count",
    "current_top_section_frame_score",
    "final_candidate_section_count",
    "final_top_section_score",
    "overlap_area_fallback_used",
    "overlap_area_strategy_used",
    "overlap_candidate_section_count",
    "finalized_event_count",
    "pending_event_count",
    "pending_vlm_tasks",
    "person_detected_total",
    "person_not_detected_total",
    "pose_candidate_section_count",
    "pose_active",
    "pose_active_inference_total",
    "pose_inference_total",
    "pose_inference_seconds",
    "processed_frames_total",
    "plotter_person_present",
    "start_metrics_server",
    "target_pose_fps",
    "target_yolo_fps",
    "vlm_candidate_section_count",
    "vlm_error_total",
    "vlm_queue_size",
    "vlm_request_seconds",
    "vlm_success_total",
    "yolo_active_inference_total",
    "yolo_active_mode",
    "yolo_idle_inference_total",
    "yolo_idle_mode",
    "yolo_inference_total",
    "yolo_inference_seconds",
]

# Grafana PromQL guide:
# - Processing FPS: rate(processed_frames_total[1m])
# - YOLO inference FPS: rate(yolo_inference_total[1m])
# - Pose inference FPS: rate(pose_inference_total[1m])
# - YOLO idle active-time FPS:
#   rate(yolo_idle_inference_total[1m]) / clamp_min(avg_over_time(yolo_idle_mode[1m]), 0.001)
# - YOLO active active-time FPS:
#   rate(yolo_active_inference_total[1m]) / clamp_min(avg_over_time(yolo_active_mode[1m]), 0.001)
# - Pose active-time FPS:
#   rate(pose_active_inference_total[1m]) / clamp_min(avg_over_time(pose_active[1m]), 0.001)
# - YOLO avg latency: rate(yolo_inference_seconds_sum[1m]) / rate(yolo_inference_seconds_count[1m])
# - Pose avg latency: rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])
# - Target YOLO FPS: target_yolo_fps
# - Target Pose FPS: target_pose_fps
