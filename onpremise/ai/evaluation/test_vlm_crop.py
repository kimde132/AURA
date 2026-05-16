import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image


AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from utils.vlm_crop import calculate_plotter_crop_box, crop_frame_for_vlm, section_bbox_in_crop
from tools.vlm import _apply_vlm_plotter_crop


class VLMCropTests(unittest.TestCase):
    def test_plotter_bbox_margin_is_applied(self):
        crop_box = calculate_plotter_crop_box(
            [100, 50, 300, 250],
            image_width=640,
            image_height=480,
            margin_ratio=0.2,
        )

        self.assertIsNotNone(crop_box)
        self.assertEqual(crop_box.as_tuple(), (60, 10, 340, 290))

    def test_plotter_crop_is_clamped_to_image_bounds(self):
        crop_box = calculate_plotter_crop_box(
            [10, 20, 110, 120],
            image_width=160,
            image_height=140,
            margin_ratio=0.5,
        )

        self.assertIsNotNone(crop_box)
        self.assertEqual(crop_box.as_tuple(), (0, 0, 160, 140))

    def test_section_bbox_is_converted_to_crop_coordinates(self):
        crop_box = calculate_plotter_crop_box(
            [100, 50, 300, 250],
            image_width=640,
            image_height=480,
            margin_ratio=0.2,
        )

        self.assertEqual(section_bbox_in_crop([120, 80, 180, 140], crop_box), (60, 70, 120, 130))

    def test_crop_frame_for_vlm_uses_crop_and_records_metadata(self):
        image = Image.new("RGB", (640, 480), color=(0, 0, 0))

        cropped, metadata = crop_frame_for_vlm(
            image,
            plotter={"id": "plotter-001", "bbox": [100, 50, 300, 250]},
            sections=[
                {"id": "S-1", "bbox": [120, 80, 180, 140], "plotter_id": "plotter-001"},
                {"id": "S-9", "bbox": [500, 400, 550, 450], "plotter_id": "plotter-001"},
            ],
            margin_ratio=0.2,
        )

        self.assertEqual(cropped.size, (280, 280))
        self.assertTrue(metadata["vlm_crop_used"])
        self.assertEqual(metadata["vlm_crop_section_ids"], ["S-1"])
        self.assertEqual(metadata["vlm_crop_x1"], 60)
        self.assertEqual(metadata["vlm_crop_y1"], 10)
        self.assertAlmostEqual(metadata["vlm_crop_area_ratio"], (280 * 280) / (640 * 480))

    def test_crop_falls_back_when_plotter_is_missing(self):
        image = Image.new("RGB", (640, 480), color=(0, 0, 0))

        cropped, metadata = crop_frame_for_vlm(
            image,
            plotter=None,
            sections=[],
            margin_ratio=0.2,
        )

        self.assertIs(cropped, image)
        self.assertFalse(metadata["vlm_crop_used"])
        self.assertEqual(metadata["vlm_crop_fallback_reason"], "missing_plotter_bbox")

    def test_crop_disabled_returns_original_frames(self):
        image = Image.new("RGB", (640, 480), color=(0, 0, 0))
        metadata = {}

        with patch("tools.vlm.ENABLE_VLM_PLOTTER_CROP", False):
            frames = _apply_vlm_plotter_crop(
                [image],
                plotter_id="plotter-001",
                crop_metadata=metadata,
            )

        self.assertEqual(frames, [image])
        self.assertFalse(metadata["vlm_crop_used"])
        self.assertEqual(metadata["vlm_crop_fallback_reason"], "disabled")


if __name__ == "__main__":
    unittest.main()
