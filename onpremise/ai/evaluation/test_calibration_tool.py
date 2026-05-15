import unittest

from tools.calibration_tool import CalibrationTool


class CalibrationToolTest(unittest.TestCase):
    def test_matching_plotter_uses_largest_section_overlap_ratio(self):
        tool = CalibrationTool.__new__(CalibrationTool)
        tool.plotters = [
            {"id": "plotter-001", "bbox": [0, 0, 100, 100]},
            {"id": "plotter-002", "bbox": [80, 0, 180, 100]},
        ]
        section = {"bbox": [90, 10, 130, 50]}

        matched = tool._matching_plotter(section)

        self.assertEqual(matched["id"], "plotter-002")

    def test_matching_plotter_rejects_tiny_overlap(self):
        tool = CalibrationTool.__new__(CalibrationTool)
        tool.plotters = [
            {"id": "plotter-001", "bbox": [0, 0, 100, 100]},
        ]
        section = {"bbox": [95, 95, 145, 145]}

        self.assertIsNone(tool._matching_plotter(section))

    def test_duplicate_id_is_global_across_plotters_and_sections(self):
        tool = CalibrationTool.__new__(CalibrationTool)
        tool.plotters = [{"id": "plotter-001"}]
        tool.sections = [{"id": "S-1"}]

        self.assertTrue(tool._is_duplicate_id("plotter-001"))
        self.assertTrue(tool._is_duplicate_id("S-1"))
        self.assertFalse(tool._is_duplicate_id("S-2"))

    def test_next_section_id_uses_short_number_format(self):
        tool = CalibrationTool.__new__(CalibrationTool)
        tool.plotters = [{"id": "plotter-001"}]
        tool.sections = [{"id": "S-1"}]

        self.assertEqual(tool._next_region_id("section"), "S-2")


if __name__ == "__main__":
    unittest.main()
