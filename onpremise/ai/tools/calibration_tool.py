from __future__ import annotations

import sys
from pathlib import Path
from tkinter import Tk, simpledialog

import cv2


AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from config.calibration_loader import (  # noqa: E402
    PLOTTER_ID_PATTERN,
    SECTION_ID_PATTERN,
    load_calibration,
    save_calibration,
)
from utils.logger import log  # noqa: E402


CAMERA_INDEX = 0
WINDOW_NAME = "Plotter / Section Calibration"
BUTTON_HEIGHT = 48
SECTION_PLOTTER_MIN_OVERLAP_RATIO = 0.2
BUTTONS = {
    "add_plotter": (10, 8, 125, 40, "Add Plotter"),
    "add_section": (135, 8, 275, 40, "Add Section"),
    "save": (285, 8, 365, 40, "Save"),
    "reset": (375, 8, 465, 40, "Reset"),
    "done": (475, 8, 555, 40, "Done"),
}


class CalibrationTool:
    def __init__(self) -> None:
        calibration = load_calibration()
        self.plotters: list[dict] = calibration.get("plotters", [])
        self.sections: list[dict] = calibration.get("sections", [])
        self.mode: str | None = None
        self.current_points: list[list[int]] = []
        self.done = False

    def handle_mouse(self, event: int, x: int, y: int, flags: int, param) -> None:
        del flags, param
        if event != cv2.EVENT_LBUTTONDOWN:
            return

        button_key = self._button_at(x, y)
        if button_key is not None:
            self._handle_button(button_key)
            return

        if y <= BUTTON_HEIGHT or self.mode is None:
            return

        self.current_points.append([x, y])
        if len(self.current_points) == 4:
            self._complete_region()

    def draw(self, frame) -> None:
        self._draw_buttons(frame)
        self._draw_saved_plotters(frame)
        self._draw_saved_sections(frame)
        self._draw_current_points(frame)
        self._draw_status(frame)

    def _handle_button(self, button_key: str) -> None:
        if button_key == "add_plotter":
            self.mode = "add_plotter"
            self.current_points = []
            log("Calibration mode: add plotter. Click 4 points.")
            return

        if button_key == "add_section":
            if not self.plotters:
                log("Add a plotter before adding sections.")
                return
            self.mode = "add_section"
            self.current_points = []
            log("Calibration mode: add section. Click 4 points.")
            return

        if button_key == "save":
            self._save()
            return

        if button_key == "reset":
            self._reset_all()
            return

        if button_key == "done":
            self.done = True

    def _complete_region(self) -> None:
        bbox = self._points_to_bbox(self.current_points)
        region = {
            "type": "plotter" if self.mode == "add_plotter" else "section",
            "bbox": bbox,
            "points": [point[:] for point in self.current_points],
        }

        if self.mode == "add_plotter":
            region_id = self._prompt_region_id(
                title="Plotter ID",
                prompt="Enter plotter number (3 digits, e.g. 001)",
                default_value=self._next_region_input("plotter"),
                region_type="plotter",
            )
            if region_id is None:
                self._clear_current_input()
                return

            region["id"] = region_id
            self.plotters.append(region)
            log(f"Plotter added: id={region_id} bbox={bbox}")
        elif self.mode == "add_section":
            matched_plotter = self._matching_plotter(region)
            if matched_plotter is None:
                log("Section does not overlap any plotter. Section was not added.")
            else:
                section_id = self._prompt_region_id(
                    title="Section ID",
                    prompt="Enter section number (digits only, e.g. 1)",
                    default_value=self._next_region_input("section"),
                    region_type="section",
                )
                if section_id is None:
                    self._clear_current_input()
                    return

                region["id"] = section_id
                region["plotter_id"] = matched_plotter["id"]
                self.sections.append(region)
                log(f"Section added: id={section_id} plotter_id={matched_plotter['id']} bbox={bbox}")

        self._clear_current_input()

    def _save(self) -> None:
        if not self.plotters:
            log("Cannot save calibration because no plotter is registered.")
            return

        try:
            save_calibration(self.plotters, self.sections)
        except ValueError as error:
            log(f"Cannot save calibration: {error}")
            return
        log(f"Calibration saved: plotters={len(self.plotters)} sections={len(self.sections)}")

    def _reset_all(self) -> None:
        self.plotters = []
        self.sections = []
        self._clear_current_input()
        log("Calibration reset: plotters and sections were cleared.")

    def _clear_current_input(self) -> None:
        self.mode = None
        self.current_points = []

    def _draw_buttons(self, frame) -> None:
        cv2.rectangle(frame, (0, 0), (frame.shape[1], BUTTON_HEIGHT), (40, 40, 40), -1)
        for key, (x1, y1, x2, y2, label) in BUTTONS.items():
            color = (80, 140, 255) if self._mode_for_button(key) == self.mode else (90, 90, 90)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, -1)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (230, 230, 230), 1)
            cv2.putText(
                frame,
                label,
                (x1 + 8, y1 + 22),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
            )

    def _draw_saved_plotters(self, frame) -> None:
        for plotter in self.plotters:
            self._draw_region(frame, plotter["points"], plotter["bbox"], plotter["id"], (0, 255, 0))

    def _draw_saved_sections(self, frame) -> None:
        for section in self.sections:
            self._draw_region(frame, section["points"], section["bbox"], section["id"], (255, 255, 0))

    def _draw_current_points(self, frame) -> None:
        if not self.current_points:
            return

        for point in self.current_points:
            cv2.circle(frame, tuple(point), 5, (0, 0, 255), -1)

        for index in range(1, len(self.current_points)):
            cv2.line(frame, tuple(self.current_points[index - 1]), tuple(self.current_points[index]), (0, 0, 255), 2)

    def _draw_status(self, frame) -> None:
        if self.mode == "add_plotter":
            text = f"Add Plotter: click {4 - len(self.current_points)} more point(s)"
        elif self.mode == "add_section":
            text = f"Add Section: click {4 - len(self.current_points)} more point(s)"
        else:
            text = "Select a button. Press q or Done to exit."

        cv2.putText(
            frame,
            text,
            (10, frame.shape[0] - 16),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )

    def _draw_region(self, frame, points: list[list[int]], bbox: list[int], label: str, color: tuple[int, int, int]) -> None:
        for index in range(len(points)):
            start = tuple(points[index])
            end = tuple(points[(index + 1) % len(points)])
            cv2.line(frame, start, end, color, 2)

        x1, y1, x2, y2 = bbox
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1)
        cv2.putText(
            frame,
            label,
            (x1 + 5, max(BUTTON_HEIGHT + 20, y1 + 24)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2,
        )

    def _matching_plotter(self, section: dict) -> dict | None:
        section_area = self._bbox_area(section["bbox"])
        if section_area <= 0:
            return None

        candidates = [
            (plotter, self._intersection_area(section["bbox"], plotter["bbox"]) / section_area)
            for plotter in self.plotters
        ]
        candidates = [
            (plotter, overlap_ratio)
            for plotter, overlap_ratio in candidates
            if overlap_ratio >= SECTION_PLOTTER_MIN_OVERLAP_RATIO
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda item: item[1])[0]

    @staticmethod
    def _intersection_area(first_bbox: list[int], second_bbox: list[int]) -> int:
        first_x1, first_y1, first_x2, first_y2 = first_bbox
        second_x1, second_y1, second_x2, second_y2 = second_bbox
        overlap_x1 = max(first_x1, second_x1)
        overlap_y1 = max(first_y1, second_y1)
        overlap_x2 = min(first_x2, second_x2)
        overlap_y2 = min(first_y2, second_y2)
        return max(0, overlap_x2 - overlap_x1) * max(0, overlap_y2 - overlap_y1)

    @staticmethod
    def _bbox_area(bbox: list[int]) -> int:
        x1, y1, x2, y2 = bbox
        return max(0, x2 - x1) * max(0, y2 - y1)

    @staticmethod
    def _points_to_bbox(points: list[list[int]]) -> list[int]:
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        return [min(xs), min(ys), max(xs), max(ys)]

    def _prompt_region_id(self, *, title: str, prompt: str, default_value: str, region_type: str) -> str | None:
        while True:
            value = self._ask_string(title=title, prompt=prompt, initialvalue=default_value)
            if value is None:
                return None

            try:
                region_id = self._normalize_region_input(value, region_type)
            except ValueError as error:
                log(str(error))
                continue
            if not region_id:
                log("ID cannot be empty.")
                continue
            if self._is_duplicate_id(region_id):
                log(f"Duplicate ID: {region_id}")
                continue
            return region_id

    @staticmethod
    def _ask_string(*, title: str, prompt: str, initialvalue: str) -> str | None:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            return simpledialog.askstring(title, prompt, initialvalue=initialvalue, parent=root)
        finally:
            root.destroy()

    def _is_duplicate_id(self, region_id: str) -> bool:
        used_ids = {plotter.get("id") for plotter in self.plotters}
        used_ids.update(section.get("id") for section in self.sections)
        return region_id in used_ids

    @staticmethod
    def _normalize_region_input(value: str, region_type: str) -> str:
        raw_value = value.strip()
        if region_type == "plotter":
            if not raw_value or not raw_value.isdigit() or len(raw_value) != 3:
                raise ValueError("Invalid plotter number. Enter exactly 3 digits, e.g. 001.")
            plotter_id = f"plotter-{raw_value}"
            if not PLOTTER_ID_PATTERN.fullmatch(plotter_id):
                raise ValueError("Invalid plotter number. Expected format after conversion: plotter-001.")
            return plotter_id

        if region_type == "section":
            if not raw_value or not raw_value.isdigit():
                raise ValueError("Invalid section number. Enter digits only, e.g. 1.")
            section_id = f"S-{int(raw_value)}"
            if not SECTION_ID_PATTERN.fullmatch(section_id):
                raise ValueError("Invalid section number. Expected format after conversion: S-1.")
            return section_id

        raise ValueError(f"Unsupported region type: {region_type}")

    def _next_region_id(self, region_type: str) -> str:
        prefix = "plotter" if region_type == "plotter" else "S"
        used_ids = {plotter.get("id") for plotter in self.plotters}
        used_ids.update(section.get("id") for section in self.sections)

        index = 1
        while True:
            candidate = f"{prefix}-{index:03d}" if region_type == "plotter" else f"{prefix}-{index}"
            if candidate not in used_ids:
                return candidate
            index += 1

    def _next_region_input(self, region_type: str) -> str:
        next_id = self._next_region_id(region_type)
        if region_type == "plotter":
            return next_id.removeprefix("plotter-")
        return next_id.removeprefix("S-")

    @staticmethod
    def _button_at(x: int, y: int) -> str | None:
        for key, (x1, y1, x2, y2, _) in BUTTONS.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return key
        return None

    @staticmethod
    def _mode_for_button(button_key: str) -> str | None:
        if button_key == "add_plotter":
            return "add_plotter"
        if button_key == "add_section":
            return "add_section"
        return None


def main() -> None:
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        log("Could not open camera. Check camera index or permissions.")
        return

    tool = CalibrationTool()
    cv2.namedWindow(WINDOW_NAME)
    cv2.setMouseCallback(WINDOW_NAME, tool.handle_mouse)

    try:
        while not tool.done:
            ret, frame = cap.read()
            if not ret:
                log("Could not read camera frame.")
                break

            tool.draw(frame)
            cv2.imshow(WINDOW_NAME, frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
