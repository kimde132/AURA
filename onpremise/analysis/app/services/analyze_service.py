"""SSS 핵심 분석 비즈니스 로직.

overview: 전체 이미지 → GS1-128 파싱 → 클리핑 감지 → 분류 → AnalysisResponse
retry:    강화 전처리 → 단일 아이템 재탐지 → AnalysisResponse

기업 SSS와 동일한 응답 구조 반환 (ADR-043 GS1-128 파싱 정책 준수).
"""
from __future__ import annotations

import calendar
import logging
import re
from collections import defaultdict

import cv2
import numpy as np

from app.core.config import settings
from app.detectors import barcode_detector, contour_detector, label_detector
from app.models.analysis import AnalysisItem, AnalysisResponse

log = logging.getLogger(__name__)

_CLIP_MARGIN = 5        # 경계 근접 판정 픽셀 임계값
_XY_MOVE_MM = 140.0     # 섹션 이동 거리 (MOVE_UP/RIGHT_SECTION)


# ── GS1-128 파싱 (ADR-043) ────────────────────────────────────────────────

def _extract_gtin(raw: str) -> str:
    """GS1-128 AI(01) → GTIN 14자리 추출. 일반 바코드는 원본 반환."""
    raw = raw.lstrip("\x1d\x00")
    m = re.search(r"\(01\)(\d{14})", raw)
    if m:
        return m.group(1)
    if re.match(r"^01\d{14}", raw):
        return raw[2:16]
    return raw


def _extract_expiry(raw: str) -> str | None:
    """GS1-128 AI(17) YYMMDD → YYYY-MM-DD. DD=00 → 월말일 변환 (ADR-043)."""
    raw = raw.lstrip("\x1d\x00")
    m = re.search(r"\(17\)(\d{6})", raw)
    if not m:
        tail = raw[16:] if len(raw) > 16 else raw
        m2 = re.search(r"17(\d{6})", tail)
        if not m2:
            return None
        yymmdd = m2.group(1)
    else:
        yymmdd = m.group(1)
    return _yymmdd_to_iso(yymmdd)


def _yymmdd_to_iso(yymmdd: str) -> str | None:
    try:
        yy, mm, dd = int(yymmdd[:2]), int(yymmdd[2:4]), int(yymmdd[4:6])
        year = 2000 + yy
        if dd == 0:
            dd = calendar.monthrange(year, mm)[1]
        return f"{year:04d}-{mm:02d}-{dd:02d}"
    except Exception:
        return None


# ── 이미지 디코딩 / 클리핑 감지 ───────────────────────────────────────────

def _decode_image(image_data: bytes):
    nparr = np.frombuffer(image_data, np.uint8)
    return cv2.imdecode(nparr, cv2.IMREAD_COLOR)


def _detect_clipping(bbox: list[int], img_w: int, img_h: int) -> dict[str, bool]:
    if len(bbox) < 4 or img_w == 0 or img_h == 0:
        return dict(left=False, right=False, top=False, bottom=False)
    x1, y1, x2, y2 = bbox
    return {
        "left":   x1 <= _CLIP_MARGIN,
        "right":  x2 >= img_w - _CLIP_MARGIN,
        "top":    y1 <= _CLIP_MARGIN,
        "bottom": y2 >= img_h - _CLIP_MARGIN,
    }


# ── 아이템 생성 ──────────────────────────────────────────────────────────

def _make_item_from_barcode(item_id: int, br, img_w: int, img_h: int) -> AnalysisItem:
    gtin = _extract_gtin(br.barcode)
    expiry = _extract_expiry(br.barcode)
    clip = _detect_clipping(br.bbox, img_w, img_h)
    is_clipped = any(clip.values())
    save_status = "PENDING" if is_clipped else "CONFIRMED"
    column_status = "CLIPPED_COLUMN" if is_clipped else "SAFE_COLUMN"
    return AnalysisItem(
        item_id=item_id,
        barcode=gtin,
        expiry_date=expiry,
        read_success=True,
        read_method="barcode",
        confidence=br.confidence,
        bbox=br.bbox,
        save_status=save_status,
        column_status=column_status,
        is_clipped_left=clip["left"],
        is_clipped_right=clip["right"],
        is_clipped_top=clip["top"],
        is_clipped_bottom=clip["bottom"],
        needs_retry=is_clipped,
    )


