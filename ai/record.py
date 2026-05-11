import argparse
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2


DEFAULT_OUTPUT_DIR = "test_videos"
DEFAULT_CODEC = "mp4v"
WINDOW_NAME = "AI Test Video Recorder"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Record webcam video for AI monitoring evaluation.")
    parser.add_argument("--camera-index", type=int, default=0, help="OpenCV camera index to record from.")
    parser.add_argument("--output", help="Output video path. Example: test_videos/normal.mp4")
    parser.add_argument("--scenario-name", help="Scenario name used to auto-generate output path.")
    parser.add_argument("--duration", type=float, required=True, help="Recording duration in seconds.")
    parser.add_argument("--fps", type=float, default=30.0, help="Target saved video FPS.")
    parser.add_argument("--width", type=int, default=1280, help="Requested capture width.")
    parser.add_argument("--height", type=int, default=720, help="Requested capture height.")
    parser.add_argument("--countdown", type=float, default=0.0, help="Countdown seconds before recording starts.")
    parser.add_argument("--codec", default=DEFAULT_CODEC, help="VideoWriter fourcc codec. Defaults to mp4v.")
    parser.add_argument(
        "--backend",
        choices=("auto", "any", "dshow", "msmf"),
        default="auto",
        help="OpenCV camera backend. On Windows, auto uses DirectShow to avoid MSMF camera crashes.",
    )
    parser.add_argument(
        "--no-preview",
        action="store_true",
        help="Disable preview window. Useful when cv2.imshow causes a native OpenCV crash.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        output_path = resolve_output_path(args.output, args.scenario_name)
        validate_args(args, output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
    except ValueError as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        return 1

    backend = resolve_backend(args.backend)
    print(f"[INFO] Opening camera: index={args.camera_index}, backend={backend_name(backend)}")
    cap = cv2.VideoCapture(args.camera_index, backend)
    if not cap.isOpened():
        print(
            f"[ERROR] 카메라를 열 수 없음: camera_index={args.camera_index}, backend={backend_name(backend)}",
            file=sys.stderr,
        )
        return 1

    writer = None
    metadata = {}
    try:
        configure_capture(cap, args.width, args.height, args.fps)

        ret, first_frame = cap.read()
        if not ret or first_frame is None:
            print("[ERROR] 첫 프레임을 읽을 수 없음", file=sys.stderr)
            return 1

        actual_height, actual_width = first_frame.shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*args.codec)
        writer = cv2.VideoWriter(str(output_path), fourcc, args.fps, (actual_width, actual_height))
        if not writer.isOpened():
            print(f"[ERROR] VideoWriter 생성 실패: output={output_path}, codec={args.codec}", file=sys.stderr)
            return 1

        print("[INFO] Recording configuration")
        print(f"  camera_index: {args.camera_index}")
        print(f"  requested_size: {args.width}x{args.height}")
        print(f"  actual_size: {actual_width}x{actual_height}")
        print(f"  target_fps: {args.fps}")
        print(f"  output: {output_path}")
        print("  press q in the preview window to stop early")

        if args.countdown > 0 and not args.no_preview:
            show_countdown(cap, args.countdown)

        metadata = record_video(
            cap=cap,
            writer=writer,
            first_frame=first_frame,
            output_path=output_path,
            camera_index=args.camera_index,
            target_duration=args.duration,
            target_fps=args.fps,
            width=actual_width,
            height=actual_height,
            preview_enabled=not args.no_preview,
        )
    finally:
        if writer is not None:
            writer.release()
        cap.release()
        cv2.destroyAllWindows()

    if not metadata:
        return 1

    metadata_path = output_path.with_suffix(".json")
    write_metadata(metadata_path, metadata)
    print(f"[INFO] Metadata saved: {metadata_path}")

    if not verify_recording(output_path):
        return 1

    return 0


def resolve_output_path(output: str | None, scenario_name: str | None) -> Path:
    if output:
        return Path(output)

    if scenario_name:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = sanitize_name(scenario_name)
        return Path(DEFAULT_OUTPUT_DIR) / f"{safe_name}_{timestamp}.mp4"

    raise ValueError("--output 또는 --scenario-name 중 하나는 필요합니다.")


def validate_args(args: argparse.Namespace, output_path: Path) -> None:
    if args.duration <= 0:
        raise ValueError("--duration은 0보다 커야 합니다.")
    if args.fps <= 0:
        raise ValueError("--fps는 0보다 커야 합니다.")
    if args.width <= 0 or args.height <= 0:
        raise ValueError("--width와 --height는 0보다 커야 합니다.")
    if args.countdown < 0:
        raise ValueError("--countdown은 0 이상이어야 합니다.")
    if output_path.suffix.lower() != ".mp4":
        raise ValueError("output 파일 확장자는 .mp4를 권장하며, 현재 스크립트는 .mp4만 허용합니다.")


def configure_capture(cap: cv2.VideoCapture, width: int, height: int, fps: float) -> None:
    # main.py와 같은 OpenCV VideoCapture 기반 입력을 사용하되, 평가 영상 촬영용 해상도/FPS를 명시적으로 요청합니다.
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, fps)


def resolve_backend(backend: str) -> int:
    if backend == "any":
        return cv2.CAP_ANY
    if backend == "dshow":
        return cv2.CAP_DSHOW
    if backend == "msmf":
        return cv2.CAP_MSMF
    if platform.system().lower() == "windows":
        return cv2.CAP_DSHOW
    return cv2.CAP_ANY


def backend_name(backend: int) -> str:
    names = {
        cv2.CAP_ANY: "CAP_ANY",
        cv2.CAP_DSHOW: "CAP_DSHOW",
        cv2.CAP_MSMF: "CAP_MSMF",
    }
    return names.get(backend, str(backend))


