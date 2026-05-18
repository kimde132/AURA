"""라벨 영역 탐지기.

우선순위:
  1. YOLO 모델 (/app/models/label_detector.pt 존재 시)
  2. OpenCV 흰색 영역 탐지 (fallback)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2
import numpy as np

log = logging.getLogger(__name__)


@dataclass
class LabelRegion:
    bbox: list[int]   # [x1, y1, x2, y2]
    conf: float


def detect_labels(img) -> list[LabelRegion]:
    """라벨 영역 탐지. YOLO 우선, fallback은 OpenCV 흰색 영역."""
    try:
        return _detect_yolo(img)
    except Exception:
        pass
    return _detect_white_regions(img)


def _detect_white_regions(img) -> list[LabelRegion]:
    """흰색 라벨 영역 탐지 (OpenCV fallback)."""
    h, w = img.shape[:2]

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_white = np.array([0, 0, 180])
    upper_white = np.array([180, 30, 255])
    mask = cv2.inRange(hsv, lower_white, upper_white)

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    regions: list[LabelRegion] = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < (h * w * 0.01) or area > (h * w * 0.8):
            continue

        x, y, rw, rh = cv2.boundingRect(cnt)
        if rw < rh:   # 가로가 세로보다 긴 직사각형만 (라벨 형태)
            continue

        regions.append(LabelRegion(bbox=[x, y, x + rw, y + rh], conf=0.7))
        log.debug("라벨 영역 탐지: bbox=[%d,%d,%d,%d]", x, y, x + rw, y + rh)

    log.info("라벨 영역 %d개 탐지 (OpenCV)", len(regions))
    return regions


def _detect_yolo(img) -> list[LabelRegion]:
    """YOLO 모델 탐지 (모델 파일 존재 시)."""
    import os
    from ultralytics import YOLO

    model_path = "/app/models/label_detector.pt"
    if not os.path.exists(model_path):
        raise FileNotFoundError("YOLO 모델 없음")

    model = YOLO(model_path)
    results = model(img, conf=0.5, device="cpu")

    regions: list[LabelRegion] = []
    for r in results[0].boxes:
        x1, y1, x2, y2 = map(int, r.xyxy[0])
        regions.append(LabelRegion(bbox=[x1, y1, x2, y2], conf=float(r.conf[0])))

    log.info("라벨 영역 %d개 탐지 (YOLO)", len(regions))
    return regions
