import time
from pathlib import Path
from typing import Optional, Union

import cv2


class VideoCaptureSourceError(RuntimeError):
    pass


class VideoCaptureSource:
    def __init__(
        self,
        source: str,
        *,
        camera_index: int = 0,
        video_path: Optional[str] = None,
        realtime_playback: bool = False,
    ) -> None:
        self.source = source
        self.camera_index = camera_index
        self.video_path = video_path
        self.realtime_playback = realtime_playback
        self.cap: Optional[cv2.VideoCapture] = None
        self.fps = 0.0
        self.width = 0
        self.height = 0
        self.total_frames = 0
        self.frame_interval = 0.0

    def open(self) -> None:
        capture_target = self._resolve_capture_target()
        self.cap = cv2.VideoCapture(capture_target)

        if not self.cap.isOpened():
            if self.source == "video":
                raise VideoCaptureSourceError(
                    f"Failed to open video file with OpenCV VideoCapture: {self.video_path}"
                )
            raise VideoCaptureSourceError(
                f"Failed to open camera with OpenCV VideoCapture: camera index {self.camera_index}"
            )

        self.fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 0.0)
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if self.source == "video" and self.realtime_playback and self.fps > 0:
            self.frame_interval = 1.0 / self.fps

    def read(self):
        if self.cap is None:
            raise VideoCaptureSourceError("VideoCaptureSource must be opened before reading frames.")
        return self.cap.read()

    def current_frame_idx(self) -> int:
        if self.cap is None:
            return 0
        pos_frames = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES) or 0)
        return max(0, pos_frames - 1)

    def seek_frame(self, frame_idx: int) -> None:
        if self.cap is None:
            raise VideoCaptureSourceError("VideoCaptureSource must be opened before seeking.")
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, frame_idx))

    def timestamp_sec(self, frame_idx: int, elapsed_sec: float) -> float:
        if self.source == "camera":
            return elapsed_sec

        if self.fps > 0:
            return frame_idx / self.fps

        return elapsed_sec

    def duration_sec(self) -> float:
        if self.fps > 0 and self.total_frames > 0:
            return self.total_frames / self.fps
        return 0.0

    def wait_for_realtime_playback(self, frame_started_at: float) -> None:
        if self.frame_interval <= 0:
            return

        elapsed = time.perf_counter() - frame_started_at
        remaining = self.frame_interval - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def release(self) -> None:
        if self.cap is not None:
            self.cap.release()

    def _resolve_capture_target(self) -> Union[int, str]:
        if self.source == "camera":
            return self.camera_index

        if self.source != "video":
            raise VideoCaptureSourceError(f"Unsupported input source: {self.source}")

        if not self.video_path:
            raise VideoCaptureSourceError("--video-path is required when --source video is used.")

        path = Path(self.video_path).expanduser()
        if not path.is_file():
            raise VideoCaptureSourceError(f"Video file does not exist: {path}")

        return str(path)
