import argparse
import ast
import csv
import json
from pathlib import Path
from typing import Any


NONE_VALUES = {"", "NONE", "None", "none", "null", "NULL"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate prediction_log.csv against ground truth intervals.")
    parser.add_argument("--pred", required=True, help="Path to prediction_log.csv.")
    parser.add_argument("--gt", required=True, help="Path to ground_truth.csv.")
    parser.add_argument(
        "--output",
        default="evaluation_result.json",
        help="Output JSON path. Defaults to evaluation_result.json in the current directory.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    predictions = read_csv(Path(args.pred))
    ground_truth = read_csv(Path(args.gt))

    result = evaluate(predictions, ground_truth)
    output_path = Path(args.output)
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print_summary(result, output_path)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def evaluate(predictions: list[dict[str, str]], ground_truth: list[dict[str, str]]) -> dict[str, Any]:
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
        interval = parse_ground_truth(gt_row, index)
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


def parse_ground_truth(row: dict[str, str], index: int) -> dict[str, Any]:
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


def parse_candidate_sections(value: str | None) -> list[str]:
    parsed = parse_list(value)
    sections = []
    for item in parsed:
        if isinstance(item, dict):
            section = item.get("section_id") or item.get("id") or item.get("section")
            if section is not None:
                sections.append(str(section))
        elif not is_none_value(item):
            sections.append(str(item))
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


def parse_list(value: str | None) -> list[Any]:
    if is_none_value(value):
        return []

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


def parse_value(value: str | None) -> Any:
    if value is None:
        return None

    text = value.strip()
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


def is_none_value(value: Any) -> bool:
    if value is None:
        return True
    return str(value).strip() in NONE_VALUES


def safe_rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(numerator / denominator, 6)


def print_summary(result: dict[str, Any], output_path: Path) -> None:
    metrics = result["metrics"]
    counts = result["counts"]

    print("Evaluation Summary")
    print("==================")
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
