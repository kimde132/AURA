from __future__ import annotations

from threading import Lock

from prometheus_client import Counter, Gauge, Histogram, start_http_server


_metrics_server_started = False
_metrics_server_lock = Lock()


ai_fps = Gauge(
    "ai_fps",
    "Current AI processing frames per second.",
)

ai_frame_process_seconds = Histogram(
    "ai_frame_process_seconds",
    "Total AI frame processing latency in seconds.",
)

yolo_inference_seconds = Histogram(
    "yolo_inference_seconds",
    "YOLO person detection inference latency in seconds.",
)

pose_inference_seconds = Histogram(
    "pose_inference_seconds",
    "MediaPipe Pose inference latency in seconds.",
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

top_section_score = Gauge(
    "top_section_score",
    "Highest candidate section score for the current or last completed session.",
)

candidate_score_gap = Gauge(
    "candidate_score_gap",
    "Score gap between the top two candidate sections at session completion.",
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
    "ai_fps",
    "ai_frame_process_seconds",
    "ai_pipeline_error_total",
    "candidate_score_gap",
    "candidate_section_count",
    "person_detected_total",
    "person_not_detected_total",
    "pose_inference_seconds",
    "start_metrics_server",
    "top_section_score",
    "vlm_error_total",
    "vlm_queue_size",
    "vlm_request_seconds",
    "vlm_success_total",
    "yolo_inference_seconds",
]
