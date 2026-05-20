# Standalone legacy utility:
# Not imported by the current runtime pipeline. Keep out of runtime cleanup until
# the old YOLOX/VLM calibration workflow is explicitly retired.

import cv2
import time
import numpy as np
import torch
import torchvision
import os
import threading
from datetime import datetime
from vlm import setup_model, analyze_video, print_parsed_output, extract_json_from_output

# --- 설정 (Configuration) ---
PLOTTER_APPROACH = [100, 100, 600, 450]  # plotter 접근 감지 구역
PLOTTER_SHELF = [200, 150, 500, 400]     # plotter 전체 구역
SECTIONS = []                        # 다중 섹션 박스 리스트 [[x1,y1,x2,y2], ...]
OVERLAP_THRESHOLD = 0.6     # 60% 이상 겹침 시 진입
ACCESS_THRESHOLD = 3.0      # 3초 체류 시 접근 확정
RECORD_FPS = 5              # 녹화 프레임 수 (초당 5장)
# YOLOX-S 모델을 사용 (torch.hub를 통해 로드)
MODEL_NAME = 'yolox_s'
# 스크립트 파일 위치 기준 절대 경로 설정
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "recordings")
RESULT_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(RESULT_DIR, exist_ok=True)

# --- YOLOX Detector Class ---
class YOLOXDetector:
    def __init__(self, model_name='yolox_s'):
        print(f"[*] Loading {model_name} via torch.hub...")
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = torch.hub.load('Megvii-BaseDetection/YOLOX', model_name, pretrained=True).to(self.device)
        self.model.eval()
        self.num_classes = 80 # COCO
        self.conf_thre = 0.3
        self.nms_thre = 0.45

    def preprocess(self, img, input_size=(640, 640)):
        # YOLOX 표준 전처리
        padded_img = np.ones((input_size[0], input_size[1], 3), dtype=np.uint8) * 114
        r = min(input_size[0] / img.shape[0], input_size[1] / img.shape[1])
        resized_img = cv2.resize(img, (int(img.shape[1] * r), int(img.shape[0] * r)), interpolation=cv2.INTER_LINEAR).astype(np.uint8)
        padded_img[: int(img.shape[0] * r), : int(img.shape[1] * r)] = resized_img
        padded_img = padded_img.transpose((2, 0, 1))
        padded_img = np.ascontiguousarray(padded_img, dtype=np.float32)
        return torch.from_numpy(padded_img).unsqueeze(0).to(self.device), r

    def detect(self, frame):
        img, ratio = self.preprocess(frame)
        with torch.no_grad():
            outputs = self.model(img)
        
        # Post-processing (Simplified NMS)
        outputs = outputs.cpu()
        predictions = self.postprocess(outputs, ratio)[0]
        
        if predictions is None:
            return np.array([]), np.array([])
            
        # Person class (0 in COCO) filter
        mask = (predictions[:, 6] == 0)
        person_boxes = predictions[mask]
        
        if len(person_boxes) == 0:
            return np.array([]), np.array([])
            
        return person_boxes[:, :4].numpy(), person_boxes[:, 4].numpy() * person_boxes[:, 5].numpy()

    def postprocess(self, prediction, ratio, num_classes=80):
        # 텐서 출력을 [x1, y1, x2, y2, obj_conf, class_conf, class_id]로 변환
        box_corner = prediction.new(prediction.shape)
        box_corner[:, :, 0] = prediction[:, :, 0] - prediction[:, :, 2] / 2
        box_corner[:, :, 1] = prediction[:, :, 1] - prediction[:, :, 3] / 2
        box_corner[:, :, 2] = prediction[:, :, 0] + prediction[:, :, 2] / 2
        box_corner[:, :, 3] = prediction[:, :, 1] + prediction[:, :, 3] / 2
        prediction[:, :, :4] = box_corner[:, :, :4]

        output = [None for _ in range(len(prediction))]
        for i, image_pred in enumerate(prediction):
            # 필터링
            class_conf, class_pred = torch.max(image_pred[:, 5 : 5 + num_classes], 1, keepdim=True)
            conf_mask = (image_pred[:, 4] * class_conf.squeeze() >= self.conf_thre).squeeze()
            detections = torch.cat((image_pred[:, :5], class_conf, class_pred.float()), 1)
            detections = detections[conf_mask]
            
            if not detections.size(0):
                continue

            # NMS
            nms_out_index = torchvision.ops.nms(
                detections[:, :4],
                detections[:, 4] * detections[:, 5],
                self.nms_thre,
            )
            detections = detections[nms_out_index]
            output[i] = detections / ratio
        return output

