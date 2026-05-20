import torch
import re
import av
import os
import time

# [FIX] torchvision.io.read_video 오류 방지를 위해 비디오 리더 백엔드를 av(PyAV)로 강제 지정
os.environ["QWEN_VL_VIDEO_READER"] = "av"

# [PATCH] PyAV 14.0.0+ 에서 AVError가 FFmpegError로 변경됨에 따른 호환성 패치
if not hasattr(av, 'AVError'):
    av.AVError = av.FFmpegError

from transformers import Qwen3VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info
import sys
from config.calibration_loader import load_calibration
from config.settings import ENABLE_VLM_PLOTTER_CROP, VLM_CROP_MARGIN_RATIO
from utils.logger import get_logger, setup_logging
from utils.vlm_result import DEFAULT_VLM_RESULT, normalize_vlm_result
from utils.vlm_crop import crop_frame_for_vlm


MAX_FRAMES = 16
MAX_NEW_TOKENS = 256
VLM_MODEL_ID = "nvidia/Cosmos-Reason2-2B"
logger = get_logger(__name__)

# NVIDIA Cosmos-Reason2-2B 범용 동영상 분석 테스트 스크립트

def setup_model():
    """
    Cosmos-Reason2-2B 모델 및 프로세서 설정
    VRAM 효율을 위해 bfloat16 및 device_map="auto" 적용
    """
    model_id = VLM_MODEL_ID
    
    logger.info("Loading VLM model: %s", model_id)
    try:
        model = Qwen3VLForConditionalGeneration.from_pretrained(
            model_id,
            torch_dtype=torch.bfloat16,
            device_map="auto",
            tie_word_embeddings=False, # [FIX] 첫 번째 경고 제거
        )
        processor = AutoProcessor.from_pretrained(model_id)
    except Exception:
        logger.exception("Failed to load VLM model: %s", model_id)
        raise
    logger.info("VLM model loaded: %s", model_id)
    return model, processor


