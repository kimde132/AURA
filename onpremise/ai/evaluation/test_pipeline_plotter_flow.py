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


class _SequenceDetector:
    def __init__(self, detections_by_frame):
        self._detections_by_frame = list(detections_by_frame)
        self._index = 0

    def detect(self, frame):
        if self._index >= len(self._detections_by_frame):
            return self._detections_by_frame[-1]
        detections = self._detections_by_frame[self._index]
        self._index += 1
        return detections


class _DummyPoseEstimator:
    def __init__(self):
        self.draw_calls = []

    def estimate(self, frame):
        return {
            "pose_detected": True,
            "motion_detected": False,
            "left_shoulder": {"x": 10, "y": 10, "visibility": 1.0},
            "right_shoulder": {"x": 20, "y": 10, "visibility": 1.0},
            "left_elbow": {"x": 10, "y": 20, "visibility": 1.0},
            "right_elbow": {"x": 20, "y": 20, "visibility": 1.0},
            "left_wrist": {"x": 10, "y": 30, "visibility": 1.0},
            "right_wrist": {"x": 20, "y": 30, "visibility": 1.0},
        }

    def draw_pose(self, frame, pose_result):
        self.draw_calls.append(dict(pose_result))
        return {
            "draw_pose_available": bool(pose_result.get("pose_detected")),
            "draw_landmark_count": 6 if pose_result.get("pose_detected") else 0,
            "draw_visible_landmark_count": 6 if pose_result.get("pose_detected") else 0,
        }

    def close(self):
        return None


class _DummyRecorder:
    def __init__(self, *args, **kwargs):
        self.frames = []

    def add_frame(self, frame):
        self.frames.append(frame)

    def save(self):
        return None

    def cleanup(self):
        return None


