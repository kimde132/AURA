import gc
import json
import os
import queue
import threading
import time

from monitoring.metrics import (
    pending_vlm_tasks,
    vlm_error_total,
    vlm_queue_size,
    vlm_request_seconds,
    vlm_success_total,
)
from tools.vlm import analyze_video, extract_json_from_output, print_parsed_output
from utils.logger import get_logger
from utils.vlm_result import (
    DEFAULT_VLM_RESULT,
    merge_candidate_sections,
    normalize_section_list,
    normalize_vlm_result,
)
from utils.vlm_timing import enrich_vlm_timing, record_vlm_timing


vlm_queue = queue.Queue()
worker_thread = None
logger = get_logger(__name__)


def get_pending_vlm_task_count() -> int:
    with vlm_queue.mutex:
        return int(vlm_queue.unfinished_tasks)


def vlm_worker(vlm_model, vlm_processor, result_dir):
    logger.debug("[VLM] Worker thread started. Waiting for tasks.")
    while True:
        callback = None
        event_id = None
        event_metadata = {}
        video_path = None
        pose_candidates = []
        all_sections = []
        try:
            task_data = vlm_queue.get()
            vlm_queue_size.set(vlm_queue.qsize())
            pending_vlm_tasks.set(get_pending_vlm_task_count())
            if task_data is None:
                break

            (
                video_path,
                person_id,
                pose_candidates,
                all_sections,
                overlap_sections,
                event_id,
                event_metadata,
                callback,
            ) = _parse_task_data(task_data)
            logger.info("[VLM] Task started: person_id=%s event_id=%s", person_id, event_id)
            merge_payload = _analyze_and_merge(
                vlm_model=vlm_model,
                vlm_processor=vlm_processor,
                video_path=video_path,
                result_dir=result_dir,
                pose_candidates=pose_candidates,
                all_sections=all_sections,
                overlap_sections=overlap_sections,
                event_metadata=event_metadata,
            )
            logger.debug("[VLM] Task completed: video=%s", os.path.splitext(os.path.basename(video_path))[0])
            try:
                print_parsed_output(json.dumps(merge_payload["vlm_result"], ensure_ascii=False))
            except Exception as print_error:
                logger.debug("[VLM] Failed to render parsed debug output: %s", print_error)
            vlm_success_total.inc()
            if callback is not None:
                callback(event_id, merge_payload)
        except Exception as e:
            vlm_error_total.inc()
            logger.exception("[VLM] Error during worker processing.")
            if video_path is not None:
                video_base_name = os.path.splitext(os.path.basename(video_path))[0]
                merge_payload = _save_default_result(
                    result_dir,
                    video_base_name,
                    pose_candidates=pose_candidates,
                    all_sections=all_sections,
                    event_metadata=event_metadata,
                    fallback_reason=str(e),
                )
                if callback is not None:
                    callback(event_id, merge_payload)
        finally:
            gc.collect()
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

            vlm_queue.task_done()
            vlm_queue_size.set(vlm_queue.qsize())
            pending_vlm_tasks.set(get_pending_vlm_task_count())


def run_vlm_analysis(
    vlm_model,
    vlm_processor,
    video_path,
    person_id,
    result_dir,
    pose_candidates=None,
    all_sections=None,
    overlap_sections=None,
    event_metadata=None,
    event_id=None,
    on_complete=None,
):
    global worker_thread

    if worker_thread is None or not worker_thread.is_alive():
        worker_thread = threading.Thread(
            target=vlm_worker,
            args=(vlm_model, vlm_processor, result_dir),
            daemon=True,
        )
        worker_thread.start()

    vlm_queue.put(
        {
            "video_path": video_path,
            "person_id": person_id,
            "pose_candidates": normalize_section_list(pose_candidates, all_sections),
            "all_sections": normalize_section_list(all_sections),
            "overlap_sections": normalize_section_list(overlap_sections, all_sections),
            "event_metadata": event_metadata or {},
            "event_id": event_id,
            "on_complete": on_complete,
        }
    )
    vlm_queue_size.set(vlm_queue.qsize())
    pending_vlm_tasks.set(get_pending_vlm_task_count())
    logger.info(
        "[VLM] Task queued: person_id=%s event_id=%s queue_size=%s",
        person_id,
        event_id,
        vlm_queue.qsize(),
    )


