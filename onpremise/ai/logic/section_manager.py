from __future__ import annotations

import math

import cv2

from config.calibration_loader import load_calibration


class SectionManager:
    def __init__(self) -> None:
        self.sections = load_calibration()["sections"]

    def get_sections(self, plotter_id: str | None = None) -> list[dict]:
        if plotter_id is None:
            return self.sections
        return [section for section in self.sections if section.get("plotter_id") == plotter_id]

    def draw_sections(self, frame) -> None:
        for section in self.sections:
            x1, y1, x2, y2 = section["bbox"]
            section_id = section["id"]

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (255, 255, 0),
                2,
            )
            cv2.putText(
                frame,
                section_id,
                (x1 + 5, max(20, y1 + 25)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2,
            )

    def find_section_containing_point(self, x: int, y: int) -> dict | None:
        for section in self.sections:
            x1, y1, x2, y2 = section["bbox"]
            if x1 <= x <= x2 and y1 <= y <= y2:
                return section

        return None

    def find_nearest_section(self, x: int, y: int, top_k: int = 2) -> list[dict]:
        ranked_sections = []

        for section in self.sections:
            x1, y1, x2, y2 = section["bbox"]
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2
            distance = math.hypot(x - center_x, y - center_y)

            ranked_sections.append(
                {
                    "id": section["id"],
                    "plotter_id": section.get("plotter_id"),
                    "bbox": section["bbox"],
                    "distance": distance,
                }
            )

        ranked_sections.sort(key=lambda section: section["distance"])
        return ranked_sections[:top_k]