# --- Simple IOU Tracker ---
class SimpleIOUTracker:
    def __init__(self, iou_threshold=0.3):
        self.next_id = 1
        self.tracked_objects = {} # id -> bbox
        self.iou_threshold = iou_threshold

    def update(self, bboxes):
        if len(bboxes) == 0:
            self.tracked_objects = {}
            return []

        new_tracked_objects = {}
        matched_ids = []

        for bbox in bboxes:
            best_iou = 0
            best_id = -1
            for obj_id, obj_bbox in self.tracked_objects.items():
                if obj_id in matched_ids: continue
                iou = self.calculate_iou(bbox, obj_bbox)
                if iou > best_iou and iou > self.iou_threshold:
                    best_iou = iou
                    best_id = obj_id

            if best_id != -1:
                new_tracked_objects[best_id] = bbox
                matched_ids.append(best_id)
            else:
                new_tracked_objects[self.next_id] = bbox
                self.next_id += 1

        self.tracked_objects = new_tracked_objects
        return [(bbox, obj_id) for obj_id, bbox in self.tracked_objects.items()]

    def calculate_iou(self, boxA, boxB):
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])
        interArea = max(0, xB - xA) * max(0, yB - yA)
        boxAArea = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
        boxBArea = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
        iou = interArea / float(boxAArea + boxBArea - interArea) if (boxAArea + boxBArea - interArea) > 0 else 0
        return iou

# --- 마우스 이벤트 전역 변수 ---
APP_MODE = "NORMAL" # "NORMAL", "DRAW_APPROACH", "DRAW_SHELF", "DRAW_SECTIONS"
drawing = False
plotter_start_pt = (-1, -1)
plotter_curr_pt = (-1, -1)

def mouse_callback(event, x, y, flags, param):
    global APP_MODE, PLOTTER_APPROACH, PLOTTER_SHELF, SECTIONS, drawing, plotter_start_pt, plotter_curr_pt

    if event == cv2.EVENT_LBUTTONDOWN:
        if APP_MODE == "NORMAL":
            if 10 <= x <= 120 and 60 <= y <= 90:
                APP_MODE = "DRAW_APPROACH"
                SECTIONS.clear()
                print("[*] Settings Mode: Drag to draw approach plotter.")
        
        elif APP_MODE in ["DRAW_APPROACH", "DRAW_SHELF", "DRAW_SECTIONS"]:
            if APP_MODE == "DRAW_SECTIONS" and 10 <= x <= 120 and 100 <= y <= 130:
                APP_MODE = "NORMAL"
                print(f"[*] Settings Complete. Total Sections: {len(SECTIONS)}")
                return
            
            drawing = True
            plotter_start_pt = (x, y)
            plotter_curr_pt = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE:
        if drawing:
            plotter_curr_pt = (x, y)
            
    elif event == cv2.EVENT_LBUTTONUP:
        if drawing:
            drawing = False
            plotter_curr_pt = (x, y)
            x1, x2 = min(plotter_start_pt[0], plotter_curr_pt[0]), max(plotter_start_pt[0], plotter_curr_pt[0])
            y1, y2 = min(plotter_start_pt[1], plotter_curr_pt[1]), max(plotter_start_pt[1], plotter_curr_pt[1])
            
            if x2 - x1 > 20 and y2 - y1 > 20:
                if APP_MODE == "DRAW_APPROACH":
                    PLOTTER_APPROACH[0], PLOTTER_APPROACH[1], PLOTTER_APPROACH[2], PLOTTER_APPROACH[3] = x1, y1, x2, y2
                    APP_MODE = "DRAW_SHELF"
                    print(f"[*] Approach plotter set. Now drag to draw Shelf Area.")
                elif APP_MODE == "DRAW_SHELF":
                    PLOTTER_SHELF[0], PLOTTER_SHELF[1], PLOTTER_SHELF[2], PLOTTER_SHELF[3] = x1, y1, x2, y2
                    APP_MODE = "DRAW_SECTIONS"
                    print(f"[*] Shelf Area Set. Now drag to draw individual Sections. Click CONFIRM when done.")
                elif APP_MODE == "DRAW_SECTIONS":
                    SECTIONS.append([x1, y1, x2, y2])
                    print(f"[*] Section {len(SECTIONS)} added.")
            else:
                print("[!] Box is too small. Try again.")

