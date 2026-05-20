import unittest
from unittest.mock import patch

from logic.section_score_tracker import SectionScoreState, SectionScoreTracker


def make_state(section_id, average_score, hit_count=3, duration=0.5):
    return SectionScoreState(
        section_id=section_id,
        total_score=average_score * hit_count,
        total_valid_duration=duration,
        hit_count=hit_count,
        reasons={"test"},
    )


class SectionScoreTrackerFinishTest(unittest.TestCase):
    def test_wrist_memory_reuses_wrist_for_short_gaps_only(self):
        tracker = SectionScoreTracker()
        sections = [{"id": "S-1", "bbox": [0, 0, 100, 100]}]
        visible_pose = {
            "pose_detected": True,
            "left_shoulder": {"x": 0, "y": 50, "visibility": 0.8},
            "left_wrist": {"x": 50, "y": 50, "visibility": 0.8},
        }
        low_wrist_pose = {
            "pose_detected": True,
            "left_shoulder": {"x": 0, "y": 50, "visibility": 0.8},
            "left_wrist": {"x": 50, "y": 50, "visibility": 0.1},
        }

        first = tracker.update(visible_pose, sections, now=0.0)
        second = tracker.update(low_wrist_pose, sections, now=0.1)
        third = tracker.update(low_wrist_pose, sections, now=0.2)
        fourth = tracker.update(low_wrist_pose, sections, now=0.3)

        self.assertFalse(first["wrist_memory_reused"]["left_wrist"])
        self.assertTrue(second["wrist_memory_reused"]["left_wrist"])
        self.assertTrue(third["wrist_memory_reused"]["left_wrist"])
        self.assertFalse(fourth["wrist_memory_reused"]["left_wrist"])
        self.assertGreater(second["top_section"]["score"], 0)
        self.assertGreater(third["top_section"]["score"], 0)
        self.assertEqual(fourth["top_section"]["score"], 0)

    def test_wrist_memory_resets_when_pose_is_missing_or_tracker_resets(self):
        tracker = SectionScoreTracker()
        sections = [{"id": "S-1", "bbox": [0, 0, 100, 100]}]
        visible_pose = {
            "pose_detected": True,
            "left_shoulder": {"x": 0, "y": 50, "visibility": 0.8},
            "left_wrist": {"x": 50, "y": 50, "visibility": 0.8},
        }
        low_wrist_pose = {
            "pose_detected": True,
            "left_shoulder": {"x": 0, "y": 50, "visibility": 0.8},
            "left_wrist": {"x": 50, "y": 50, "visibility": 0.1},
        }

        tracker.update(visible_pose, sections, now=0.0)
        tracker.update({"pose_detected": False}, sections, now=0.1)
        after_pose_missing = tracker.update(low_wrist_pose, sections, now=0.2)

        tracker.update(visible_pose, sections, now=0.3)
        tracker.reset()
        after_reset = tracker.update(low_wrist_pose, sections, now=0.4)

        self.assertFalse(after_pose_missing["wrist_memory_reused"]["left_wrist"])
        self.assertEqual(after_pose_missing["top_section"]["score"], 0)
        self.assertFalse(after_reset["wrist_memory_reused"]["left_wrist"])
        self.assertEqual(after_reset["top_section"]["score"], 0)

    def test_wrist_scoring_visibility_threshold_is_lower_than_shoulder_threshold(self):
        tracker = SectionScoreTracker()
        section = {"id": "S-1", "bbox": [0, 0, 100, 100]}

        usable_wrist_score, usable_wrist_reasons = tracker._calculate_frame_score(
            {
                "pose_detected": True,
                "left_shoulder": {"x": 0, "y": 50, "visibility": 0.6},
                "left_wrist": {"x": 50, "y": 50, "visibility": 0.4},
            },
            section,
        )
        low_wrist_score, low_wrist_reasons = tracker._calculate_frame_score(
            {
                "pose_detected": True,
                "left_shoulder": {"x": 0, "y": 50, "visibility": 0.6},
                "left_wrist": {"x": 50, "y": 50, "visibility": 0.2},
            },
            section,
        )
        low_shoulder_score, low_shoulder_reasons = tracker._calculate_frame_score(
            {
                "pose_detected": True,
                "left_shoulder": {"x": 0, "y": 50, "visibility": 0.4},
                "left_wrist": {"x": 50, "y": 50, "visibility": 0.4},
            },
            section,
        )

        self.assertGreater(usable_wrist_score, 0)
        self.assertIn("wrist_inside_section", usable_wrist_reasons)
        self.assertEqual(low_wrist_score, 0)
        self.assertEqual(low_wrist_reasons, set())
        self.assertGreater(low_shoulder_score, 0)
        self.assertIn("wrist_inside_section", low_shoulder_reasons)
        self.assertNotIn("arm_direction_matched", low_shoulder_reasons)

    def test_excludes_candidates_below_final_score_threshold(self):
        tracker = SectionScoreTracker()
        tracker.states = {
            "A-1": make_state("A-1", average_score=0.49, hit_count=10, duration=2.0),
            "A-2": make_state("A-2", average_score=0.60, hit_count=3, duration=0.5),
        }

        candidates = tracker.finish()

        self.assertEqual([candidate["section_id"] for candidate in candidates], ["A-2"])
        self.assertEqual(tracker.last_finish_stats["raw_count"], 2)
        self.assertEqual(tracker.last_finish_stats["filtered_count"], 1)
        self.assertEqual(tracker.last_finish_stats["final_count"], 1)

    def test_keeps_duration_or_hit_count_as_reach_condition(self):
        tracker = SectionScoreTracker()
        tracker.states = {
            "duration-only": make_state("duration-only", average_score=0.70, hit_count=1, duration=0.6),
            "hit-only": make_state("hit-only", average_score=0.65, hit_count=3, duration=0.1),
            "neither": make_state("neither", average_score=0.90, hit_count=1, duration=0.1),
        }

        candidates = tracker.finish()

        self.assertEqual(
            [candidate["section_id"] for candidate in candidates],
            ["duration-only", "hit-only"],
        )

    def test_applies_first_large_score_gap(self):
        tracker = SectionScoreTracker()
        tracker.states = {
            "A-1": make_state("A-1", average_score=0.92),
            "A-2": make_state("A-2", average_score=0.89),
            "A-3": make_state("A-3", average_score=0.86),
            "A-4": make_state("A-4", average_score=0.60),
            "A-5": make_state("A-5", average_score=0.58),
        }

        candidates = tracker.finish()

        self.assertEqual([candidate["section_id"] for candidate in candidates], ["A-1", "A-2", "A-3"])
        self.assertEqual(candidates[2]["gap_to_next"], 0.26)
        self.assertEqual(tracker.last_finish_stats["score_gap_cut_applied"], 1)

    def test_applies_max_candidate_sections_after_gap_cut(self):
        tracker = SectionScoreTracker()
        tracker.states = {
            f"A-{index}": make_state(f"A-{index}", average_score=0.90 - index * 0.01)
            for index in range(6)
        }

        with patch("logic.section_score_tracker.MAX_CANDIDATE_SECTIONS", 5):
            candidates = tracker.finish()

        self.assertEqual(len(candidates), 5)
        self.assertEqual(tracker.last_finish_stats["filtered_count"], 6)
        self.assertEqual(tracker.last_finish_stats["final_count"], 5)

    def test_handles_zero_and_one_candidate(self):
        tracker = SectionScoreTracker()
        self.assertEqual(tracker.finish(), [])
        self.assertEqual(tracker.last_finish_stats["final_count"], 0)

        tracker.states = {"A-1": make_state("A-1", average_score=0.75)}
        candidates = tracker.finish()

        self.assertEqual(len(candidates), 1)
        self.assertIsNone(candidates[0]["gap_to_next"])


if __name__ == "__main__":
    unittest.main()
