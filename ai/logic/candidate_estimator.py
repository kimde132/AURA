from __future__ import annotations

from logic.section_score_tracker import SectionScoreTracker
from models.schemas import CandidateCell


class CandidateEstimator:
    def __init__(self) -> None:
        self.tracker = SectionScoreTracker()
        self.session_active = False
        self.session_started_at: float | None = None
        self.last_finish_stats = dict(self.tracker.last_finish_stats)

    def start_session(self, now: float) -> None:
        self.tracker.reset()
        self.last_finish_stats = dict(self.tracker.last_finish_stats)
        self.session_active = True
        self.session_started_at = now

    def update_session(self, pose_result: dict, sections: list[dict], now: float) -> dict:
        if not self.session_active:
            return {"top_section": None}

        return self.tracker.update(pose_result=pose_result, sections=sections, now=now)

    def finish_session(self) -> list[dict]:
        if not self.session_active:
            return []

        candidates = self.tracker.finish()
        self.last_finish_stats = dict(self.tracker.last_finish_stats)
        self.reset_session()
        return candidates

    def reset_session(self) -> None:
        self.tracker.reset()
        self.session_active = False
        self.session_started_at = None

    def estimate(self, pose_result: dict) -> list[CandidateCell]:
        return []
