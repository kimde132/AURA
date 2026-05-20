# logic/scope_selector.py
#
# Deprecated runtime-unused module:
# Kept as a compatibility placeholder for the old ScopeSelector flow.
# TODO(deprecated): remove with TOP_N_CANDIDATES when the old scope path is deleted.
# TODO(domain-rename): `full_roi` is a legacy analysis_scope enum value.
# Confirm downstream contracts before renaming it to a plotter-based value.

from config.thresholds import TOP_N_CANDIDATES
from models.schemas import CandidateCell


class ScopeSelector:
    def select(self, candidate_cells: list[CandidateCell]) -> str:
        """
        candidate 결과를 기반으로 분석 범위 결정.
        지금은 단순 규칙 사용.
        """
        if not candidate_cells:
            return "full_roi"

        top_score = candidate_cells[0].score

        if top_score >= 0.85:
            return "single_cell"

        if len(candidate_cells) >= TOP_N_CANDIDATES:
            return "top_n"

        return "full_roi"
