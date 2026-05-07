import torch
import re
import av
import os

# [FIX] torchvision.io.read_video 오류 방지를 위해 비디오 리더 백엔드를 av(PyAV)로 강제 지정
os.environ["QWEN_VL_VIDEO_READER"] = "av"

# [PATCH] PyAV 14.0.0+ 에서 AVError가 FFmpegError로 변경됨에 따른 호환성 패치
if not hasattr(av, 'AVError'):
    av.AVError = av.FFmpegError

from transformers import Qwen3VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info
import sys


MAX_FRAMES = 16
MAX_NEW_TOKENS = 512

# NVIDIA Cosmos-Reason2-2B 범용 동영상 분석 테스트 스크립트

def setup_model():
    """
    Cosmos-Reason2-2B 모델 및 프로세서 설정
    VRAM 효율을 위해 bfloat16 및 device_map="auto" 적용
    """
    model_id = "nvidia/Cosmos-Reason2-2B"
    
    print(f"[*] 모델 로딩 중: {model_id}...")
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        model_id,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        tie_word_embeddings=False, # [FIX] 첫 번째 경고 제거
    )
    
    processor = AutoProcessor.from_pretrained(model_id)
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

def analyze_video(model, processor, video_path):
    """
    비디오 분석 수행
    제약 사항: sampled frames, max_new_tokens limit
    """
    # [FIX] 경로 정규화 및 abs_path 정의 추가
    import os
    abs_path = os.path.abspath(video_path).replace("\\", "/")

    # [FIX] torchvision.io.read_video 오류를 원천 차단하기 위해 av로 직접 프레임 추출
    video_frames = []
    try:
        container = av.open(abs_path)
        total_frames = _metadata_frame_count(container)
        container.close()

        if total_frames <= 0:
            total_frames = _count_frames(abs_path)

        sample_indices = _sample_frame_indices(total_frames, MAX_FRAMES)
        video_frames = _load_sampled_frames(abs_path, sample_indices)
    except Exception as e:
        print(f"[VLM] Video loading error with PyAV: {e}")
        return "Error: Could not load video frames."

    print(f"[VLM] Total frames: {total_frames}")
    print(f"[VLM] Sampled frames: {len(video_frames)}")
    print(f"[VLM] max_new_tokens: {MAX_NEW_TOKENS}")

    if not video_frames:
        return "Error: No frames extracted from video."

    messages = [
        {
            "role": "system",
            "content": (
                "You are an intelligent video analyst observing a person interacting with a shelf. "
                "The shelf area and its individual sections (Sec 1, Sec 2, etc.) are marked with bounding boxes in the video. "
                "Analyze the video to determine which section the person interacts with, and classify their action. "
                "The action must be one of: 'pickup', 'restock', or 'None'. "
                "Always output your reasoning inside <think>...</think> tags, and your final result strictly in valid JSON format inside <answer>...</answer> tags.\n"
                "JSON format:\n{\n  \"section\": 1,\n  \"action\": \"pickup\"\n}"
            )
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "video",
                    "video": video_frames, # [FIX] 파일 경로 대신 직접 추출한 프레임 리스트 전달
                },
                {"type": "text", "text": "Analyze the person's action in the video. Identify the interacted section number based on the labels (1, 2, 3...) and the action type (pickup, restock, None). Return the reasoning and the JSON answer."}
            ]
        }
    ]

    # 입력 데이터 준비
    text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    image_inputs, video_inputs = process_vision_info(messages)
    
    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt",
    ).to(model.device)

    # 텍스트 생성 
    print(f"[*] 분석 수행 중 (Video: {video_path})...")
    with torch.no_grad():
        generated_ids = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS)
    
    # 출력 디코딩
    generated_ids_trimmed = [
        out_ids[len(in_ids) :] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]
    output_text = processor.batch_decode(
        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0]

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
        return json.dumps(parsed_json, indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        return json_str

def print_parsed_output(output_text):
    """
    JSON <answer> 태그 파싱 및 콘솔 출력 (Reasoning 제외)
    """
    print("\n" + "="*60)
    print(" [NVIDIA Cosmos-Reason2-2B Video Analysis Result]")
    print("="*60)

    # JSON <answer>만 출력
    json_result = extract_json_from_output(output_text)
    print("\n✅ [FINAL JSON ANSWER]")
    print("-" * 30)
    print(json_result)

    print("="*60 + "\n")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python vlm_test.py <video_file_path>")
        video_path = "C:/Users/SSAFY/Desktop/특화/S14P31S302/sample.mp4"
        print(f"No path provided. Using default: {video_path}")
    else:
        video_path = sys.argv[1]

    try:
        model, processor = setup_model()
        result = analyze_video(model, processor, video_path)
        print_parsed_output(result)
    except Exception as e:
        print(f"[!] Error: {e}")

