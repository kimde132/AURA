from __future__ import annotations

import sys
from pathlib import Path

import cv2


AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from config.calibration_loader import load_calibration, save_calibration  # noqa: E402
from utils.logger import log  # noqa: E402


CAMERA_INDEX = 0
WINDOW_NAME = "Plotter / Section Calibration"
BUTTON_HEIGHT = 48
BUTTONS = {
    "set_plotter": (10, 8, 120, 40, "Set Plotter"),
    "add_section": (120, 8, 260, 40, "Add Section"),
    "save": (270, 8, 350, 40, "Save"),
    "reset": (360, 8, 450, 40, "Reset"),
    "done": (460, 8, 540, 40, "Done"),
}


class CalibrationTool:
    def __init__(self) -> None:
        calibration = load_calibration()
        self.plotter: dict | None = calibration.get("plotter")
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

        if y <= BUTTON_HEIGHT:
            return

        if self.mode is None:
            return

        self.current_points.append([x, y])
        if len(self.current_points) == 4:
            self._complete_region()

    def draw(self, frame) -> None:
        self._draw_buttons(frame)
        self._draw_saved_plotter(frame)
        self._draw_saved_sections(frame)
        self._draw_current_points(frame)
        self._draw_status(frame)

    def _handle_button(self, button_key: str) -> None:
        if button_key == "set_plotter":
            self.mode = "set_plotter"
            self.current_points = []
            log("캘리브레이션 모드: plotter 설정. 화면에서 4개 점을 클릭하세요.")
            return

        if button_key == "add_section":
            if self.plotter is None:
                log("section을 추가하기 전에 plotter를 먼저 설정하세요.")
                return
            self.mode = "set_section"
            self.current_points = []
            log("캘리브레이션 모드: section 추가. 화면에서 4개 점을 클릭하세요.")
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
            "bbox": bbox,
            "points": [point[:] for point in self.current_points],
        }

        if self.mode == "set_plotter":
            self.plotter = region
            self.sections = []
            log(f"plotter 설정 완료: bbox={bbox}. 기존 section은 초기화되었습니다.")
        elif self.mode == "set_section":
            if self.plotter is None:
                log("plotter가 없어 section을 추가하지 못했습니다.")
            elif not self._section_inside_plotter(region):
                log("section은 plotter 내부에 있어야 합니다. section을 추가하지 않았습니다.")
            else:
                section_id = f"S-{len(self.sections) + 1}"
                self.sections.append(
                    {
                        "id": section_id,
                        **region,
                    }
                )
                log(f"section 추가 완료: id={section_id} bbox={bbox}")

        self.mode = None
        self.current_points = []

    def _save(self) -> None:
        if self.plotter is None:
            log("plotter가 없어 캘리브레이션을 저장할 수 없습니다.")
            return

        # Sections are optional. Saving plotter-only calibration is allowed for early setup.
        save_calibration(self.plotter, self.sections)
        log(f"캘리브레이션 저장 완료: plotter={self.plotter['bbox']} sections={len(self.sections)}")

    def _reset_all(self) -> None:
        self.plotter = None
        self.sections = []
        self.mode = None
        self.current_points = []
        log("캘리브레이션 초기화 완료: plotter와 section을 모두 지웠습니다.")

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
                0.55,
                (255, 255, 255),
                1,
            )

    def _draw_saved_plotter(self, frame) -> None:
        if self.plotter is None:
            return

        self._draw_region(frame, self.plotter["points"], self.plotter["bbox"], "Plotter", (0, 255, 0))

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
        if self.mode == "set_plotter":
            text = f"Set Plotter: click {4 - len(self.current_points)} more point(s)"
        elif self.mode == "set_section":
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

    @staticmethod
    def _points_to_bbox(points: list[list[int]]) -> list[int]:
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        return [min(xs), min(ys), max(xs), max(ys)]

    def _section_inside_plotter(self, section: dict) -> bool:
        if self.plotter is None:
            return False

        plotter_x1, plotter_y1, plotter_x2, plotter_y2 = self.plotter["bbox"]
        for x, y in section["points"]:
            if not (plotter_x1 <= x <= plotter_x2 and plotter_y1 <= y <= plotter_y2):
                return False
        return True

    @staticmethod
    def _button_at(x: int, y: int) -> str | None:
        for key, (x1, y1, x2, y2, _) in BUTTONS.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return key
        return None

    @staticmethod
    def _mode_for_button(button_key: str) -> str | None:
        if button_key == "set_plotter":
            return "set_plotter"
        if button_key == "add_section":
            return "set_section"
        return None


def main() -> None:
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        log("카메라를 열지 못했습니다. 카메라 번호 또는 권한을 확인하세요.")
        return

    tool = CalibrationTool()
    cv2.namedWindow(WINDOW_NAME)
    cv2.setMouseCallback(WINDOW_NAME, tool.handle_mouse)

    try:
        while not tool.done:
            ret, frame = cap.read()
            if not ret:
                log("카메라 프레임을 읽지 못했습니다.")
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