def _make_retry_item(item_id: int, bbox: list[int], img_w: int, img_h: int) -> AnalysisItem:
    clip = _detect_clipping(bbox, img_w, img_h)
    return AnalysisItem(
        item_id=item_id,
        read_success=False,
        read_method="contour",
        confidence=contour_detector._FALLBACK_CONFIDENCE,
        bbox=bbox,
        save_status="RETRY_REQUIRED",
        column_status="RETRY_COLUMN",
        is_clipped_left=clip["left"],
        is_clipped_right=clip["right"],
        is_clipped_top=clip["top"],
        is_clipped_bottom=clip["bottom"],
        needs_retry=True,
    )


def _group_barcodes(barcode_results, img_w: int, img_h: int) -> list[AnalysisItem]:
    """동일 GTIN을 그룹핑하여 수량(quantity) 합산."""
    groups: dict[str, list] = defaultdict(list)
    for result in barcode_results:
        gtin = _extract_gtin(result.barcode)
        groups[gtin].append(result)

    items: list[AnalysisItem] = []
    for idx, (_gtin, detections) in enumerate(groups.items(), 1):
        best = max(detections, key=lambda d: d.confidence)
        item = _make_item_from_barcode(idx, best, img_w, img_h)
        item.quantity = len(detections)
        items.append(item)
    return items


# ── next_action 결정 ──────────────────────────────────────────────────────

def _decide_next_action(
    confirmed: list[AnalysisItem],
    pending: list[AnalysisItem],
    retry: list[AnalysisItem],
    retry_count: int = 0,
) -> tuple[str, float]:
    """우선순위: 상단 클리핑 → 우측 클리핑 → RETRY → SECTION_FINISH."""
    if retry_count >= settings.RETRY_COUNT_LIMIT:
        return "SECTION_FINISH", 0.0
    if any(i.is_clipped_top for i in pending):
        return "MOVE_UP_SECTION", _XY_MOVE_MM
    if any(i.is_clipped_right for i in pending):
        return "MOVE_RIGHT_SECTION", _XY_MOVE_MM
    if retry:
        return "RETRY", 0.0
    return "SECTION_FINISH", 0.0


# ── 바코드 탐지 파이프라인 ────────────────────────────────────────────────

def _detect_barcodes_from_image(image_data: bytes, img) -> list:
    """라벨 탐지 → crop 2배 확대 → 바코드 판독. 라벨 미탐지 시 전체 이미지 fallback."""
    if img is None:
        return barcode_detector.detect(image_data)

    h, w = img.shape[:2]
    regions = label_detector.detect_labels(img)

    if not regions:
        log.warning("라벨 영역 미탐지 — 전체 이미지 바코드 탐지 fallback")
        return barcode_detector.detect(image_data)

    pad = 10
    all_results: list = []
    for region in regions:
        x1, y1, x2, y2 = region.bbox
        x1 = max(0, x1 - pad)
        y1 = max(0, y1 - pad)
        x2 = min(w, x2 + pad)
        y2 = min(h, y2 + pad)

        crop = img[y1:y2, x1:x2]
        crop_big = cv2.resize(crop, (crop.shape[1] * 2, crop.shape[0] * 2))
        _, encoded = cv2.imencode(".jpg", crop_big)
        crop_bytes = encoded.tobytes()

        results = barcode_detector.detect(crop_bytes)
        if results:
            all_results.extend(results)
            log.info("라벨 crop 바코드 판독 성공: %s", results[0].barcode)
        else:
            log.debug("라벨 crop 바코드 판독 실패 (region=%s)", region.bbox)

    if not all_results:
        log.warning("라벨 crop 전체 판독 실패 — 전체 이미지 바코드 탐지 fallback")
        return barcode_detector.detect(image_data)

    return all_results


# ── 공개 API ─────────────────────────────────────────────────────────────

