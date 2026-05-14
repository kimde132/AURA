from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config.sections import SECTIONS
from utils.logger import log


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_PATH = PROJECT_ROOT / "config" / "calibration.json"
DEFAULT_PLOTTER = {
    "bbox": [100, 100, 400, 400],
    "points": [[100, 100], [400, 100], [400, 400], [100, 400]],
}


def load_calibration() -> dict:
    if not CALIBRATION_PATH.exists():
        return _default_calibration()

    try:
        with CALIBRATION_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        log(f"캘리브레이션 파일을 읽지 못했습니다. 기본 plotter/section을 사용합니다. 이유={error}")
        return _default_calibration()

    if not _is_valid_calibration(data):
        log("캘리브레이션 파일 형식이 올바르지 않습니다. 기본 plotter/section을 사용합니다.")
        return _default_calibration()

    return {
        "plotter": data["plotter"],
        "sections": data.get("sections", []),
    }


def save_calibration(plotter: dict, sections: list[dict]) -> None:
    CALIBRATION_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "plotter": plotter,
        "sections": sections,
    }

    with CALIBRATION_PATH.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def _default_calibration() -> dict:
    return {
        "plotter": DEFAULT_PLOTTER,
        "sections": [
            {
                "id": section["id"],
                "bbox": section["bbox"],
                "points": _bbox_to_points(section["bbox"]),
            }
            for section in SECTIONS
        ],
    }


def _is_valid_calibration(data: Any) -> bool:
    if not isinstance(data, dict):
        return False

    plotter = data.get("plotter")
    if not _is_valid_region(plotter):
        return False

    sections = data.get("sections", [])
    if not isinstance(sections, list):
        return False

    return all(_is_valid_section(section) for section in sections)


def _is_valid_section(section: Any) -> bool:
    if not isinstance(section, dict):
        return False
    if not isinstance(section.get("id"), str) or not section["id"]:
        return False
    return _is_valid_region(section)


def _is_valid_region(region: Any) -> bool:
    if not isinstance(region, dict):
        return False

    bbox = region.get("bbox")
    points = region.get("points")
    if not _is_valid_bbox(bbox):
        return False
    if points is not None and not _is_valid_points(points):
        return False

    return True


def _is_valid_bbox(bbox: Any) -> bool:
    if not isinstance(bbox, list) or len(bbox) != 4:
        return False
    if not all(isinstance(value, int) for value in bbox):
        return False

    x1, y1, x2, y2 = bbox
    return x1 < x2 and y1 < y2


def _is_valid_points(points: Any) -> bool:
    if not isinstance(points, list) or len(points) != 4:
        return False

    for point in points:
        if not isinstance(point, list) or len(point) != 2:
            return False
        if not all(isinstance(value, int) for value in point):
            return False

    return True


def _bbox_to_points(bbox: list[int]) -> list[list[int]]:
    x1, y1, x2, y2 = bbox
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
