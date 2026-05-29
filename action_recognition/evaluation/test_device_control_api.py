import unittest
from pathlib import Path
from unittest.mock import patch

import requests

import api.device_control as device_control_module
from api.device_control import DeviceControlClient, build_scan_sections, section_code_to_scan_id


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class _Response:
    def __init__(self, status_code=200, body=None, text='{"status":"success"}'):
        self.status_code = status_code
        self._body = body if body is not None else {}
        self.text = text

    def json(self):
        return self._body


class _Session:
    def __init__(self, responses=None, exception=None):
        self.responses = list(responses or [_Response()])
        self.exception = exception
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append({"url": url, "json": json, "timeout": timeout})
        if self.exception is not None:
            raise self.exception
        return self.responses.pop(0)


class DeviceControlClientTest(unittest.TestCase):
    def setUp(self):
        self._original_enabled = device_control_module.ENABLE_DEVICE_CONTROL_API
        device_control_module.ENABLE_DEVICE_CONTROL_API = True

    def tearDown(self):
        device_control_module.ENABLE_DEVICE_CONTROL_API = self._original_enabled

    def flush_worker(self, client):
        client.stop_worker(flush_timeout=1.0)

    def test_disabled_client_skips_settings_sync_http_request(self):
        session = _Session()
        client = DeviceControlClient(session=session, enabled=False)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            ok = client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertFalse(ok)
        self.assertEqual(session.calls, [])
        self.assertEqual(client.api_call_count, 0)
        self.assertEqual(client.api_call_total_ms, 0.0)
        self.assertTrue(any("Device Control API disabled" in message for message in logs.output))

    def test_disabled_client_skips_access_event_http_request(self):
        session = _Session()
        client = DeviceControlClient(session=session, enabled=False)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            sent = client.send_access_event(
                event_type="PLOTTER_ENTER",
                plotter_id="plotter-001",
                current_person_count=1,
            )

        self.assertFalse(sent)
        self.assertEqual(session.calls, [])
        self.assertEqual(client.api_call_count, 0)
        self.assertEqual(client.api_call_total_ms, 0.0)
        self.assertTrue(any("skipping /event/access" in message for message in logs.output))

    def test_disabled_client_skips_scan_queue_http_request(self):
        session = _Session()
        client = DeviceControlClient(session=session, enabled=False)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            sent = client.send_scan_queue(section_codes=["S-1", "S-3"], plotter_id="plotter-001")

        self.assertFalse(sent)
        self.assertEqual(session.calls, [])
        self.assertEqual(client.api_call_count, 0)
        self.assertEqual(client.api_call_total_ms, 0.0)
        self.assertTrue(any("scan-queue mapped sections=[1, 3]" in message for message in logs.output))
        self.assertTrue(any("skipping /scan-queue" in message for message in logs.output))

    def test_enabled_access_event_is_queued_without_immediate_http_when_worker_not_started(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://device", session=session)
        client.start_worker = lambda: True

        sent = client.send_access_event(
            event_type="PLOTTER_ENTER",
            plotter_id="plotter-001",
            current_person_count=1,
        )

        self.assertTrue(sent)
        self.assertEqual(session.calls, [])
        self.assertEqual(client.api_enqueue_count, 1)
        self.assertEqual(client.api_queue_remaining_on_shutdown, 1)
        queued = client._queue.get_nowait()
        client._queue.task_done()
        self.assertEqual(queued.endpoint, "/event/access")
        self.assertEqual(queued.payload["event_type"], "PLOTTER_ENTER")

    def test_worker_sends_queued_payload(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://device", session=session)

        sent = client.send_access_event(
            event_type="PLOTTER_EXIT",
            plotter_id="plotter-001",
            current_person_count=0,
        )
        self.flush_worker(client)

        self.assertTrue(sent)
        self.assertEqual(len(session.calls), 1)
        self.assertEqual(session.calls[0]["url"], "http://device/event/access")
        self.assertEqual(client.api_sent_count, 1)
        self.assertEqual(client.api_failed_count, 0)

    def test_stop_worker_is_safe_when_never_started(self):
        client = DeviceControlClient(session=_Session(), enabled=False)

        client.stop_worker(flush_timeout=0.01)

        self.assertFalse(client.api_worker_enabled)

    def test_enabled_client_records_api_call_count_and_total_ms(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://device", session=session)

        sent = client.send_scan_queue(section_codes=["S-1"], plotter_id="plotter-001")
        self.flush_worker(client)

        self.assertTrue(sent)
        self.assertEqual(client.api_call_count, 1)
        self.assertGreaterEqual(client.api_call_total_ms, 0.0)

    def test_settings_sync_builds_section_mapping_cache(self):
        session = _Session(
            [
                _Response(
                    body={
                        "timezone": "Asia/Seoul",
                        "delay_sec": 5,
                        "section_mappings": [
                            {"section_code": "S-1", "section_id": 1},
                            {"section_code": "S-2", "section_id": 2},
                        ],
                    }
                )
            ]
        )
        client = DeviceControlClient(
            base_url="http://device",
            settings_sync_url="http://backend/api/v1/internal/ai/settings-sync",
            session=session,
        )

        ok = client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertTrue(ok)
        self.assertEqual(client.settings_cache.timezone_name, "Asia/Seoul")
        self.assertEqual(client.settings_cache.delay_sec, 5)
        self.assertEqual(client.settings_cache.section_mappings, {"S-1": 1, "S-2": 2})
        self.assertEqual(session.calls[0]["url"], "http://backend/api/v1/internal/ai/settings-sync")
        self.assertIn("calibration", session.calls[0]["json"])

    def test_settings_sync_parses_wrapped_data_response(self):
        session = _Session(
            [
                _Response(
                    body={
                        "success": True,
                        "data": {
                            "timezone": "Asia/Seoul",
                            "delay_sec": 5,
                            "section_mappings": [
                                {"section_code": "S-1", "section_id": 1},
                                {"section_code": "S-2", "section_id": 2},
                                {"section_code": "S-3", "section_id": 3},
                                {"section_code": "S-4", "section_id": 4},
                            ],
                        },
                    }
                )
            ]
        )
        client = DeviceControlClient(session=session)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            ok = client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertTrue(ok)
        self.assertEqual(client.settings_cache.timezone_name, "Asia/Seoul")
        self.assertEqual(client.settings_cache.delay_sec, 5)
        self.assertEqual(
            client.settings_cache.section_mappings,
            {"S-1": 1, "S-2": 2, "S-3": 3, "S-4": 4},
        )
        joined = "\n".join(logs.output)
        self.assertIn("settings-sync completed: timezone=Asia/Seoul delay_sec=5.0 section_mappings=4", joined)
        self.assertNotIn("empty section_mappings", joined)

    def test_settings_sync_payload_includes_camera_resolution(self):
        session = _Session(
            [
                _Response(
                    body={
                        "timezone": "Asia/Seoul",
                        "delay_sec": 5,
                        "section_mappings": [],
                    }
                )
            ]
        )
        client = DeviceControlClient(session=session)
        calibration = {
            "plotters": [],
            "sections": [],
            "camera_resolution": {"width": 1280, "height": 720},
        }

        client.sync_settings(calibration=calibration)

        self.assertEqual(
            session.calls[0]["json"]["calibration"]["camera_resolution"],
            {"width": 1280, "height": 720},
        )

    def test_settings_sync_adds_default_camera_resolution_when_missing(self):
        session = _Session(
            [
                _Response(
                    body={
                        "timezone": "Asia/Seoul",
                        "delay_sec": 5,
                        "section_mappings": [],
                    }
                )
            ]
        )
        client = DeviceControlClient(session=session)

        client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertEqual(
            session.calls[0]["json"]["calibration"]["camera_resolution"],
            {"width": 640, "height": 480},
        )

    def test_settings_sync_payload_uses_api_contract_fields(self):
        session = _Session(
            [
                _Response(
                    body={
                        "timezone": "Asia/Seoul",
                        "delay_sec": 5,
                        "section_mappings": [],
                    }
                )
            ]
        )
        client = DeviceControlClient(session=session)
        calibration = {
            "plotters": [
                {
                    "id": "plotter-001",
                    "type": "plotter",
                    "bbox": [0, 0, 100, 100],
                    "points": [[0, 0], [100, 0], [100, 100], [0, 100]],
                }
            ],
            "sections": [
                {
                    "id": "S-1",
                    "type": "section",
                    "plotter_id": "plotter-001",
                    "bbox": [0, 0, 50, 50],
                    "points": [[0, 0], [50, 0], [50, 50], [0, 50]],
                }
            ],
            "camera_resolution": {"width": 640, "height": 480},
        }

        client.sync_settings(calibration=calibration)

        sent_calibration = session.calls[0]["json"]["calibration"]
        self.assertEqual(set(sent_calibration["plotters"][0].keys()), {"id", "type", "points"})
        self.assertEqual(set(sent_calibration["sections"][0].keys()), {"id", "type", "plotter_id", "points"})

    def test_settings_sync_empty_section_mappings_warns_about_mvp_fallback(self):
        session = _Session(
            [
                _Response(
                    body={
                        "timezone": "Asia/Seoul",
                        "delay_sec": 5,
                        "section_mappings": [],
                    }
                )
            ]
        )
        client = DeviceControlClient(session=session)

        with self.assertLogs("api.device_control", level="WARNING") as logs:
            client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertTrue(any("MVP fallback" in message for message in logs.output))

    def test_settings_sync_non_empty_mappings_do_not_warn_about_empty_fallback(self):
        session = _Session(
            [
                _Response(
                    body={
                        "success": True,
                        "data": {
                            "timezone": "Asia/Seoul",
                            "delay_sec": 5,
                            "section_mappings": [
                                {"section_code": "S-1", "section_id": 1},
                            ],
                        },
                    }
                )
            ]
        )
        client = DeviceControlClient(session=session)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertFalse(any("empty section_mappings" in message for message in logs.output))

    def test_payload_summary_reports_camera_resolution(self):
        summary = DeviceControlClient._payload_summary(
            {
                "calibration": {
                    "plotters": [{}],
                    "sections": [{}, {}],
                    "camera_resolution": {"width": 640, "height": 480},
                }
            }
        )

        self.assertEqual(summary["calibration"]["plotters"], 1)
        self.assertEqual(summary["calibration"]["sections"], 2)
        self.assertTrue(summary["calibration"]["has_camera_resolution"])
        self.assertEqual(summary["calibration"]["camera_resolution"], {"width": 640, "height": 480})

    def test_section_code_to_scan_id_parses_s_number_format(self):
        self.assertEqual(section_code_to_scan_id("S-1"), 1)
        self.assertEqual(section_code_to_scan_id("S-2"), 2)
        self.assertEqual(section_code_to_scan_id("S-003"), 3)
        self.assertEqual(section_code_to_scan_id("S-10"), 10)

    def test_section_code_to_scan_id_rejects_invalid_formats(self):
        self.assertIsNone(section_code_to_scan_id("section-1"))
        self.assertIsNone(section_code_to_scan_id("S-A"))
        self.assertIsNone(section_code_to_scan_id("1"))
        self.assertIsNone(section_code_to_scan_id(""))

    def test_section_codes_map_to_section_ids(self):
        client = DeviceControlClient(session=_Session())

        self.assertEqual(client.map_section_codes(["S-1", "S-2"]), [1, 2])

    def test_section_code_list_maps_to_section_ids(self):
        client = DeviceControlClient(session=_Session())

        self.assertEqual(client.map_section_codes(["S-2", "S-3"]), [2, 3])

    def test_section_code_mapping_deduplicates_preserving_order(self):
        client = DeviceControlClient(session=_Session())

        self.assertEqual(client.map_section_codes(["S-2", "S-2", "S-3"]), [2, 3])

    def test_build_scan_sections_deduplicates_preserving_order(self):
        self.assertEqual(build_scan_sections(["S-2", "S-2", "S-3"]), [2, 3])

    def test_unknown_section_code_is_skipped_with_warning(self):
        client = DeviceControlClient(session=_Session())

        with self.assertLogs("api.device_control", level="WARNING") as logs:
            mapped = client.map_section_codes(["S-1", "section-1", "S-A"])

        self.assertEqual(mapped, [1])
        self.assertTrue(any("Invalid section_code" in message for message in logs.output))

    def test_plotter_id_none_skips_access_event(self):
        session = _Session()
        client = DeviceControlClient(session=session)

        sent = client.send_access_event(
            event_type="PLOTTER_ENTER",
            plotter_id=None,
            current_person_count=1,
        )

        self.assertFalse(sent)
        self.assertEqual(session.calls, [])

    def test_plotter_enter_payload_matches_spec(self):
        session = _Session()
        client = DeviceControlClient(
            base_url="http://your-domain.example.com:8001",
            camera_id="camera-001",
            session=session,
        )

        with patch.object(client, "utc_timestamp", return_value="2026-05-13T06:30:00Z"):
            sent = client.send_access_event(
                event_type="PLOTTER_ENTER",
                plotter_id="plotter-001",
                current_person_count=1,
            )
        self.flush_worker(client)

        self.assertTrue(sent)
        self.assertEqual(session.calls[0]["url"], "http://your-domain.example.com:8001/event/access")
        self.assertEqual(
            session.calls[0]["json"],
            {
                "event_type": "PLOTTER_ENTER",
                "camera_id": "camera-001",
                "plotter_id": "plotter-001",
                "current_person_count": 1,
                "timestamp": "2026-05-13T06:30:00Z",
            },
        )

    def test_access_event_success_logs_at_info(self):
        session = _Session([_Response(text='{"status":"success"}')])
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001", session=session)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            client.send_access_event(
                event_type="PLOTTER_ENTER",
                plotter_id="plotter-001",
                current_person_count=1,
            )
            self.flush_worker(client)

        joined = "\n".join(logs.output)
        self.assertIn("queueing /event/access", joined)
        self.assertIn("plotter_id=plotter-001", joined)
        self.assertIn("[event/access] success status_code=200", joined)

    def test_plotter_exit_payload_matches_spec(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://device", camera_id="camera-001", session=session)

        with patch.object(client, "utc_timestamp", return_value="2026-05-13T06:30:00Z"):
            sent = client.send_access_event(
                event_type="PLOTTER_EXIT",
                plotter_id="plotter-001",
                current_person_count=2,
            )
        self.flush_worker(client)

        self.assertTrue(sent)
        self.assertEqual(session.calls[0]["json"]["event_type"], "PLOTTER_EXIT")
        self.assertEqual(session.calls[0]["json"]["current_person_count"], 2)

    def test_scan_queue_payload_matches_spec(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001", session=session)

        sent = client.send_scan_queue(section_codes=["S-1", "S-2"], plotter_id="plotter-001")
        self.flush_worker(client)

        self.assertTrue(sent)
        self.assertEqual(session.calls[0]["url"], "http://your-domain.example.com:8001/scan-queue")
        self.assertEqual(session.calls[0]["json"], {"sections": [1, 2], "plotter_id": "plotter-001"})

    def test_scan_queue_success_logs_at_info(self):
        session = _Session([_Response(text='{"status":"success"}')])
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001", session=session)

        with self.assertLogs("api.device_control", level="INFO") as logs:
            client.send_scan_queue(section_codes=["S-1", "S-3"], plotter_id="plotter-001")
            self.flush_worker(client)

        joined = "\n".join(logs.output)
        self.assertIn("scan-queue candidate section_codes=['S-1', 'S-3']", joined)
        self.assertIn("scan-queue mapped sections=[1, 3]", joined)
        self.assertIn("queueing /scan-queue plotter_id=plotter-001 sections=[1, 3]", joined)
        self.assertIn("[/scan-queue] success status_code=200", joined)

    def test_device_control_url_trailing_slash_is_safe_for_access_event(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001/", session=session)

        client.send_access_event(
            event_type="PLOTTER_ENTER",
            plotter_id="plotter-001",
            current_person_count=1,
        )
        self.flush_worker(client)

        self.assertEqual(session.calls[0]["url"], "http://your-domain.example.com:8001/event/access")

    def test_device_control_url_trailing_slash_is_safe_for_scan_queue(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001/", session=session)

        client.send_scan_queue(section_codes=["S-1"], plotter_id="plotter-001")
        self.flush_worker(client)

        self.assertEqual(session.calls[0]["url"], "http://your-domain.example.com:8001/scan-queue")

    def test_scan_queue_is_not_called_when_all_section_codes_are_invalid(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001", session=session)

        with self.assertLogs("api.device_control", level="WARNING"):
            sent = client.send_scan_queue(section_codes=["section-1", "S-A"], plotter_id="plotter-001")

        self.assertFalse(sent)
        self.assertEqual(session.calls, [])

    def test_scan_queue_works_without_settings_sync_mappings(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001", session=session)
        self.assertEqual(client.settings_cache.section_mappings, {})

        sent = client.send_scan_queue(section_codes=["S-1"], plotter_id="plotter-001")
        self.flush_worker(client)

        self.assertTrue(sent)
        self.assertEqual(session.calls[0]["json"]["sections"], [1])

    def test_scan_queue_maps_candidate_sections_to_payload(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://your-domain.example.com:8001", session=session)

        client.send_scan_queue(section_codes=["S-1", "S-3"], plotter_id="plotter-001")
        self.flush_worker(client)

        self.assertEqual(session.calls[0]["json"], {"sections": [1, 3], "plotter_id": "plotter-001"})

    def test_runtime_code_has_no_localhost_device_control_hardcoding(self):
        runtime_files = [
            PROJECT_ROOT / "api" / "device_control.py",
            PROJECT_ROOT / "config" / "settings.py",
            PROJECT_ROOT / "main.py",
            PROJECT_ROOT / "pipeline" / "pipeline.py",
        ]

        for path in runtime_files:
            with self.subTest(path=path):
                self.assertNotIn("localhost:8001", path.read_text(encoding="utf-8"))

    def test_scan_queue_deduplicates_sections_preserving_order(self):
        session = _Session()
        client = DeviceControlClient(base_url="http://device", session=session)

        client.send_scan_queue(section_codes=["S-2", "S-1", "S-2", "S-3"], plotter_id="plotter-001")
        self.flush_worker(client)

        self.assertEqual(session.calls[0]["json"]["sections"], [2, 1, 3])

    def test_settings_sync_failure_keeps_invalid_scan_queue_safely_blocked(self):
        session = _Session(exception=requests.Timeout("settings-sync timed out"))
        client = DeviceControlClient(
            base_url="http://device",
            settings_sync_url="http://backend/settings-sync",
            session=session,
        )

        with self.assertLogs("api.device_control", level="WARNING") as logs:
            synced = client.sync_settings(calibration={"plotters": [], "sections": []})

        self.assertFalse(synced)
        self.assertEqual(client.settings_cache.section_mappings, {})
        self.assertTrue(any("settings-sync failed" in message for message in logs.output))

        session.exception = None
        session.calls.clear()
        sent = client.send_scan_queue(section_codes=["section-1"], plotter_id="plotter-001")

        self.assertFalse(sent)
        self.assertEqual(session.calls, [])

    def test_timestamp_uses_utc_z_format(self):
        client = DeviceControlClient(session=_Session())

        timestamp = client.utc_timestamp()

        self.assertTrue(timestamp.endswith("Z"))
        self.assertNotIn("+00:00", timestamp)

    def test_timeout_and_500_do_not_raise(self):
        timeout_client = DeviceControlClient(
            session=_Session(exception=requests.Timeout("timed out"))
        )
        server_error_client = DeviceControlClient(
            session=_Session([_Response(status_code=500, text="boom")])
        )

        self.assertTrue(
            timeout_client.send_access_event(
                event_type="PLOTTER_ENTER",
                plotter_id="plotter-001",
                current_person_count=1,
            )
        )
        self.flush_worker(timeout_client)
        self.assertEqual(timeout_client.api_failed_count, 1)
        self.assertTrue(
            server_error_client.send_scan_queue(
                section_codes=["S-1"],
                plotter_id="plotter-001",
            )
        )
        self.flush_worker(server_error_client)
        self.assertEqual(server_error_client.api_failed_count, 1)


if __name__ == "__main__":
    unittest.main()