def run_vlm_analysis_sync(
    vlm_model,
    vlm_processor,
    video_path,
    person_id,
    result_dir,
    pose_candidates=None,
    all_sections=None,
    overlap_sections=None,
):
    logger.info("[VLM] Processing task synchronously: person_id=%s", person_id)
    pose_candidates = normalize_section_list(pose_candidates, all_sections)
    all_sections = normalize_section_list(all_sections)
    overlap_sections = normalize_section_list(overlap_sections, all_sections)

    try:
        merge_payload = _analyze_and_merge(
            vlm_model=vlm_model,
            vlm_processor=vlm_processor,
            video_path=video_path,
            result_dir=result_dir,
            pose_candidates=pose_candidates,
            all_sections=all_sections,
            overlap_sections=overlap_sections,
            event_metadata=None,
        )
        vlm_success_total.inc()
        return merge_payload
    except Exception as e:
        vlm_error_total.inc()
        logger.exception("[VLM] Error during synchronous processing.")
        video_base_name = os.path.splitext(os.path.basename(video_path))[0]
        return _save_default_result(
            result_dir,
            video_base_name,
            pose_candidates=pose_candidates,
            all_sections=all_sections,
            fallback_reason=str(e),
        )


def _parse_task_data(task_data):
    if isinstance(task_data, dict):
        all_sections = task_data.get("all_sections") or []
        return (
            task_data.get("video_path"),
            task_data.get("person_id"),
            normalize_section_list(task_data.get("pose_candidates"), all_sections),
            normalize_section_list(all_sections),
            normalize_section_list(task_data.get("overlap_sections"), all_sections),
            task_data.get("event_id"),
            dict(task_data.get("event_metadata") or {}),
            task_data.get("on_complete"),
        )

    if len(task_data) == 2:
        video_path, person_id = task_data
        return video_path, person_id, [], [], [], None, {}, None

    video_path, person_id, pose_candidates, all_sections, overlap_sections = task_data
    return video_path, person_id, pose_candidates or [], all_sections or [], overlap_sections or [], None, {}, None


