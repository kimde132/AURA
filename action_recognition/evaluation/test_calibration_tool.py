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

    def test_plotter_input_converts_three_digits_to_prefixed_id(self):
        self.assertEqual(CalibrationTool._normalize_region_input("001", "plotter"), "plotter-001")

    def test_plotter_input_rejects_invalid_values(self):
        for value in ["1", "01", "plotter-001", "abc", "001a", ""]:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "Invalid plotter number"):
                    CalibrationTool._normalize_region_input(value, "plotter")

    def test_section_input_converts_digits_to_prefixed_id(self):
        self.assertEqual(CalibrationTool._normalize_region_input("1", "section"), "S-1")

    def test_section_input_rejects_invalid_values(self):
        for value in ["S-1", "section-1", "abc", "1a", ""]:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "Invalid section number"):
                    CalibrationTool._normalize_region_input(value, "section")

    def test_next_region_input_returns_suffix_only(self):
        tool = CalibrationTool.__new__(CalibrationTool)
        tool.plotters = [{"id": "plotter-001"}]
        tool.sections = [{"id": "S-1"}]

        self.assertEqual(tool._next_region_input("plotter"), "002")
        self.assertEqual(tool._next_region_input("section"), "2")


if __name__ == "__main__":
    unittest.main()
