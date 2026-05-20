import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from tools.vlm import extract_json_from_output
from utils.vlm_result import merge_candidate_sections, normalize_section_id, normalize_vlm_result
from utils.vlm_task import run_vlm_analysis, run_vlm_analysis_sync, vlm_queue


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

    def test_empty_candidates_are_valid_for_scan_strategies(self):
        overlap_result = normalize_vlm_result(
            {
                "action": "pickup",
                "candidate_sections": [],
                "occlusion_level": "high",
                "search_strategy": "scan_overlap_area",
                "confidence": 0.45,
            },
            ["S-1", "S-2"],
        )
        all_sections_result = normalize_vlm_result(
            {
                "action": "restock",
                "candidate_sections": [],
                "occlusion_level": "high",
                "search_strategy": "scan_all_sections",
                "confidence": 0.35,
            },
            ["S-1", "S-2"],
        )

        self.assertEqual(overlap_result["candidate_sections"], [])
        self.assertEqual(overlap_result["search_strategy"], "scan_overlap_area")
        self.assertEqual(all_sections_result["candidate_sections"], [])
        self.assertEqual(all_sections_result["search_strategy"], "scan_all_sections")

    def test_reason_is_optional_in_vlm_json(self):
        result = normalize_vlm_result(
            {
                "action": "pickup",
                "candidate_sections": ["S-1"],
                "occlusion_level": "medium",
                "search_strategy": "use_candidates",
                "confidence": 0.7,
            },
            ["S-1", "S-2"],
        )

        self.assertEqual(result["candidate_sections"], ["S-1"])
        self.assertEqual(result["reason"], "")

    def test_extract_json_from_answer_without_think(self):
        output = (
            '<answer>{"action":"pickup","candidate_sections":["S-1"],'
            '"occlusion_level":"medium","search_strategy":"use_candidates","confidence":0.7}</answer>'
        )

        result = json.loads(extract_json_from_output(output))

        self.assertEqual(result["candidate_sections"], ["S-1"])
        self.assertEqual(result["reason"], "")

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

    def test_merge_is_independent_of_reason_field(self):
        with_reason = merge_candidate_sections(
            pose_candidates=[],
            vlm_result={
                "action": "pickup",
                "candidate_sections": ["B-1"],
                "search_strategy": "expand_candidates",
                "reason": "debug only",
            },
            all_sections=["A-1", "A-2", "B-1", "B-2"],
        )
        without_reason = merge_candidate_sections(
            pose_candidates=[],
            vlm_result={
                "action": "pickup",
                "candidate_sections": ["B-1"],
                "search_strategy": "expand_candidates",
            },
            all_sections=["A-1", "A-2", "B-1", "B-2"],
        )

        self.assertEqual(with_reason, without_reason)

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

    def test_scan_overlap_area_uses_overlap_when_vlm_candidates_empty(self):
        result = normalize_vlm_result(
            {
                "action": "pickup",
                "candidate_sections": [],
                "occlusion_level": "high",
                "search_strategy": "scan_overlap_area",
            }
        )

        merged = merge_candidate_sections(
            pose_candidates=[],
            vlm_result=result,
            all_sections=["A-1", "A-2", "B-1", "B-2"],
            overlap_sections=["A-1", "A-2"],
        )

        self.assertEqual(merged, ["A-1", "A-2"])

    def test_sync_vlm_result_is_final_candidate_payload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "utils.vlm_task.analyze_video",
                return_value='{"action":"pickup","candidate_sections":["B-1"],'
                '"search_strategy":"expand_candidates","confidence":0.74}',
            ):
                payload = run_vlm_analysis_sync(
                    vlm_model=None,
                    vlm_processor=None,
                    video_path=str(Path(temp_dir) / "sample.mp4"),
                    person_id="test",
                    result_dir=temp_dir,
                    pose_candidates=["A-1"],
                    all_sections=["A-1", "A-2", "B-1", "B-2"],
                )
                merge_file = Path(temp_dir) / "sample_candidate_merge.json"
                self.assertTrue(merge_file.exists())
                saved_payload = json.loads(merge_file.read_text(encoding="utf-8"))

        self.assertEqual(payload["pose_candidate_sections"], ["A-1"])
        self.assertEqual(payload["vlm_candidate_sections"], ["B-1"])
        self.assertEqual(payload["final_candidate_sections"], ["A-1", "A-2", "B-1", "B-2"])
        self.assertEqual(saved_payload["final_candidate_sections"], payload["final_candidate_sections"])
        self.assertEqual(payload["merge_strategy"], "expand_candidates")
        self.assertTrue(payload["vlm_used_for_final_candidates"])
        self.assertFalse(payload["vlm_fallback_used"])

    def test_sync_scan_overlap_area_records_overlap_sections(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "utils.vlm_task.analyze_video",
                return_value='{"action":"pickup","candidate_sections":["B-1"],'
                '"search_strategy":"scan_overlap_area","confidence":0.74}',
            ):
                payload = run_vlm_analysis_sync(
                    vlm_model=None,
                    vlm_processor=None,
                    video_path=str(Path(temp_dir) / "sample.mp4"),
                    person_id="test",
                    result_dir=temp_dir,
                    pose_candidates=["A-1"],
                    all_sections=["A-1", "A-2", "B-1", "B-2"],
                    overlap_sections=["B-2"],
                )
                merge_file = Path(temp_dir) / "sample_candidate_merge.json"
                self.assertTrue(merge_file.exists())
                saved_payload = json.loads(merge_file.read_text(encoding="utf-8"))

        self.assertEqual(payload["overlap_sections"], ["B-2"])
        self.assertEqual(payload["final_candidate_sections"], ["A-1", "B-1", "B-2"])
        self.assertEqual(saved_payload["overlap_sections"], ["B-2"])
        self.assertFalse(payload["overlap_area_fallback_used"])

    def test_sync_scan_overlap_area_allows_empty_vlm_candidates(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "utils.vlm_task.analyze_video",
                return_value='{"action":"pickup","candidate_sections":[],'
                '"occlusion_level":"high","search_strategy":"scan_overlap_area","confidence":0.45}',
            ):
                payload = run_vlm_analysis_sync(
                    vlm_model=None,
                    vlm_processor=None,
                    video_path=str(Path(temp_dir) / "sample.mp4"),
                    person_id="test",
                    result_dir=temp_dir,
                    pose_candidates=[],
                    all_sections=["A-1", "A-2", "B-1", "B-2"],
                    overlap_sections=["A-1", "A-2"],
                )

        self.assertEqual(payload["vlm_candidate_sections"], [])
        self.assertEqual(payload["overlap_sections"], ["A-1", "A-2"])
        self.assertEqual(payload["final_candidate_sections"], ["A-1", "A-2"])
        self.assertEqual(payload["merge_strategy"], "scan_overlap_area")
        self.assertTrue(payload["vlm_used_for_final_candidates"])

    def test_sync_vlm_failure_falls_back_to_pose_candidates(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch("utils.vlm_task.analyze_video", side_effect=RuntimeError("boom")):
                payload = run_vlm_analysis_sync(
                    vlm_model=None,
                    vlm_processor=None,
                    video_path=str(Path(temp_dir) / "sample.mp4"),
                    person_id="test",
                    result_dir=temp_dir,
                    pose_candidates=["A-1"],
                    all_sections=["A-1", "A-2"],
                )
                merge_file = Path(temp_dir) / "sample_candidate_merge.json"
                self.assertTrue(merge_file.exists())
                saved_payload = json.loads(merge_file.read_text(encoding="utf-8"))

        self.assertEqual(payload["final_candidate_sections"], ["A-1"])
        self.assertEqual(saved_payload["final_candidate_sections"], ["A-1"])
        self.assertEqual(payload["merge_strategy"], "ignore")
        self.assertFalse(payload["vlm_used_for_final_candidates"])
        self.assertTrue(payload["vlm_fallback_used"])

    def test_async_vlm_calls_completion_callback_with_event_id(self):
        completed = []
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "utils.vlm_task.analyze_video",
                return_value='{"action":"pickup","candidate_sections":["A-2"],'
                '"search_strategy":"use_candidates","confidence":0.8}',
            ):
                run_vlm_analysis(
                    vlm_model=None,
                    vlm_processor=None,
                    video_path=str(Path(temp_dir) / "sample.mp4"),
                    person_id="test",
                    result_dir=temp_dir,
                    pose_candidates=["A-1"],
                    all_sections=["A-1", "A-2"],
                    event_metadata={"plotter_id": "plotter-001"},
                    event_id="event-test",
                    on_complete=lambda event_id, payload: completed.append((event_id, payload)),
                )
                vlm_queue.join()

        self.assertEqual(completed[0][0], "event-test")
        self.assertEqual(completed[0][1]["plotter_id"], "plotter-001")
        self.assertEqual(completed[0][1]["final_candidate_sections"], ["A-1", "A-2"])


if __name__ == "__main__":
    unittest.main()
