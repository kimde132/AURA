from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from config.thresholds import (
    ARM_DIRECTION_COSINE_THRESHOLD,
    ARM_DIRECTION_SCORE_WEIGHT,
    CANDIDATE_SCORE_GAP_THRESHOLD,
    FRAME_SECTION_SCORE_THRESHOLD,
    FINAL_SECTION_SCORE_THRESHOLD,
    MAX_CANDIDATE_SECTIONS,
    MIN_CONTINUOUS_REACH_SECONDS,
    MIN_SECTION_HIT_COUNT,
    MIN_TOTAL_REACH_SECONDS,
    REACH_SECTION_SCORE_THRESHOLD,
    SHOULDER_SCORING_VISIBILITY_THRESHOLD,
    WRIST_DISTANCE_SCORE_WEIGHT,
    WRIST_INSIDE_SECTION_SCORE,
    WRIST_MEMORY_MAX_MISSING_FRAMES,
    WRIST_SCORING_VISIBILITY_THRESHOLD,
)


ARM_JOINTS = [
    ("left", "left_shoulder", "left_wrist"),
    ("right", "right_shoulder", "right_wrist"),
]

WRIST_KEYS = ("left_wrist", "right_wrist")


@dataclass
class SectionScoreState:
    section_id: str
    current_streak_frames: int = 0
    current_streak_start_time: float = 0.0
    current_streak_duration: float = 0.0
    total_valid_duration: float = 0.0
    total_score: float = 0.0
    hit_count: int = 0
    max_score: float = 0.0
    reasons: set[str] = field(default_factory=set)


