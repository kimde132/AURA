import os
from pathlib import Path

from dotenv import load_dotenv


# config/settings.py

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"
ENV_EXAMPLE_PATH = PROJECT_ROOT / ".env.example"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv(ENV_EXAMPLE_PATH)


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


DEBUG = True
LOG_SECTION_SCORE = False

YOLO_IDLE_FPS = 5
YOLO_ACTIVE_FPS = 10
POSE_ACTIVE_FPS = 15

EXTERNAL_API_URL = "http://example.com/inventory/analyze"
API_TIMEOUT_SECONDS = 5

POSE_LANDMARKER_MODEL_PATH = "weights/pose_landmarker_full.task"

DEVICE_CONTROL_URL = os.getenv("DEVICE_CONTROL_URL", "http://your-domain.example.com:8001").rstrip("/")
DEVICE_CONTROL_TIMEOUT = float(os.getenv("DEVICE_CONTROL_TIMEOUT", "3.0"))
ENABLE_DEVICE_CONTROL_API = _env_bool("ENABLE_DEVICE_CONTROL_API", True)
CAMERA_ID = os.getenv("CAMERA_ID", "camera-001")
SITE_ID = os.getenv("SITE_ID", "site-001")
BACKEND_URL = os.getenv("BACKEND_URL", "https://your-domain.example.com/api/v1").rstrip("/")
SETTINGS_SYNC_URL = os.getenv(
    "SETTINGS_SYNC_URL",
    "https://your-domain.example.com/api/v1/internal/ai/settings-sync",
)

ENABLE_VLM_PLOTTER_CROP = _env_bool("ENABLE_VLM_PLOTTER_CROP", True)
VLM_CROP_MARGIN_RATIO = float(os.getenv("VLM_CROP_MARGIN_RATIO", "0.2"))
