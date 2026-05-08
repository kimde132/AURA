import os
import threading
import queue
import time
from monitoring.metrics import (
    vlm_error_total,
    vlm_queue_size,
    vlm_request_seconds,
    vlm_success_total,
)
from tools.vlm import analyze_video, extract_json_from_output, print_parsed_output

# 분석 요청을 담을 글로벌 큐
vlm_queue = queue.Queue()
worker_thread = None

def vlm_worker(vlm_model, vlm_processor, result_dir):
    """
    큐에서 분석 요청을 하나씩 꺼내어 순차적으로 처리하는 워커 스레드입니다.
    """
    print("[VLM] Worker thread started. Waiting for tasks...")
    while True:
        analysis_start = None
        try:
            # 큐에서 데이터를 가져옴 (데이터가 올 때까지 대기)
            task_data = vlm_queue.get()
            vlm_queue_size.set(vlm_queue.qsize())
            if task_data is None: # 종료 시그널
                break
                
            video_path, person_id = task_data
            
            print(f"\n[VLM] Processing task from queue: Person #{person_id}...")
            
            os.makedirs(result_dir, exist_ok=True)
            video_base_name = os.path.splitext(os.path.basename(video_path))[0]
            
            # VLM 분석 수행
            analysis_start = time.time()
            with vlm_request_seconds.time():
                result = analyze_video(vlm_model, vlm_processor, video_path)
            analysis_elapsed = time.time() - analysis_start
            print(f"[VLM] analyze_video elapsed: {analysis_elapsed:.2f}s")
            analysis_start = None
            
            # 결과 저장
            log_file = os.path.join(result_dir, f"{video_base_name}.txt")
            with open(log_file, "w", encoding="utf-8") as f:
                f.write(result)
                
            json_data = extract_json_from_output(result)
            json_file = os.path.join(result_dir, f"{video_base_name}.json")
            with open(json_file, "w", encoding="utf-8") as f:
                f.write(json_data)
                
            print(f"[VLM] Task complete: {video_base_name}")
            print_parsed_output(result)
            vlm_success_total.inc()
            
        except Exception as e:
            if analysis_start is not None:
                analysis_elapsed = time.time() - analysis_start
                print(f"[VLM] analyze_video elapsed: {analysis_elapsed:.2f}s")
            vlm_error_total.inc()
            print(f"[VLM] Error during worker processing: {e}")
        finally:
            # [FIX] VLM 추론 후 GPU 메모리(VRAM) 누수 방지를 위한 캐시 정리
            import torch
            import gc
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            vlm_queue.task_done()
            vlm_queue_size.set(vlm_queue.qsize())

def run_vlm_analysis(vlm_model, vlm_processor, video_path, person_id, result_dir):
    """
    분석 요청을 큐에 추가합니다. 워커 스레드가 없으면 생성합니다.
    """
    global worker_thread
    
    if worker_thread is None or not worker_thread.is_alive():
        worker_thread = threading.Thread(
            target=vlm_worker, 
            args=(vlm_model, vlm_processor, result_dir),
            daemon=True # 메인 프로그램 종료 시 함께 종료
        )
        worker_thread.start()
    
    # 큐에 작업 추가
    vlm_queue.put((video_path, person_id))
    vlm_queue_size.set(vlm_queue.qsize())
    print(f"[VLM] Task added to queue for Person #{person_id}. Current queue size: {vlm_queue.qsize()}")
