"""SSS 핵심 분석 비즈니스 로직.

overview: 전체 이미지 → 바코드 그룹핑 → AnalysisResponse
retry:    전처리 강화 → 단일 아이템 재탐지 → AnalysisResponse
"""
from __future__ import annotations

import logging
from collections import defaultdict

from app.core.config import settings
from app.detectors import barcode_detector, contour_detector
from app.models.analysis import AnalysisItem, AnalysisResponse

log = logging.getLogger(__name__)


def analyze_overview(
    image_data: bytes,
    scan_id: int,
    section_id: int,
) -> AnalysisResponse:
    """overview 모드: pyzbar → contour fallback → next_action 결정."""
    barcode_results = barcode_detector.detect(image_data)

    items: list[AnalysisItem] = []

    if barcode_results:
        items = _group_barcodes(barcode_results)
    else:
        log.info("scan_id=%d 바코드 미탐지 — contour fallback 실행", scan_id)
        regions = contour_detector.detect(image_data)
        for idx, region in enumerate(regions, 1):
            items.append(AnalysisItem(
                item_id=f"ITEM-{idx:03d}",
                barcode=None,
                quantity=1,
                confidence=region.confidence,
                bbox=region.bbox,
            ))

    next_action = _decide_next_action(items, retry_count=0)

    log.info(
        "analyze_overview scan_id=%d section_id=%d items=%d next_action=%s",
        scan_id, section_id, len(items), next_action,
    )

    return AnalysisResponse(
        success=True,
        scan_id=scan_id,
        section_id=f"S-{section_id}",
        detected_item_count=len(items),
        next_action=next_action,
        items=items,
    )


def analyze_retry(
    image_data: bytes,
    scan_id: int,
    section_id: int,
    retry_count: int,
) -> AnalysisResponse:
    """retry 모드: 강화 전처리 후 탐지 → retry_count 기반 next_action 결정."""
    if retry_count >= settings.RETRY_COUNT_LIMIT:
        log.info(
            "analyze_retry scan_id=%d section_id=%d retry_count=%d → UNKNOWN",
            scan_id, section_id, retry_count,
        )
        return AnalysisResponse(
            success=True,
            scan_id=scan_id,
            section_id=f"S-{section_id}",
            detected_item_count=0,
            next_action="UNKNOWN",
            items=[],
        )

    barcode_results = barcode_detector.detect_with_enhanced_preprocessing(image_data)

    items: list[AnalysisItem] = []

    if barcode_results:
        items = _group_barcodes(barcode_results)
    else:
        regions = contour_detector.detect(image_data)
        for idx, region in enumerate(regions, 1):
            items.append(AnalysisItem(
                item_id=f"ITEM-{idx:03d}",
                barcode=None,
                quantity=1,
                confidence=region.confidence,
                bbox=region.bbox,
            ))

    next_action = _decide_next_action(items, retry_count=retry_count)

    log.info(
        "analyze_retry scan_id=%d section_id=%d retry_count=%d items=%d next_action=%s",
        scan_id, section_id, retry_count, len(items), next_action,
    )

    return AnalysisResponse(
        success=True,
        scan_id=scan_id,
        section_id=f"S-{section_id}",
        detected_item_count=len(items),
        next_action=next_action,
        items=items,
    )


def _group_barcodes(barcode_results) -> list[AnalysisItem]:
    """동일 바코드 값을 그룹핑하여 수량(quantity) 합산."""
    groups: dict[str, list] = defaultdict(list)
    for result in barcode_results:
        groups[result.barcode].append(result)

    items: list[AnalysisItem] = []
    for idx, (barcode, detections) in enumerate(groups.items(), 1):
        best_confidence = max(d.confidence for d in detections)
        items.append(AnalysisItem(
            item_id=f"ITEM-{idx:03d}",
            barcode=barcode,
            quantity=len(detections),
            confidence=best_confidence,
            bbox=detections[0].bbox,
        ))
    return items


def _decide_next_action(items: list[AnalysisItem], retry_count: int) -> str:
    """
    confidence > 0.7  → SUCCESS
    confidence <= 0.7 → RETRY
    retry_count >= 3  → UNKNOWN (호출 전 처리됨, 방어 코드)
    items 없음        → RETRY
    """
    if retry_count >= settings.RETRY_COUNT_LIMIT:
        return "UNKNOWN"
    if not items:
        return "RETRY"
    threshold = settings.BARCODE_CONFIDENCE_THRESHOLD
    if all(item.confidence > threshold for item in items):
        return "SUCCESS"
    return "RETRY"
