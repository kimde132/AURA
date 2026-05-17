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
    frame_id: int = 0,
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
                item_id=idx,
                barcode=None,
                quantity=1,
                read_success=False,
                read_method="contour",
                confidence=region.confidence,
                bbox=region.bbox,
            ))

    next_action = _decide_next_action(items, retry_count=0)
    read_success_count = sum(1 for it in items if it.read_success)
    retry_ids = [it.item_id for it in items if not it.read_success]

    log.info(
        "analyze_overview scan_id=%d section_id=%d frame_id=%d items=%d next_action=%s",
        scan_id, section_id, frame_id, len(items), next_action,
    )

    return AnalysisResponse(
        mode="overview",
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        next_action=next_action,
        detected_item_count=len(items),
        read_success_count=read_success_count,
        read_fail_count=len(items) - read_success_count,
        retry_target_ids=retry_ids,
        items=items,
    )


def analyze_retry(
    image_data: bytes,
    scan_id: int,
    section_id: int,
    retry_count: int,
    frame_id: int = 0,
    target_item_id: int | None = None,
) -> AnalysisResponse:
    """retry 모드: 강화 전처리 후 탐지 → retry_count 기반 next_action 결정."""
    if retry_count >= settings.RETRY_COUNT_LIMIT:
        log.info(
            "analyze_retry scan_id=%d section_id=%d retry_count=%d → UNKNOWN",
            scan_id, section_id, retry_count,
        )
        return AnalysisResponse(
            mode="retry",
            scan_id=scan_id,
            section_id=section_id,
            frame_id=frame_id,
            next_action="UNKNOWN",
            target_item_id=target_item_id,
            detected_item_count=0,
            read_success_count=0,
            read_fail_count=0,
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
                item_id=idx,
                barcode=None,
                quantity=1,
                read_success=False,
                read_method="contour",
                confidence=region.confidence,
                bbox=region.bbox,
            ))

    next_action = _decide_next_action(items, retry_count=retry_count)
    read_success_count = sum(1 for it in items if it.read_success)
    retry_ids = [it.item_id for it in items if not it.read_success]

    log.info(
        "analyze_retry scan_id=%d section_id=%d frame_id=%d retry_count=%d items=%d next_action=%s",
        scan_id, section_id, frame_id, retry_count, len(items), next_action,
    )

    return AnalysisResponse(
        mode="retry",
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        next_action=next_action,
        target_item_id=target_item_id,
        detected_item_count=len(items),
        read_success_count=read_success_count,
        read_fail_count=len(items) - read_success_count,
        retry_target_ids=retry_ids,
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
            item_id=idx,
            barcode=barcode,
            quantity=len(detections),
            read_success=True,
            read_method="barcode",
            confidence=best_confidence,
            bbox=detections[0].bbox,
        ))
    return items


def _decide_next_action(items: list[AnalysisItem], retry_count: int) -> str:
    """
    confidence > threshold  → SUCCESS
    confidence <= threshold → RETRY
    retry_count >= limit    → UNKNOWN (호출 전 처리됨, 방어 코드)
    items 없음              → RETRY
    """
    if retry_count >= settings.RETRY_COUNT_LIMIT:
        return "UNKNOWN"
    if not items:
        return "RETRY"
    threshold = settings.BARCODE_CONFIDENCE_THRESHOLD
    if all(item.confidence > threshold for item in items):
        return "SUCCESS"
    return "RETRY"