def get_overlap_ratio(bbox, plotter):
    ix1 = max(bbox[0], plotter[0])
    iy1 = max(bbox[1], plotter[1])
    ix2 = min(bbox[2], plotter[2])
    iy2 = min(bbox[3], plotter[3])
    if ix1 >= ix2 or iy1 >= iy2: return 0.0
    inter_area = (ix2 - ix1) * (iy2 - iy1)
    bbox_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
    return inter_area / bbox_area if bbox_area > 0 else 0

class VideoRecorder:
    def __init__(self, person_id):
        self.person_id = person_id
        self.frames = []
        self.last_capture_time = 0
        self.interval = 1.0 / RECORD_FPS
        self.filename = os.path.join(OUTPUT_DIR, f"person_{person_id}_{datetime.now().strftime('%H%M%S')}.mp4")

    def add_frame(self, frame):
        curr_time = time.time()
        if curr_time - self.last_capture_time >= self.interval:
            self.frames.append(frame.copy())
            self.last_capture_time = curr_time

    def save(self):
        if not self.frames: return None
        h, w, _ = self.frames[0].shape
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.filename, fourcc, RECORD_FPS, (w, h))
        for f in self.frames: out.write(f)
        out.release()
        return self.filename

    def cleanup(self):
        if os.path.exists(self.filename): os.remove(self.filename)

def vlm_analysis_task(vlm_model, vlm_processor, video_path, person_id):
    print(f"\n[VLM] Starting analysis for Person #{person_id}...")
    try:
        video_base_name = os.path.splitext(os.path.basename(video_path))[0]
        result = analyze_video(vlm_model, vlm_processor, video_path)
        log_file = os.path.join(RESULT_DIR, f"{video_base_name}.txt")
        with open(log_file, "w", encoding="utf-8") as f: f.write(result)
        json_data = extract_json_from_output(result)
        json_file = os.path.join(RESULT_DIR, f"{video_base_name}.json")
        with open(json_file, "w", encoding="utf-8") as f: f.write(json_data)
        print(f"[VLM] Analysis complete. Result matched with video: {video_base_name}")
        print_parsed_output(result)
    except Exception as e:
        print(f"[VLM] Error during analysis: {e}")

