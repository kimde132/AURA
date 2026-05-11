# detectors/tracker.py
#
# Runtime unused / future tracker placeholder:
# The current pipeline selects a primary detection directly and does not import Tracker.

from models.schemas import Detection, Track


class Tracker:
    def update(self, detections: list[Detection]) -> list[Track]:
        """
        현재는 간단히 detection마다 person_id를 붙여줌.
        나중에 ByteTrack/SORT 등으로 교체 가능.
        """
        tracks = []

        for index, detection in enumerate(detections, start=1):
            tracks.append(
                Track(
                    person_id=f"P-{index:02d}",
                    bbox=detection.bbox,
                    track_confidence=detection.confidence,
                )
            )

        return tracks
