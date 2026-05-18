"""pyzbar 기반 바코드 탐지기.

primary: 그레이스케일 이미지로 pyzbar 실행
fallback: 원본 컬러 이미지로 재시도
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2
import numpy as np
from pyzbar import pyzbar

log = logging.getLogger(__name__)

_DEFAULT_CONFIDENCE = 0.92


@dataclass
class BarcodeResult:
    barcode: str
    bbox: list[int]   # [x1, y1, x2, y2]
    confidence: float


def detect(image_data: bytes) -> list[BarcodeResult]:
    """이미지 바이트에서 바코드를 탐지하여 결과 목록을 반환한다."""
    img = _decode_image(image_data)
    if img is None:
        log.warning("이미지 디코딩 실패")
        return []

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    decoded = pyzbar.decode(gray)
    if not decoded:
        decoded = pyzbar.decode(img)

    results: list[BarcodeResult] = []
    for item in decoded:
        try:
            barcode_str = item.data.decode("utf-8")
        except UnicodeDecodeError:
            barcode_str = item.data.decode("latin-1")

        x, y, w, h = item.rect
        confidence = _calc_confidence(item.quality)

        results.append(BarcodeResult(
            barcode=barcode_str,
            bbox=[x, y, x + w, y + h],
            confidence=confidence,
        ))
        log.debug("바코드 탐지: %s confidence=%.2f bbox=%s", barcode_str, confidence, [x, y, x + w, y + h])

    return results


def detect_with_enhanced_preprocessing(image_data: bytes) -> list[BarcodeResult]:
    """retry 전용 — CLAHE + 블러 전처리 후 탐지, 실패 시 반전 이미지로 재시도."""
    img = _decode_image(image_data)
    if img is None:
        return []

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)

    decoded = pyzbar.decode(blurred)
    if not decoded:
        # 반전 이미지로 재시도 (흰 배경에 검은 바코드 경우)
        inverted = cv2.bitwise_not(blurred)
        decoded = pyzbar.decode(inverted)

    results: list[BarcodeResult] = []
    for item in decoded:
        try:
            barcode_str = item.data.decode("utf-8")
        except UnicodeDecodeError:
            barcode_str = item.data.decode("latin-1")

        x, y, w, h = item.rect
        results.append(BarcodeResult(
            barcode=barcode_str,
            bbox=[x, y, x + w, y + h],
            confidence=_calc_confidence(item.quality),
        ))

    return results


def _decode_image(image_data: bytes):
    nparr = np.frombuffer(image_data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    return img


def _calc_confidence(quality: int) -> float:
    if quality and quality > 0:
        return min(quality / 100.0, 0.99)
    return _DEFAULT_CONFIDENCE
