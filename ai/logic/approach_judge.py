# logic/approach_judge.py

from config.thresholds import APPROACH_DWELL_SECONDS, ROI_OVERLAP_THRESHOLD


class ApproachJudge:
    def is_approached(self, roi_overlap: float, dwell_time: float, motion_detected: bool) -> bool:
        """
        접근 확정 조건:
        1) 모션 감지 시 즉시 접근 확정
        2) 모션이 없더라도 ROI 안에서 일정 시간 이상 체류하면 접근 확정
        """
        if roi_overlap < ROI_OVERLAP_THRESHOLD:
            return False

        if motion_detected:
            return True

        return dwell_time >= APPROACH_DWELL_SECONDS