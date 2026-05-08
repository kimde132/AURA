from __future__ import annotations

from typing import Any


VALID_ACTIONS = {"pickup", "restock", "None"}
VALID_OCCLUSION_LEVELS = {"low", "medium", "high"}
VALID_SEARCH_STRATEGIES = {
    "use_candidates",
    "expand_candidates",
    "scan_overlap_area",
    "scan_all_sections",
    "ignore",
}

DEFAULT_VLM_RESULT = {
    "action": "None",
    "candidate_sections": [],
    "occlusion_level": "low",
    "search_strategy": "ignore",
    "confidence": 0.0,
    "reason": "VLM analysis failed or returned invalid output.",
}


def normalize_section_id(value: Any, all_sections: list[str] | None = None) -> str | None:
    if value is None or isinstance(value, bool):
        return None

    all_sections = normalize_all_sections(all_sections)
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer()):
        return _legacy_number_to_section(int(value), all_sections)

    text = str(value).strip()
    if not text:
        return None

    if text in all_sections:
        return text

    if text.isdigit():
        return _legacy_number_to_section(int(text), all_sections)

    return text


def normalize_section_list(values: Any, all_sections: list[str] | None = None) -> list[str]:
    if values is None:
        return []

    if isinstance(values, dict):
        values = [values.get("section_id") or values.get("id") or values.get("section")]
    elif not isinstance(values, list):
        values = [values]

    normalized = []
    for value in values:
        if isinstance(value, dict):
            value = value.get("section_id") or value.get("id") or value.get("section")
        section_id = normalize_section_id(value, all_sections)
        if section_id is not None:
            normalized.append(section_id)

    return _dedupe_preserve_order(normalized)


def normalize_all_sections(values: Any) -> list[str]:
    if values is None:
        return []

    if isinstance(values, dict):
        values = [values.get("section_id") or values.get("id") or values.get("section")]
    elif not isinstance(values, list):
        values = [values]

    normalized = []
    for value in values:
        if isinstance(value, dict):
            value = value.get("section_id") or value.get("id") or value.get("section")
        if value is not None and not isinstance(value, bool):
            text = str(value).strip()
            if text:
                normalized.append(text)
    return _dedupe_preserve_order(normalized)


def normalize_vlm_result(raw_result: dict | None, all_sections: list[str] | None = None) -> dict:
    if not isinstance(raw_result, dict):
        return dict(DEFAULT_VLM_RESULT)

    action = _normalize_action(raw_result.get("action", "None"))
    candidate_sections = normalize_section_list(
        raw_result.get("candidate_sections", raw_result.get("section")),
        all_sections,
    )

    occlusion_level = raw_result.get("occlusion_level", "low")
    if occlusion_level not in VALID_OCCLUSION_LEVELS:
        occlusion_level = "low"

    search_strategy = raw_result.get("search_strategy")
    if search_strategy not in VALID_SEARCH_STRATEGIES:
        if action == "None":
            search_strategy = "ignore"
        elif occlusion_level == "high":
            search_strategy = "scan_all_sections"
        else:
            search_strategy = "use_candidates"

    confidence = _clamp_float(raw_result.get("confidence", 0.0), 0.0, 1.0)
    reason = str(raw_result.get("reason") or "").strip()

    if "candidate_sections" not in raw_result and "section" in raw_result:
        reason = reason or "Converted from legacy VLM output."

    if action == "None":
        candidate_sections = []
        search_strategy = "ignore"

    return {
        "action": action,
        "candidate_sections": candidate_sections,
        "occlusion_level": occlusion_level,
        "search_strategy": search_strategy,
        "confidence": confidence,
        "reason": reason,
    }


def merge_candidate_sections(
    pose_candidates: list[str],
    vlm_result: dict,
    all_sections: list[str],
    overlap_sections: list[str] | None = None,
) -> list[str]:
    all_sections = normalize_all_sections(all_sections)
    all_section_set = set(all_sections)
    pose_candidates = normalize_section_list(pose_candidates, all_sections)
    vlm_result = normalize_vlm_result(vlm_result, all_sections)
    vlm_candidates = normalize_section_list(vlm_result.get("candidate_sections"), all_sections)
    search_strategy = vlm_result["search_strategy"]

    final_candidates = set(pose_candidates)

    if search_strategy == "ignore":
        return _order_by_all_sections(final_candidates, all_sections)

    if search_strategy == "use_candidates":
        final_candidates.update(vlm_candidates)
        return _filter_and_order(final_candidates, all_sections, all_section_set)

    if search_strategy == "expand_candidates":
        final_candidates.update(vlm_candidates)
        final_candidates.update(_neighbor_sections(final_candidates, all_sections))
        return _filter_and_order(final_candidates, all_sections, all_section_set)

    if search_strategy == "scan_overlap_area":
        if overlap_sections:
            final_candidates.update(normalize_section_list(overlap_sections, all_sections))
            return _filter_and_order(final_candidates, all_sections, all_section_set)

        # TODO: Replace this fallback with bbox-based person/section overlap calculation.
        final_candidates.update(vlm_candidates)
        final_candidates.update(_neighbor_sections(final_candidates, all_sections))
        return _filter_and_order(final_candidates, all_sections, all_section_set)

    if search_strategy == "scan_all_sections":
        return list(all_sections)

    return _filter_and_order(final_candidates | set(vlm_candidates), all_sections, all_section_set)


def _legacy_number_to_section(value: int, all_sections: list[str]) -> str:
    if all_sections and 1 <= value <= len(all_sections):
        return all_sections[value - 1]
    return str(value)


def _neighbor_sections(sections: set[str], all_sections: list[str]) -> set[str]:
    neighbors = set()
    for section in sections:
        if section not in all_sections:
            continue
        index = all_sections.index(section)
        for neighbor_index in (index - 1, index + 1):
            if 0 <= neighbor_index < len(all_sections):
                neighbors.add(all_sections[neighbor_index])
    return neighbors


def _filter_and_order(sections: set[str], all_sections: list[str], all_section_set: set[str]) -> list[str]:
    if not all_sections:
        return sorted(sections)
    return [section for section in all_sections if section in sections and section in all_section_set]


def _order_by_all_sections(sections: set[str], all_sections: list[str]) -> list[str]:
    if not all_sections:
        return sorted(sections)
    ordered = [section for section in all_sections if section in sections]
    extras = sorted(section for section in sections if section not in set(all_sections))
    return ordered + extras


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _clamp_float(value: Any, minimum: float, maximum: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = minimum
    return max(minimum, min(maximum, number))


def _normalize_action(value: Any) -> str:
    text = str(value or "None").strip().lower()
    if text == "pickup":
        return "pickup"
    if text == "restock":
        return "restock"
    if text == "none":
        return "None"
    return "None"
