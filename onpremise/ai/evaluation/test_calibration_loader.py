import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import calibration_loader


class CalibrationLoaderTest(unittest.TestCase):
    def test_load_calibration_adds_runtime_bbox_from_plotters_array(self):
        payload = {
            "plotters": [
                {
                    "id": "plotter-001",
                    "type": "plotter",
                    "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
                }
            ],
            "sections": [
                {
                    "id": "S-1",
                    "type": "section",
                    "plotter_id": "plotter-001",
                    "points": [[11, 21], [20, 21], [20, 30], [11, 30]],
                }
            ],
            "camera_resolution": {"width": 640, "height": 480},
        }

        calibration = self._load_from_payload(payload)

        self.assertEqual(calibration["plotters"][0]["id"], "plotter-001")
        self.assertEqual(calibration["plotters"][0]["bbox"], [10, 20, 30, 40])
        self.assertEqual(calibration["sections"][0]["id"], "S-1")
        self.assertEqual(calibration["sections"][0]["plotter_id"], "plotter-001")
        self.assertEqual(calibration["sections"][0]["bbox"], [11, 21, 20, 30])
        self.assertEqual(calibration["camera_resolution"], {"width": 640, "height": 480})

    def test_load_calibration_rejects_missing_plotter_id_reference(self):
        payload = {
            "plotters": [
                {
                    "id": "plotter-001",
                    "type": "plotter",
                    "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
                }
            ],
            "sections": [
                {
                    "id": "S-1",
                    "type": "section",
                    "plotter_id": "missing",
                    "points": [[11, 21], [20, 21], [20, 30], [11, 30]],
                }
            ],
            "camera_resolution": {"width": 640, "height": 480},
        }

        calibration = self._load_from_payload(payload)

        self.assertEqual(calibration["plotters"][0]["id"], "plotter-001")
        self.assertEqual(calibration["sections"][0]["plotter_id"], "plotter-001")

    def test_save_calibration_writes_contract_fields_only(self):
        plotters = [
            {
                "id": "plotter-009",
                "type": "plotter",
                "bbox": [10, 20, 30, 40],
                "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
            }
        ]
        sections = [
            {
                "id": "S-009",
                "type": "section",
                "plotter_id": "plotter-009",
                "bbox": [11, 21, 20, 30],
                "points": [[11, 21], [20, 21], [20, 30], [11, 30]],
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                calibration_loader.save_calibration(plotters, sections)
            saved = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual(set(saved["plotters"][0].keys()), {"id", "type", "points"})
        self.assertEqual(set(saved["sections"][0].keys()), {"id", "type", "plotter_id", "points"})
        self.assertEqual(saved["camera_resolution"], {"width": 640, "height": 480})

    def test_save_calibration_sorts_by_ids(self):
        plotters = [
            {"id": "plotter-002", "type": "plotter", "points": [[50, 0], [100, 0], [100, 50], [50, 50]]},
            {"id": "plotter-001", "type": "plotter", "points": [[0, 0], [50, 0], [50, 50], [0, 50]]},
        ]
        sections = [
            {
                "id": "S-2",
                "type": "section",
                "plotter_id": "plotter-001",
                "points": [[10, 10], [20, 10], [20, 20], [10, 20]],
            },
            {
                "id": "S-1",
                "type": "section",
                "plotter_id": "plotter-001",
                "points": [[30, 10], [40, 10], [40, 20], [30, 20]],
            },
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                calibration_loader.save_calibration(plotters, sections)
            saved = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual([plotter["id"] for plotter in saved["plotters"]], ["plotter-001", "plotter-002"])
        self.assertEqual([section["id"] for section in saved["sections"]], ["S-1", "S-2"])

    def test_save_calibration_sorts_section_ids_numerically(self):
        plotters = [
            {"id": "plotter-001", "type": "plotter", "points": [[0, 0], [50, 0], [50, 50], [0, 50]]},
        ]
        sections = [
            {
                "id": "S-10",
                "type": "section",
                "plotter_id": "plotter-001",
                "points": [[10, 10], [20, 10], [20, 20], [10, 20]],
            },
            {
                "id": "S-2",
                "type": "section",
                "plotter_id": "plotter-001",
                "points": [[30, 10], [40, 10], [40, 20], [30, 20]],
            },
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                calibration_loader.save_calibration(plotters, sections)
            saved = json.loads(path.read_text(encoding="utf-8"))

        self.assertEqual([section["id"] for section in saved["sections"]], ["S-2", "S-10"])

    def test_save_calibration_rejects_duplicate_ids(self):
        plotters = [
            {
                "id": "plotter-001",
                "type": "plotter",
                "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
            },
            {
                "id": "plotter-001",
                "type": "plotter",
                "points": [[40, 20], [60, 20], [60, 40], [40, 40]],
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                with self.assertRaisesRegex(ValueError, "unique"):
                    calibration_loader.save_calibration(plotters, [])

    def test_save_calibration_rejects_invalid_plotter_id_format(self):
        plotters = [
            {
                "id": "plotter-a",
                "type": "plotter",
                "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
            }
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                with self.assertRaisesRegex(ValueError, "plotter-000"):
                    calibration_loader.save_calibration(plotters, [])

    def test_save_calibration_rejects_invalid_section_id_format(self):
        plotters = [
            {
                "id": "plotter-001",
                "type": "plotter",
                "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
            }
        ]
        sections = [
            {
                "id": "section-a",
                "type": "section",
                "plotter_id": "plotter-001",
                "points": [[11, 21], [20, 21], [20, 30], [11, 30]],
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                with self.assertRaisesRegex(ValueError, "S-0"):
                    calibration_loader.save_calibration(plotters, sections)

    def test_save_calibration_rejects_section_without_known_plotter(self):
        plotters = [
            {
                "id": "plotter-001",
                "type": "plotter",
                "points": [[10, 20], [30, 20], [30, 40], [10, 40]],
            }
        ]
        sections = [
            {
                "id": "S-1",
                "type": "section",
                "plotter_id": "plotter-002",
                "points": [[11, 21], [20, 21], [20, 30], [11, 30]],
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                with self.assertRaisesRegex(ValueError, "plotter_id"):
                    calibration_loader.save_calibration(plotters, sections)

    def _load_from_payload(self, payload: dict) -> dict:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with patch.object(calibration_loader, "CALIBRATION_PATH", path):
                return calibration_loader.load_calibration()


if __name__ == "__main__":
    unittest.main()
