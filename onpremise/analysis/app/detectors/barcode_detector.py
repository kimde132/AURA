"""바코드 탐지기 — zxingcpp 우선, pyzbar fallback."""
from __future__ import annotations

import logging
from dataclasses import dataclass

import cv2
import numpy as np

log = logging.getLogger(__name__)

_DEFAULT_CONFIDENCE = 0.92


@dataclass
class BarcodeResult:
    barcode: str
    bbox: list[int]   # [x1, y1, x2, y2]
    confidence: float


def detect(image_data: bytes) -> list[BarcodeResult]:
    """전체 이미지에서 바코드 탐지. zxingcpp 우선, pyzbar fallback."""
    img = _decode_image(image_data)
    if img is None:
        log.warning("이미지 디코딩 실패")
        return []

    results = _try_zxingcpp(img)
    if results:
        return results

    results = _try_zxingcpp_preprocessed(img)
    if results:
        return results

    results = _try_pyzbar(img)
    if results:
        return results

    log.debug("바코드 미탐지 (전체 단계 실패)")
    return []


def detect_with_enhanced_preprocessing(image_data: bytes) -> list[BarcodeResult]:
    """retry 전용 — CLAHE + 반전까지 추가 시도."""
    img = _decode_image(image_data)
    if img is None:
        return []

    results = _try_zxingcpp(img)
    if results:
        return results

    results = _try_zxingcpp_preprocessed(img)
    if results:
        return results

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # CLAHE + 블러
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)
    results = _try_zxingcpp(blurred)
    if results:
        return results

    # 반전
    inverted = cv2.bitwise_not(gray)
    results = _try_zxingcpp(inverted)
    if results:
        return results

    return _try_pyzbar(img)


# ── 내부 헬퍼 ─────────────────────────────────────────────────────────────

def _try_zxingcpp(img) -> list[BarcodeResult]:
    """zxingcpp로 바코드 탐지."""
    try:
        import zxingcpp
        decoded = zxingcpp.read_barcodes(img)
        if decoded:
            results = []
            for item in decoded:
                pos = item.position
                pts = [
                    [pos.top_left.x,     pos.top_left.y],
                    [pos.top_right.x,    pos.top_right.y],
                    [pos.bottom_right.x, pos.bottom_right.y],
                    [pos.bottom_left.x,  pos.bottom_left.y],
                ]
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                bbox = [min(xs), min(ys), max(xs), max(ys)]
                results.append(BarcodeResult(
                    barcode=item.text,
                    bbox=bbox,
                    confidence=_DEFAULT_CONFIDENCE,
                ))
                log.info("zxingcpp 탐지: format=%s value=%.40s", item.format, item.text)
            return results
    except ImportError:
        log.debug("zxingcpp 미설치")
    except Exception as e:
        log.debug("zxingcpp 실패: %s", e)
    return []


def _try_zxingcpp_preprocessed(img) -> list[BarcodeResult]:
    """그레이스케일 + 샤프닝 / 2배 리사이즈 후 zxingcpp 재시도."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img

    kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
    sharpened = cv2.filter2D(gray, -1, kernel)
    results = _try_zxingcpp(sharpened)
    if results:
        return results

    h, w = gray.shape[:2]
    resized = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    return _try_zxingcpp(resized)


def _try_pyzbar(img) -> list[BarcodeResult]:
    """pyzbar fallback."""
    try:
        from pyzbar import pyzbar as pz
        from pyzbar.pyzbar import ZBarSymbol
        decoded = pz.decode(img, symbols=[ZBarSymbol.CODE128])
        if not decoded:
            decoded = pz.decode(img)
        results = []
        for item in decoded:
            try:
                barcode_str = item.data.decode("utf-8")
            except UnicodeDecodeError:
                barcode_str = item.data.decode("latin-1")
            x, y, w, h = item.rect
            results.append(BarcodeResult(
                barcode=barcode_str,
                bbox=[x, y, x + w, y + h],
                confidence=_DEFAULT_CONFIDENCE,
            ))
            log.info("pyzbar 탐지: type=%s value=%.40s", item.type, barcode_str)
        return results
    except Exception as e:
        log.debug("pyzbar 실패: %s", e)
    return []


def _decode_image(image_data: bytes):
    nparr = np.frombuffer(image_data, np.uint8)
    return cv2.imdecode(nparr, cv2.IMREAD_COLOR)