def _analyze_and_merge(
    vlm_model,
    vlm_processor,
    video_path,
    result_dir,
    pose_candidates,
    all_sections,
    overlap_sections,
    event_metadata=None,
):
    os.makedirs(result_dir, exist_ok=True)
    video_base_name = os.path.splitext(os.path.basename(video_path))[0]
    pose_candidates = normalize_section_list(pose_candidates, all_sections)
    all_sections = normalize_section_list(all_sections)
    overlap_sections = normalize_section_list(overlap_sections, all_sections)

    analysis_start = time.time()
    vlm_crop_metadata = {}
    vlm_timing_metadata = {}
    with vlm_request_seconds.time():
        result_text = analyze_video(
            vlm_model,
            vlm_processor,
            video_path,
            plotter_id=(event_metadata or {}).get("plotter_id"),
            crop_metadata=vlm_crop_metadata,
            timing_metadata=vlm_timing_metadata,
        )
    analysis_elapsed = time.time() - analysis_start
    logger.debug("[VLM] analyze_video elapsed: %.2fs", analysis_elapsed)
    try:
        vlm_timing_metadata = enrich_vlm_timing(
            vlm_timing_metadata,
            result_text=result_text,
            event_metadata=event_metadata,
            video_path=video_path,
        )
        record_vlm_timing(result_dir, vlm_timing_metadata)
    except Exception:
        logger.exception("[VLM] Failed to record timing metadata.")

    log_file = os.path.join(result_dir, f"{video_base_name}.txt")
    try:
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(result_text)
    except Exception:
        logger.exception("[VLM] Failed to save raw VLM response: %s", log_file)
        raise

    fallback_used = False
    fallback_reason = ""
    json_data = extract_json_from_output(result_text)
    try:
        raw_vlm_result = json.loads(json_data)
    except json.JSONDecodeError as e:
        raw_vlm_result = dict(DEFAULT_VLM_RESULT)
        fallback_used = True
        fallback_reason = f"VLM JSON parse failed: {e}"
        logger.warning("[VLM] JSON parse failed. Falling back to pose candidates: %s", e)

    vlm_result = normalize_vlm_result(raw_vlm_result, all_sections)
    if fallback_used:
        vlm_result["reason"] = fallback_reason

    final_candidates = (
        list(pose_candidates)
        if fallback_used
        else merge_candidate_sections(
            pose_candidates=pose_candidates,
            vlm_result=vlm_result,
            all_sections=all_sections,
            overlap_sections=overlap_sections,
        )
    )

    json_file = os.path.join(result_dir, f"{video_base_name}.json")
    try:
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(vlm_result, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except Exception:
        logger.exception("[VLM] Failed to save normalized VLM result: %s", json_file)
        raise

    return _save_merge_result(
        result_dir=result_dir,
        video_base_name=video_base_name,
        pose_candidates=pose_candidates,
        vlm_result=vlm_result,
        final_candidates=final_candidates,
        overlap_sections=overlap_sections,
        event_metadata=event_metadata,
        fallback_used=fallback_used,
        fallback_reason=fallback_reason,
        vlm_crop_metadata=vlm_crop_metadata,
        vlm_timing_metadata=vlm_timing_metadata,
    )


def _save_merge_result(
    result_dir,
    video_base_name,
    pose_candidates,
    vlm_result,
    final_candidates,
    overlap_sections=None,
    event_metadata=None,
    fallback_used=False,
    fallback_reason="",
    vlm_crop_metadata=None,
    vlm_timing_metadata=None,
):
    os.makedirs(result_dir, exist_ok=True)
    overlap_sections = normalize_section_list(overlap_sections)
    event_metadata = dict(event_metadata or {})
    payload = {
        **event_metadata,
        "pose_candidate_sections": normalize_section_list(pose_candidates),
        "vlm_candidate_sections": normalize_section_list(vlm_result["candidate_sections"]),
        "overlap_sections": overlap_sections,
        "final_candidate_sections": normalize_section_list(final_candidates),
        "vlm_result": vlm_result,
        "merge_strategy": vlm_result["search_strategy"],
        "overlap_area_fallback_used": bool(
            vlm_result["search_strategy"] == "scan_overlap_area"
            and not overlap_sections
        ),
        "vlm_used_for_final_candidates": bool(
            not fallback_used and vlm_result["search_strategy"] != "ignore"
        ),
        "vlm_fallback_used": bool(fallback_used),
    }
    if vlm_crop_metadata:
        payload["vlm_crop"] = dict(vlm_crop_metadata)
    if vlm_timing_metadata:
        payload["vlm_timing"] = dict(vlm_timing_metadata)
    if fallback_reason:
        payload["fallback_reason"] = fallback_reason

    merge_file = os.path.join(result_dir, f"{video_base_name}_candidate_merge.json")
    try:
        with open(merge_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except Exception:
        logger.exception("[VLM] Failed to save candidate_merge: %s", merge_file)
        raise
    return payload


def _save_default_result(
    result_dir,
    video_base_name,
    pose_candidates=None,
    all_sections=None,
    event_metadata=None,
    fallback_reason="",
):
    pose_candidates = normalize_section_list(pose_candidates, all_sections)
    vlm_result = normalize_vlm_result(dict(DEFAULT_VLM_RESULT), all_sections)
    reason = fallback_reason or vlm_result["reason"]
    vlm_result["reason"] = reason

    os.makedirs(result_dir, exist_ok=True)
    log_file = os.path.join(result_dir, f"{video_base_name}.txt")
    json_file = os.path.join(result_dir, f"{video_base_name}.json")
    try:
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(reason)
            f.write("\n")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(vlm_result, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except Exception:
        logger.exception("[VLM] Failed to save fallback VLM result for %s", video_base_name)
        raise

    return _save_merge_result(
        result_dir=result_dir,
        video_base_name=video_base_name,
        pose_candidates=pose_candidates,
        vlm_result=vlm_result,
        final_candidates=pose_candidates,
        overlap_sections=[],
        event_metadata=event_metadata,
        fallback_used=True,
        fallback_reason=reason,
    )
