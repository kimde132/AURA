from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch

from config.thresholds import YOLO_CONFIDENCE_THRESHOLD
from models.schemas import BBox, Detection
from utils.logger import get_logger


COCO_PERSON_CLASS_ID = 0
YOLOX_MODEL_NAME = "yolox-s"
YOLOX_CHECKPOINT_NAME = "yolox_s.pth"
YOLOX_NMS_THRESHOLD = 0.45

# Previous Ultralytics model path kept intentionally for easy rollback.
# To switch back later, restore the old YOLO-based implementation and use this file.
YOLO26N_MODEL_PATH = Path(__file__).resolve().parents[1] / "yolo26n.pt"
logger = get_logger(__name__)


class PersonDetector:
    def __init__(self) -> None:
        self.project_root = Path(__file__).resolve().parents[1]
        self.checkpoint_path = self._resolve_checkpoint_path()
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info("YOLOX CUDA available: %s", torch.cuda.is_available())
        logger.info("YOLOX device: %s", self.device)
        if torch.cuda.is_available():
            logger.info("YOLOX GPU: %s", torch.cuda.get_device_name(0))
        self.exp, self.model, self.preprocessor, self.postprocess = self._load_model()
        self.input_size: tuple[int, int] = tuple(self.exp.test_size)

    def _resolve_checkpoint_path(self) -> Path:
        candidates = [
            self.project_root / "weights" / YOLOX_CHECKPOINT_NAME,
            self.project_root / YOLOX_CHECKPOINT_NAME,
        ]

        for path in candidates:
            if path.exists():
                return path

        searched_paths = "\n".join(f"- {path}" for path in candidates)
        raise FileNotFoundError(
            "YOLOX-s 모델 파일을 찾을 수 없습니다.\n"
            f"필요한 파일명: {YOLOX_CHECKPOINT_NAME}\n"
            "아래 위치 중 하나에 파일을 넣어주세요.\n"
            f"{searched_paths}\n"
            "권장 위치: AI/weights/yolox_s.pth"
        )

    def _load_yolox_dependencies(self) -> tuple[Any, Any, Any]:
        try:
            from yolox.data.data_augment import ValTransform
            from yolox.exp import get_exp
            from yolox.utils import postprocess
        except ImportError as error:
            raise ImportError(
                "YOLOX 실행에 필요한 패키지를 찾을 수 없습니다.\n"
                "AI 폴더에서 아래 명령으로 의존성을 설치해주세요.\n"
                "pip install -r requirements.txt"
            ) from error

        return get_exp, ValTransform, postprocess

    def _load_model(self) -> tuple[Any, torch.nn.Module, Any, Any]:
        get_exp, ValTransform, postprocess = self._load_yolox_dependencies()
        exp = get_exp(exp_name=YOLOX_MODEL_NAME)
        model = exp.get_model()

        checkpoint = torch.load(self.checkpoint_path, map_location=self.device, weights_only=True)
        state_dict = checkpoint.get("model", checkpoint)
        model.load_state_dict(state_dict)
        model.to(self.device)
        model.eval()

        return exp, model, ValTransform(legacy=False), postprocess

    def _preprocess(self, frame: np.ndarray) -> tuple[torch.Tensor, float]:
        image, _ = self.preprocessor(frame, None, self.input_size)
        ratio = min(self.input_size[0] / frame.shape[0], self.input_size[1] / frame.shape[1])
        image = torch.from_numpy(image).unsqueeze(0).float().to(self.device)
        return image, ratio

    def _infer(self, image: torch.Tensor) -> torch.Tensor | None:
        with torch.no_grad():
            outputs = self.model(image)
            outputs = self.postprocess(
                outputs,
                num_classes=self.exp.num_classes,
                conf_thre=YOLO_CONFIDENCE_THRESHOLD,
                nms_thre=YOLOX_NMS_THRESHOLD,
                class_agnostic=True,
            )

        return outputs[0]

    def _to_detection(self, output: torch.Tensor, ratio: float, frame_shape: tuple[int, ...]) -> Detection | None:
        class_id = int(output[6].item())
        if class_id != COCO_PERSON_CLASS_ID:
            return None

        object_confidence = float(output[4].item())
        class_confidence = float(output[5].item())
        confidence = object_confidence * class_confidence
        if confidence < YOLO_CONFIDENCE_THRESHOLD:
            return None

        height, width = frame_shape[:2]
        x1, y1, x2, y2 = (output[:4] / ratio).tolist()
        x1 = min(max(0, int(round(x1))), width - 1)
        y1 = min(max(0, int(round(y1))), height - 1)
        x2 = min(max(0, int(round(x2))), width - 1)
        y2 = min(max(0, int(round(y2))), height - 1)

        box_width = max(0, x2 - x1)
        box_height = max(0, y2 - y1)
        if box_width == 0 or box_height == 0:
            return None

        return Detection(
            class_name="person",
            bbox=BBox(x=x1, y=y1, width=box_width, height=box_height),
            confidence=confidence,
        )

    def _postprocess(self, outputs: torch.Tensor | None, ratio: float, frame_shape: tuple[int, ...]) -> list[Detection]:
        if outputs is None:
            return []

        detections: list[Detection] = []
        for output in outputs.cpu():
            detection = self._to_detection(output, ratio, frame_shape)
            if detection is not None:
                detections.append(detection)

        return detections

    def detect(self, frame) -> list[Detection]:
        if not isinstance(frame, np.ndarray) or frame.size == 0:
            return []

        image, ratio = self._preprocess(frame)
        outputs = self._infer(image)
        return self._postprocess(outputs, ratio, frame.shape)
