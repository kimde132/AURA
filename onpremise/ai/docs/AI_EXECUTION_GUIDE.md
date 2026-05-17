# AI 파트 실행 가이드

이 문서는 AI 파트를 처음 실행하는 팀원이 기본 세팅부터 모델 다운로드, 캘리브레이션, 실행, 결과 확인까지 한 번에 따라 할 수 있도록 정리한 실행 가이드입니다.

기준 환경은 Windows PowerShell입니다. 모든 명령어는 `ai` 폴더에서 실행하는 것을 기준으로 합니다.

```powershell
cd C:\Users\SSAFY\Desktop\final_project\S14P31S302\onpremise\ai
```

---

## 1. 전체 실행 흐름

처음 세팅하는 경우 아래 순서대로 진행합니다.

1. Python 3.11 설치
2. 가상환경 생성 및 활성화
3. Python 패키지 설치
4. GPU 사용 여부 확인
5. 모델 파일 다운로드
6. `.env` 설정
7. 카메라 영역 캘리브레이션
8. AI 파이프라인 실행
9. 결과 로그 및 평가 확인

이미 세팅된 PC에서는 보통 `가상환경 활성화 -> AI 실행`만 하면 됩니다.

---

## 2. 사전 준비

### 필수 프로그램

- Python 3.11.x
- Git
- NVIDIA GPU 권장
- NVIDIA 그래픽 드라이버
- 웹캠 또는 테스트 영상 파일

### 권장 GPU

VLM 모델 `nvidia/Cosmos-Reason2-2B`를 함께 사용하므로 NVIDIA GPU 사용을 권장합니다.

- 권장 VRAM: 8GB 이상
- 확인된 예시 환경: RTX 4050 Laptop GPU, PyTorch CUDA 12.1

GPU가 없어도 일부 코드는 CPU로 동작할 수 있지만, YOLO/VLM 추론 속도가 매우 느릴 수 있습니다.

---

## 3. 가상환경 생성

### 3.1 Python 버전 확인

```powershell
python --version
```

정상 예시:

```text
Python 3.11.x
```

여러 Python 버전이 설치되어 있으면 아래처럼 3.11을 명시해서 확인합니다.

```powershell
py -3.11 --version
```

### 3.2 가상환경 만들기

새로 세팅하는 PC에서는 아래 명령으로 `venv` 가상환경을 만듭니다.

```powershell
py -3.11 -m venv venv
```

`py -3.11`이 동작하지 않으면 아래 명령을 사용합니다.

```powershell
python -m venv venv
```

### 3.3 가상환경 활성화

```powershell
.\venv\Scripts\activate
```

정상 활성화되면 프롬프트 앞에 `(venv)`가 표시됩니다.

만약 PowerShell 실행 정책 오류가 나면 현재 터미널에서만 아래 명령을 실행한 뒤 다시 활성화합니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\activate
```

### 3.4 pip 업그레이드

```powershell
python -m pip install --upgrade pip
```

---

## 4. 패키지 설치

### 4.1 기본 패키지 설치

```powershell
pip install -r requirements.txt
```

### 4.2 PyTorch GPU 버전 설치

GPU를 사용할 PC에서는 CUDA 12.1 빌드의 PyTorch를 설치합니다.

```powershell
pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
```

CPU만 사용할 경우 이 단계는 생략할 수 있습니다.

### 4.3 YOLOX 설치

Windows에서는 YOLOX의 오래된 export 의존성 때문에 설치가 꼬일 수 있으므로 `--no-deps` 옵션을 사용합니다.

```powershell
pip install yolox --no-deps
```

### 4.4 설치 확인

```powershell
python -c "import cv2, torch, mediapipe; print('cv2 ok'); print('torch', torch.__version__); print('cuda', torch.cuda.is_available())"
```

GPU가 정상 인식되면 `cuda True`가 출력됩니다.

GPU 이름까지 확인하려면 아래 명령을 실행합니다.

```powershell
python -c "import torch; print('CUDA available:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None')"
```

---

## 5. 모델 다운로드

AI 파이프라인 실행에 필요한 모델은 3종류입니다.

| 용도 | 모델 | 저장 위치 |
| --- | --- | --- |
| 사람 탐지 | YOLOX-s | `weights/yolox_s.pth` |
| 포즈 추정 | MediaPipe Pose Landmarker Full | `weights/pose_landmarker_full.task` |
| 영상-언어 분석 | NVIDIA Cosmos-Reason2-2B | Hugging Face 캐시 |

### 5.1 weights 폴더 준비

```powershell
New-Item -ItemType Directory -Force weights
```

### 5.2 YOLOX-s 다운로드

```powershell
Invoke-WebRequest `
  -Uri "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.pth" `
  -OutFile "weights\yolox_s.pth"
