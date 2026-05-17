import argparse
import ast
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


NONE_VALUES = {"", "NONE", "None", "none", "null", "NULL"}
DEFAULT_FINAL_EVENT_CSV = Path("evaluation/final_event_evaluation.csv")
DEFAULT_FINAL_EVENT_SUMMARY = Path("evaluation/final_event_evaluation_summary.json")
DEFAULT_GROUND_TRUTH = Path("evaluation/ground_truth_events.csv")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate event-level final candidate sections from final_event.json. "
            "Use --mode frame-log for prediction_log.csv debug evaluation."
        )
    )
    parser.add_argument(
        "--mode",
        choices=("final-event", "frame-log"),
        default="final-event",
        help="Evaluation mode. Defaults to final-event.",
    )
    parser.add_argument(
        "--events",
        help="Path to a final_event.json file or a directory containing *_final_event.json files.",
    )
    parser.add_argument(
        "--pred",
        help="Path to prediction_log.csv. Used only with --mode frame-log.",
    )
    parser.add_argument(
        "--ground-truth",
        "--gt",
        dest="ground_truth",
        default=str(DEFAULT_GROUND_TRUTH),
        help="Path to ground truth CSV. Defaults to evaluation/ground_truth_events.csv.",
    )
    parser.add_argument(
        "--output",
        help=(
            "Output path. In final-event mode, this is the per-event CSV path. "
            "In frame-log mode, this is the debug JSON path."
        ),
    )
    parser.add_argument(
        "--summary-output",
        help="Final-event summary JSON path. Defaults to evaluation/final_event_evaluation_summary.json.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ground_truth = read_csv(Path(args.ground_truth))

    if args.mode == "frame-log":
        if not args.pred:
            raise SystemExit("--pred is required when --mode frame-log.")
        result = debug_evaluate_prediction_log(read_csv(Path(args.pred)), ground_truth)
        output_path = Path(args.output or "evaluation_result.json")
        write_json(output_path, result)
        print_frame_log_summary(result, output_path)
        return

    if not args.events:
        raise SystemExit("--events is required when --mode final-event.")

    events = read_final_events(Path(args.events))
    result = evaluate_final_events(events, ground_truth)
    output_path = Path(args.output or DEFAULT_FINAL_EVENT_CSV)
    summary_path = Path(args.summary_output or DEFAULT_FINAL_EVENT_SUMMARY)
    write_final_event_csv(output_path, result["events"])
    write_json(summary_path, result["summary"])
    print_final_event_summary(result["summary"], output_path, summary_path)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def read_final_events(path: Path) -> list[dict[str, Any]]:
    if path.is_file():
        event_paths = [path]
    else:
        event_paths = sorted(path.rglob("*_final_event.json"))

    events = []
    for event_path in event_paths:
        with event_path.open(encoding="utf-8-sig") as file:
            event = json.load(file)
        event["_source_path"] = str(event_path)
        event["_source_mtime"] = event_path.stat().st_mtime
        event.setdefault("event_id", event_path.stem.removesuffix("_final_event"))
        events.append(event)
    return events


def evaluate_final_events(
    events: list[dict[str, Any]],
    ground_truth: list[dict[str, str]],
) -> dict[str, Any]:
    event_ground_truth = select_event_ground_truth_rows(ground_truth)
    gt_rows = [parse_event_ground_truth(row, index) for index, row in enumerate(event_ground_truth)]
    matches = match_events_to_ground_truth(events, gt_rows)
    event_results = [evaluate_final_event(event, gt) for event, gt in matches]
    summary = summarize_final_event_results(event_results)
    return {"summary": summary, "events": event_results}


def match_events_to_ground_truth(
    events: list[dict[str, Any]],
    ground_truth: list[dict[str, Any]],
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    event_by_id = {str(event.get("event_id")): event for event in events if event.get("event_id")}
    events_by_video = group_sorted_events(events, "video_name")
    events_by_source_path = group_sorted_events(events, "source_video_path")
    sorted_events = sort_final_events(events)

    matched = []
    used_event_keys = set()
    for index, gt in enumerate(ground_truth):
        event = None
        match_method = "missing_event"

        if gt["event_id"]:
            candidate = event_by_id.get(gt["event_id"])
            if candidate is not None and event_key(candidate) not in used_event_keys:
                event = candidate
                match_method = "event_id"

        if event is None and gt["event_index"] is not None and gt["video_name"]:
            event = event_by_index(events_by_video.get(gt["video_name"], []), gt["event_index"], used_event_keys)
            if event is not None:
                match_method = "video_name_event_index"

        if event is None and gt["event_index"] is not None and gt["source_video_path"]:
            event = event_by_index(
                events_by_source_path.get(gt["source_video_path"], []),
                gt["event_index"],
                used_event_keys,
            )
            if event is not None:
                match_method = "source_video_path_event_index"

        if event is None and gt["start_time"] is not None and gt["end_time"] is not None:
            event = event_by_time_range(events, gt, used_event_keys)
            if event is not None:
                match_method = "time_range"

        if event is None and gt["event_index"] is None:
            event = unique_key_match(events_by_video, gt["video_name"], used_event_keys)
            if event is not None:
                match_method = "video_name"

        if event is None and gt["event_index"] is None:
            event = unique_key_match(events_by_source_path, gt["source_video_path"], used_event_keys)
            if event is not None:
                match_method = "source_video_path"

        has_match_key = bool(
            gt["event_id"]
            or gt["event_index"] is not None
            or gt["video_name"]
            or gt["source_video_path"]
            or (gt["start_time"] is not None and gt["end_time"] is not None)
        )
        legacy_events_without_video_keys = not events_by_video and not events_by_source_path
        can_use_row_order = not has_match_key or (
            not gt["event_id"]
            and gt["event_index"] is None
            and legacy_events_without_video_keys
        )
        if event is None and can_use_row_order:
            event = next_unused_event(sorted_events, used_event_keys)
            if event is not None:
                match_method = "row_order"

        if event is None:
            event = {
                "event_id": gt["event_id"] or gt["video_name"] or f"missing_event_{index}",
                "video_name": gt["video_name"],
                "source_video_path": gt["source_video_path"],
                "gt_event_index": gt["event_index"],
                "final_candidate_sections": [],
                "pose_candidate_sections": [],
                "vlm_candidate_sections": [],
                "vlm_search_strategy": "",
                "vlm_occlusion_level": "",
                "vlm_fallback_used": None,
                "_missing_event": True,
            }

        if not event.get("_missing_event"):
            used_event_keys.add(event_key(event))
        event["_match_method"] = match_method
        matched.append((event, gt))

    extra_events = [
        event
        for event in events
        if event_key(event) not in used_event_keys
    ]
    for event in sort_final_events(extra_events):
        event["_match_method"] = "extra_predicted_event"
        event["_extra_predicted_event"] = True
        matched.append((event, empty_event_ground_truth(len(matched))))
    return matched


def group_sorted_events(events: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        value = normalize_optional(event.get(key))
        if value:
            grouped[value].append(event)
    return {value: sort_final_events(items) for value, items in grouped.items()}


def sort_final_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(events, key=final_event_sort_key)


def final_event_sort_key(event: dict[str, Any]) -> tuple[int, float | str]:
    event_index = parse_int_or_none(event.get("event_index"))
    if event_index is not None:
        return (0, event_index)

    event_id_timestamp = parse_event_id_timestamp(event.get("event_id"))
    if event_id_timestamp is not None:
        return (1, event_id_timestamp)

    source_mtime = event.get("_source_mtime")
    if source_mtime is not None:
        return (2, float(source_mtime))

    return (3, str(event.get("_source_path") or event.get("event_id") or ""))


def parse_event_id_timestamp(event_id: Any) -> int | None:
    if is_none_value(event_id):
        return None
    match = re.search(r"event_(\d+)", str(event_id))
    if not match:
        return None
    return int(match.group(1))


def event_key(event: dict[str, Any]) -> str:
    if event.get("_source_path"):
        return f"path:{event['_source_path']}"
    if event.get("event_id"):
        return f"id:{event['event_id']}"
    return f"object:{id(event)}"


def event_by_index(
    events: list[dict[str, Any]],
    event_index: int,
    used_event_keys: set[str],
) -> dict[str, Any] | None:
    for event in events:
        if parse_int_or_none(event.get("event_index")) != event_index:
            continue
        if event_key(event) not in used_event_keys:
            return event

    if event_index <= 0 or event_index > len(events):
        return None
    event = events[event_index - 1]
    if event_key(event) in used_event_keys:
        return None
    return event


def unique_key_match(
    grouped_events: dict[str, list[dict[str, Any]]],
    key: str,
    used_event_keys: set[str],
) -> dict[str, Any] | None:
    if not key:
        return None
    candidates = [event for event in grouped_events.get(key, []) if event_key(event) not in used_event_keys]
    if len(candidates) != 1:
        return None
    return candidates[0]


def event_by_time_range(
    events: list[dict[str, Any]],
    gt: dict[str, Any],
    used_event_keys: set[str],
) -> dict[str, Any] | None:
    candidates = []
    for event in events:
        if event_key(event) in used_event_keys:
            continue
        if gt["video_name"] and normalize_optional(event.get("video_name")) != gt["video_name"]:
            continue
        event_time = final_event_time(event)
        if event_time is None:
            continue
        if gt["start_time"] <= event_time <= gt["end_time"]:
            candidates.append((abs(event_time - ((gt["start_time"] + gt["end_time"]) / 2)), event))
    if not candidates:
        return None
    return sorted(candidates, key=lambda item: item[0])[0][1]


def final_event_time(event: dict[str, Any]) -> float | None:
    for key in ("timestamp_sec", "event_time", "event_time_sec", "recording_time_sec"):
        value = event.get(key)
        if not is_none_value(value):
            return parse_float(value)
    return None


def evaluate_final_event(event: dict[str, Any], gt: dict[str, Any]) -> dict[str, Any]:
    true_sections = gt["true_sections"]
    final_candidate_sections = parse_candidate_sections(event.get("final_candidate_sections"))
    true_section_set = set(true_sections)
    candidate_set = set(final_candidate_sections)
    has_truth = bool(true_sections)
    hit = true_section_set.issubset(candidate_set) if has_truth else len(final_candidate_sections) == 0
    extra_candidate_count = len([section for section in final_candidate_sections if section not in true_section_set])

    true_action = gt["true_action"]
    predicted_action = normalize_action((event.get("vlm_result") or {}).get("action"))
    action_evaluated = not is_none_value(true_action)
    action_hit = predicted_action == true_action if action_evaluated else None
    extra_predicted_event = bool(event.get("_extra_predicted_event"))
    missing_event = bool(event.get("_missing_event"))
    label_mismatch_warning = detect_label_mismatch(true_sections, final_candidate_sections)

    return {
        "event_id": str(event.get("event_id") or ""),
        "video_name": str(event.get("video_name") or gt["video_name"] or ""),
        "source_video_path": str(event.get("source_video_path") or gt["source_video_path"] or ""),
        "source_path": str(event.get("_source_path") or ""),
        "gt_event_index": "" if gt["event_index"] is None else gt["event_index"],
        "final_event_index": "" if parse_int_or_none(event.get("event_index")) is None else parse_int_or_none(event.get("event_index")),
        "match_method": str(event.get("_match_method") or ""),
        "extra_predicted_event": extra_predicted_event,
        "true_sections": true_sections,
        "final_candidate_sections": final_candidate_sections,
        "hit": hit,
        "candidate_count": len(final_candidate_sections),
        "extra_candidate_count": extra_candidate_count,
        "pose_candidate_sections": parse_candidate_sections(event.get("pose_candidate_sections")),
        "vlm_candidate_sections": parse_candidate_sections(event.get("vlm_candidate_sections")),
        "vlm_search_strategy": str(event.get("vlm_search_strategy") or ""),
        "vlm_occlusion_level": str(event.get("vlm_occlusion_level") or ""),
        "vlm_confidence": event.get("vlm_confidence"),
        "vlm_fallback_used": parse_bool_or_none(event.get("vlm_fallback_used")),
        "true_action": true_action,
        "predicted_action": predicted_action,
        "action_evaluated": action_evaluated,
        "action_hit": action_hit,
        "missing_event": missing_event,
        "label_mismatch_warning": label_mismatch_warning,
    }


def summarize_final_event_results(event_results: list[dict[str, Any]]) -> dict[str, Any]:
    gt_results = [result for result in event_results if not result["extra_predicted_event"]]
    total_events = len(gt_results)
    hit_count = sum(1 for result in gt_results if result["hit"])
    candidate_counts = [result["candidate_count"] for result in gt_results]
    extra_counts = [result["extra_candidate_count"] for result in gt_results]
    fallback_count = sum(1 for result in gt_results if result["vlm_fallback_used"] is True)
    matched_event_count = sum(1 for result in gt_results if not result["missing_event"])
    missing_event_count = sum(1 for result in gt_results if result["missing_event"])
    extra_predicted_event_count = sum(1 for result in event_results if result["extra_predicted_event"])
    label_mismatch_warning_count = sum(1 for result in gt_results if result["label_mismatch_warning"])

    strategy_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"count": 0, "hit_count": 0})
    for result in gt_results:
        strategy = result["vlm_search_strategy"] or "UNKNOWN"
        strategy_counts[strategy]["count"] += 1
        strategy_counts[strategy]["hit_count"] += int(result["hit"])

    strategy_summary = {
        strategy: {
            "count": values["count"],
            "hit_count": values["hit_count"],
            "recall": safe_rate(values["hit_count"], values["count"]),
        }
        for strategy, values in sorted(strategy_counts.items())
    }

    return {
        "total_events": total_events,
        "hit_count": hit_count,
        "recall": safe_rate(hit_count, total_events),
        "average_candidate_count": average(candidate_counts),
        "average_extra_candidate_count": average(extra_counts),
        "vlm_fallback_count": fallback_count,
        "matched_event_count": matched_event_count,
        "missing_event_count": missing_event_count,
        "extra_predicted_event_count": extra_predicted_event_count,
        "unmatched_final_event_count": extra_predicted_event_count,
        "label_mismatch_warning_count": label_mismatch_warning_count,
        "strategy_summary": strategy_summary,
    }


def parse_event_ground_truth(row: dict[str, str], index: int) -> dict[str, Any]:
    source_video_path = row.get("source_video_path") or row.get("video_path") or ""
    video_name = row.get("video_name") or Path(source_video_path).name
    true_sections_value = first_present(
        row.get("true_sections"),
        row.get("expected_section"),
        row.get("expected_candidate_sections"),
    )
    true_sections = parse_candidate_sections(true_sections_value)
    if len(true_sections) == 1 and is_none_value(true_sections[0]):
        true_sections = []

    return {
        "index": index,
        "event_id": normalize_optional(row.get("event_id")),
        "video_name": normalize_optional(video_name),
        "source_video_path": normalize_optional(source_video_path),
        "event_index": parse_int_or_none(row.get("event_index")),
        "start_time": parse_optional_seconds(row.get("start_time") or row.get("start_sec")),
        "end_time": parse_optional_seconds(row.get("end_time") or row.get("end_sec")),
        "true_sections": true_sections,
        "true_action": normalize_action(row.get("true_action")),
    }


def select_event_ground_truth_rows(ground_truth: list[dict[str, str]]) -> list[dict[str, str]]:
    if not ground_truth:
        return []

    has_event_columns = any(
        any(
            key in row
            for key in (
                "event_id",
                "video_name",
                "source_video_path",
                "event_index",
                "start_time",
                "end_time",
                "true_sections",
                "true_action",
            )
        )
        for row in ground_truth
    )
    if has_event_columns:
        return ground_truth

    exit_rows = [
        row
        for row in ground_truth
        if str(row.get("event_type", "")).strip().upper() == "EXIT"
    ]
    if exit_rows:
        return exit_rows

    return [
        row
        for row in ground_truth
        if not is_none_value(row.get("expected_section"))
    ]


def empty_event_ground_truth(index: int) -> dict[str, Any]:
    return {
        "index": index,
        "event_id": "",
        "video_name": "",
        "source_video_path": "",
        "event_index": None,
        "start_time": None,
        "end_time": None,
        "true_sections": [],
        "true_action": "NONE",
    }


def write_final_event_csv(path: Path, event_results: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "event_id",
        "video_name",
        "source_video_path",
        "gt_event_index",
        "final_event_index",
        "match_method",
        "extra_predicted_event",
        "true_sections",
        "final_candidate_sections",
        "hit",
        "candidate_count",
        "extra_candidate_count",
        "pose_candidate_sections",
        "vlm_candidate_sections",
        "vlm_search_strategy",
        "vlm_occlusion_level",
        "vlm_confidence",
        "vlm_fallback_used",
        "true_action",
        "predicted_action",
        "action_evaluated",
        "action_hit",
        "missing_event",
        "label_mismatch_warning",
        "source_path",
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for result in event_results:
            row = dict(result)
            for key in (
                "true_sections",
                "final_candidate_sections",
                "pose_candidate_sections",
                "vlm_candidate_sections",
            ):
                row[key] = json.dumps(row[key], ensure_ascii=False)
            writer.writerow(row)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True) if path.parent != Path("") else None
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")


def debug_evaluate_prediction_log(
    predictions: list[dict[str, str]],
    ground_truth: list[dict[str, str]],
) -> dict[str, Any]:
    interval_results = []
    candidate_eval_count = 0
    candidate_hit_count = 0
    top1_eval_count = 0
    top1_hit_count = 0
    false_positive_count = 0
    false_negative_count = 0
    fallback_eval_count = 0
    fallback_match_count = 0

    parsed_predictions = [parse_prediction(row) for row in predictions]

    for index, gt_row in enumerate(ground_truth):
        interval = parse_frame_log_ground_truth(gt_row, index)
        interval_predictions = [
            prediction
            for prediction in parsed_predictions
            if interval["start_sec"] <= prediction["timestamp_sec"] <= interval["end_sec"]
        ]
        interval_eval = evaluate_interval(interval, interval_predictions)
        interval_results.append(interval_eval)

        if interval_eval["candidate_evaluated"]:
            candidate_eval_count += 1
            candidate_hit_count += int(interval_eval["candidate_hit"])

        if interval_eval["top1_evaluated"]:
            top1_eval_count += 1
            top1_hit_count += int(interval_eval["top1_hit"])

        false_positive_count += interval_eval["false_positive_count"]
        false_negative_count += interval_eval["false_negative_count"]

        if interval_eval["fallback_evaluated"]:
            fallback_eval_count += 1
            fallback_match_count += int(interval_eval["fallback_matched"])

    metrics = {
        "candidate_hit_rate": safe_rate(candidate_hit_count, candidate_eval_count),
        "top1_accuracy": safe_rate(top1_hit_count, top1_eval_count),
        "false_positive_count": false_positive_count,
        "false_negative_count": false_negative_count,
        "fallback_match_rate": safe_rate(fallback_match_count, fallback_eval_count),
    }

    counts = {
        "ground_truth_intervals": len(ground_truth),
        "prediction_rows": len(predictions),
        "candidate_eval_count": candidate_eval_count,
        "top1_eval_count": top1_eval_count,
        "fallback_eval_count": fallback_eval_count,
    }

    return {
        "mode": "frame-log-debug",
        "note": "prediction_log.csv is frame-level debug data, not final candidate-section evaluation.",
        "metrics": metrics,
        "counts": counts,
        "intervals": interval_results,
    }


def evaluate_interval(interval: dict[str, Any], predictions: list[dict[str, Any]]) -> dict[str, Any]:
    expected_section = interval["expected_section"]
    expected_none = is_none_value(expected_section)
    predicted_candidates = []
    predicted_top_sections = []
    fallback_values = []

    for prediction in predictions:
        predicted_candidates.extend(prediction["candidate_sections"])
        if not is_none_value(prediction["top_section"]):
            predicted_top_sections.append(prediction["top_section"])
        if prediction["fallback_used"] is not None:
            fallback_values.append(bool(prediction["fallback_used"]))

    unique_candidates = sorted(set(predicted_candidates))
    unique_top_sections = sorted(set(predicted_top_sections))
    candidate_hit = False if expected_none else expected_section in unique_candidates
    top1_hit = False if expected_none else expected_section in unique_top_sections

    false_positive_count = 0
    false_negative_count = 0
    if expected_none:
        false_positive_count = 1 if unique_candidates or unique_top_sections else 0
    else:
        false_negative_count = 1 if not unique_candidates else 0

    fallback_expected = interval["expected_fallback"]
    fallback_evaluated = fallback_expected is True
    fallback_matched = any(fallback_values) if fallback_evaluated else False

    return {
        "scenario": interval["scenario"],
        "video_path": interval["video_path"],
        "start_sec": interval["start_sec"],
        "end_sec": interval["end_sec"],
        "event_type": interval["event_type"],
        "expected_section": expected_section,
        "prediction_count": len(predictions),
        "predicted_candidate_sections": unique_candidates,
        "predicted_top_sections": unique_top_sections,
        "candidate_evaluated": not expected_none,
        "candidate_hit": candidate_hit,
        "top1_evaluated": not expected_none,
        "top1_hit": top1_hit,
        "false_positive_count": false_positive_count,
        "false_negative_count": false_negative_count,
        "fallback_evaluated": fallback_evaluated,
        "fallback_matched": fallback_matched,
    }


def parse_frame_log_ground_truth(row: dict[str, str], index: int) -> dict[str, Any]:
    return {
        "index": index,
        "scenario": row.get("scenario", ""),
        "video_path": row.get("video_path", ""),
        "start_sec": parse_float(row.get("start_sec")),
        "end_sec": parse_float(row.get("end_sec")),
        "event_type": row.get("event_type", ""),
        "expected_section": normalize_section(row.get("expected_section")),
        "expected_candidate_sections": parse_list(row.get("expected_candidate_sections")),
        "expected_fallback": parse_bool_or_none(row.get("expected_fallback")),
    }


def parse_prediction(row: dict[str, str]) -> dict[str, Any]:
    top_section = parse_top_section(row.get("top_section"))
    return {
        "frame_idx": parse_int(row.get("frame_idx")),
        "timestamp_sec": parse_float(row.get("timestamp_sec")),
        "candidate_sections": parse_candidate_sections(row.get("candidate_sections")),
        "top_section": top_section,
        "fallback_used": parse_bool_or_none(row.get("fallback_used")),
    }


def parse_candidate_sections(value: Any) -> list[str]:
    parsed = parse_list(value)
    sections = []
    for item in parsed:
        if isinstance(item, dict):
            section = item.get("section_id") or item.get("id") or item.get("section")
            if section is not None and not is_none_value(section):
                sections.append(str(section).strip())
        elif not is_none_value(item):
            sections.append(str(item).strip())
    return sections


def parse_top_section(value: str | None) -> str:
    if is_none_value(value):
        return "NONE"

    parsed = parse_value(value)
    if isinstance(parsed, dict):
        section = parsed.get("section_id") or parsed.get("id") or parsed.get("section")
        return normalize_section(section)
    if isinstance(parsed, list):
        sections = parse_candidate_sections(value)
        return sections[0] if sections else "NONE"
    return normalize_section(parsed)


def parse_list(value: Any) -> list[Any]:
    if is_none_value(value):
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]

    parsed = parse_value(value)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        return [parsed]

    text = str(parsed).strip()
    if ";" in text:
        return [part.strip() for part in text.split(";") if part.strip()]
    if "," in text:
        return [part.strip() for part in text.split(",") if part.strip()]
    return [text] if text else []


