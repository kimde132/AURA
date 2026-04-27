# logic/exit_judge.py

from config.thresholds import EXIT_DWELL_SECONDS


class ExitJudge:
    def is_exited(self, roi_overlap: float, outside_time: float) -> bool:
        """
        ROI와 겹침이 0이고 일정 시간 이상 유지되면 이탈로 판단.
        """
        return roi_overlap == 0.0 and outside_time >= EXIT_DWELL_SECONDS