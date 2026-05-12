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
