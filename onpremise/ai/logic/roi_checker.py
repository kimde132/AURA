import cv2

from config.calibration_loader import load_calibration
from config.thresholds import ROI_OVERLAP_THRESHOLD
from models.schemas import BBox


class ROIChecker:
    def __init__(self) -> None:
        calibration = load_calibration()
        self.roi_x1, self.roi_y1, self.roi_x2, self.roi_y2 = calibration["roi"]["bbox"]

    def draw_roi(self, frame) -> None:
        cv2.rectangle(
            frame,
            (self.roi_x1, self.roi_y1),
            (self.roi_x2, self.roi_y2),
            (0, 255, 0),
            2,
        )
        cv2.putText(
            frame,
            "ROI",
            (self.roi_x1, max(25, self.roi_y1 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2,
        )

    def calculate_overlap_ratio(self, bbox: BBox) -> float:
        bbox_x1 = bbox.x
        bbox_y1 = bbox.y
        bbox_x2 = bbox.x + bbox.width
        bbox_y2 = bbox.y + bbox.height

        overlap_x1 = max(bbox_x1, self.roi_x1)
        overlap_y1 = max(bbox_y1, self.roi_y1)
        overlap_x2 = min(bbox_x2, self.roi_x2)
        overlap_y2 = min(bbox_y2, self.roi_y2)

        overlap_width = max(0, overlap_x2 - overlap_x1)
        overlap_height = max(0, overlap_y2 - overlap_y1)
        overlap_area = overlap_width * overlap_height

        bbox_area = bbox.width * bbox.height
        if bbox_area <= 0:
            return 0.0

        return overlap_area / bbox_area

    def is_inside(self, bbox: BBox) -> bool:
        return self.calculate_overlap_ratio(bbox) >= ROI_OVERLAP_THRESHOLD
