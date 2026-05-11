from __future__ import annotations

from typing import Any


def compute_overlap_sections(
    person_bbox: Any,
    section_bboxes: dict[str, Any] | list[dict],
    min_overlap_ratio: float = 0.05,
) -> list[str]:
    person = _normalize_bbox(person_bbox)
    sections = _normalize_sections(section_bboxes)
    if person is None or not sections:
        return []

    result = []
    for section_id, section_bbox in sections:
        section = _normalize_bbox(section_bbox)
        if section is None:
            continue

        section_area = _area(section)
        if section_area <= 0:
            continue

        intersection_area = _intersection_area(person, section)
        if intersection_area <= 0:
            continue

        overlap_ratio = intersection_area / section_area
        if overlap_ratio >= min_overlap_ratio:
            result.append(section_id)

    return result


def _normalize_sections(section_bboxes: dict[str, Any] | list[dict]) -> list[tuple[str, Any]]:
    if isinstance(section_bboxes, dict):
        return [(str(section_id), bbox) for section_id, bbox in section_bboxes.items()]

    if not isinstance(section_bboxes, list):
        return []

    sections = []
    for section in section_bboxes:
        if not isinstance(section, dict):
            continue
        section_id = section.get("id") or section.get("section_id") or section.get("section")
        if section_id is None:
            continue
        sections.append((str(section_id), section.get("bbox")))
    return sections


def _normalize_bbox(bbox: Any) -> tuple[float, float, float, float] | None:
    if bbox is None:
        return None

    if hasattr(bbox, "x") and hasattr(bbox, "y") and hasattr(bbox, "width") and hasattr(bbox, "height"):
        x1 = float(bbox.x)
        y1 = float(bbox.y)
        x2 = x1 + float(bbox.width)
        y2 = y1 + float(bbox.height)
        return _ordered_bbox(x1, y1, x2, y2)

    if isinstance(bbox, dict):
        if all(key in bbox for key in ("x", "y", "width", "height")):
            x1 = float(bbox["x"])
            y1 = float(bbox["y"])
            x2 = x1 + float(bbox["width"])
            y2 = y1 + float(bbox["height"])
            return _ordered_bbox(x1, y1, x2, y2)
        values = [bbox.get(key) for key in ("x1", "y1", "x2", "y2")]
        if all(value is not None for value in values):
            return _ordered_bbox(*(float(value) for value in values))

    if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
        try:
            return _ordered_bbox(*(float(value) for value in bbox))
        except (TypeError, ValueError):
            return None

    return None


def _ordered_bbox(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float, float] | None:
    left, right = sorted((x1, x2))
    top, bottom = sorted((y1, y2))
    if left == right or top == bottom:
        return None
    return left, top, right, bottom


def _area(bbox: tuple[float, float, float, float]) -> float:
    x1, y1, x2, y2 = bbox
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def _intersection_area(
    bbox_a: tuple[float, float, float, float],
    bbox_b: tuple[float, float, float, float],
) -> float:
    ax1, ay1, ax2, ay2 = bbox_a
    bx1, by1, bx2, by2 = bbox_b
    width = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    height = max(0.0, min(ay2, by2) - max(ay1, by1))
    return width * height
