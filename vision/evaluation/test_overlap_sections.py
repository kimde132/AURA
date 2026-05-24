import unittest

from logic.overlap_sections import compute_overlap_sections
from models.schemas import BBox
from utils.vlm_result import merge_candidate_sections


class OverlapSectionsTests(unittest.TestCase):
    def test_returns_section_when_person_overlaps_enough(self):
        sections = {"A-1": [100, 100, 200, 200]}

        result = compute_overlap_sections([150, 150, 250, 250], sections, min_overlap_ratio=0.05)

        self.assertEqual(result, ["A-1"])

    def test_excludes_section_below_min_overlap_ratio(self):
        sections = {"A-1": [100, 100, 200, 200]}

        result = compute_overlap_sections([195, 195, 205, 205], sections, min_overlap_ratio=0.05)

        self.assertEqual(result, [])

    def test_returns_multiple_overlapped_sections(self):
        sections = {
            "A-1": [100, 100, 200, 200],
            "A-2": [200, 100, 300, 200],
            "B-1": [100, 200, 200, 300],
        }

        result = compute_overlap_sections([150, 120, 260, 190], sections, min_overlap_ratio=0.05)

        self.assertEqual(result, ["A-1", "A-2"])

    def test_handles_empty_or_invalid_inputs(self):
        self.assertEqual(compute_overlap_sections(None, {"A-1": [0, 0, 10, 10]}), [])
        self.assertEqual(compute_overlap_sections([0, 0, 10, 10], {}), [])
        self.assertEqual(compute_overlap_sections([10, 10, 0, 0], {"A-1": [0, 0, 5, 5]}), ["A-1"])
        self.assertEqual(compute_overlap_sections([0, 0, 10, 10], {"bad": [0, 0, 0, 10]}), [])

    def test_accepts_project_bbox_dataclass(self):
        sections = [{"id": "A-1", "bbox": [100, 100, 200, 200]}]

        result = compute_overlap_sections(BBox(x=120, y=120, width=30, height=30), sections)

        self.assertEqual(result, ["A-1"])

    def test_scan_overlap_area_uses_overlap_sections(self):
        result = merge_candidate_sections(
            pose_candidates=["A-1"],
            vlm_result={
                "action": "pickup",
                "candidate_sections": ["B-1"],
                "search_strategy": "scan_overlap_area",
            },
            all_sections=["A-1", "A-2", "B-1", "B-2"],
            overlap_sections=["B-2"],
        )

        self.assertEqual(result, ["A-1", "B-1", "B-2"])

    def test_scan_overlap_area_falls_back_without_overlap_sections(self):
        result = merge_candidate_sections(
            pose_candidates=["A-1"],
            vlm_result={
                "action": "pickup",
                "candidate_sections": ["B-1"],
                "search_strategy": "scan_overlap_area",
            },
            all_sections=["A-1", "A-2", "B-1", "B-2"],
            overlap_sections=[],
        )

        self.assertEqual(result, ["A-1", "A-2", "B-1", "B-2"])


if __name__ == "__main__":
    unittest.main()
