from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageDraw


MIN_CROP_SIZE = 8


@dataclass(frozen=True)
class CropBox:
    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def width(self) -> int:
        return max(0, self.x2 - self.x1)

    @property
    def height(self) -> int:
        return max(0, self.y2 - self.y1)

    def as_tuple(self) -> tuple[int, int, int, int]:
        return self.x1, self.y1, self.x2, self.y2


def calculate_plotter_crop_box(
    plotter_bbox: list[int] | tuple[int, int, int, int],
    image_width: int,
    image_height: int,
    margin_ratio: float,
) -> CropBox | None:
    if image_width <= 0 or image_height <= 0:
        return None
    if not isinstance(plotter_bbox, (list, tuple)) or len(plotter_bbox) != 4:
        return None

    try:
        x1, y1, x2, y2 = [int(value) for value in plotter_bbox]
    except (TypeError, ValueError):
        return None

    if x1 >= x2 or y1 >= y2:
        return None

    width = x2 - x1
    height = y2 - y1
    margin_x = int(round(width * max(0.0, margin_ratio)))
    margin_y = int(round(height * max(0.0, margin_ratio)))

    crop_box = CropBox(
        x1=max(0, x1 - margin_x),
        y1=max(0, y1 - margin_y),
        x2=min(image_width, x2 + margin_x),
        y2=min(image_height, y2 + margin_y),
    )
    if crop_box.width < MIN_CROP_SIZE or crop_box.height < MIN_CROP_SIZE:
        return None
    return crop_box


def section_bbox_in_crop(
    section_bbox: list[int] | tuple[int, int, int, int],
    crop_box: CropBox,
) -> tuple[int, int, int, int] | None:
    if not isinstance(section_bbox, (list, tuple)) or len(section_bbox) != 4:
        return None
    try:
        x1, y1, x2, y2 = [int(value) for value in section_bbox]
    except (TypeError, ValueError):
        return None

    ix1 = max(x1, crop_box.x1)
    iy1 = max(y1, crop_box.y1)
    ix2 = min(x2, crop_box.x2)
    iy2 = min(y2, crop_box.y2)
    if ix1 >= ix2 or iy1 >= iy2:
        return None
    return ix1 - crop_box.x1, iy1 - crop_box.y1, ix2 - crop_box.x1, iy2 - crop_box.y1


def crop_frame_for_vlm(
    image: Image.Image,
    *,
    plotter: dict[str, Any] | None,
    sections: list[dict[str, Any]],
    margin_ratio: float,
) -> tuple[Image.Image, dict[str, Any]]:
    original_width, original_height = image.size
    metadata = {
        "vlm_crop_enabled": True,
        "vlm_crop_used": False,
        "vlm_crop_margin_ratio": margin_ratio,
        "vlm_original_width": original_width,
        "vlm_original_height": original_height,
    }

    if not plotter or not plotter.get("bbox"):
        metadata["vlm_crop_fallback_reason"] = "missing_plotter_bbox"
        return image, metadata

    crop_box = calculate_plotter_crop_box(
        plotter.get("bbox"),
        image_width=original_width,
        image_height=original_height,
        margin_ratio=margin_ratio,
    )
    if crop_box is None:
        metadata["vlm_crop_fallback_reason"] = "invalid_crop_box"
        return image, metadata

    cropped = image.crop(crop_box.as_tuple())
    if cropped.size[0] <= 0 or cropped.size[1] <= 0:
        metadata["vlm_crop_fallback_reason"] = "empty_crop"
        return image, metadata

    draw = ImageDraw.Draw(cropped)
    drawn_sections = []
    for section in sections:
        crop_bbox = section_bbox_in_crop(section.get("bbox"), crop_box)
        if crop_bbox is None:
            continue
        section_id = str(section.get("id") or "")
        draw.rectangle(crop_bbox, outline=(255, 255, 0), width=2)
        draw.text((crop_bbox[0] + 5, max(2, crop_bbox[1] + 5)), section_id, fill=(255, 255, 0))
        drawn_sections.append(section_id)

    metadata.update(
        {
            "vlm_crop_used": True,
            "vlm_crop_x1": crop_box.x1,
            "vlm_crop_y1": crop_box.y1,
            "vlm_crop_x2": crop_box.x2,
            "vlm_crop_y2": crop_box.y2,
            "vlm_crop_width": crop_box.width,
            "vlm_crop_height": crop_box.height,
            "vlm_crop_area_ratio": (crop_box.width * crop_box.height) / (original_width * original_height),
            "vlm_crop_section_ids": drawn_sections,
        }
    )
    return cropped, metadata
