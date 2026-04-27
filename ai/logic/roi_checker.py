# logic/roi_checker.py

from models.schemas import Track


class ROIChecker:
    def calculate_overlap(self, track: Track) -> float:
        """
        현재는 테스트용 고정 overlap 값 반환.
        나중에 bbox와 ROI 좌표를 실제 계산하도록 수정 예정.
        """
        return 0.45