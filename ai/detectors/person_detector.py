# detectors/person_detector.py

from models.schemas import BBox, Detection


class PersonDetector:
    def detect(self, frame) -> list[Detection]:
        """
        현재는 테스트용 더미 데이터 반환.
        나중에 YOLO 모델 추론 코드로 교체할 예정.
        """
        return [
            Detection(
                class_name="person",
                bbox=BBox(x=120, y=200, width=80, height=160),
                confidence=0.92,
            )
        ]