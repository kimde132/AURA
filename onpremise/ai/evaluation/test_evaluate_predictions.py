import tempfile
import unittest
from pathlib import Path

from evaluation.evaluate_predictions import (
    debug_evaluate_prediction_log,
    evaluate_final_events,
    parse_candidate_sections,
    parse_optional_seconds,
    read_final_events,
)


class EvaluatePredictionsTest(unittest.TestCase):
    def test_parse_candidate_sections_keeps_labels(self):
        self.assertEqual(parse_candidate_sections("A-1,A-2"), ["A-1", "A-2"])
        self.assertEqual(parse_candidate_sections('["A-1", "A-2"]'), ["A-1", "A-2"])
        self.assertEqual(parse_candidate_sections("NONE"), [])

    def test_parse_optional_seconds_supports_numeric_and_timestamp_values(self):
        cases = {
            "": None,
            "18": 18.0,
            "18.5": 18.5,
            "00:18": 18.0,
            "01:16": 76.0,
            "01:02.5": 62.5,
            "00:01:18": 78.0,
            "00:01:18.5": 78.5,
        }

        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(parse_optional_seconds(value), expected)

    def test_parse_optional_seconds_raises_clear_error_for_invalid_values(self):
        with self.assertRaisesRegex(ValueError, "Invalid time value 'bad'"):
            parse_optional_seconds("bad")

    def test_evaluate_final_events_uses_final_candidate_sections(self):
        events = [
            {
                "event_id": "event_1",
                "pose_candidate_sections": ["A-1"],
                "vlm_candidate_sections": ["A-2"],
                "final_candidate_sections": ["A-1", "A-2", "B-1"],
                "vlm_search_strategy": "expand_neighbors",
                "vlm_occlusion_level": "medium",
                "vlm_confidence": 0.8,
                "vlm_fallback_used": False,
                "vlm_result": {"action": "pickup"},
            }
        ]
        ground_truth = [
            {
                "event_id": "event_1",
                "true_sections": '["A-2"]',
                "true_action": "pickup",
            }
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["summary"]["total_events"], 1)
        self.assertEqual(result["summary"]["hit_count"], 1)
        self.assertEqual(result["summary"]["recall"], 1.0)
        self.assertEqual(result["events"][0]["candidate_count"], 3)
        self.assertEqual(result["events"][0]["extra_candidate_count"], 2)
        self.assertTrue(result["events"][0]["action_hit"])

    def test_multi_true_sections_hit_requires_all_truth_sections_in_candidates(self):
        cases = [
            (["S-1", "S-2", "S-3"], ["S-1", "S-2", "S-4"], False),
            (["S-1", "S-2", "S-3"], ["S-1", "S-2", "S-3", "S-4"], True),
            (["S-2"], ["S-1", "S-2", "S-3"], True),
        ]

        for true_sections, final_candidate_sections, expected_hit in cases:
            with self.subTest(true_sections=true_sections, final_candidate_sections=final_candidate_sections):
                result = evaluate_final_events(
                    [{"event_id": "event_1", "final_candidate_sections": final_candidate_sections}],
                    [{"event_id": "event_1", "true_sections": true_sections}],
                )

                self.assertEqual(result["events"][0]["hit"], expected_hit)

    def test_legacy_interval_ground_truth_uses_exit_rows_for_final_events(self):
        events = [
            {
                "event_id": "event_1",
                "final_candidate_sections": ["Sec 2"],
                "vlm_search_strategy": "ignore",
            }
        ]
        ground_truth = [
            {"event_type": "ENTER", "expected_section": "NONE", "video_path": "sample.mp4"},
            {"event_type": "EXIT", "expected_section": "Sec 2", "video_path": "sample.mp4"},
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["summary"]["total_events"], 1)
        self.assertEqual(result["events"][0]["true_sections"], ["Sec 2"])
        self.assertTrue(result["events"][0]["hit"])

    def test_evaluate_final_events_matches_by_source_video_path(self):
        events = [
            {
                "event_id": "runtime_event",
                "video_name": "other.mp4",
                "source_video_path": "test_videos/source_match.mp4",
                "final_candidate_sections": ["A-3"],
            }
        ]
        ground_truth = [
            {
                "source_video_path": "test_videos/source_match.mp4",
                "true_sections": "A-3",
            }
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["summary"]["hit_count"], 1)
        self.assertEqual(result["events"][0]["source_video_path"], "test_videos/source_match.mp4")

    def test_matches_multiple_events_by_video_name_event_index_once(self):
        events = [
            {"event_id": "event_300_b", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-3"]},
            {"event_id": "event_100_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-1"]},
            {"event_id": "event_200_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-2"]},
        ]
        ground_truth = [
            {"video_name": "01_baseline.mp4", "event_index": "1", "true_sections": "S-1"},
            {"video_name": "01_baseline.mp4", "event_index": "2", "true_sections": "S-2"},
            {"video_name": "01_baseline.mp4", "event_index": "3", "true_sections": "S-3"},
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["summary"]["total_events"], 3)
        self.assertEqual(result["summary"]["matched_event_count"], 3)
        self.assertEqual(result["summary"]["hit_count"], 3)
        self.assertEqual(
            [event["event_id"] for event in result["events"]],
            ["event_100_a", "event_200_a", "event_300_b"],
        )
        self.assertEqual(
            [event["match_method"] for event in result["events"]],
            ["video_name_event_index", "video_name_event_index", "video_name_event_index"],
        )
        self.assertEqual(len({event["event_id"] for event in result["events"]}), 3)

    def test_missing_event_when_ground_truth_has_more_rows_than_final_events(self):
        events = [
            {"event_id": "event_100_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-1"]},
            {"event_id": "event_200_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-2"]},
        ]
        ground_truth = [
            {"video_name": "01_baseline.mp4", "event_index": "1", "true_sections": "S-1"},
            {"video_name": "01_baseline.mp4", "event_index": "2", "true_sections": "S-2"},
            {"video_name": "01_baseline.mp4", "event_index": "3", "true_sections": "S-3"},
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["summary"]["total_events"], 3)
        self.assertEqual(result["summary"]["matched_event_count"], 2)
        self.assertEqual(result["summary"]["missing_event_count"], 1)
        self.assertTrue(result["events"][2]["missing_event"])
        self.assertEqual(result["events"][2]["match_method"], "missing_event")

    def test_extra_predicted_event_count_when_more_final_events_than_ground_truth(self):
        events = [
            {"event_id": "event_100_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-1"]},
            {"event_id": "event_200_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-2"]},
            {"event_id": "event_300_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-3"]},
        ]
        ground_truth = [
            {"video_name": "01_baseline.mp4", "event_index": "1", "true_sections": "S-1"},
            {"video_name": "01_baseline.mp4", "event_index": "2", "true_sections": "S-2"},
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["summary"]["total_events"], 2)
        self.assertEqual(result["summary"]["extra_predicted_event_count"], 1)
        self.assertTrue(result["events"][2]["extra_predicted_event"])
        self.assertEqual(result["events"][2]["match_method"], "extra_predicted_event")

    def test_event_id_matching_takes_priority_over_event_index(self):
        events = [
            {"event_id": "event_100_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-1"]},
            {"event_id": "event_200_a", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-2"]},
        ]
        ground_truth = [
            {
                "event_id": "event_200_a",
                "video_name": "01_baseline.mp4",
                "event_index": "1",
                "true_sections": "S-2",
            }
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["events"][0]["event_id"], "event_200_a")
        self.assertEqual(result["events"][0]["match_method"], "event_id")
        self.assertTrue(result["events"][0]["hit"])

    def test_event_id_timestamp_sorting_for_event_index_matching(self):
        events = [
            {"event_id": "event_300_z", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-3"]},
            {"event_id": "event_100_z", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-1"]},
            {"event_id": "event_200_z", "video_name": "01_baseline.mp4", "final_candidate_sections": ["S-2"]},
        ]
        ground_truth = [
            {"video_name": "01_baseline.mp4", "event_index": "2", "true_sections": "S-2"},
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["events"][0]["event_id"], "event_200_z")
        self.assertEqual(result["events"][0]["gt_event_index"], 2)
        self.assertTrue(result["events"][0]["hit"])

    def test_final_event_index_matching_does_not_depend_on_timestamp_order(self):
        events = [
            {
                "event_id": "event_300_z",
                "video_name": "01_baseline.mp4",
                "event_index": 1,
                "final_candidate_sections": ["S-1"],
            },
            {
                "event_id": "event_100_z",
                "video_name": "01_baseline.mp4",
                "event_index": 2,
                "final_candidate_sections": ["S-2"],
            },
        ]
        ground_truth = [
            {"video_name": "01_baseline.mp4", "event_index": "2", "true_sections": "S-2"},
        ]

        result = evaluate_final_events(events, ground_truth)

        self.assertEqual(result["events"][0]["event_id"], "event_100_z")
        self.assertEqual(result["events"][0]["final_event_index"], 2)
        self.assertEqual(result["events"][0]["match_method"], "video_name_event_index")
        self.assertTrue(result["events"][0]["hit"])

    def test_read_final_events_from_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "event_1_final_event.json"
            path.write_text('{"final_candidate_sections": ["A-1"]}\n', encoding="utf-8")

            events = read_final_events(Path(temp_dir))

        self.assertEqual(events[0]["event_id"], "event_1")
        self.assertEqual(events[0]["final_candidate_sections"], ["A-1"])

    def test_frame_log_debug_evaluation_still_works(self):
        predictions = [
            {
                "frame_idx": "1",
                "timestamp_sec": "1.0",
                "candidate_sections": '["A-1"]',
                "top_section": '{"section_id": "A-1"}',
                "fallback_used": "false",
            }
        ]
        ground_truth = [
            {
                "scenario": "debug",
                "video_path": "sample.mp4",
                "start_sec": "0.0",
                "end_sec": "2.0",
                "event_type": "APPROACH_CONFIRMED",
                "expected_section": "A-1",
                "expected_candidate_sections": '["A-1"]',
                "expected_fallback": "false",
            }
        ]

        result = debug_evaluate_prediction_log(predictions, ground_truth)

        self.assertEqual(result["mode"], "frame-log-debug")
        self.assertEqual(result["metrics"]["candidate_hit_rate"], 1.0)
        self.assertEqual(result["metrics"]["top1_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