def run_pipeline():
    detector = YOLOXDetector(MODEL_NAME)
    tracker = SimpleIOUTracker()
    
    print("[*] Loading VLM Analysis Model (Cosmos)...")
    vlm_model, vlm_processor = setup_model()
    
    cap = cv2.VideoCapture(0)
    person_data = {} 
    prev_time = 0

    print("[*] YOLOX Intelligence Pipeline Active. Waiting for events...")
    cv2.namedWindow("Intelligence Pipeline - VLM Integration")
    cv2.setMouseCallback("Intelligence Pipeline - VLM Integration", mouse_callback)

    while cap.isOpened():
        success, frame = cap.read()
        if not success: break

        # YOLOX Detection
        bboxes, scores = detector.detect(frame)
        # Tracking
        tracks = tracker.update(bboxes)
        
        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if (curr_time - prev_time) > 0 else 0
        prev_time = curr_time

        # UI Visualization
        cv2.putText(frame, f"YOLOX FPS: {fps:.1f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
        cv2.rectangle(frame, (10, 60), (120, 90), (200, 200, 200), -1)
        cv2.putText(frame, "SETTINGS", (15, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        if APP_MODE == "DRAW_SECTIONS":
            cv2.rectangle(frame, (10, 100), (120, 130), (0, 255, 0), -1)
            cv2.putText(frame, "CONFIRM", (15, 122), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

        if APP_MODE == "NORMAL":
            cv2.rectangle(frame, (PLOTTER_APPROACH[0], PLOTTER_APPROACH[1]), (PLOTTER_APPROACH[2], PLOTTER_APPROACH[3]), (255, 0, 0), 2)
            cv2.rectangle(frame, (PLOTTER_SHELF[0], PLOTTER_SHELF[1]), (PLOTTER_SHELF[2], PLOTTER_SHELF[3]), (255, 255, 255), 2)
            for idx, sec in enumerate(SECTIONS):
                cv2.rectangle(frame, (sec[0], sec[1]), (sec[2], sec[3]), (0, 255, 0), 2)
                cv2.putText(frame, f"Sec {idx+1}", (sec[0]+5, sec[1]+20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

            active_ids = []
            for box, pid in tracks:
                active_ids.append(pid)
                overlap = get_overlap_ratio(box, PLOTTER_APPROACH)
                if pid not in person_data:
                    person_data[pid] = {'status': 'OUT', 'entry_time': None, 'recorder': None}
                
                data = person_data[pid]
                if overlap >= OVERLAP_THRESHOLD:
                    if data['status'] == 'OUT':
                        data['status'] = 'ENTER'
                        data['entry_time'] = curr_time
                        data['recorder'] = VideoRecorder(pid)
                        print(f" >> [EVENT] ID:{pid} ENTERED (YOLOX Detect)")
                    elif data['status'] == 'ENTER':
                        if curr_time - data['entry_time'] >= ACCESS_THRESHOLD:
                            data['status'] = 'ACCESS'
                            print(f" >> [EVENT] ID:{pid} ACCESS CONFIRMED")
                    if data['recorder']: data['recorder'].add_frame(frame)

                color = (255, 0, 0)
                if data['status'] == 'ENTER': color = (0, 255, 255)
                if data['status'] == 'ACCESS': color = (0, 255, 0)
                cv2.rectangle(frame, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), color, 2)
                cv2.putText(frame, f"ID:{pid} {data['status']}", (int(box[0]), int(box[1])-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            for pid in list(person_data.keys()):
                if pid not in active_ids:
                    data = person_data[pid]
                    if data['status'] != 'OUT':
                        print(f" >> [EVENT] ID:{pid} EXITED")
                        if data['status'] == 'ACCESS':
                            video_path = data['recorder'].save()
                            threading.Thread(target=vlm_analysis_task, args=(vlm_model, vlm_processor, video_path, pid)).start()
                        else:
                            if data['recorder']: data['recorder'].cleanup()
                        data['status'] = 'OUT'
                        data['entry_time'] = None
                        data['recorder'] = None
        else:
            if APP_MODE == "DRAW_APPROACH":
                if drawing: cv2.rectangle(frame, plotter_start_pt, plotter_curr_pt, (255, 0, 0), 2)
            elif APP_MODE == "DRAW_SHELF":
                cv2.rectangle(frame, (PLOTTER_APPROACH[0], PLOTTER_APPROACH[1]), (PLOTTER_APPROACH[2], PLOTTER_APPROACH[3]), (255, 0, 0), 2)
                if drawing: cv2.rectangle(frame, plotter_start_pt, plotter_curr_pt, (255, 255, 255), 2)
            elif APP_MODE == "DRAW_SECTIONS":
                cv2.rectangle(frame, (PLOTTER_APPROACH[0], PLOTTER_APPROACH[1]), (PLOTTER_APPROACH[2], PLOTTER_APPROACH[3]), (255, 0, 0), 2)
                cv2.rectangle(frame, (PLOTTER_SHELF[0], PLOTTER_SHELF[1]), (PLOTTER_SHELF[2], PLOTTER_SHELF[3]), (255, 255, 255), 2)
                for sec in SECTIONS: cv2.rectangle(frame, (sec[0], sec[1]), (sec[2], sec[3]), (0, 255, 0), 2)
                if drawing: cv2.rectangle(frame, plotter_start_pt, plotter_curr_pt, (0, 255, 0), 2)

        cv2.imshow("Intelligence Pipeline - VLM Integration", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_pipeline()
