from __future__ import annotations

from dataclasses import dataclass, field

from config.thresholds import MIN_CONTINUOUS_REACH_SECONDS, REACH_SECTION_SCORE_THRESHOLD
from logic.section_score_tracker import SectionScoreTracker


@dataclass
class MotionTriggerState:
    triggered_sections: set[str] = field(default_factory=set)


class MotionTrigger:
    def __init__(self) -> None:
        self.tracker = SectionScoreTracker()
        self.state = MotionTriggerState()

    def reset(self) -> None:
        self.tracker.reset()
        self.state = MotionTriggerState()

    def update(self, pose_result: dict, sections: list[dict], now: float) -> dict:
        update_result = self.tracker.update(pose_result=pose_result, sections=sections, now=now)
        top_section = update_result.get("top_section")

        if top_section is None:
            return self._empty_result()

        section_id = top_section["section_id"]
        confidence = float(top_section["score"])
        streak_duration = float(top_section["streak_duration"])

        if (
            confidence >= REACH_SECTION_SCORE_THRESHOLD
            and streak_duration >= MIN_CONTINUOUS_REACH_SECONDS
            and section_id not in self.state.triggered_sections
        ):
            self.state.triggered_sections.add(section_id)
            return {
                "triggered": True,
                "trigger_type": "reach_motion",
                "confidence": confidence,
                "target_section_id": section_id,
                "used_hand": top_section.get("used_hand"),
                "duration": streak_duration,
                "reason": top_section["reasons"] + ["temporal_consistency"],
            }

        return self._empty_result()

    @staticmethod
    def _empty_result() -> dict:
        return {
            "triggered": False,
            "trigger_type": None,
            "confidence": 0.0,
            "target_section_id": None,
            "used_hand": None,
            "reason": [],
        }