def _sample_frame_indices(total_frames: int, max_frames: int) -> set[int]:
    if total_frames <= 0 or max_frames <= 0:
        return set()

    if total_frames <= max_frames:
        return set(range(total_frames))

    if max_frames == 1:
        return {total_frames // 2}

    return {
        round(index * (total_frames - 1) / (max_frames - 1))
        for index in range(max_frames)
    }


def _metadata_frame_count(container) -> int:
    stream = container.streams.video[0]
    frame_count = int(stream.frames or 0)
    return frame_count if frame_count > 0 else 0


def _count_frames(video_path: str) -> int:
    container = av.open(video_path)
    try:
        return sum(1 for _ in container.decode(video=0))
    finally:
        container.close()


def _load_sampled_frames(video_path: str, sample_indices: set[int]) -> list:
    if not sample_indices:
        return []

    video_frames = []
    last_sample_index = max(sample_indices)
    container = av.open(video_path)
    try:
        for frame_index, frame in enumerate(container.decode(video=0)):
            if frame_index in sample_indices:
                video_frames.append(frame.to_image())

            if frame_index >= last_sample_index:
                break
    finally:
        container.close()

    return video_frames


def _find_plotter(calibration: dict, plotter_id: str | None) -> dict | None:
    if not plotter_id:
        return None
    for plotter in calibration.get("plotters", []):
        if plotter.get("id") == plotter_id:
            return plotter
    return None


def _sections_for_plotter(calibration: dict, plotter_id: str | None) -> list[dict]:
    sections = calibration.get("sections", [])
    if not plotter_id:
        return sections
    return [section for section in sections if section.get("plotter_id") == plotter_id]


def _apply_vlm_plotter_crop(
    video_frames: list,
    *,
    plotter_id: str | None,
    crop_metadata: dict | None = None,
) -> list:
    metadata = crop_metadata if crop_metadata is not None else {}
    metadata.update(
        {
            "vlm_crop_enabled": bool(ENABLE_VLM_PLOTTER_CROP),
            "vlm_crop_used": False,
            "vlm_crop_margin_ratio": VLM_CROP_MARGIN_RATIO,
        }
    )
    if not ENABLE_VLM_PLOTTER_CROP:
        metadata["vlm_crop_fallback_reason"] = "disabled"
        return video_frames
    if not video_frames:
        metadata["vlm_crop_fallback_reason"] = "no_frames"
        return video_frames

    try:
        calibration = load_calibration()
        plotter = _find_plotter(calibration, plotter_id)
        sections = _sections_for_plotter(calibration, plotter_id)
        cropped_frames = []
        first_frame_metadata = None
        for frame in video_frames:
            cropped_frame, frame_metadata = crop_frame_for_vlm(
                frame,
                plotter=plotter,
                sections=sections,
                margin_ratio=VLM_CROP_MARGIN_RATIO,
            )
            cropped_frames.append(cropped_frame)
            if first_frame_metadata is None:
                first_frame_metadata = frame_metadata

        if first_frame_metadata:
            metadata.update(first_frame_metadata)
        metadata["vlm_crop_frame_count"] = len(cropped_frames)
        logger.info(
            "[VLM] plotter crop: used=%s plotter_id=%s crop=(%s,%s,%s,%s) size=%sx%s original=%sx%s area_ratio=%s",
            metadata.get("vlm_crop_used"),
            plotter_id,
            metadata.get("vlm_crop_x1", ""),
            metadata.get("vlm_crop_y1", ""),
            metadata.get("vlm_crop_x2", ""),
            metadata.get("vlm_crop_y2", ""),
            metadata.get("vlm_crop_width", ""),
            metadata.get("vlm_crop_height", ""),
            metadata.get("vlm_original_width", ""),
            metadata.get("vlm_original_height", ""),
            f"{metadata.get('vlm_crop_area_ratio', 0.0):.3f}" if metadata.get("vlm_crop_used") else "",
        )
        return cropped_frames
    except Exception as exc:
        metadata["vlm_crop_fallback_reason"] = f"crop_error: {exc}"
        logger.warning("[VLM] plotter crop failed. Falling back to full frames: %s", exc)
        return video_frames

def analyze_video(
    model,
    processor,
    video_path,
    *,
    plotter_id: str | None = None,
    crop_metadata: dict | None = None,
    timing_metadata: dict | None = None,
):
    """
    비디오 분석 수행
    제약 사항: sampled frames, max_new_tokens limit
    """
    # [FIX] 경로 정규화 및 abs_path 정의 추가
    import os
    abs_path = os.path.abspath(video_path).replace("\\", "/")
    timing = timing_metadata if timing_metadata is not None else {}
    total_analyze_start = time.perf_counter()
    timing.update(
        {
            "max_frames": MAX_FRAMES,
            "max_new_tokens": MAX_NEW_TOKENS,
            "processor_includes_device_move": True,
        }
    )

    # [FIX] torchvision.io.read_video 오류를 원천 차단하기 위해 av로 직접 프레임 추출
    video_frames = []
    try:
        video_load_start = time.perf_counter()
        container = av.open(abs_path)
        total_frames = _metadata_frame_count(container)
        container.close()

        if total_frames <= 0:
            total_frames = _count_frames(abs_path)
        timing["video_load_seconds"] = time.perf_counter() - video_load_start
        timing["source_frame_count"] = total_frames

        frame_sample_start = time.perf_counter()
        sample_indices = _sample_frame_indices(total_frames, MAX_FRAMES)
        video_frames = _load_sampled_frames(abs_path, sample_indices)
        timing["frame_sample_seconds"] = time.perf_counter() - frame_sample_start
        timing["sampled_frame_count"] = len(video_frames)

        crop_start = time.perf_counter()
        video_frames = _apply_vlm_plotter_crop(
            video_frames,
            plotter_id=plotter_id,
            crop_metadata=crop_metadata,
        )
        timing["crop_seconds"] = time.perf_counter() - crop_start
        if crop_metadata:
            timing["crop_used"] = bool(crop_metadata.get("vlm_crop_used"))
            timing["crop_area_ratio"] = crop_metadata.get("vlm_crop_area_ratio")
            timing["crop_width"] = crop_metadata.get("vlm_crop_width")
            timing["crop_height"] = crop_metadata.get("vlm_crop_height")
            timing["original_width"] = crop_metadata.get("vlm_original_width")
            timing["original_height"] = crop_metadata.get("vlm_original_height")
    except Exception as e:
        timing["total_analyze_video_seconds"] = time.perf_counter() - total_analyze_start
        logger.error("[VLM] Video loading error with PyAV: %s", e)
        return "Error: Could not load video frames."

    logger.debug("[VLM] Total frames: %s", total_frames)
    logger.debug("[VLM] Sampled frames: %s", len(video_frames))
    logger.debug("[VLM] max_new_tokens: %s", MAX_NEW_TOKENS)

    if not video_frames:
        timing["total_analyze_video_seconds"] = time.perf_counter() - total_analyze_start
        return "Error: No frames extracted from video."

    messages = [
        {
            "role": "system",
            "content": (
                "You are a video analysis assistant for a shelf inventory monitoring system.\n\n"
                "You will be given a short video clip captured when a person entered, interacted with, "
                "and left a shelf/workbench plotter. The plotter contains multiple sections. Each section ID/label "
                "is shown visually in the video and must be preserved exactly.\n\n"
                "Your task is not to decide the final inventory result. Your task is to identify "
                "only visually confirmed shelf sections and provide a search strategy hint for downstream checking.\n\n"
                "Analyze the video and determine:\n"
                "1. Whether the person interacted with the shelf.\n"
                "2. The action type: \"pickup\", \"restock\", or \"None\".\n"
                "3. The candidate shelf sections that are visually clear and directly involved in the interaction.\n"
                "4. The occlusion level of the interacting arm/hand.\n"
                "5. The recommended search strategy for checking inventory changes.\n\n"
                "Definitions:\n\n"
                "action:\n"
                "- \"pickup\": The person appears to take an item from the shelf.\n"
                "- \"restock\": The person appears to place or return an item onto the shelf.\n"
                "- \"None\": The person does not clearly interact with the shelf, only passes by, "
                "stands near it, or the action is unclear.\n\n"
                "candidate_sections:\n"
                "- Return only section IDs/labels that are visually clear and directly involved in the interaction, preserving IDs such as \"S-1\", \"A-1\", or \"B-1\" exactly as shown.\n"
                "- candidate_sections should represent confirmed visual candidates, not expanded downstream search scope.\n"
                "- Do not include adjacent sections only because they are near the hand, arm, body, or object.\n"
                "- If the likely affected section is ambiguous, keep candidate_sections conservative and express uncertainty through occlusion_level and search_strategy.\n"
                "- If no section can be confirmed even though shelf interaction likely occurred, candidate_sections may be [].\n"
                "- If no shelf interaction occurred, return an empty list.\n"
                "- Use only visible section IDs/labels from the video.\n"
                "- Do not invent section IDs/labels.\n\n"
                "occlusion_level:\n"
                "- \"low\": The interacting hand/arm and affected section are clearly visible.\n"
                "- \"medium\": The interacting hand/arm is partially hidden or near a section boundary, but at least the rough area can be estimated.\n"
                "- \"high\": The interacting hand/arm or affected area cannot be reliably localized.\n"
                "- Do not mark \"high\" only because one arm is not visible. Use \"high\" only when the actual interacting hand/arm or affected section cannot be localized.\n\n"
                "search_strategy:\n"
                "- \"use_candidates\": Use this when confirmed candidate_sections are sufficient.\n"
                "- \"expand_candidates\": Use this when one or more sections are clearly confirmed, but downstream logic should also check adjacent sections due to boundary ambiguity, partial occlusion, or object/hand movement near a section border.\n"
                "- \"scan_overlap_area\": Use this when no section is confidently confirmed, but the body/arm/hand overlaps a specific shelf area, so downstream logic should inspect sections in that overlap area.\n"
                "- \"scan_all_sections\": Use this when shelf interaction likely occurred, but the affected area cannot be localized due to heavy occlusion or unclear view.\n"
                "- \"ignore\": Use this when there is no clear shelf interaction or action is \"None\".\n\n"
                "confidence:\n"
                "- A number between 0.0 and 1.0.\n"
                "- Use higher confidence when the action and affected sections are visually clear.\n"
                "- Use lower confidence when the action is ambiguous, the video is blurry, or the hand/arm is occluded.\n\n"
                "Important rules:\n"
                "- Prioritize visual certainty for candidate_sections. Do not broaden candidate_sections to cover uncertainty.\n"
                "- Use occlusion_level and search_strategy, not extra candidate_sections, to describe ambiguity, adjacent-section risk, hand/arm occlusion, or boundary uncertainty.\n"
                "- If action is \"None\", candidate_sections must be [] and search_strategy must be \"ignore\".\n"
                "- If search_strategy is \"scan_overlap_area\" or \"scan_all_sections\", candidate_sections may be [] when no section is visually confirmed.\n"
                "- The video may be cropped around the active plotter. Section labels and boxes are drawn in the crop image coordinates.\n"
                "- Return ONLY valid JSON inside <answer>...</answer>.\n"
                "- Do not output <think>.\n"
                "- Do not include reason.\n"
                "- Do not include markdown.\n"
                "- Do not include explanation.\n"
                "- Do not include any text outside <answer>.\n\n"
                "Examples:\n"
                "- Clear S-1 interaction while S-2 is only adjacent:\n"
                "{ \"action\": \"pickup\", \"candidate_sections\": [\"S-1\"], \"occlusion_level\": \"low\", \"search_strategy\": \"use_candidates\", \"confidence\": 0.9 }\n"
                "- S-1 is confirmed, but the hand/object moves near the S-1/S-2 boundary:\n"
                "{ \"action\": \"pickup\", \"candidate_sections\": [\"S-1\"], \"occlusion_level\": \"medium\", \"search_strategy\": \"expand_candidates\", \"confidence\": 0.75 }\n"
                "- Shelf interaction occurred, but the hand is hidden by the body and only the left overlap area is known:\n"
                "{ \"action\": \"pickup\", \"candidate_sections\": [], \"occlusion_level\": \"high\", \"search_strategy\": \"scan_overlap_area\", \"confidence\": 0.45 }\n"
                "- Shelf interaction occurred, but the affected position cannot be localized at all:\n"
                "{ \"action\": \"pickup\", \"candidate_sections\": [], \"occlusion_level\": \"high\", \"search_strategy\": \"scan_all_sections\", \"confidence\": 0.35 }\n\n"
                "Return format:\n"
                "<answer>\n"
                "{\n"
                "  \"action\": \"pickup\",\n"
                "  \"candidate_sections\": [\"S-1\"],\n"
                "  \"occlusion_level\": \"low\",\n"
                "  \"search_strategy\": \"use_candidates\",\n"
                "  \"confidence\": 0.9\n"
                "}\n"
                "</answer>"
            )
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "video",
                    "video": video_frames, # [FIX] 파일 경로 대신 직접 추출한 프레임 리스트 전달
                },
                {
                    "type": "text",
                    "text": (
                        "Analyze this clip as an inventory search-scope assistant. "
                        "The visible image may be an active-plotter crop, with section labels drawn on that cropped image. "
                        "Return only the required JSON fields: action, candidate_sections, occlusion_level, search_strategy, confidence. "
                        "Do not include reasoning, explanation, markdown, or reason. "
                        "Remember: candidate_sections must contain only visually confirmed interacting sections; "
                        "use occlusion_level and search_strategy for ambiguity or downstream expansion."
                    ),
                }
            ]
        }
    ]

    # 입력 데이터 준비
    text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    process_vision_start = time.perf_counter()
    image_inputs, video_inputs = process_vision_info(messages)
    timing["process_vision_info_seconds"] = time.perf_counter() - process_vision_start

    processor_start = time.perf_counter()
    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt",
    ).to(model.device)
    timing["processor_seconds"] = time.perf_counter() - processor_start

    # 텍스트 생성 
    logger.debug("[VLM] Running analysis: video=%s", video_path)
    with torch.no_grad():
        generate_start = time.perf_counter()
        generated_ids = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS)
        timing["generate_seconds"] = time.perf_counter() - generate_start
    
    # 출력 디코딩
    generated_ids_trimmed = [
        out_ids[len(in_ids) :] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]
    timing["generated_token_count"] = sum(int(ids.numel()) for ids in generated_ids_trimmed)
    decode_start = time.perf_counter()
    output_text = processor.batch_decode(
        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0]
    timing["decode_seconds"] = time.perf_counter() - decode_start
    timing["total_analyze_video_seconds"] = time.perf_counter() - total_analyze_start

    return output_text