def parse_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (list, dict)):
        return value

    text = str(value).strip()
    if is_none_value(text):
        return None

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text


def normalize_section(value: Any) -> str:
    if is_none_value(value):
        return "NONE"
    return str(value).strip()


def normalize_action(value: Any) -> str:
    if is_none_value(value):
        return "NONE"
    return str(value).strip()


def normalize_optional(value: Any) -> str:
    if is_none_value(value):
        return ""
    return str(value).strip()


def first_present(*values: Any) -> Any:
    for value in values:
        if not is_none_value(value):
            return value
    return None


def parse_bool_or_none(value: Any) -> bool | None:
    if is_none_value(value):
        return None
    if isinstance(value, bool):
        return value

    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return None


def parse_float(value: Any) -> float:
    if is_none_value(value):
        return 0.0
    return float(value)


def parse_int(value: Any) -> int:
    if is_none_value(value):
        return 0
    return int(float(value))


def parse_int_or_none(value: Any) -> int | None:
    if is_none_value(value):
        return None
    return int(float(value))


def parse_optional_seconds(value: Any) -> float | None:
    if is_none_value(value):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if ":" not in text:
        try:
            return float(text)
        except ValueError as exc:
            raise ValueError(f"Invalid time value '{value}'. Expected seconds, MM:SS, or HH:MM:SS.") from exc

    parts = text.split(":")
    if len(parts) not in {2, 3}:
        raise ValueError(f"Invalid time value '{value}'. Expected MM:SS or HH:MM:SS.")

    try:
        values = [float(part) for part in parts]
    except ValueError as exc:
        raise ValueError(f"Invalid time value '{value}'. Time components must be numeric.") from exc

    if any(part < 0 for part in values):
        raise ValueError(f"Invalid time value '{value}'. Time components must be non-negative.")
    if len(parts) == 2:
        minutes, seconds = values
        return minutes * 60 + seconds

    hours, minutes, seconds = values
    return hours * 3600 + minutes * 60 + seconds


