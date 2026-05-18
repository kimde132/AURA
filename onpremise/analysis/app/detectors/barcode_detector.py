"""pyzbar 기반 바코드 탐지기.

탐지 우선순위 (overview/retry 공통):
  1. 전체 이미지 CODE128 직접 탐지 (GS1-128 최우선)
  2. 그레이스케일 + 샤프닝 후 재시도
  3. 2배 리사이즈 후 재시도
  4. 전체 심볼 타입으로 재시도
  5. (retry 전용) CLAHE + 블러 + 반전 재시도
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2
import numpy as np
from pyzbar import pyzbar
from pyzbar.pyzbar import ZBarSymbol

log = logging.getLogger(__name__)

_DEFAULT_CONFIDENCE = 0.92
_SHARPEN_KERNEL = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]])


@dataclass
class BarcodeResult:
    barcode: str
    bbox: list[int]   # [x1, y1, x2, y2]
    confidence: float


def detect(image_data: bytes) -> list[BarcodeResult]:
    """전체 이미지에서 바코드를 탐지한다. GS1-128(CODE128) 우선."""
    img = _decode_image(image_data)
    if img is None:
        log.warning("이미지 디코딩 실패")
        return []

    decoded = _try_decode_cascade(img)
    if not decoded:
        return []

    return _to_results(decoded)


def detect_with_enhanced_preprocessing(image_data: bytes) -> list[BarcodeResult]:
    """retry 전용 — cascade 탐지 후 CLAHE + 블러 + 반전까지 추가 시도."""
    img = _decode_image(image_data)
    if img is None:
        return []

    decoded = _try_decode_cascade(img)

    if not decoded:
        # CLAHE + 블러
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)
        decoded = pyzbar.decode(blurred)

    if not decoded:
        # 반전 (흰 배경에 검은 바코드)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        inverted = cv2.bitwise_not(gray)
        decoded = pyzbar.decode(inverted)

    return _to_results(decoded)


# ── 내부 헬퍼 ─────────────────────────────────────────────────────────────

def _try_decode_cascade(img) -> list:
    """4단계 cascade 탐지. 성공 시 즉시 반환."""
    # 1단계: 전체 이미지 CODE128 직접 탐지
    decoded = pyzbar.decode(img, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (1단계: CODE128 직접)")
        return decoded

    # 2단계: 그레이스케일 + 샤프닝
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    sharpened = cv2.filter2D(gray, -1, _SHARPEN_KERNEL)
    decoded = pyzbar.decode(sharpened, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (2단계: 그레이스케일+샤프닝)")
        return decoded

    # 3단계: 2배 리사이즈
    h, w = gray.shape[:2]
    resized = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    decoded = pyzbar.decode(resized, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (3단계: 2배 리사이즈)")
        return decoded

    # 4단계: 전체 심볼 타입 (QR, EAN 등 포함)
    decoded = pyzbar.decode(img)
    if decoded:
        log.debug("바코드 탐지 성공 (4단계: 전체 심볼)")
        return decoded

    log.debug("바코드 미탐지 (4단계 모두 실패)")
    return []


def _to_results(decoded: list) -> list[BarcodeResult]:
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
        log.info("바코드 탐지: type=%s value=%.40s confidence=%.2f", item.type, barcode_str, confidence)

    return results


def _decode_image(image_data: bytes):
    nparr = np.frombuffer(image_data, np.uint8)
    return cv2.imdecode(nparr, cv2.IMREAD_COLOR)


def _calc_confidence(quality: int) -> float:
    if quality and quality > 0:
        return min(quality / 100.0, 0.99)
    return _DEFAULT_CONFIDENCE