import json

def extract_json_from_output(output_text):
    """
    VLM 출력에서 <answer> 태그 내의 JSON 추출
    """
    answer_match = re.search(r"<answer>(.*?)</answer>", output_text, re.DOTALL)
    if answer_match:
        json_str = answer_match.group(1).strip()
    else:
        # 태그가 없는 경우 가장 마지막에 나타나는 중괄호 블록 추출 시도 (Reasoning 방지)
        json_matches = re.findall(r"(\{.*?\})", output_text, re.DOTALL)
        json_str = json_matches[-1] if json_matches else "{}"
        
    # JSON 형식 검증 (선택적)
    try:
        parsed_json = json.loads(json_str)
    except json.JSONDecodeError as exc:
        logger.warning("[VLM] JSON parse failed while extracting answer. Using default result: %s", exc)
        parsed_json = DEFAULT_VLM_RESULT

    normalized_json = normalize_vlm_result(parsed_json)
    return json.dumps(normalized_json, indent=2, ensure_ascii=False)

def print_parsed_output(output_text):
    """
    JSON <answer> 태그 파싱 및 콘솔 출력 (Reasoning 제외)
    """
    logger.debug("=" * 60)
    logger.debug(" [NVIDIA Cosmos-Reason2-2B Video Analysis Result]")
    logger.debug("=" * 60)

    # JSON <answer>만 출력
    json_result = extract_json_from_output(output_text)
    logger.debug("[FINAL JSON ANSWER]")
    logger.debug("-" * 30)
    logger.debug("%s", json_result)

    logger.debug("=" * 60)

if __name__ == "__main__":
    setup_logging("INFO")
    if len(sys.argv) < 2:
        logger.info("Usage: python vlm_test.py <video_file_path>")
        video_path = "C:/Users/SSAFY/Desktop/특화/S14P31S302/sample.mp4"
        logger.info("No path provided. Using default: %s", video_path)
    else:
        video_path = sys.argv[1]

    try:
        model, processor = setup_model()
        result = analyze_video(model, processor, video_path)
        print_parsed_output(result)
    except Exception:
        logger.exception("VLM standalone execution failed.")
