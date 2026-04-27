# detectors/pose_estimator.py

class PoseEstimator:
    def estimate(self, frame, track) -> dict:
        """
        현재는 테스트용 포즈 결과 반환.
        나중에 MediaPipe Pose 결과로 교체 예정.
        """
        return {
            "motion_detected": True,
            "left_wrist": {"x": 210, "y": 155},
            "right_wrist": {"x": 245, "y": 160},
        }