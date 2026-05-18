"""pyzbar 기반 바코드 탐지기.

탐지 우선순위 (overview/retry 공통):
  1. 전체 이미지 CODE128 직접 탐지 (GS1-128 최우선)
  2. 그레이스케일 + 샤프닝 후 재시도
  3. CLAHE 적응형 히스토그램 평활화
  4. 적응형 이진화 (ADAPTIVE_THRESH_GAUSSIAN_C)
  5. 기울기 보정 (minAreaRect 각도 감지 후 회전)
  6. 4배 리사이즈
  7. 반전
  8. 전체 심볼 타입으로 재시도
  9. (retry 전용) 추가 CLAHE + 블러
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
    """retry 전용 — cascade 탐지 후 추가 CLAHE + 블러까지 시도."""
    img = _decode_image(image_data)
    if img is None:
        return []

    decoded = _try_decode_cascade(img)

    if not decoded:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)
        decoded = pyzbar.decode(blurred)

    return _to_results(decoded)


# ── 내부 헬퍼 ─────────────────────────────────────────────────────────────

def _try_decode_cascade(img) -> list:
    """8단계 cascade 탐지. 성공 시 즉시 반환."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1단계: 전체 이미지 CODE128 직접 탐지
    decoded = pyzbar.decode(img, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (1단계: CODE128 직접)")
        return decoded

    # 2단계: 그레이스케일 + 샤프닝
    sharpened = cv2.filter2D(gray, -1, _SHARPEN_KERNEL)
    decoded = pyzbar.decode(sharpened, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (2단계: 그레이스케일+샤프닝)")
        return decoded

    # 3단계: CLAHE 적응형 히스토그램 평활화
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    clahe_img = clahe.apply(gray)
    decoded = pyzbar.decode(clahe_img, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (3단계: CLAHE)")
        return decoded

    # 4단계: 적응형 이진화
    adaptive = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11, 2,
    )
    decoded = pyzbar.decode(adaptive, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (4단계: 적응형 이진화)")
        return decoded

    # 5단계: 기울기 보정 (minAreaRect로 각도 감지 후 회전)
    rotated = _correct_skew(gray)
    if rotated is not None:
        decoded = pyzbar.decode(rotated, symbols=[ZBarSymbol.CODE128])
        if decoded:
            log.debug("바코드 탐지 성공 (5단계: 기울기 보정)")
            return decoded

    # 6단계: 4배 리사이즈
    h, w = gray.shape[:2]
    resized4x = cv2.resize(gray, (w * 4, h * 4), interpolation=cv2.INTER_CUBIC)
    decoded = pyzbar.decode(resized4x, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (6단계: 4배 리사이즈)")
        return decoded

    # 7단계: 반전
    inverted = cv2.bitwise_not(gray)
    decoded = pyzbar.decode(inverted, symbols=[ZBarSymbol.CODE128])
    if decoded:
        log.debug("바코드 탐지 성공 (7단계: 반전)")
        return decoded

    # 8단계: 전체 심볼 타입 (QR, EAN 등 포함)
    decoded = pyzbar.decode(img)
    if decoded:
        log.debug("바코드 탐지 성공 (8단계: 전체 심볼)")
        return decoded

    log.debug("바코드 미탐지 (8단계 모두 실패)")
    return []


def _correct_skew(gray) -> np.ndarray | None:
    """바코드 영역의 기울기를 minAreaRect로 감지하여 회전 보정."""
    try:
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        coords = np.column_stack(np.where(binary > 0))
        if len(coords) < 10:
            return None
        rect = cv2.minAreaRect(coords)
        angle = rect[2]
        # minAreaRect 각도 정규화: -45 ~ 45도 범위로 제한
        if angle < -45:
            angle += 90
        if abs(angle) < 1.0:
            return None  # 보정 불필요
        h, w = gray.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC,
                                 borderMode=cv2.BORDER_REPLICATE)
        return rotated
    except Exception:
        return None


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
