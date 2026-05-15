import argparse
import time
from pathlib import Path

import cv2

from api.settings_sync import sync as settings_sync, watch_calibration
from input_source import VideoCaptureSource, VideoCaptureSourceError
from monitoring.metrics import ai_pipeline_error_total, start_metrics_server
from monitoring.resource_metrics import start_resource_metrics_collector
from pipeline.pipeline import AIPipeline
from prediction_logger import PredictionLogger
from run_config import create_run_dir, write_run_config
from utils.logger import log


CAMERA_INDEX = 0
METRICS_PORT = 9101


def parse_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes", "y", "on"}:
        return True
    if normalized in {"false", "0", "no", "n", "off"}:
        return False
    raise argparse.ArgumentTypeError("expected one of: true, false, 1, 0, yes, no")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the AI monitoring pipeline.")
    parser.add_argument(
        "--source",
        choices=("camera", "video"),
        default="camera",
        help="Input source to use. Defaults to camera.",
    )
    parser.add_argument(
        "--video-path",
        help="Path to a video file. Required when --source video is used.",
    )
    parser.add_argument(
        "--video-mode",
        choices=("all-frames", "realtime-skip"),
        default="all-frames",
        help="Video processing mode. all-frames processes every frame; realtime-skip skips late frames.",
    )
    parser.add_argument(
        "--camera-index",
        type=int,
        default=CAMERA_INDEX,
        help="OpenCV camera index to use when --source camera is selected.",
    )
    parser.add_argument(
        "--realtime-playback",
        type=parse_bool,
        default=False,
        help="For video input, delay frames using the original video FPS. Example: --realtime-playback true",
    )
    parser.add_argument(
        "--fps-limit",
        type=float,
        default=None,
        help="Optional max processing FPS. Defaults to no explicit limit.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    start_metrics_server(port=METRICS_PORT)
    start_resource_metrics_collector(interval_seconds=2)

    settings_sync()
    watch_calibration()

    log("AI monitoring pipeline started. Press q to quit.")

    input_source = VideoCaptureSource(
        args.source,
        camera_index=args.camera_index,
        video_path=args.video_path,
        realtime_playback=args.realtime_playback,
    )
    pipeline = None
    prediction_logger = None
    processed_frames = 0
    skipped_frames_total = 0
    video_start_wall_time = None

    try:
        run_started_at = time.perf_counter()
        try:
            input_source.open()
        except VideoCaptureSourceError as exc:
            log(f"Input source error: {exc}")
            return

        if args.source == "video":
            log(f"Using video input: {args.video_path}")
            log(f"Input properties: width={input_source.width}, height={input_source.height}, fps={input_source.fps:.2f}")
            log(f"Video mode: {args.video_mode}")
            if args.realtime_playback:
                if input_source.fps > 0:
                    log(f"Realtime playback enabled at source FPS: {input_source.fps:.2f}")
                else:
                    log("Realtime playback requested, but source FPS could not be read. Continuing without delay.")
        else:
            log(f"Using camera input: index {args.camera_index}")
            log(f"Input properties: width={input_source.width}, height={input_source.height}, fps={input_source.fps:.2f}")

        source_video_path, video_name = input_identity(args.source, args.video_path)
        base_dir = str(Path(__file__).resolve().parent)
        run_dir = create_run_dir(base_dir, args.source, args.video_path)
        config_path = write_run_config(
            run_dir,
            args=args,
            input_fps=input_source.fps,
            fps_limit=args.fps_limit,
            recorder_fps=AIPipeline.DEFAULT_RECORDER_FPS,
        )
        log(f"Run directory created: {run_dir}")
        log(f"Run config saved: {config_path}")
        prediction_logger = PredictionLogger(run_dir)
        log(f"Prediction log saved: {prediction_logger.path}")

        pipeline = AIPipeline(
            run_dir=str(run_dir),
            video_name=video_name,
            source_video_path=source_video_path,
        )
        frame_idx = 0
        if args.source == "video" and args.video_mode == "realtime-skip":
            if input_source.fps <= 0:
                log("Input source error: realtime-skip requires a readable video FPS.")
                return
            video_start_wall_time = time.time()

        while True:
            frame_started_at = time.perf_counter()
            skipped_this_frame = 0
            skipped_from_frame = None
            skipped_to_frame = None

            if args.source == "video" and args.video_mode == "realtime-skip":
                expected_frame_idx = int((time.time() - video_start_wall_time) * input_source.fps)
                if input_source.total_frames > 0 and expected_frame_idx >= input_source.total_frames:
                    log("Video input ended by realtime clock. Exiting AI monitoring pipeline.")
                    break

                next_frame_idx = input_source.current_frame_idx() + 1
                if expected_frame_idx > next_frame_idx:
                    skipped_from_frame = next_frame_idx
                    skipped_to_frame = expected_frame_idx
                    skipped_this_frame = expected_frame_idx - next_frame_idx
                    skipped_frames_total += skipped_this_frame
                    input_source.seek_frame(expected_frame_idx)

            ret, frame = input_source.read()
            if not ret:
                if args.source == "video":
                    log("Video input ended. Exiting AI monitoring pipeline.")
                else:
                    log("Failed to read a camera frame. Exiting AI monitoring pipeline.")
                break

            try:
                result = pipeline.process_frame(frame)
            except Exception:
                ai_pipeline_error_total.inc()
                raise

            processing_time_ms = (time.perf_counter() - frame_started_at) * 1000.0
            processed_frame_idx = input_source.current_frame_idx() if args.source == "video" else frame_idx
            wall_elapsed_sec = time.perf_counter() - run_started_at
            timestamp_sec = input_source.timestamp_sec(
                frame_idx=processed_frame_idx,
                elapsed_sec=wall_elapsed_sec,
            )
            prediction_logger.write_frame(
                frame_idx=processed_frame_idx,
                timestamp_sec=timestamp_sec,
                wall_elapsed_sec=wall_elapsed_sec,
                video_mode=args.video_mode if args.source == "video" else "camera",
                result=result,
                processing_time_ms=processing_time_ms,
                skipped_frames=skipped_this_frame,
                skipped_from_frame=skipped_from_frame,
                skipped_to_frame=skipped_to_frame,
            )
            processed_frames += 1
            frame_idx += 1

            cv2.imshow("YOLO + MediaPipe Pose", result["frame"])
            if args.source == "video" and args.video_mode == "realtime-skip":
                wait_for_video_clock(processed_frame_idx, video_start_wall_time, input_source.fps)
            elif args.source != "video" or args.realtime_playback:
                input_source.wait_for_realtime_playback(frame_started_at)
            wait_for_fps_limit(args.fps_limit, frame_started_at)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                log("Quit requested by keyboard input. Exiting AI monitoring pipeline.")
                break
        if args.source == "video":
            print_video_summary(
                video_path=args.video_path,
                video_fps=input_source.fps,
                total_video_frames=input_source.total_frames,
                processed_frames=processed_frames,
                skipped_frames=skipped_frames_total,
                wall_elapsed_sec=time.perf_counter() - run_started_at,
                video_duration_sec=input_source.duration_sec(),
            )
    finally:
        if pipeline is not None:
            if args.source == "video":
                pipeline.wait_for_pending_vlm_tasks(timeout=300)
            pipeline.close()
        if prediction_logger is not None:
            prediction_logger.close()
        input_source.release()
        cv2.destroyAllWindows()


def wait_for_fps_limit(fps_limit: float | None, frame_started_at: float) -> None:
    if fps_limit is None or fps_limit <= 0:
        return

    frame_interval = 1.0 / fps_limit
    elapsed = time.perf_counter() - frame_started_at
    remaining = frame_interval - elapsed
    if remaining > 0:
        time.sleep(remaining)


def input_identity(source: str, video_path: str | None) -> tuple[str, str]:
    if source == "video" and video_path:
        return video_path, Path(video_path).name
    return "camera", "camera"


def wait_for_video_clock(frame_idx: int, video_start_wall_time: float, video_fps: float) -> None:
    if video_fps <= 0:
        return

    target_wall_elapsed = (frame_idx + 1) / video_fps
    current_wall_elapsed = time.time() - video_start_wall_time
    remaining = target_wall_elapsed - current_wall_elapsed
    if remaining > 0:
        time.sleep(remaining)


def print_video_summary(
    *,
    video_path: str,
    video_fps: float,
    total_video_frames: int,
    processed_frames: int,
    skipped_frames: int,
    wall_elapsed_sec: float,
    video_duration_sec: float,
) -> None:
    average_processing_fps = processed_frames / wall_elapsed_sec if wall_elapsed_sec > 0 else 0.0
    log("Video test summary")
    log(f"  video_path: {video_path}")
    log(f"  video_fps: {video_fps:.3f}")
    log(f"  total_video_frames: {total_video_frames}")
    log(f"  processed_frames: {processed_frames}")
    log(f"  skipped_frames: {skipped_frames}")
    log(f"  wall_elapsed_sec: {wall_elapsed_sec:.3f}")
    log(f"  video_duration_sec: {video_duration_sec:.3f}")
    log(f"  average_processing_fps: {average_processing_fps:.3f}")


if __name__ == "__main__":
    main()
