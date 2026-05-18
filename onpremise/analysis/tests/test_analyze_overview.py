"""analyze_overview 서비스 단위 테스트."""
from __future__ import annotations

from unittest.mock import patch

import numpy as np
import cv2
import pytest

from app.detectors.barcode_detector import BarcodeResult
from app.detectors.contour_detector import RegionResult
from app.models.analysis import AnalysisResponse
from app.services import analyze_service


def _make_blank_image() -> bytes:
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    img[:] = (200, 200, 200)
    _, buf = cv2.imencode(".jpg", img)
    return buf.tobytes()


BLANK_IMAGE = _make_blank_image()

_BARCODE_RESULTS = [
    BarcodeResult(barcode="8801234567890", bbox=[10, 10, 100, 50], confidence=0.92),
    BarcodeResult(barcode="8809876543210", bbox=[200, 10, 300, 50], confidence=0.92),
]

_CONTOUR_RESULTS = [
    RegionResult(bbox=[10, 10, 100, 50], confidence=0.35),
]


class TestAnalyzeOverviewSuccess:
    def test_returns_success_when_barcodes_detected(self):
        with patch("app.services.analyze_service.barcode_detector.detect", return_value=_BARCODE_RESULTS):
            result = analyze_service.analyze_overview(BLANK_IMAGE, scan_id=1, section_id=1)

        assert isinstance(result, AnalysisResponse)
        assert result.success is True
        assert result.next_action == "SUCCESS"
        assert result.detected_item_count == 2
        assert result.section_id == "S-1"
        assert result.scan_id == 1

    def test_items_have_correct_barcodes(self):
        with patch("app.services.analyze_service.barcode_detector.detect", return_value=_BARCODE_RESULTS):
            result = analyze_service.analyze_overview(BLANK_IMAGE, scan_id=1, section_id=2)

        barcodes = {item.barcode for item in result.items}
        assert "8801234567890" in barcodes
        assert "8809876543210" in barcodes

    def test_duplicate_barcodes_merged_as_quantity(self):
        duplicates = [
            BarcodeResult(barcode="1111111111", bbox=[0, 0, 50, 30], confidence=0.92),
            BarcodeResult(barcode="1111111111", bbox=[100, 0, 150, 30], confidence=0.92),
        ]
        with patch("app.services.analyze_service.barcode_detector.detect", return_value=duplicates):
            result = analyze_service.analyze_overview(BLANK_IMAGE, scan_id=1, section_id=1)

        assert result.detected_item_count == 1
        assert result.items[0].quantity == 2


class TestAnalyzeOverviewFallback:
    def test_contour_fallback_when_no_barcode(self):
        with (
            patch("app.services.analyze_service.barcode_detector.detect", return_value=[]),
            patch("app.services.analyze_service.contour_detector.detect", return_value=_CONTOUR_RESULTS),
        ):
            result = analyze_service.analyze_overview(BLANK_IMAGE, scan_id=1, section_id=1)

        assert result.next_action == "RETRY"
        assert result.detected_item_count == 1
        assert result.items[0].barcode is None
        assert result.items[0].confidence == 0.35

    def test_retry_when_nothing_detected(self):
        with (
            patch("app.services.analyze_service.barcode_detector.detect", return_value=[]),
            patch("app.services.analyze_service.contour_detector.detect", return_value=[]),
        ):
            result = analyze_service.analyze_overview(BLANK_IMAGE, scan_id=1, section_id=1)

        assert result.next_action == "RETRY"
        assert result.detected_item_count == 0

    def test_retry_when_low_confidence(self):
        low_conf = [BarcodeResult(barcode="000", bbox=[0, 0, 10, 5], confidence=0.5)]
        with patch("app.services.analyze_service.barcode_detector.detect", return_value=low_conf):
            result = analyze_service.analyze_overview(BLANK_IMAGE, scan_id=1, section_id=1)

        assert result.next_action == "RETRY"
