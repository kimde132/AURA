# config/settings.py

DEBUG = True
LOG_SECTION_SCORE = False

YOLO_IDLE_FPS = 5
YOLO_ACTIVE_FPS = 10
POSE_ACTIVE_FPS = 15

EXTERNAL_API_URL = "http://example.com/inventory/analyze"
API_TIMEOUT_SECONDS = 5

POSE_LANDMARKER_MODEL_PATH = "weights/pose_landmarker_full.task"