def analyze_overview(
    image_data: bytes,
    scan_id: int,
    section_id: int,
    frame_id: int = 0,
) -> AnalysisResponse:
    """overview 모드: 라벨 탐지 → crop → pyzbar → GS1-128 파싱 → 클리핑 감지 → next_action."""
    img = _decode_image(image_data)
    img_h, img_w = (img.shape[:2] if img is not None else (0, 0))

    barcode_results = _detect_barcodes_from_image(image_data, img)

    all_items: list[AnalysisItem] = []
    if barcode_results:
        all_items = _group_barcodes(barcode_results, img_w, img_h)
    else:
        log.info("scan_id=%d 바코드 미탐지 — contour fallback 실행", scan_id)
        regions = contour_detector.detect(image_data)
        for idx, region in enumerate(regions, 1):
            all_items.append(_make_retry_item(idx, region.bbox, img_w, img_h))

    confirmed = [i for i in all_items if i.save_status == "CONFIRMED"]
    pending   = [i for i in all_items if i.save_status == "PENDING"]
    retry     = [i for i in all_items if i.save_status == "RETRY_REQUIRED"]

    next_action, next_action_mm = _decide_next_action(confirmed, pending, retry)
    retry_ids = [i.item_id for i in retry]

    log.info(
        "analyze_overview scan_id=%d section_id=%d frame_id=%d "
        "items=%d confirmed=%d pending=%d retry=%d next_action=%s",
        scan_id, section_id, frame_id,
        len(all_items), len(confirmed), len(pending), len(retry), next_action,
    )

    return AnalysisResponse(
        mode="overview",
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        next_action=next_action,
        next_action_mm=next_action_mm,
        detected_item_count=len(all_items),
        read_success_count=len(confirmed) + len(pending),
        read_fail_count=len(retry),
        confirmed_count=len(confirmed),
        pending_count=len(pending),
        retry_count=len(retry),
        confirmed_items=confirmed,
        pending_items=pending,
        retry_items=retry,
        skipped_items=[],
        retry_target_ids=retry_ids,
        items=all_items,
    )


def analyze_retry(
    image_data: bytes,
    scan_id: int,
    section_id: int,
    retry_count: int,
    frame_id: int = 0,
    target_item_id: int | None = None,
) -> AnalysisResponse:
    """retry 모드: 강화 전처리 후 탐지 → AnalysisResponse."""
    if retry_count >= settings.RETRY_COUNT_LIMIT:
        log.info(
            "analyze_retry scan_id=%d section_id=%d retry_count=%d → SECTION_FINISH",
            scan_id, section_id, retry_count,
        )
        return AnalysisResponse(
            mode="retry",
            scan_id=scan_id,
            section_id=section_id,
            frame_id=frame_id,
            next_action="SECTION_FINISH",
            target_item_id=target_item_id,
            detected_item_count=0,
            read_success_count=0,
            read_fail_count=0,
        )

    img = _decode_image(image_data)
    img_h, img_w = (img.shape[:2] if img is not None else (0, 0))

    barcode_results = _detect_barcodes_from_image(image_data, img)

    all_items: list[AnalysisItem] = []
    if barcode_results:
        all_items = _group_barcodes(barcode_results, img_w, img_h)
    else:
        regions = contour_detector.detect(image_data)
        for idx, region in enumerate(regions, 1):
            all_items.append(_make_retry_item(idx, region.bbox, img_w, img_h))

    confirmed = [i for i in all_items if i.save_status == "CONFIRMED"]
    pending   = [i for i in all_items if i.save_status == "PENDING"]
    retry     = [i for i in all_items if i.save_status == "RETRY_REQUIRED"]

    next_action, next_action_mm = _decide_next_action(
        confirmed, pending, retry, retry_count=retry_count,
    )
    retry_ids = [i.item_id for i in retry]

    log.info(
        "analyze_retry scan_id=%d section_id=%d frame_id=%d retry_count=%d "
        "items=%d next_action=%s",
        scan_id, section_id, frame_id, retry_count, len(all_items), next_action,
    )

    return AnalysisResponse(
        mode="retry",
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        next_action=next_action,
        next_action_mm=next_action_mm,
        target_item_id=target_item_id,
        detected_item_count=len(all_items),
        read_success_count=len(confirmed) + len(pending),
        read_fail_count=len(retry),
        confirmed_count=len(confirmed),
        pending_count=len(pending),
        retry_count=len(retry),
        confirmed_items=confirmed,
        pending_items=pending,
        retry_items=retry,
        skipped_items=[],
        retry_target_ids=retry_ids,
        items=all_items,
    )
