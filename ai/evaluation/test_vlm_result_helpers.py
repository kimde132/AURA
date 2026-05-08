import sys
import unittest
from pathlib import Path


AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from utils.vlm_result import merge_candidate_sections, normalize_section_id, normalize_vlm_result


class VLMResultHelperTests(unittest.TestCase):
    def test_legacy_output_is_converted(self):
        result = normalize_vlm_result({"section": 2, "action": "pickup"}, ["A-1", "A-2", "B-1"])

        self.assertEqual(result["action"], "pickup")
        self.assertEqual(result["candidate_sections"], ["A-2"])
        self.assertEqual(result["occlusion_level"], "low")
        self.assertEqual(result["search_strategy"], "use_candidates")
        self.assertEqual(result["confidence"], 0.0)

    def test_legacy_number_without_mapping_is_preserved_as_string(self):
        result = normalize_vlm_result({"section": 2, "action": "pickup"})
        self.assertEqual(result["candidate_sections"], ["2"])

    def test_none_action_forces_ignore_and_empty_candidates(self):
        result = normalize_vlm_result(
            {
                "action": "None",
                "candidate_sections": ["Sec 1"],
                "search_strategy": "use_candidates",
            }
        )

        self.assertEqual(result["candidate_sections"], [])
        self.assertEqual(result["search_strategy"], "ignore")

    def test_section_string_normalization(self):
        self.assertEqual(normalize_section_id("A-1"), "A-1")
        self.assertEqual(normalize_section_id("B-1"), "B-1")
        self.assertEqual(normalize_section_id("2", ["A-1", "A-2"]), "A-2")

        result = normalize_vlm_result(
            {
                "action": "pickup",
                "candidate_sections": ["A-1", "B-1", 3, "A-1"],
            },
            ["A-1", "A-2", "B-1"],
        )
        self.assertEqual(result["candidate_sections"], ["A-1", "B-1"])

    def test_expand_candidates_adds_neighbors(self):
        result = normalize_vlm_result(
            {
                "action": "pickup",
                "candidate_sections": ["B-1"],
                "search_strategy": "expand_candidates",
            }
        )

        merged = merge_candidate_sections(
            pose_candidates=[],
            vlm_result=result,
            all_sections=["A-1", "A-2", "B-1", "B-2"],
        )

        self.assertEqual(merged, ["A-2", "B-1", "B-2"])

    def test_scan_all_sections_returns_all_sections(self):
        result = normalize_vlm_result(
            {
                "action": "pickup",
                "candidate_sections": [],
                "occlusion_level": "high",
                "search_strategy": "scan_all_sections",
            }
        )

        merged = merge_candidate_sections(
            pose_candidates=["A-2"],
            vlm_result=result,
            all_sections=["A-1", "A-2", "B-1", "B-2"],
        )

        self.assertEqual(merged, ["A-1", "A-2", "B-1", "B-2"])


if __name__ == "__main__":
    unittest.main()
