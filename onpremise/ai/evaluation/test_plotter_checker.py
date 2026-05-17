import unittest
from unittest.mock import patch

from logic.plotter_checker import PlotterChecker
from models.schemas import BBox


class PlotterCheckerTest(unittest.TestCase):
    def test_select_active_plotter_uses_highest_threshold_overlap(self):
        calibration = {
            "plotters": [
                {"id": "plotter-001", "type": "plotter", "bbox": [0, 0, 100, 100], "points": []},
                {"id": "plotter-002", "type": "plotter", "bbox": [50, 0, 150, 100], "points": []},
            ],
            "sections": [],
        }

        with patch("logic.plotter_checker.load_calibration", return_value=calibration):
            checker = PlotterChecker()

        active_plotter, overlap_ratio = checker.select_active_plotter(BBox(x=100, y=10, width=40, height=40))

        self.assertEqual(active_plotter["id"], "plotter-002")
        self.assertEqual(overlap_ratio, 1.0)

    def test_select_active_plotter_returns_none_below_threshold(self):
        calibration = {
            "plotters": [
                {"id": "plotter-001", "type": "plotter", "bbox": [0, 0, 10, 10], "points": []},
            ],
            "sections": [],
        }

        with patch("logic.plotter_checker.load_calibration", return_value=calibration):
            checker = PlotterChecker()

        active_plotter, overlap_ratio = checker.select_active_plotter(BBox(x=100, y=100, width=40, height=40))

        self.assertIsNone(active_plotter)
        self.assertEqual(overlap_ratio, 0.0)


if __name__ == "__main__":
    unittest.main()