class _DummyDeviceClient:
    def __init__(self):
        self.access_events = []
        self.scan_queues = []

    def send_access_event(self, *, event_type, plotter_id, current_person_count):
        self.access_events.append(
            {
                "event_type": event_type,
                "plotter_id": plotter_id,
                "current_person_count": current_person_count,
            }
        )
        return True

    def send_scan_queue(self, *, section_codes, plotter_id):
        self.scan_queues.append({"section_codes": section_codes, "plotter_id": plotter_id})
        return True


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

    def test_plotter_enter_is_not_repeated_while_person_stays_inside(self):
        detection = Detection(
            class_name="person",
            bbox=BBox(x=10, y=10, width=40, height=40),
            confidence=0.99,
        )
        device_client = _DummyDeviceClient()
        pipeline = self._build_pipeline(detections=[detection], sections=[], device_client=device_client)
        pipeline.last_yolo_inference_time = -999.0
        frame = np.zeros((120, 120, 3), dtype=np.uint8)

        with patch("pipeline.pipeline.VideoRecorder", _DummyRecorder):
            with patch("pipeline.pipeline.time.time", return_value=1000.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1003.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1004.0):
                pipeline.process_frame(frame.copy())

        self.assertEqual(
            [event["event_type"] for event in device_client.access_events],
            ["PLOTTER_ENTER"],
        )

    def test_reused_pose_frame_is_drawn_again(self):
        detection = Detection(
            class_name="person",
            bbox=BBox(x=10, y=10, width=40, height=40),
            confidence=0.99,
        )
        pose_estimator = _DummyPoseEstimator()
        pipeline = self._build_pipeline(
            detections=[detection],
            sections=[],
            pose_estimator=pose_estimator,
        )
        frame = np.zeros((120, 120, 3), dtype=np.uint8)

        with patch("pipeline.pipeline.time.time", return_value=1000.0):
            first_result = pipeline.process_frame(frame.copy())
        with patch("pipeline.pipeline.time.time", return_value=1000.01):
            second_result = pipeline.process_frame(frame.copy())

        self.assertTrue(first_result["pose_inference_executed"])
        self.assertFalse(first_result["pose_tracking_reused"])
        self.assertTrue(first_result["draw_pose_available"])
        self.assertFalse(first_result["draw_reused_pose"])
        self.assertFalse(second_result["pose_inference_executed"])
        self.assertTrue(second_result["pose_tracking_reused"])
        self.assertTrue(second_result["draw_pose_available"])
        self.assertTrue(second_result["draw_reused_pose"])
        self.assertEqual(len(pose_estimator.draw_calls), 2)

    def test_plotter_exit_sends_remaining_person_count(self):
        inside_large = Detection(
            class_name="person",
            bbox=BBox(x=10, y=10, width=50, height=50),
            confidence=0.99,
        )
        inside_small = Detection(
            class_name="person",
            bbox=BBox(x=20, y=20, width=20, height=20),
            confidence=0.99,
        )
        outside_large = Detection(
            class_name="person",
            bbox=BBox(x=150, y=10, width=70, height=70),
            confidence=0.99,
        )
        device_client = _DummyDeviceClient()
        pipeline = self._build_pipeline(
            detections=[
                [inside_large],
                [inside_large, inside_small],
                [outside_large, inside_small],
                [outside_large, inside_small],
            ],
            sections=[],
            device_client=device_client,
            sequence=True,
        )
        pipeline.last_yolo_inference_time = -999.0
        frame = np.zeros((240, 240, 3), dtype=np.uint8)

        with patch("pipeline.pipeline.VideoRecorder", _DummyRecorder):
            with patch("pipeline.pipeline.time.time", return_value=1000.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1003.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1004.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1007.0):
                pipeline.process_frame(frame.copy())

        self.assertEqual(device_client.access_events[-1]["event_type"], "PLOTTER_EXIT")
        self.assertEqual(device_client.access_events[-1]["current_person_count"], 1)

    def test_plotter_exit_does_not_send_scan_queue_before_vlm_final_event(self):
        inside = Detection(
            class_name="person",
            bbox=BBox(x=10, y=10, width=50, height=50),
            confidence=0.99,
        )
        outside = Detection(
            class_name="person",
            bbox=BBox(x=150, y=10, width=70, height=70),
            confidence=0.99,
        )
        device_client = _DummyDeviceClient()
        pipeline = self._build_pipeline(
            detections=[[inside], [inside], [outside], [outside]],
            sections=[],
            device_client=device_client,
            sequence=True,
        )
        pipeline.candidate_estimator.finish_session = lambda: [
            {"section_id": "S-1", "score": 0.9},
            {"section_id": "S-3", "score": 0.8},
        ]
        pipeline.last_yolo_inference_time = -999.0
        frame = np.zeros((240, 240, 3), dtype=np.uint8)

        with patch("pipeline.pipeline.VideoRecorder", _DummyRecorder):
            with patch("pipeline.pipeline.time.time", return_value=1000.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1003.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1004.0):
                pipeline.process_frame(frame.copy())
            with patch("pipeline.pipeline.time.time", return_value=1007.0):
                pipeline.process_frame(frame.copy())

        self.assertEqual(device_client.scan_queues, [])
        self.assertEqual(device_client.access_events[-1]["event_type"], "PLOTTER_EXIT")

    def test_vlm_final_event_sends_scan_queue_with_merged_sections(self):
        device_client = _DummyDeviceClient()
        pipeline = self._build_pipeline(detections=[], sections=[], device_client=device_client)
        pending = {
            "event_id": "event-1",
            "event_info": {"event_id": "event-1", "plotter_id": "plotter-001"},
            "pose_candidate_sections": ["S-1"],
            "pose_candidate_dicts": [{"section_id": "S-1", "score": 0.9}],
        }
        merge_result = {
            "vlm_result": {"candidate_sections": ["S-2", "S-3"], "search_strategy": "scan_candidates"},
            "vlm_candidate_sections": ["S-2", "S-3"],
            "final_candidate_sections": ["S-1", "S-2", "S-3"],
            "merge_strategy": "scan_candidates",
        }

        pipeline._finalize_pending_event(pending, merge_result=merge_result)

        self.assertEqual(
            device_client.scan_queues,
            [{"section_codes": ["S-1", "S-2", "S-3"], "plotter_id": "plotter-001"}],
        )

    def test_vlm_final_event_sends_scan_queue_when_vlm_candidates_empty(self):
        device_client = _DummyDeviceClient()
        pipeline = self._build_pipeline(detections=[], sections=[], device_client=device_client)
        pending = {
            "event_id": "event-overlap",
            "event_info": {"event_id": "event-overlap", "plotter_id": "plotter-001"},
            "pose_candidate_sections": [],
            "pose_candidate_dicts": [],
        }
        merge_result = {
            "vlm_result": {
                "action": "pickup",
                "candidate_sections": [],
                "occlusion_level": "high",
                "search_strategy": "scan_overlap_area",
                "confidence": 0.45,
            },
            "vlm_candidate_sections": [],
            "overlap_sections": ["S-1", "S-2"],
            "final_candidate_sections": ["S-1", "S-2"],
            "merge_strategy": "scan_overlap_area",
            "vlm_used_for_final_candidates": True,
        }

        pipeline._finalize_pending_event(pending, merge_result=merge_result)

        self.assertEqual(
            device_client.scan_queues,
            [{"section_codes": ["S-1", "S-2"], "plotter_id": "plotter-001"}],
        )

    def test_scan_queue_is_not_sent_twice_for_same_event_id(self):
        device_client = _DummyDeviceClient()
        pipeline = self._build_pipeline(detections=[], sections=[], device_client=device_client)
        event_info = {
            "event_id": "event-duplicate",
            "plotter_id": "plotter-001",
            "final_candidate_sections": ["S-1", "S-3"],
        }

        pipeline._send_scan_queue_for_event(event_info)
        pipeline._send_scan_queue_for_event(event_info)

        self.assertEqual(
            device_client.scan_queues,
            [{"section_codes": ["S-1", "S-3"], "plotter_id": "plotter-001"}],
        )

    def _build_pipeline(self, *, detections, sections=None, device_client=None, sequence=False, pose_estimator=None):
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
        detector = _SequenceDetector(detections) if sequence else _DummyDetector(detections)
        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch("pipeline.pipeline.PersonDetector", return_value=detector),
                patch("pipeline.pipeline.PoseEstimator", return_value=pose_estimator or _DummyPoseEstimator()),
                patch("pipeline.pipeline.VideoRecorder", _DummyRecorder),
                patch("pipeline.pipeline.setup_model", return_value=(object(), object())),
                patch("logic.plotter_checker.load_calibration", return_value=calibration),
                patch("logic.section_manager.load_calibration", return_value=calibration),
            ):
                pipeline = AIPipeline(run_dir=temp_dir, device_client=device_client)
        return pipeline


if __name__ == "__main__":
    unittest.main()