def show_countdown(cap: cv2.VideoCapture, countdown_seconds: float) -> None:
    end_time = time.perf_counter() + countdown_seconds
    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("[WARN] 카운트다운 중 프레임을 읽지 못했습니다. 녹화를 계속 진행합니다.")
            return

        remaining = end_time - time.perf_counter()
        if remaining <= 0:
            return

        text = f"Recording starts in {remaining:.1f}s"
        draw_center_text(frame, text)
        cv2.imshow(WINDOW_NAME, frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("[INFO] Countdown skipped by q key.")
            return


def record_video(
    *,
    cap: cv2.VideoCapture,
    writer: cv2.VideoWriter,
    first_frame,
    output_path: Path,
    camera_index: int,
    target_duration: float,
    target_fps: float,
    width: int,
    height: int,
    preview_enabled: bool,
) -> dict:
    started_at_dt = datetime.now().astimezone()
    started_at = time.perf_counter()
    last_fps_at = started_at
    fps_window_frames = 0
    measured_fps = 0.0
    frame_count = 0
    early_stopped = False
    frame = first_frame
    frame_interval = 1.0 / target_fps

    try:
        while True:
            frame_started_at = time.perf_counter()
            now = frame_started_at
            elapsed = now - started_at
            if elapsed >= target_duration:
                break

            if frame is None:
                ret, frame = cap.read()
                if not ret or frame is None:
                    print("[WARN] 녹화 중 프레임을 읽지 못해 종료합니다.")
                    break

            writer.write(frame)
            frame_count += 1
            fps_window_frames += 1

            now = time.perf_counter()
            fps_elapsed = now - last_fps_at
            if fps_elapsed >= 1.0:
                measured_fps = fps_window_frames / fps_elapsed
                fps_window_frames = 0
                last_fps_at = now

            if preview_enabled:
                preview = frame.copy()
                draw_overlay(
                    preview,
                    output_path=output_path,
                    elapsed=elapsed,
                    remaining=max(0.0, target_duration - elapsed),
                    frame_count=frame_count,
                    target_fps=target_fps,
                    measured_fps=measured_fps,
                )
                cv2.imshow(WINDOW_NAME, preview)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    early_stopped = True
                    print("[INFO] q 입력으로 녹화를 조기 종료합니다.")
                    break

            sleep_remaining = frame_interval - (time.perf_counter() - frame_started_at)
            if sleep_remaining > 0:
                time.sleep(sleep_remaining)

            ret, frame = cap.read()
            if not ret:
                print("[WARN] 녹화 중 다음 프레임을 읽지 못해 종료합니다.")
                frame = None
    except KeyboardInterrupt:
        early_stopped = True
        print("[INFO] Ctrl+C 입력으로 녹화를 조기 종료합니다.")

    ended_at_dt = datetime.now().astimezone()
    actual_duration = time.perf_counter() - started_at
    actual_fps = frame_count / actual_duration if actual_duration > 0 else 0.0

    return {
        "started_at": started_at_dt.isoformat(timespec="seconds"),
        "ended_at": ended_at_dt.isoformat(timespec="seconds"),
        "requested_duration_sec": target_duration,
        "actual_duration_sec": round(actual_duration, 3),
        "target_fps": target_fps,
        "measured_capture_fps": round(actual_fps, 3),
        "width": width,
        "height": height,
        "camera_index": camera_index,
        "output_path": str(output_path),
        "frame_count": frame_count,
        "early_stopped": early_stopped,
    }


def draw_overlay(
    frame,
    *,
    output_path: Path,
    elapsed: float,
    remaining: float,
    frame_count: int,
    target_fps: float,
    measured_fps: float,
) -> None:
    lines = [
        "REC",
        f"elapsed: {elapsed:.1f}s",
        f"remaining: {remaining:.1f}s",
        f"frames: {frame_count}",
        f"fps target/actual: {target_fps:.1f}/{measured_fps:.1f}",
        f"output: {output_path}",
    ]
    x, y = 20, 35
    for index, line in enumerate(lines):
        color = (0, 0, 255) if index == 0 else (255, 255, 255)
        cv2.putText(frame, line, (x, y + index * 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)
        cv2.putText(frame, line, (x, y + index * 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)


def draw_center_text(frame, text: str) -> None:
    height, width = frame.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 1.2
    thickness = 3
    text_size, _ = cv2.getTextSize(text, font, scale, thickness)
    x = max(20, (width - text_size[0]) // 2)
    y = max(60, height // 2)
    cv2.putText(frame, text, (x, y), font, scale, (0, 0, 0), thickness + 3)
    cv2.putText(frame, text, (x, y), font, scale, (255, 255, 255), thickness)


def verify_recording(output_path: Path) -> bool:
    cap = cv2.VideoCapture(str(output_path))
    if not cap.isOpened():
        print(f"[ERROR] 저장된 영상을 OpenCV VideoCapture로 열 수 없음: {output_path}", file=sys.stderr)
        return False

    try:
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        duration = frame_count / fps if fps > 0 else 0.0
    finally:
        cap.release()

    print("[INFO] Saved video verification")
    print(f"  path: {output_path}")
    print(f"  total_frames: {frame_count}")
    print(f"  fps: {fps:.3f}")
    print(f"  duration_sec: {duration:.3f}")
    return frame_count > 0 and fps > 0


def write_metadata(path: Path, metadata: dict) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
        file.write("\n")


def sanitize_name(value: str) -> str:
    sanitized = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in value)
    return sanitized.strip("_") or "scenario"


if __name__ == "__main__":
    raise SystemExit(main())
