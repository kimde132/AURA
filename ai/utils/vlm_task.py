import os
import threading
<<<<<<< HEAD
<<<<<<< HEAD
import queue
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
        try:
            # 큐에서 데이터를 가져옴 (데이터가 올 때까지 대기)
            task_data = vlm_queue.get()
            if task_data is None: # 종료 시그널
                break
                
            video_path, person_id = task_data
            
            print(f"\n[VLM] Processing task from queue: Person #{person_id}...")
            
            os.makedirs(result_dir, exist_ok=True)
            video_base_name = os.path.splitext(os.path.basename(video_path))[0]
            
            # VLM 분석 수행
            result = analyze_video(vlm_model, vlm_processor, video_path)
            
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
            
        except Exception as e:
            print(f"[VLM] Error during worker processing: {e}")
        finally:
            vlm_queue.task_done()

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
    print(f"[VLM] Task added to queue for Person #{person_id}. Current queue size: {vlm_queue.qsize()}")
=======
=======
import queue
>>>>>>> 6a20c20 (feat: queue 방식의 vlm 추론, weights load 방식 수정)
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
        try:
            # 큐에서 데이터를 가져옴 (데이터가 올 때까지 대기)
            task_data = vlm_queue.get()
            if task_data is None: # 종료 시그널
                break
                
            video_path, person_id = task_data
            
            print(f"\n[VLM] Processing task from queue: Person #{person_id}...")
            
            os.makedirs(result_dir, exist_ok=True)
            video_base_name = os.path.splitext(os.path.basename(video_path))[0]
            
            # VLM 분석 수행
            result = analyze_video(vlm_model, vlm_processor, video_path)
            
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
            
        except Exception as e:
            print(f"[VLM] Error during worker processing: {e}")
        finally:
            vlm_queue.task_done()

def run_vlm_analysis(vlm_model, vlm_processor, video_path, person_id, result_dir):
    """
    분석 요청을 큐에 추가합니다. 워커 스레드가 없으면 생성합니다.
    """
<<<<<<< HEAD
    thread = threading.Thread(
        target=vlm_analysis_task, 
        args=(vlm_model, vlm_processor, video_path, person_id, result_dir)
    )
    thread.start()
    return thread
>>>>>>> 227c74e (feat: 모션 분석, vlm 통합)
=======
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
    print(f"[VLM] Task added to queue for Person #{person_id}. Current queue size: {vlm_queue.qsize()}")
>>>>>>> 6a20c20 (feat: queue 방식의 vlm 추론, weights load 방식 수정)