def parse_optional_float(value: Any) -> float | None:
    return parse_optional_seconds(value)


def next_unused_event(events: list[dict[str, Any]], used_event_keys: set[str]) -> dict[str, Any] | None:
    for event in events:
        if event_key(event) not in used_event_keys:
            return event
    return None


def detect_label_mismatch(true_sections: list[str], final_candidate_sections: list[str]) -> bool:
    true_prefixes = section_prefixes(true_sections)
    predicted_prefixes = section_prefixes(final_candidate_sections)
    if not true_prefixes or not predicted_prefixes:
        return False
    known_prefixes = {"A", "B", "C", "S"}
    if not (true_prefixes & known_prefixes) or not (predicted_prefixes & known_prefixes):
        return False
    return true_prefixes.isdisjoint(predicted_prefixes)


def section_prefixes(sections: list[str]) -> set[str]:
    prefixes = set()
    for section in sections:
        text = str(section).strip()
        if "-" in text:
            prefixes.add(text.split("-", 1)[0])
    return prefixes


def is_none_value(value: Any) -> bool:
    if value is None:
        return True
    return str(value).strip() in NONE_VALUES


def safe_rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(numerator / denominator, 6)


def average(values: list[int]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 6)


def print_final_event_summary(summary: dict[str, Any], output_path: Path, summary_path: Path) -> None:
    print("Final Event Evaluation Summary")
    print("==============================")
    print(f"total_events: {summary['total_events']}")
    print(f"hit_count: {summary['hit_count']}")
    print(f"recall: {format_metric(summary['recall'])}")
    print(f"average_candidate_count: {format_metric(summary['average_candidate_count'])}")
    print(f"average_extra_candidate_count: {format_metric(summary['average_extra_candidate_count'])}")
    print(f"vlm_fallback_count: {summary['vlm_fallback_count']}")
    print(f"matched_event_count: {summary['matched_event_count']}")
    print(f"missing_event_count: {summary['missing_event_count']}")
    print(f"extra_predicted_event_count: {summary['extra_predicted_event_count']}")
    print(f"label_mismatch_warning_count: {summary['label_mismatch_warning_count']}")
    print(f"saved_csv: {output_path}")
    print(f"saved_summary: {summary_path}")


def print_frame_log_summary(result: dict[str, Any], output_path: Path) -> None:
    metrics = result["metrics"]
    counts = result["counts"]

    print("Frame Log Debug Evaluation Summary")
    print("==================================")
    print(f"ground_truth_intervals: {counts['ground_truth_intervals']}")
    print(f"prediction_rows: {counts['prediction_rows']}")
    print(f"candidate_hit_rate: {format_metric(metrics['candidate_hit_rate'])}")
    print(f"top1_accuracy: {format_metric(metrics['top1_accuracy'])}")
    print(f"false_positive_count: {metrics['false_positive_count']}")
    print(f"false_negative_count: {metrics['false_negative_count']}")
    print(f"fallback_match_rate: {format_metric(metrics['fallback_match_rate'])}")
    print(f"saved: {output_path}")


def format_metric(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"{value:.4f}"


if __name__ == "__main__":
    main()
