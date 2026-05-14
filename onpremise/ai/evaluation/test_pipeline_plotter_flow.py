import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from models.schemas import BBox, Detection
from pipeline.pipeline import AIPipeline


class _DummyDetector:
    def __init__(self, detections):
        self._detections = detections

    def detect(self, frame):
        return self._detections


class _DummyPoseEstimator:
    def estimate(self, frame):
        return {"pose_detected": True, "motion_detected": False}

    def close(self):
        return None


class PipelinePlotterFlowTest(unittest.TestCase):
    def test_no_active_plotter_does_not_emit_access_event(self):
        pipeline = self._build_pipeline(detections=[])
        result = pipeline.process_frame(np.zeros((120, 120, 3), dtype=np.uint8))

        self.assertIsNone(result["active_plotter_id"])
        self.assertIsNone(result["event"])
        self.assertIsNone(result["section_update"])

    def test_active_plotter_without_sections_does_not_raise(self):
        detection = Detection(
            class_name="person",
            bbox=BBox(x=10, y=10, width=40, height=40),
            confidence=0.99,
        )
        pipeline = self._build_pipeline(detections=[detection], sections=[])
        frame = np.zeros((120, 120, 3), dtype=np.uint8)

        first_result = pipeline.process_frame(frame.copy())
        second_result = pipeline.process_frame(frame.copy())

        self.assertEqual(first_result["active_plotter_id"], "plotter-001")
        self.assertEqual(first_result["event"]["plotter_id"], "plotter-001")
        self.assertEqual(second_result["active_plotter_id"], "plotter-001")
        self.assertIsNone(second_result["section_update"]["top_section"])

    def _build_pipeline(self, *, detections, sections=None):
        calibration = {
            "plotters": [
                {
                    "id": "plotter-001",
                    "type": "plotter",
                    "bbox": [0, 0, 100, 100],
                    "points": [[0, 0], [100, 0], [100, 100], [0, 100]],
                }
            ],
            "sections": sections if sections is not None else [],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch("pipeline.pipeline.PersonDetector", return_value=_DummyDetector(detections)),
                patch("pipeline.pipeline.PoseEstimator", return_value=_DummyPoseEstimator()),
                patch("pipeline.pipeline.setup_model", return_value=(object(), object())),
                patch("logic.plotter_checker.load_calibration", return_value=calibration),
                patch("logic.section_manager.load_calibration", return_value=calibration),
            ):
                pipeline = AIPipeline(run_dir=temp_dir)
        return pipeline


if __name__ == "__main__":
    unittest.main()
