from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

from config.settings import POSE_LANDMARKER_MODEL_PATH
from config.thresholds import POSE_VISIBILITY_THRESHOLD


LANDMARK_INDEXES = {
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_elbow": 13,
    "right_elbow": 14,
    "left_wrist": 15,
    "right_wrist": 16,
}

ARM_CONNECTIONS = [
    ("left_shoulder", "left_elbow"),
    ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"),
    ("right_elbow", "right_wrist"),
]

POSE_NUM_POSES = 1
POSE_MIN_DETECTION_CONFIDENCE = 0.5
POSE_MIN_PRESENCE_CONFIDENCE = 0.5
POSE_MIN_TRACKING_CONFIDENCE = 0.5
POSE_OUTPUT_SEGMENTATION_MASKS = False


class PoseEstimator:
    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parents[1]
        self.model_path = self._resolve_model_path()
        self.timestamp_ms = 0
        self.landmarker = self._create_landmarker()

    def _resolve_model_path(self) -> Path:
        configured_path = Path(POSE_LANDMARKER_MODEL_PATH)
        if configured_path.is_absolute():
            candidates = [configured_path]
        else:
            candidates = [
                self.project_root / configured_path,
                self.project_root / "weights" / "pose_landmarker_full.task",
                self.project_root / "pose_landmarker_full.task",
            ]

        for path in candidates:
            if path.exists():
                return path

        searched_paths = "\n".join(f"- {path}" for path in candidates)
        raise FileNotFoundError(
            "MediaPipe Pose Landmarker Full 모델 파일을 찾을 수 없습니다.\n"
            "필요한 파일명: pose_landmarker_full.task\n"
            "아래 위치 중 하나에 파일을 넣어주세요.\n"
            f"{searched_paths}\n"
            "권장 위치: AI/weights/pose_landmarker_full.task"
        )

    def _create_landmarker(self) -> vision.PoseLandmarker:
        # [FIX] 한글 경로(특화) 문제로 인한 MediaPipe 로딩 오류 해결을 위해 메모리 버퍼 사용
        with open(self.model_path, "rb") as f:
            model_data = f.read()

        options = vision.PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_buffer=model_data),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=POSE_NUM_POSES,
            min_pose_detection_confidence=POSE_MIN_DETECTION_CONFIDENCE,
            min_pose_presence_confidence=POSE_MIN_PRESENCE_CONFIDENCE,
            min_tracking_confidence=POSE_MIN_TRACKING_CONFIDENCE,
            output_segmentation_masks=POSE_OUTPUT_SEGMENTATION_MASKS,
        )
        return vision.PoseLandmarker.create_from_options(options)

    @staticmethod
    def _clamp(value: int, minimum: int, maximum: int) -> int:
        return min(max(value, minimum), maximum)

    @staticmethod
    def _landmark_visibility(landmark: Any) -> float:
        visibility = getattr(landmark, "visibility", None)
        if visibility is None:
            visibility = getattr(landmark, "presence", 0.0)
        return float(visibility or 0.0)

    def _landmark_to_point(self, landmark: Any, width: int, height: int) -> dict[str, float | int]:
        x = self._clamp(int(round(landmark.x * width)), 0, width - 1)
        y = self._clamp(int(round(landmark.y * height)), 0, height - 1)
        return {
            "x": x,
            "y": y,
            "visibility": self._landmark_visibility(landmark),
        }

    def _extract_keypoints(self, landmarks: list[Any], width: int, height: int) -> dict[str, dict[str, float | int]]:
        return {
            name: self._landmark_to_point(landmarks[index], width, height)
            for name, index in LANDMARK_INDEXES.items()
        }

    def draw_pose(self, frame: np.ndarray, pose_result: dict) -> dict:
        if not pose_result.get("pose_detected"):
            return {
                "draw_pose_available": False,
                "draw_landmark_count": 0,
                "draw_visible_landmark_count": 0,
            }

        keypoints = {
            name: pose_result[name]
            for name in LANDMARK_INDEXES
            if isinstance(pose_result.get(name), dict)
        }
        visible_count = self._draw_pose_keypoints(frame, keypoints)
        return {
            "draw_pose_available": bool(keypoints),
            "draw_landmark_count": len(keypoints),
            "draw_visible_landmark_count": visible_count,
        }

    def _draw_pose_keypoints(self, frame: np.ndarray, keypoints: dict[str, dict[str, float | int]]) -> int:
        visible_points = {
            name: point
            for name, point in keypoints.items()
            if float(point["visibility"]) >= POSE_VISIBILITY_THRESHOLD
        }

        for start_name, end_name in ARM_CONNECTIONS:
            if start_name not in visible_points or end_name not in visible_points:
                continue

            start = visible_points[start_name]
            end = visible_points[end_name]
            cv2.line(
                frame,
                (int(start["x"]), int(start["y"])),
                (int(end["x"]), int(end["y"])),
                (255, 255, 0),
                3,
            )

        for point in visible_points.values():
            cv2.circle(
                frame,
                (int(point["x"]), int(point["y"])),
                5,
                (0, 255, 255),
                -1,
            )
        return len(visible_points)

    def estimate(self, frame) -> dict:
        if not isinstance(frame, np.ndarray) or frame.size == 0:
            return {"pose_detected": False, "motion_detected": False}

        height, width, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        self.timestamp_ms += 33
        result = self.landmarker.detect_for_video(mp_image, self.timestamp_ms)

        if not result.pose_landmarks:
            return {"pose_detected": False, "motion_detected": False}

        landmarks = result.pose_landmarks[0]
        keypoints = self._extract_keypoints(landmarks, width, height)

        return {
            "pose_detected": True,
            "motion_detected": True,
            **keypoints,
        }

    def close(self) -> None:
        self.landmarker.close()
