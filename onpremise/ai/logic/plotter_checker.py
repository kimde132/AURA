from __future__ import annotations

import cv2
import numpy as np

from config.calibration_loader import load_calibration
from config.thresholds import PLOTTER_OVERLAP_THRESHOLD
from models.schemas import BBox


class PlotterChecker:
    def __init__(self) -> None:
        calibration = load_calibration()
        self.plotters = calibration["plotters"]

    def draw_plotters(self, frame) -> None:
        for plotter in self.plotters:
            x1, y1, x2, y2 = plotter["bbox"]
            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2,
            )
            cv2.putText(
                frame,
                plotter["id"],
                (x1, max(25, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2,
            )

    def select_active_plotter(self, bbox: BBox) -> tuple[dict | None, float]:
        center_x = bbox.x + bbox.width / 2
        center_y = bbox.y + bbox.height / 2
        polygon_candidates = [
            (plotter, self.calculate_overlap_ratio(bbox, plotter))
            for plotter in self.plotters
            if self._point_inside_plotter(center_x, center_y, plotter)
        ]
        if polygon_candidates:
            return max(polygon_candidates, key=lambda item: item[1])

        candidates = [
            (plotter, self.calculate_overlap_ratio(bbox, plotter))
            for plotter in self.plotters
        ]
        candidates = [
            (plotter, overlap_ratio)
            for plotter, overlap_ratio in candidates
            if overlap_ratio >= PLOTTER_OVERLAP_THRESHOLD
        ]
        if not candidates:
            return None, 0.0

        return max(candidates, key=lambda item: item[1])

    def count_persons_by_plotter(self, bboxes: list[BBox]) -> dict[str, int]:
        counts = {plotter["id"]: 0 for plotter in self.plotters}
        for bbox in bboxes:
            plotter = self.find_plotter_for_bbox(bbox)
            if plotter is not None:
                counts[plotter["id"]] = counts.get(plotter["id"], 0) + 1
        return counts

    def find_plotter_for_bbox(self, bbox: BBox) -> dict | None:
        center_x = bbox.x + bbox.width / 2
        center_y = bbox.y + bbox.height / 2
        for plotter in self.plotters:
            if self._point_inside_plotter(center_x, center_y, plotter):
                return plotter

        plotter, overlap_ratio = self.select_active_plotter(bbox)
        if overlap_ratio >= PLOTTER_OVERLAP_THRESHOLD:
            return plotter
        return None

    def calculate_overlap_ratio(self, bbox: BBox, plotter: dict) -> float:
        bbox_x1 = bbox.x
        bbox_y1 = bbox.y
        bbox_x2 = bbox.x + bbox.width
        bbox_y2 = bbox.y + bbox.height
        plotter_x1, plotter_y1, plotter_x2, plotter_y2 = plotter["bbox"]

        overlap_x1 = max(bbox_x1, plotter_x1)
        overlap_y1 = max(bbox_y1, plotter_y1)
        overlap_x2 = min(bbox_x2, plotter_x2)
        overlap_y2 = min(bbox_y2, plotter_y2)

        overlap_width = max(0, overlap_x2 - overlap_x1)
        overlap_height = max(0, overlap_y2 - overlap_y1)
        overlap_area = overlap_width * overlap_height

        bbox_area = bbox.width * bbox.height
        if bbox_area <= 0:
            return 0.0

        return overlap_area / bbox_area

    @staticmethod
    def _point_inside_plotter(x: float, y: float, plotter: dict) -> bool:
        points = plotter.get("points")
        if not points:
            return False
        polygon = np.array(points, dtype=np.float32)
        return cv2.pointPolygonTest(polygon, (float(x), float(y)), False) >= 0