class SectionScoreTracker:
    def __init__(self) -> None:
        self.states: dict[str, SectionScoreState] = {}
        self.last_update_time: float | None = None
        self.last_finish_stats: dict[str, int] = self._empty_finish_stats()
        self.wrist_memory: dict[str, dict[str, Any]] = {}
        self.wrist_missing_counts: dict[str, int] = {key: 0 for key in WRIST_KEYS}

    def reset(self) -> None:
        self.states = {}
        self.last_update_time = None
        self.last_finish_stats = self._empty_finish_stats()
        self._reset_wrist_memory()

    def update(self, pose_result: dict, sections: list[dict], now: float) -> dict:
        if not pose_result.get("pose_detected"):
            self._reset_wrist_memory()
            self._reset_streaks()
            self.last_update_time = now
            return {
                "top_section": None,
                "section_scores": [],
                "reach_motion": None,
                "wrist_memory_reused": self._empty_wrist_memory_reused(),
            }

        delta_time = 0.0 if self.last_update_time is None else max(0.0, now - self.last_update_time)
        self.last_update_time = now
        scoring_pose_result, wrist_memory_reused = self._pose_result_with_wrist_memory(pose_result)

        frame_scores = []
        for section in sections:
            section_id = section["id"]
            state = self.states.setdefault(section_id, SectionScoreState(section_id=section_id))
            frame_score, reasons = self._calculate_frame_score(scoring_pose_result, section)

            if frame_score >= FRAME_SECTION_SCORE_THRESHOLD:
                if state.current_streak_frames == 0:
                    state.current_streak_start_time = now

                state.current_streak_frames += 1
                state.current_streak_duration = max(0.0, now - state.current_streak_start_time)
            else:
                state.current_streak_frames = 0
                state.current_streak_start_time = 0.0
                state.current_streak_duration = 0.0

            if state.current_streak_duration >= MIN_CONTINUOUS_REACH_SECONDS:
                state.total_score += frame_score
                state.total_valid_duration += delta_time
                state.hit_count += 1
                state.max_score = max(state.max_score, frame_score)
                state.reasons.update(reasons)
                state.reasons.add("temporal_consistency")

            frame_scores.append(
                {
                    "section_id": section_id,
                    "score": frame_score,
                    "streak_duration": state.current_streak_duration,
                    "reasons": sorted(reasons),
                    "used_hand": getattr(self, "_last_used_hand", None),
                }
            )

        frame_scores.sort(key=lambda item: item["score"], reverse=True)

        return {
            "top_section": frame_scores[0] if frame_scores else None,
            "section_scores": frame_scores,
            "wrist_memory_reused": wrist_memory_reused,
        }

    def finish(self) -> list[dict]:
        raw_candidates = []
        filtered_candidates = []

        for state in self.states.values():
            if state.hit_count <= 0 and state.total_valid_duration <= 0:
                continue

            average_score = state.total_score / max(1, state.hit_count)
            candidate = {
                "section_id": state.section_id,
                "score": round(min(1.0, average_score), 3),
                "total_score": round(state.total_score, 3),
                "total_valid_duration": round(state.total_valid_duration, 3),
                "hit_count": state.hit_count,
                "reason": sorted(state.reasons),
                "passed_final_score_threshold": average_score >= FINAL_SECTION_SCORE_THRESHOLD,
                "gap_to_next": None,
                "cut_by_score_gap": False,
            }
            raw_candidates.append(candidate)

            has_enough_reach = (
                state.total_valid_duration >= MIN_TOTAL_REACH_SECONDS
                or state.hit_count >= MIN_SECTION_HIT_COUNT
            )
            if not has_enough_reach:
                continue
            if average_score < FINAL_SECTION_SCORE_THRESHOLD:
                continue

            filtered_candidates.append(candidate)

        filtered_candidates.sort(
            key=lambda item: (item["score"], item["total_valid_duration"], item["hit_count"]),
            reverse=True,
        )

        gap_cut_applied = False
        gap_cut_index = len(filtered_candidates)
        for index in range(len(filtered_candidates) - 1):
            gap = round(filtered_candidates[index]["score"] - filtered_candidates[index + 1]["score"], 3)
            filtered_candidates[index]["gap_to_next"] = gap
            if gap >= CANDIDATE_SCORE_GAP_THRESHOLD:
                gap_cut_applied = True
                gap_cut_index = index + 1
                for cut_candidate in filtered_candidates[gap_cut_index:]:
                    cut_candidate["cut_by_score_gap"] = True
                break

        gap_cut_candidates = filtered_candidates[:gap_cut_index]
        final_candidates = gap_cut_candidates[:MAX_CANDIDATE_SECTIONS]

        self.last_finish_stats = {
            "raw_count": len(raw_candidates),
            "filtered_count": len(filtered_candidates),
            "final_count": len(final_candidates),
            "score_gap_cut_applied": int(gap_cut_applied),
        }
        return final_candidates

    def _reset_streaks(self) -> None:
        for state in self.states.values():
            state.current_streak_frames = 0
            state.current_streak_start_time = 0.0
            state.current_streak_duration = 0.0

    def _reset_wrist_memory(self) -> None:
        self.wrist_memory = {}
        self.wrist_missing_counts = {key: 0 for key in WRIST_KEYS}

    @staticmethod
    def _empty_wrist_memory_reused() -> dict[str, bool]:
        return {key: False for key in WRIST_KEYS}

    def _pose_result_with_wrist_memory(self, pose_result: dict) -> tuple[dict, dict[str, bool]]:
        scoring_pose_result = dict(pose_result)
        wrist_memory_reused = self._empty_wrist_memory_reused()

        for wrist_key in WRIST_KEYS:
            wrist = pose_result.get(wrist_key)
            if not wrist:
                self.wrist_memory.pop(wrist_key, None)
                self.wrist_missing_counts[wrist_key] = 0
                continue

            wrist_visible = float(wrist.get("visibility", 0.0)) >= WRIST_SCORING_VISIBILITY_THRESHOLD
            if wrist_visible:
                self.wrist_memory[wrist_key] = dict(wrist)
                self.wrist_missing_counts[wrist_key] = 0
                continue

            self.wrist_missing_counts[wrist_key] += 1
            if (
                wrist_key in self.wrist_memory
                and self.wrist_missing_counts[wrist_key] <= WRIST_MEMORY_MAX_MISSING_FRAMES
            ):
                scoring_pose_result[wrist_key] = dict(self.wrist_memory[wrist_key])
                wrist_memory_reused[wrist_key] = True
            elif self.wrist_missing_counts[wrist_key] > WRIST_MEMORY_MAX_MISSING_FRAMES:
                self.wrist_memory.pop(wrist_key, None)

        return scoring_pose_result, wrist_memory_reused

    @staticmethod
    def _empty_finish_stats() -> dict[str, int]:
        return {
            "raw_count": 0,
            "filtered_count": 0,
            "final_count": 0,
            "score_gap_cut_applied": 0,
        }

    def _calculate_frame_score(self, pose_result: dict, section: dict) -> tuple[float, set[str]]:
        section_bbox = section["bbox"]
        best_score = 0.0
        best_reasons: set[str] = set()

        self._last_used_hand = None
        for hand, shoulder_key, wrist_key in ARM_JOINTS:
            shoulder = pose_result.get(shoulder_key)
            wrist = pose_result.get(wrist_key)
            if not shoulder or not wrist:
                continue

            score, reasons = self._calculate_arm_score(shoulder, wrist, section_bbox)
            if score > best_score:
                best_score = score
                best_reasons = reasons
                self._last_used_hand = hand

        return best_score, best_reasons

    def _calculate_arm_score(self, shoulder: dict, wrist: dict, section_bbox: list[int]) -> tuple[float, set[str]]:
        reasons: set[str] = set()
        score = 0.0

        wrist_visible = float(wrist.get("visibility", 0.0)) >= WRIST_SCORING_VISIBILITY_THRESHOLD
        shoulder_visible = float(shoulder.get("visibility", 0.0)) >= SHOULDER_SCORING_VISIBILITY_THRESHOLD

        if wrist_visible:
            if self._point_inside_bbox(int(wrist["x"]), int(wrist["y"]), section_bbox):
                score += WRIST_INSIDE_SECTION_SCORE
                reasons.add("wrist_inside_section")

            distance_score = self._wrist_distance_score(int(wrist["x"]), int(wrist["y"]), section_bbox)
            if distance_score > 0:
                score += distance_score
                reasons.add("wrist_near_section")

        if wrist_visible and shoulder_visible:
            direction_score = self._arm_direction_score(shoulder, wrist, section_bbox)
            if direction_score > 0:
                score += direction_score
                reasons.add("arm_direction_matched")

        return min(1.0, score), reasons

    @staticmethod
    def _point_inside_bbox(x: int, y: int, bbox: list[int]) -> bool:
        x1, y1, x2, y2 = bbox
        return x1 <= x <= x2 and y1 <= y <= y2

    @staticmethod
    def _section_center(bbox: list[int]) -> tuple[float, float]:
        x1, y1, x2, y2 = bbox
        return (x1 + x2) / 2, (y1 + y2) / 2

    def _wrist_distance_score(self, wrist_x: int, wrist_y: int, bbox: list[int]) -> float:
        center_x, center_y = self._section_center(bbox)
        x1, y1, x2, y2 = bbox
        half_diagonal = math.hypot(x2 - x1, y2 - y1) / 2
        if half_diagonal <= 0:
            return 0.0

        distance = math.hypot(wrist_x - center_x, wrist_y - center_y)
        normalized_score = max(0.0, 1.0 - (distance / half_diagonal))
        return normalized_score * WRIST_DISTANCE_SCORE_WEIGHT

    def _arm_direction_score(self, shoulder: dict, wrist: dict, bbox: list[int]) -> float:
        center_x, center_y = self._section_center(bbox)
        arm_vector = (float(wrist["x"]) - float(shoulder["x"]), float(wrist["y"]) - float(shoulder["y"]))
        section_vector = (center_x - float(shoulder["x"]), center_y - float(shoulder["y"]))

        cosine = self._cosine_similarity(arm_vector, section_vector)
        if cosine < ARM_DIRECTION_COSINE_THRESHOLD:
            return 0.0

        normalized = (cosine - ARM_DIRECTION_COSINE_THRESHOLD) / (1.0 - ARM_DIRECTION_COSINE_THRESHOLD)
        return normalized * ARM_DIRECTION_SCORE_WEIGHT

    @staticmethod
    def _cosine_similarity(vector_a: tuple[float, float], vector_b: tuple[float, float]) -> float:
        ax, ay = vector_a
        bx, by = vector_b
        norm_a = math.hypot(ax, ay)
        norm_b = math.hypot(bx, by)
        if norm_a <= 0 or norm_b <= 0:
            return 0.0

        return (ax * bx + ay * by) / (norm_a * norm_b)
