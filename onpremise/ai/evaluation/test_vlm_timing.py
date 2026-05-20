import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path


AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from utils.vlm_timing import enrich_vlm_timing, record_vlm_timing, summarize_vlm_timing


class VLMTimingTests(unittest.TestCase):
    def test_enrich_timing_adds_required_response_fields(self):
        timing = {
            "max_new_tokens": 4,
            "generated_token_count": 4,
            "sampled_frame_count": 8,
            "total_analyze_video_seconds": 1.2,
        }

        enriched = enrich_vlm_timing(
            timing,
            result_text="<answer>{",
            event_metadata={"event_id": "event-1", "event_index": 2, "video_name": "sample.mp4"},
            video_path="recordings/sample.mp4",
        )

        self.assertEqual(enriched["event_id"], "event-1")
        self.assertEqual(enriched["event_index"], 2)
        self.assertEqual(enriched["raw_response_char_length"], 9)
        self.assertFalse(enriched["answer_closed"])
        self.assertTrue(enriched["max_token_truncated_suspected"])

    def test_summary_aggregates_timing_values(self):
        summary = summarize_vlm_timing(
            [
                {
                    "video_load_seconds": "1.0",
                    "generate_seconds": "10.0",
                    "sampled_frame_count": "8",
                    "crop_area_ratio": "0.5",
                    "raw_response_char_length": "100",
                    "max_token_truncated_suspected": "false",
                },
                {
                    "video_load_seconds": "3.0",
                    "generate_seconds": "20.0",
                    "sampled_frame_count": "4",
                    "crop_area_ratio": "0.25",
                    "raw_response_char_length": "300",
                    "max_token_truncated_suspected": "true",
                },
            ]
        )

        self.assertEqual(summary["count"], 2)
        self.assertEqual(summary["timings"]["video_load_seconds"], {"avg": 2.0, "min": 1.0, "max": 3.0})
        self.assertEqual(summary["timings"]["generate_seconds"], {"avg": 15.0, "min": 10.0, "max": 20.0})
        self.assertEqual(summary["avg_sampled_frame_count"], 6.0)
        self.assertEqual(summary["avg_crop_area_ratio"], 0.375)
        self.assertEqual(summary["avg_raw_response_char_length"], 200.0)
        self.assertEqual(summary["max_token_truncation_count"], 1)

    def test_record_timing_writes_events_and_summary_under_run_dir(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result_dir = Path(temp_dir) / "results"
            result_dir.mkdir()

            record_vlm_timing(
                result_dir,
                {
                    "event_id": "event-1",
                    "event_index": 1,
                    "video_name": "sample.mp4",
                    "sampled_frame_count": 8,
                    "max_frames": 8,
                    "max_new_tokens": 256,
                    "crop_used": True,
                    "crop_area_ratio": 0.5,
                    "generate_seconds": 12.3,
                    "total_analyze_video_seconds": 14.0,
                },
            )

            events_path = Path(temp_dir) / "vlm_timing_events.csv"
            summary_path = Path(temp_dir) / "vlm_timing_summary.json"
            self.assertTrue(events_path.exists())
            self.assertTrue(summary_path.exists())

            with events_path.open("r", newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            summary = json.loads(summary_path.read_text(encoding="utf-8"))

        self.assertEqual(rows[0]["event_id"], "event-1")
        self.assertEqual(rows[0]["crop_used"], "true")
        self.assertEqual(summary["count"], 1)
        self.assertEqual(summary["timings"]["generate_seconds"]["avg"], 12.3)


if __name__ == "__main__":
    unittest.main()
