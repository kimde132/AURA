from __future__ import annotations

import csv
import json
import re
import threading
from pathlib import Path
from typing import Any


TIMING_KEYS = [
    "video_load_seconds",
    "frame_sample_seconds",
    "crop_seconds",
    "process_vision_info_seconds",
    "processor_seconds",
    "generate_seconds",
    "decode_seconds",
    "total_analyze_video_seconds",
]

EVENT_FIELDNAMES = [
    "event_id",
    "event_index",
    "video_name",
    "video_path",
    "sampled_frame_count",
    "max_frames",
    "max_new_tokens",
    "crop_used",
    "crop_area_ratio",
    "crop_width",
    "crop_height",
    "original_width",
    "original_height",
    "raw_response_char_length",
    "generated_token_count",
    "answer_closed",
    "max_token_truncated_suspected",
    "processor_includes_device_move",
    *TIMING_KEYS,
]

_timing_lock = threading.Lock()


def enrich_vlm_timing(
    timing: dict[str, Any],
    *,
    result_text: str,
    event_metadata: dict[str, Any] | None,
    video_path: str,
) -> dict[str, Any]:
    enriched = dict(timing or {})
    metadata = dict(event_metadata or {})
    enriched["event_id"] = metadata.get("event_id")
    enriched["event_index"] = metadata.get("event_index")
    enriched["video_name"] = metadata.get("video_name")
    enriched["video_path"] = video_path
    enriched["raw_response_char_length"] = len(result_text or "")
    enriched["answer_closed"] = bool(re.search(r"</answer>", result_text or "", re.IGNORECASE))
    max_new_tokens = _to_int(enriched.get("max_new_tokens"))
    generated_token_count = _to_int(enriched.get("generated_token_count"))
    enriched["max_token_truncated_suspected"] = bool(
        max_new_tokens
        and generated_token_count
        and generated_token_count >= max_new_tokens
        and not enriched["answer_closed"]
    )
    return enriched


def record_vlm_timing(result_dir: str | Path, timing: dict[str, Any]) -> None:
    if not timing:
        return

    run_dir = _run_dir_for_result_dir(Path(result_dir))
    run_dir.mkdir(parents=True, exist_ok=True)
    event_path = run_dir / "vlm_timing_events.csv"
    summary_path = run_dir / "vlm_timing_summary.json"

    with _timing_lock:
        rows = _read_rows(event_path)
        rows.append(_normalize_event_row(timing))
        _write_rows(event_path, rows)
        _write_summary(summary_path, rows)


def summarize_vlm_timing(rows: list[dict[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "count": len(rows),
        "timings": {},
        "avg_sampled_frame_count": _avg([_to_float(row.get("sampled_frame_count")) for row in rows]),
        "avg_crop_area_ratio": _avg([_to_float(row.get("crop_area_ratio")) for row in rows]),
        "avg_raw_response_char_length": _avg([_to_float(row.get("raw_response_char_length")) for row in rows]),
        "max_token_truncation_count": sum(
            1 for row in rows if _to_bool(row.get("max_token_truncated_suspected"))
        ),
    }
    for key in TIMING_KEYS:
        values = [_to_float(row.get(key)) for row in rows]
        values = [value for value in values if value is not None]
        summary["timings"][key] = _stats(values)
    return summary


def _run_dir_for_result_dir(result_dir: Path) -> Path:
    if result_dir.name == "results":
        return result_dir.parent
    return result_dir


def _normalize_event_row(timing: dict[str, Any]) -> dict[str, Any]:
    row = {}
    for field in EVENT_FIELDNAMES:
        value = timing.get(field)
        if isinstance(value, float):
            row[field] = f"{value:.6f}"
        elif isinstance(value, bool):
            row[field] = "true" if value else "false"
        elif value is None:
            row[field] = ""
        else:
            row[field] = str(value)
    return row


def _read_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=EVENT_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def _write_summary(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(summarize_vlm_timing(rows), file, ensure_ascii=False, indent=2)
        file.write("\n")


def _stats(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"avg": None, "min": None, "max": None}
    return {
        "avg": round(sum(values) / len(values), 6),
        "min": round(min(values), 6),
        "max": round(max(values), 6),
    }


def _avg(values: list[float | None]) -> float | None:
    filtered = [value for value in values if value is not None]
    if not filtered:
        return None
    return round(sum(filtered) / len(filtered), 6)


def _to_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}
