"""OpenCV contour 기반 바코드 영역 탐지 (fallback).

pyzbar가 탐지에 실패했을 때 호출된다.
바코드 스트라이프 패턴을 모폴로지 연산으로 결합 후 직사각 영역 반환.
barcode 값은 반환하지 못하며 confidence는 0.35 고정.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2
import numpy as np

log = logging.getLogger(__name__)

_FALLBACK_CONFIDENCE = 0.35
_MIN_AREA = 500
_MORPH_KERNEL_W = 21
_MORPH_KERNEL_H = 7


@dataclass
class RegionResult:
    bbox: list[int]   # [x1, y1, x2, y2]
    confidence: float


def detect(image_data: bytes) -> list[RegionResult]:
    """이미지에서 바코드 후보 영역을 탐지한다."""
    nparr = np.frombuffer(image_data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return []

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT, (_MORPH_KERNEL_W, _MORPH_KERNEL_H)
    )
    morphed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(morphed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    results: list[RegionResult] = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        area = w * h
        if area < _MIN_AREA:
            continue
        # 바코드는 가로가 세로보다 길다
        if w <= h:
            continue

        results.append(RegionResult(
            bbox=[x, y, x + w, y + h],
            confidence=_FALLBACK_CONFIDENCE,
        ))
        log.debug("contour 영역 탐지: bbox=%s area=%d", [x, y, x + w, y + h], area)

    return results
