"""analyze_retry 서비스 단위 테스트."""
from __future__ import annotations

from unittest.mock import patch

import numpy as np
import cv2

from app.detectors.barcode_detector import BarcodeResult
from app.detectors.contour_detector import RegionResult
from app.services import analyze_service


def _blank() -> bytes:
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", img)
    return buf.tobytes()


IMAGE = _blank()
_BARCODE = [BarcodeResult(barcode="8801234567890", bbox=[10, 10, 100, 50], confidence=0.92)]
_CONTOUR = [RegionResult(bbox=[10, 10, 100, 50], confidence=0.35)]


class TestAnalyzeRetryUnknown:
    def test_unknown_when_retry_count_equals_limit(self):
        result = analyze_service.analyze_retry(IMAGE, scan_id=1, section_id=1, retry_count=3)
        assert result.next_action == "UNKNOWN"
        assert result.detected_item_count == 0

    def test_unknown_when_retry_count_exceeds_limit(self):
        result = analyze_service.analyze_retry(IMAGE, scan_id=1, section_id=1, retry_count=5)
        assert result.next_action == "UNKNOWN"

    def test_unknown_returns_correct_section(self):
        result = analyze_service.analyze_retry(IMAGE, scan_id=7, section_id=3, retry_count=3)
        assert result.section_id == "S-3"
        assert result.scan_id == 7


class TestAnalyzeRetrySuccess:
    def test_success_when_barcode_detected(self):
        with patch(
            "app.services.analyze_service.barcode_detector.detect_with_enhanced_preprocessing",
            return_value=_BARCODE,
        ):
            result = analyze_service.analyze_retry(IMAGE, scan_id=1, section_id=1, retry_count=1)

        assert result.next_action == "SUCCESS"
        assert result.items[0].barcode == "8801234567890"

    def test_retry_when_contour_only(self):
        with (
            patch(
                "app.services.analyze_service.barcode_detector.detect_with_enhanced_preprocessing",
                return_value=[],
            ),
            patch("app.services.analyze_service.contour_detector.detect", return_value=_CONTOUR),
        ):
            result = analyze_service.analyze_retry(IMAGE, scan_id=1, section_id=1, retry_count=1)

        assert result.next_action == "RETRY"
        assert result.items[0].confidence == 0.35

    def test_retry_when_nothing_detected(self):
        with (
            patch(
                "app.services.analyze_service.barcode_detector.detect_with_enhanced_preprocessing",
                return_value=[],
            ),
            patch("app.services.analyze_service.contour_detector.detect", return_value=[]),
        ):
            result = analyze_service.analyze_retry(IMAGE, scan_id=1, section_id=1, retry_count=2)

        assert result.next_action == "RETRY"
        assert result.detected_item_count == 0
