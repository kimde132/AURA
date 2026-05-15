from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from config.sections import SECTIONS
from utils.logger import log


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_PATH = PROJECT_ROOT / "config" / "calibration.json"
DEFAULT_PLOTTER_ID = "plotter-001"
DEFAULT_CAMERA_RESOLUTION = {"width": 640, "height": 480}
PLOTTER_ID_PATTERN = re.compile(r"^plotter-\d{3}$")
SECTION_ID_PATTERN = re.compile(r"^S-\d+$")
DEFAULT_PLOTTERS = [
    {
        "id": DEFAULT_PLOTTER_ID,
        "type": "plotter",
        "bbox": [100, 100, 400, 400],
        "points": [[100, 100], [400, 100], [400, 400], [100, 400]],
    }
]


def load_calibration() -> dict:
    if not CALIBRATION_PATH.exists():
        return _default_calibration()

    try:
        with CALIBRATION_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        log(f"Failed to read calibration.json. Using default calibration. reason={error}")
        log(f"캘리브레이션 파일을 읽지 못했습니다. 기본 plotter/section을 사용합니다. 이유={error}")
        return _default_calibration()

    normalized = _normalize_calibration(data)
    if not _is_valid_calibration(normalized):
        log(
            "Invalid calibration.json. Expected plotter.id=plotter-000, section.id=S-N, "
            "section.plotter_id referencing a plotter, unique IDs, and camera_resolution. "
            "Using default calibration."
        )
        log("캘리브레이션 파일 형식이 올바르지 않습니다. 기본 plotter/section을 사용합니다.")
        return _default_calibration()

    return normalized


def save_calibration(plotters: list[dict], sections: list[dict]) -> None:
    CALIBRATION_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "plotters": [
            _serialize_region(plotter, region_type="plotter", fallback_id=_default_region_id("plotter", index + 1))
            for index, plotter in enumerate(plotters)
        ],
        "sections": [
            _serialize_region(section, region_type="section", fallback_id=_default_region_id("section", index + 1))
            for index, section in enumerate(sections)
        ],
        "camera_resolution": dict(DEFAULT_CAMERA_RESOLUTION),
    }
    normalized = _normalize_calibration(data)
    if not _is_valid_calibration(normalized):
        raise ValueError(
            "Calibration IDs must match plotter-000/S-0 formats, be unique, include camera_resolution, "
            "and sections must have a valid plotter_id."
        )
    data["plotters"].sort(key=lambda plotter: _plotter_sort_key(plotter["id"]))
    data["sections"].sort(key=lambda section: _section_sort_key(section["id"]))

    with CALIBRATION_PATH.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def _default_calibration() -> dict:
    return {
        "plotters": [dict(plotter) for plotter in DEFAULT_PLOTTERS],
        "sections": [
            {
                "id": _default_region_id("section", index + 1),
                "type": "section",
                "plotter_id": DEFAULT_PLOTTER_ID,
                "bbox": section["bbox"],
                "points": _bbox_to_points(section["bbox"]),
            }
            for index, section in enumerate(SECTIONS)
        ],
        "camera_resolution": dict(DEFAULT_CAMERA_RESOLUTION),
    }


def _normalize_calibration(data: Any) -> dict:
    if not isinstance(data, dict):
        return {}

    plotters_value = data.get("plotters", [])
    plotters = plotters_value if isinstance(plotters_value, list) else []
    sections_value = data.get("sections", [])
    sections = sections_value if isinstance(sections_value, list) else []
    return {
        "plotters": [
            _normalize_region(
                plotter,
                region_type="plotter",
                fallback_id=_default_region_id("plotter", index + 1),
            )
            for index, plotter in enumerate(plotters)
        ],
        "sections": [
            _normalize_region(
                section,
                region_type="section",
                fallback_id=_default_region_id("section", index + 1),
            )
            for index, section in enumerate(sections)
        ],
        "camera_resolution": data.get("camera_resolution"),
    }


def _normalize_region(region: Any, *, region_type: str, fallback_id: str) -> dict:
    if not isinstance(region, dict):
        return {}

    points = region.get("points")
    bbox = region.get("bbox")
    if not _is_valid_points(points) and _is_valid_bbox(bbox):
        points = _bbox_to_points(bbox)
    if _is_valid_points(points):
        bbox = _points_to_bbox(points)

    region_id = str(region.get("id") or fallback_id).strip()
    region_type_value = str(region.get("type") or region_type).strip() or region_type
    normalized = {
        "id": region_id,
        "type": region_type_value,
        "bbox": bbox,
        "points": points,
    }
    if region_type == "section":
        normalized["plotter_id"] = str(region.get("plotter_id") or "").strip()
    return normalized


def _serialize_region(region: dict, *, region_type: str, fallback_id: str) -> dict:
    normalized = _normalize_region(region, region_type=region_type, fallback_id=fallback_id)
    serialized = {
        "id": normalized["id"],
        "type": normalized["type"],
        "points": normalized["points"],
    }
    if region_type == "section":
        serialized["plotter_id"] = normalized["plotter_id"]
    return serialized


def _is_valid_calibration(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    if not _is_valid_camera_resolution(data.get("camera_resolution")):
        return False

    plotters = data.get("plotters", [])
    if not isinstance(plotters, list) or not plotters:
        return False
    if not all(_is_valid_plotter(plotter) for plotter in plotters):
        return False

    sections = data.get("sections", [])
    if not isinstance(sections, list):
        return False
    if not all(_is_valid_section(section) for section in sections):
        return False

    ids = [plotter["id"] for plotter in plotters] + [section["id"] for section in sections]
    if len(ids) != len(set(ids)):
        return False

    plotter_ids = {plotter["id"] for plotter in plotters}
    return all(section["plotter_id"] in plotter_ids for section in sections)


def _is_valid_plotter(plotter: Any) -> bool:
    if not _is_valid_region(plotter):
        return False
    return plotter.get("type") == "plotter" and bool(PLOTTER_ID_PATTERN.fullmatch(plotter["id"]))


def _is_valid_section(section: Any) -> bool:
    if not _is_valid_region(section):
        return False
    if section.get("type") != "section":
        return False
    return (
        bool(SECTION_ID_PATTERN.fullmatch(section["id"]))
        and isinstance(section.get("plotter_id"), str)
        and bool(PLOTTER_ID_PATTERN.fullmatch(section["plotter_id"]))
    )


def _is_valid_region(region: Any) -> bool:
    if not isinstance(region, dict):
        return False
    if not isinstance(region.get("id"), str) or not region["id"].strip():
        return False

    bbox = region.get("bbox")
    points = region.get("points")
    if not _is_valid_bbox(bbox):
        return False
    if not _is_valid_points(points):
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


def _is_valid_camera_resolution(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    width = value.get("width")
    height = value.get("height")
    return isinstance(width, int) and width > 0 and isinstance(height, int) and height > 0


def _default_region_id(region_type: str, index: int) -> str:
    if region_type == "plotter":
        return f"plotter-{index:03d}"
    if region_type == "zone":
        return f"zone-{index:03d}"
    return f"S-{index}"


def _bbox_to_points(bbox: list[int]) -> list[list[int]]:
    x1, y1, x2, y2 = bbox
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def _points_to_bbox(points: list[list[int]]) -> list[int]:
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    return [min(xs), min(ys), max(xs), max(ys)]


def _plotter_sort_key(plotter_id: str) -> int:
    return int(plotter_id.removeprefix("plotter-"))


def _section_sort_key(section_id: str) -> int:
    return int(section_id.removeprefix("S-"))
