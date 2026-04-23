# logic/candidate_estimator.py

from models.schemas import CandidateCell


class CandidateEstimator:
    def estimate(self, pose_result: dict) -> list[CandidateCell]:
        """
        현재는 테스트용 candidate cell 반환.
        나중에 손목 위치 / 팔 방향 / 체류 패턴 기반 규칙 로직으로 교체 예정.
        """
        return [
            CandidateCell(cell_id="CELL-01", score=0.91, rank=1),
            CandidateCell(cell_id="CELL-02", score=0.62, rank=2),
        ]