```

정상 위치:

```text
ai/weights/yolox_s.pth
```

대체 위치로 `ai/yolox_s.pth`도 지원하지만, 기본적으로 `weights` 폴더에 두는 것을 권장합니다.

### 5.3 MediaPipe Pose Landmarker 다운로드

```powershell
Invoke-WebRequest `
  -Uri "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task" `
  -OutFile "weights\pose_landmarker_full.task"
```

정상 위치:

```text
ai/weights/pose_landmarker_full.task
```

대체 위치로 `ai/pose_landmarker_full.task`도 지원합니다.

### 5.4 Hugging Face VLM 모델 접근 설정

VLM은 `nvidia/Cosmos-Reason2-2B` 모델을 사용합니다.

이 모델은 Hugging Face에서 접근 권한이 필요할 수 있습니다.

1. Hugging Face 계정 생성
2. `nvidia/Cosmos-Reason2-2B` 모델 페이지에서 access 요청
3. Hugging Face 토큰 생성
4. 로컬에서 로그인

로그인 명령:

```powershell
huggingface-cli login
```

또는 `hf` 명령이 설치되어 있으면 아래 명령도 가능합니다.

```powershell
hf auth login
```

토큰 입력 후 첫 실행 시 모델이 자동으로 다운로드되어 Hugging Face 캐시에 저장됩니다.

모델 다운로드에는 시간이 오래 걸릴 수 있습니다.

---

## 6. 환경변수 설정

### 6.1 `.env` 생성

```powershell
Copy-Item .env.example .env
```

### 6.2 기본 `.env` 내용

필요 시 `.env`를 열어서 서버 주소와 카메라/사이트 ID를 수정합니다.

```env
DEVICE_CONTROL_URL=http://k14s302.p.ssafy.io:8001
DEVICE_CONTROL_TIMEOUT=3.0
ENABLE_DEVICE_CONTROL_API=true
CAMERA_ID=camera-001
SITE_ID=site-001
BACKEND_URL=https://k14s302.p.ssafy.io/api/v1
SETTINGS_SYNC_URL=https://k14s302.p.ssafy.io/api/v1/internal/ai/settings-sync
ENABLE_VLM_PLOTTER_CROP=true
VLM_CROP_MARGIN_RATIO=0.20
```

### 6.3 외부 API 호출 끄기

로컬 테스트 중 서버 연동을 끄고 싶으면 아래처럼 설정합니다.

```env
ENABLE_DEVICE_CONTROL_API=false
```

---

## 7. 캘리브레이션

AI는 카메라 화면에서 plotter와 section 영역을 알아야 합니다.

캘리브레이션 결과는 아래 파일로 저장됩니다.

```text
config/calibration.json
```

### 7.1 캘리브레이션 도구 실행

```powershell
python tools\calibration_tool.py
```

### 7.2 조작 방법

캘리브레이션 창 상단 버튼을 사용합니다.

| 버튼 | 역할 |
| --- | --- |
| Add Plotter | Plotter 영역 추가 |
| Add Section | Section 영역 추가 |
| Save | `config/calibration.json` 저장 |
| Reset | 현재 영역 초기화 |
| Done | 종료 |

영역을 추가할 때는 화면에서 꼭짓점 4개를 순서대로 클릭합니다.

Plotter ID 입력 예시:

```text
001
```

저장되는 ID:

```text
plotter-001
```

Section ID 입력 예시:

```text
1
```

저장되는 ID:

```text
S-1
```

### 7.3 캘리브레이션 없이 실행할 경우

`config/calibration.json`이 없으면 코드의 기본 영역이 사용됩니다.

다만 실제 카메라 위치와 맞지 않을 가능성이 높으므로, 실환경 실행 전에는 반드시 캘리브레이션을 진행하는 것을 권장합니다.

---

## 8. AI 파이프라인 실행

실행 진입점은 `main.py`입니다.

### 8.1 카메라로 실행

기본 카메라 인덱스 `0`을 사용합니다.

```powershell
python main.py --source camera
```

카메라 인덱스를 바꾸려면:

```powershell
python main.py --source camera --camera-index 1
```

실행 중 종료는 OpenCV 창에서 `q`를 누릅니다.

### 8.2 테스트 영상으로 실행

```powershell
python main.py --source video --video-path test_videos\01_baseline.mp4
```

원본 FPS 속도에 맞춰 재생하듯 처리하려면:

```powershell
python main.py --source video --video-path test_videos\01_baseline.mp4 --realtime-playback true
```

실시간 상황처럼 늦은 프레임을 건너뛰며 처리하려면:

```powershell
python main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode realtime-skip
```

처리 FPS를 제한하려면:

```powershell
python main.py --source video --video-path test_videos\01_baseline.mp4 --fps-limit 10
```

로그를 더 자세히 보려면:

```powershell
python main.py --source video --video-path test_videos\01_baseline.mp4 --log-level DEBUG
```

---

## 9. 실행 결과 확인

실행하면 `logs/runs` 아래에 실행별 폴더가 생성됩니다.

예시:

```text
logs/runs/2026-05-17_14-30-20_01_baseline/
```

주요 산출물:

| 파일/폴더 | 설명 |
| --- | --- |
| `run_config.json` | 해당 실행의 입력, FPS, 모델, threshold 설정 |
| `prediction_log.csv` | 프레임 단위 디버그 로그 |
| `recordings/` | 이벤트별 녹화 영상 |
| `results/` | 최종 이벤트 JSON 결과 |

최종 이벤트 결과 파일은 보통 아래 형태로 저장됩니다.

```text
logs/runs/{실행폴더}/results/*_final_event.json
```

---

## 10. 평가 실행

최종 후보 section 성능 평가는 `*_final_event.json` 기준으로 수행합니다.

### 10.1 기본 평가

```powershell
python evaluation\evaluate_predictions.py --events logs\runs\{실행폴더}\results
```

예시:

```powershell
python evaluation\evaluate_predictions.py --events logs\runs\2026-05-17_14-30-20_01_baseline\results
```

기본 출력:

```text
evaluation/final_event_evaluation.csv
evaluation/final_event_evaluation_summary.json
```

### 10.2 출력 위치 지정

```powershell
python evaluation\evaluate_predictions.py `
  --events logs\runs\2026-05-17_14-30-20_01_baseline\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output logs\runs\2026-05-17_14-30-20_01_baseline\final_event_evaluation.csv `
  --summary-output logs\runs\2026-05-17_14-30-20_01_baseline\final_event_evaluation_summary.json
```

### 10.3 프레임 로그 디버그 평가

`prediction_log.csv`를 디버깅용으로 평가할 때만 사용합니다.

```powershell
python evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\2026-05-17_14-30-20_01_baseline\prediction_log.csv `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output logs\runs\2026-05-17_14-30-20_01_baseline\frame_log_debug_evaluation.json
```

최종 성능 판단은 frame-log가 아니라 final-event 평가를 기준으로 보는 것을 권장합니다.

---

## 11. 테스트 실행

전체 테스트:

```powershell
pytest
```

평가 관련 테스트만 실행:

```powershell
pytest evaluation
```

특정 테스트 파일만 실행:

```powershell
pytest evaluation\test_evaluate_predictions.py
```

---

## 12. 모니터링

`main.py` 실행 시 Prometheus metrics 서버가 자동으로 `9101` 포트에서 시작됩니다.

메트릭 확인:

```text
http://localhost:9101/metrics
```

Prometheus 설정 파일:

```text
monitoring/prometheus.yml
```

설정 내용:

```yaml
global:
  scrape_interval: 5s

scrape_configs:
  - job_name: "local-ai-app"
    static_configs:
      - targets: ["localhost:9101"]
```

Prometheus를 직접 실행하려면:

```powershell
.\tools\prometheus\prometheus.exe --config.file=monitoring\prometheus.yml
```

Prometheus UI:

```text
http://localhost:9090
```

자주 보는 PromQL:

```promql
rate(processed_frames_total[1m])
rate(yolo_inference_total[1m])
rate(pose_inference_total[1m])
rate(vlm_success_total[1m])
rate(vlm_error_total[1m])
```

---

## 13. 자주 발생하는 문제

### PowerShell에서 venv 활성화가 안 됨

증상:

```text
running scripts is disabled on this system
```

해결:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\activate
```

### YOLOX 모델 파일을 찾을 수 없음

확인할 위치:

```text
weights/yolox_s.pth
```

다시 다운로드:

```powershell
Invoke-WebRequest `
  -Uri "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.pth" `
  -OutFile "weights\yolox_s.pth"
```

### Pose Landmarker 모델 파일을 찾을 수 없음

확인할 위치:

```text
weights/pose_landmarker_full.task
```

다시 다운로드:

```powershell
Invoke-WebRequest `
  -Uri "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task" `
  -OutFile "weights\pose_landmarker_full.task"
```

### CUDA가 False로 나옴

확인 명령:

```powershell
python -c "import torch; print(torch.__version__); print(torch.version.cuda); print(torch.cuda.is_available())"
```

해결 순서:

1. NVIDIA 드라이버 설치 확인
2. 가상환경 활성화 확인
3. PyTorch CUDA 버전 재설치

```powershell
pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
```

### Hugging Face VLM 접근 오류

확인할 것:

1. `nvidia/Cosmos-Reason2-2B` 모델 접근 권한 승인 여부
2. Hugging Face 로그인 여부
3. 토큰 권한이 Read인지 확인

로그인:

```powershell
huggingface-cli login
```

### 카메라가 열리지 않음

다른 카메라 인덱스로 실행합니다.

```powershell
python main.py --source camera --camera-index 1
```

또는 다른 프로그램이 카메라를 사용 중인지 확인합니다.

### 서버 연동 때문에 로컬 테스트가 실패함

`.env`에서 아래 설정으로 외부 장비 제어 API 호출을 끕니다.

```env
ENABLE_DEVICE_CONTROL_API=false
```

---

## 14. 빠른 실행 체크리스트

새 PC에서 처음 실행:

```powershell
cd C:\Users\SSAFY\Desktop\final_project\S14P31S302\onpremise\ai
py -3.11 -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
pip install yolox --no-deps
Copy-Item .env.example .env
New-Item -ItemType Directory -Force weights
```

모델 다운로드:

```powershell
Invoke-WebRequest -Uri "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.pth" -OutFile "weights\yolox_s.pth"
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task" -OutFile "weights\pose_landmarker_full.task"
huggingface-cli login
```

캘리브레이션:

```powershell
python tools\calibration_tool.py
```

카메라 실행:

```powershell
python main.py --source camera
```

영상 실행:

```powershell
python main.py --source video --video-path test_videos\01_baseline.mp4
```

평가:

```powershell
python evaluation\evaluate_predictions.py --events logs\runs\{실행폴더}\results
```

