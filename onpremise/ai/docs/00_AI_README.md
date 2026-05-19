# AI README

AI 파트는 카메라 또는 테스트 영상을 입력으로 받아 사람 접근, MediaPipe pose 기반 후보 섹션(candidate section), VLM 분석 결과를 결합해 최종 이벤트(final event)를 생성하는 모듈입니다.

이 문서는 전체 서비스가 아니라 `onpremise/ai` 디렉토리 기준 AI 실행, 평가, 인수인계를 위한 문서입니다.

## Quick Start

Windows PowerShell 기준 최소 실행 절차입니다.

```powershell
cd onpremise\ai

py -3.11 -m venv venv
.\venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt

hf auth login

Copy-Item .env.example .env
# .env에서 ENABLE_DEVICE_CONTROL_API=false 권장

.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

`.env.example`이 없으면 직접 `.env`를 생성하고 `ENABLE_DEVICE_CONTROL_API=false` 설정을 두는 것을 권장합니다.

실행 후 최신 결과 확인:

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
Get-ChildItem $run.FullName
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
```

정상 실행 성공 기준:

- `logs/runs/{run}/` 생성
- `prediction_log.csv` 생성
- `results/*_final_event.json` 생성
- `vlm_timing_events.csv` 생성

## Table of Contents

- [Quick Start](#quick-start)
- [1. AI 프로젝트 개요](#1-ai-프로젝트-개요)
- [2. AI 핵심 기능](#2-ai-핵심-기능)
- [3. AI 파이프라인 흐름](#3-ai-파이프라인-흐름)
- [4. 주요 디렉토리 구조](#4-주요-디렉토리-구조)
- [5. 운영 코드와 실험/평가 코드 구분](#5-운영-코드와-실험평가-코드-구분)
- [6. 환경 요구사항](#6-환경-요구사항)
- [7. 설치 방법](#7-설치-방법)
- [8. 모델 준비 방법](#8-모델-준비-방법)
- [9. 환경 변수](#9-환경-변수)
- [10. 대표 실행 명령어](#10-대표-실행-명령어)
- [11. 테스트 실행](#11-테스트-실행)
- [12. Evaluation 실행 방법](#12-evaluation-실행-방법)
- [13. logs/runs 구조](#13-logsruns-구조)
- [14. 주요 결과 파일 설명](#14-주요-결과-파일-설명)
- [15. Calibration 구조](#15-calibration-구조)
- [16. Device Control API 연동](#16-device-control-api-연동)
- [17. Monitoring](#17-monitoring)
- [18. Test Videos 기반 실험 흐름](#18-test-videos-기반-실험-흐름)
- [19. docs 문서 링크](#19-docs-문서-링크)
- [20. Known Issues / 주의사항](#20-known-issues--주의사항)

## 1. AI 프로젝트 개요

AI 파트의 주요 실행 진입점은 `main.py`입니다.

입력 소스:

- 실시간 카메라: `--source camera`
- 테스트 영상: `--source video --video-path ...`

주요 처리 결과는 실행마다 `logs/runs/{timestamp}_{source}/` 아래에 저장됩니다.

핵심 출력:

- `prediction_log.csv`: 프레임 단위 디버그/성능 로그
- `recordings/*.mp4`: 이벤트 단위 녹화 영상
- `results/*_final_event.json`: 최종 이벤트(final event)
- `vlm_timing_events.csv`: VLM 처리 시간 로그
- `vlm_timing_summary.json`: VLM timing 요약

## 2. AI 핵심 기능

- YOLOX 기반 사람 감지
- MediaPipe Pose Landmarker 기반 상체/팔 keypoint 추정
- plotter 영역 진입/이탈 판단
- 손목/팔 방향/section score 기반 후보 섹션 추정
- 이벤트 구간 녹화
- VLM 기반 영상 분석
- MediaPipe 후보 섹션과 VLM 후보 섹션 병합
- `*_final_event.json` 생성
- Device Control API 연동
  - `settings-sync`
  - `/event/access`
  - `/scan-queue`
- Prometheus metric 노출
  - 기본 포트: `9101`

## 3. AI 파이프라인 흐름

### Architecture

```text
Camera / Video
      |
      v
YOLOX Person Detection
      |
      v
Plotter Enter / Exit 판단
      |
      v
MediaPipe Pose Estimation
      |
      v
Candidate Section Estimation
      |
      v
Event Recording (*.mp4)
      |
      v
VLM Analysis
      |
      v
Candidate Merge
      |
      v
results/*_final_event.json
      |
      v
Device Control API
  - /event/access
  - /scan-queue
```

실제 실행 흐름은 다음과 같습니다.

```text
main.py
  -> VideoCaptureSource open
  -> logs/runs/{run}/ 생성
  -> PredictionLogger 생성
  -> AIPipeline 생성
      -> PersonDetector 초기화
      -> PoseEstimator 초기화
      -> PlotterChecker / SectionManager / CandidateEstimator 초기화
      -> VLM model 로드
  -> frame loop
      -> person detect
      -> plotter overlap 판단
      -> pose estimation
      -> section score 계산
      -> 접근/이탈 이벤트 판단
      -> 이벤트 녹화
      -> VLM task queue 등록
      -> prediction_log.csv 기록
  -> video 종료 시 pending VLM task drain
  -> final_event 저장 완료 후 종료
```

## 4. 주요 디렉토리 구조

```text
ai/
  main.py                         # AI 실행 진입점
  input_source.py                 # camera/video 입력 처리
  run_config.py                   # run 디렉토리 및 run_config.json 생성
  prediction_logger.py            # prediction_log.csv 기록

  api/
    device_control.py             # Device Control API 연동
    settings_sync.py              # calibration sync 관련 보조 코드
    external_api.py               # legacy/API 후보

  config/
    settings.py                   # env 및 기본 설정
    thresholds.py                 # 판단 threshold
    calibration_loader.py         # config/calibration.json 로드/검증
    sections.py                   # calibration 없을 때 기본 section

  detectors/
    person_detector.py            # YOLOX person detector
    pose_estimator.py             # MediaPipe Pose Landmarker

  logic/
    plotter_checker.py            # plotter 진입 판단
    section_manager.py            # section 조회
    candidate_estimator.py        # 후보 섹션 추정
    section_score_tracker.py      # section score 누적
    motion_trigger.py             # reach/motion 기반 이벤트 판단
    exit_judge.py                 # exit 판단
    overlap_sections.py           # VLM crop/overlap 보조

  pipeline/
    pipeline.py                   # AI 핵심 파이프라인

  tools/
    vlm.py                        # VLM 모델 로드 및 영상 분석
    calibration_tool.py           # calibration 생성 도구
    detector.py                   # legacy/실험 스크립트 후보

  utils/
    video_recorder.py             # 이벤트 영상 저장
    vlm_task.py                   # VLM 비동기 task 처리
    vlm_result.py                 # VLM 결과 정규화/병합
    vlm_timing.py                 # VLM timing 로그
    vlm_crop.py                   # plotter crop

  evaluation/
    evaluate_predictions.py       # final_event / frame-log 평가
    ground_truth_events.csv       # 기본 event-level 정답
    test_*.py                     # evaluation/unit tests

  test_videos/                    # 로컬 테스트 영상
  weights/                        # 모델 weight 위치
  logs/runs/                      # 실행 산출물
```

## 5. 운영 코드와 실험/평가 코드 구분

운영 실행 핵심:

- `main.py`
- `pipeline/`
- `detectors/`
- `logic/`
- `config/`
- `api/device_control.py`
- `tools/vlm.py`
- `utils/vlm_task.py`
- `utils/vlm_result.py`
- `utils/video_recorder.py`

실험/평가/보조 코드:

- `evaluation/`
- `test_videos/`
- `record.py`
- `tools/calibration_tool.py`
- `tools/detector.py`
- `tools/mediapipe_pose_demo.py`

주의:

- `tools/vlm.py`는 `tools/` 아래에 있지만 현재 운영 파이프라인에서 직접 import합니다.
- `evaluation/`은 테스트와 성능 평가에 사용됩니다.
- `test_videos/`는 로컬 실험 데이터이며 실행 산출물과 함께 git tracking 대상에서 제외하는 것을 권장합니다.

## 6. 환경 요구사항

권장 환경:

- Python 3.11.x
- NVIDIA GPU 권장
- CUDA 사용 가능한 PyTorch 권장
- Hugging Face gated model 접근 권한 필요
- OpenCV GUI 실행 가능 환경
  - `main.py`는 `cv2.imshow()`를 사용합니다.

주요 Python 패키지는 `requirements.txt`를 기준으로 설치합니다.

## 7. 설치 방법

Windows PowerShell 기준:

```powershell
cd onpremise\ai
py -3.11 -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

GPU용 PyTorch가 맞지 않으면 환경에 맞게 별도 설치가 필요합니다.

예시:

```powershell
pip uninstall -y torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

## 8. 모델 준비 방법

필수 모델 파일 위치:

```text
weights/yolox_s.pth
weights/pose_landmarker_full.task
```

코드 기준 탐색 위치:

- YOLOX
  - `weights/yolox_s.pth`
  - root의 `yolox_s.pth`
- MediaPipe Pose
  - `config.settings.POSE_LANDMARKER_MODEL_PATH`
  - 기본값: `weights/pose_landmarker_full.task`
  - fallback: root의 `pose_landmarker_full.task`

VLM 모델:

```text
nvidia/Cosmos-Reason2-2B
```

VLM 로드는 `tools/vlm.py`에서 수행합니다. Hugging Face 접근 권한 및 로컬 캐시가 필요할 수 있습니다.

Hugging Face 로그인:

```powershell
hf auth login
```

## 9. 환경 변수

`.env.example`을 참고해 `.env`를 둘 수 있습니다.

주요 값:

```env
DEVICE_CONTROL_URL=http://k14s302.p.ssafy.io:8001
DEVICE_CONTROL_TIMEOUT=3.0
ENABLE_DEVICE_CONTROL_API=true
CAMERA_ID=camera-001
SITE_ID=site-001
BACKEND_URL=https://k14s302.p.ssafy.io/api/v1
SETTINGS_SYNC_URL=https://k14s302.p.ssafy.io/api/v1/internal/ai/settings-sync
ENABLE_VLM_PLOTTER_CROP=true
VLM_CROP_MARGIN_RATIO=0.2
```

로컬 단독 테스트에서 외부 API 호출을 피하려면:

```env
ENABLE_DEVICE_CONTROL_API=false
```

## 10. 대표 실행 명령어

카메라 실행:

```powershell
.\venv\Scripts\python.exe main.py --source camera
```

테스트 영상 실행:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4
```

모든 프레임 처리:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames
```

실시간 skip 모드:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode realtime-skip
```

FPS 제한:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --fps-limit 10
```

디버그 로그:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --log-level DEBUG
```

## 11. 테스트 실행

전체 evaluation/unit test:

```powershell
.\venv\Scripts\python.exe -m pytest evaluation
```

최근 확인 결과:

```text
118 passed
```

평가 스크립트 도움말:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py --help
```

## 12. Evaluation 실행 방법

기본 평가는 `*_final_event.json` 기준입니다.

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\2026-05-19_01-10-24_01_baseline\results
```

기본 ground truth:

```text
evaluation/ground_truth_events.csv
```

출력 경로를 run 폴더로 지정하는 것을 권장합니다.

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\2026-05-19_01-10-24_01_baseline\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output logs\runs\2026-05-19_01-10-24_01_baseline\final_event_evaluation.csv `
  --summary-output logs\runs\2026-05-19_01-10-24_01_baseline\final_event_evaluation_summary.json
```

프레임 단위 디버그 평가는 `prediction_log.csv`를 사용합니다.

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\2026-05-19_01-10-24_01_baseline\prediction_log.csv `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output logs\runs\2026-05-19_01-10-24_01_baseline\frame_log_debug_evaluation.json
```

주의:

- 최종 성능 평가는 `final_candidate_sections` 기준입니다.
- `prediction_log.csv`는 frame-level debug 용도입니다.

## 13. logs/runs 구조

실행 시 `run_config.create_run_dir()`가 다음 구조를 생성합니다.

```text
logs/runs/{YYYY-MM-DD_HH-MM-SS}_{label}/
  run_config.json
  prediction_log.csv
  prediction_debug_summary.json
  vlm_timing_events.csv
  vlm_timing_summary.json

  recordings/
    person_primary_{HHMMSS}.mp4

  results/
    person_primary_{HHMMSS}.txt
    person_primary_{HHMMSS}.json
    person_primary_{HHMMSS}_candidate_merge.json
    event_{timestamp}_{id}_final_event.json
```

예시:

```text
logs/runs/2026-05-19_01-10-24_01_baseline/
```

## 14. 주요 결과 파일 설명

### run_config.json

실행 당시 설정 snapshot입니다.

포함 내용:

- 입력 source/video path
- FPS 설정
- YOLOX 설정
- MediaPipe Pose 설정
- threshold 값
- VLM 설정
- API 설정

### prediction_log.csv

프레임 단위 디버그 로그입니다.

주요 컬럼:

- `frame_idx`
- `timestamp_sec`
- `person_detected`
- `pose_detected`
- `yolo_inference_executed`
- `pose_inference_executed`
- `target_yolo_fps`
- `target_pose_fps`
- `section_score`
- `candidate_sections`
- `pose_candidate_sections`
- `vlm_candidate_sections`
- `final_candidate_sections`
- `vlm_search_strategy`
- `processing_time_ms`
- `fps`
- `skipped_frames`

용도:

- 프레임별 상태 확인
- FPS/latency 확인
- 후보 섹션 계산 디버깅
- VLM fallback 여부 확인

### recordings/\*.mp4

plotter session/event 단위로 저장된 영상입니다.

파일명 예시:

```text
person_primary_011048.mp4
```

### results/person*primary*\*.txt

VLM raw response 텍스트입니다.

### results/person*primary*\*.json

VLM response에서 추출/정규화한 JSON 결과입니다.

### results/\*\_candidate_merge.json

MediaPipe 후보 섹션, VLM 후보 섹션, overlap 후보 섹션을 병합한 중간 결과입니다.

### results/\*\_final_event.json

최종 이벤트(final event) 결과입니다.

주요 필드:

- `event_id`
- `event_index`
- `video_name`
- `source_video_path`
- `event_type`
- `plotter_id`
- `pose_candidate_sections`
- `vlm_candidate_sections`
- `final_candidate_sections`
- `candidate_sections`
- `vlm_result`
- `vlm_search_strategy`
- `vlm_occlusion_level`
- `vlm_confidence`
- `vlm_fallback_used`
- `vlm_used_for_final_candidates`
- `overlap_sections`
- `overlap_area_fallback_used`

이 파일이 evaluation의 기본 입력입니다.

### vlm_timing_events.csv

VLM 이벤트별 처리 시간 로그입니다.

주요 컬럼:

- `event_id`
- `event_index`
- `video_name`
- `video_path`
- `sampled_frame_count`
- `crop_used`
- `crop_area_ratio`
- `video_load_seconds`
- `frame_sample_seconds`
- `crop_seconds`
- `processor_seconds`
- `generate_seconds`
- `decode_seconds`
- `total_analyze_video_seconds`
- `generated_token_count`
- `max_token_truncated_suspected`

### vlm_timing_summary.json

`vlm_timing_events.csv`를 기반으로 생성되는 summary입니다.

포함 내용:

- 이벤트 수
- 평균 sampled frame 수
- 평균 crop area ratio
- VLM 단계별 avg/min/max timing
- token truncation 의심 횟수

## 15. Calibration 구조

기본 calibration 경로:

```text
config/calibration.json
```

로드 흐름:

```text
config/calibration_loader.py
  -> config/calibration.json 존재 시 로드
  -> 없거나 invalid면 config/sections.py 기반 기본 calibration 사용
```

주요 구조:

```json
{
  "plotters": [
    {
      "id": "plotter-001",
      "type": "plotter",
      "points": [
        [100, 100],
        [400, 100],
        [400, 400],
        [100, 400]
      ]
    }
  ],
  "sections": [
    {
      "id": "S-1",
      "type": "section",
      "plotter_id": "plotter-001",
      "points": [
        [120, 120],
        [220, 120],
        [220, 220],
        [120, 220]
      ]
    }
  ],
  "camera_resolution": {
    "width": 640,
    "height": 480
  }
}
```

Calibration 도구:

```powershell
.\venv\Scripts\python.exe tools\calibration_tool.py
```

주의:

- `config/calibration.json`은 로컬 런타임 설정으로 `.gitignore` 대상입니다.
- 실제 판단 로직은 normalized calibration의 bbox/points를 사용합니다.

## 16. Device Control API 연동

`main.py` 시작 시:

```text
device_control_client.sync_settings()
```

이후 이벤트 흐름:

```text
plotter enter/exit
  -> /event/access queue

final_event 생성
  -> final_candidate_sections 존재 시 /scan-queue queue
```

연동 파일:

```text
api/device_control.py
```

외부 API가 실패해도 파이프라인은 계속 진행되도록 설계되어 있습니다. 실패/timeout은 warning으로 기록됩니다.

로컬 테스트에서 API 호출을 끄려면 `.env`에 설정합니다.

```env
ENABLE_DEVICE_CONTROL_API=false
```

## 17. Monitoring

`main.py`는 Prometheus metric server를 시작합니다.

```text
port: 9101
```

설정 파일:

```text
monitoring/prometheus.yml
```

로컬 Prometheus 실행 예시:

```powershell
.\tools\prometheus\prometheus.exe --config.file=monitoring\prometheus.yml
```

주의:

- `tools/prometheus/*.exe`는 대용량 바이너리이므로 repo tracking 제외 권장입니다.
- `tools/prometheus/data/`는 runtime data입니다.

## 18. Test Videos 기반 실험 흐름

대표 실행:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames
```

실행 후 확인:

```powershell
Get-ChildItem logs\runs | Sort-Object LastWriteTime -Descending | Select-Object -First 1
```

최신 run 결과 확인:

```powershell
Get-ChildItem logs\runs\{run}
Get-ChildItem logs\runs\{run}\results
Get-ChildItem logs\runs\{run}\recordings
```

evaluation 실행:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\{run}\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output logs\runs\{run}\final_event_evaluation.csv `
  --summary-output logs\runs\{run}\final_event_evaluation_summary.json
```

## 19. docs 문서 링크

추가 문서는 다음 파일을 우선 참고합니다.

추천 읽기 순서:

- 처음 실행: [Quick Start](01_quick_start.md), [Command Guide](03_command_guide.md)
- 구조 이해: [AI Pipeline](02_ai_pipeline.md), [Calibration Guide](06_calibration_guide.md)
- 운영/디버깅: [Logging and Outputs](04_logging_and_outputs.md), [Troubleshooting](05_troubleshooting.md)
- 평가/모니터링/실험: [Evaluation Guide](07_evaluation_guide.md), [Monitoring Guide](08_monitoring_guide.md), [Experiment Guide](09_experiment_guide.md)

- [Quick Start](01_quick_start.md)
- [AI Pipeline](02_ai_pipeline.md)
- [Command Guide](03_command_guide.md)
- [Logging and Outputs](04_logging_and_outputs.md)
- [Troubleshooting](05_troubleshooting.md)
- [Calibration Guide](06_calibration_guide.md)
- [Evaluation Guide](07_evaluation_guide.md)
- [Monitoring Guide](08_monitoring_guide.md)
- [Experiment Guide](09_experiment_guide.md)
- [Archived AI Execution Guide](archive/AI_EXECUTION_GUIDE.md)
- [GPU Setup](GPU_SETUP.md)
- [Evaluation README](../evaluation/README.md)
- [Archived Section Candidate Score Guide](<archive/section_candidate_score_guide_ver1(2026.04.29).md>)
- [Archived VLM Candidate Section Guide](<archive/VLM을 사용한 후보섹션 추출.md>)
- [Archived AI Code Structure Guide ver3](<archive/AI 코드 구조 설명서_ver3(2026.05.01).md>)

## 20. Known Issues / 주의사항

### 1. VLM 모델 로드에는 네트워크 또는 로컬 캐시가 필요함

`nvidia/Cosmos-Reason2-2B` processor/model 접근이 필요합니다.

네트워크가 막힌 환경에서는 `main.py` 실행 중 VLM 로드 단계에서 실패할 수 있습니다.

### 2. Device Control API timeout은 실행 실패로 처리되지 않음

`/event/access`, `/scan-queue` 요청이 timeout될 수 있습니다. 현재 파이프라인은 warning을 남기고 계속 진행합니다.

### 3. Windows CP949 콘솔 로그 인코딩 문제

외부 API 응답에 일부 Unicode 문자가 포함되면 Windows 콘솔에서 logging error가 발생할 수 있습니다. 프로세스 자체는 계속 실행될 수 있습니다.

### 4. OpenCV GUI 환경 필요

`main.py`는 `cv2.imshow()`를 사용합니다. Headless 서버에서는 별도 조치가 필요할 수 있습니다.

### 5. 실행 산출물은 git에 포함하지 않음

다음은 runtime 산출물입니다.

```text
logs/
recordings/
results/
outputs/
test_videos/
weights/*.pth
weights/*.task
```

최종 제출 전 확인:

```powershell
git status --short --ignored
```

### 6. 현재 운영 코드에서 직접 쓰는 파일은 이동 금지

특히 다음 파일은 path/import dependency가 있습니다.

```text
main.py
pipeline/pipeline.py
tools/vlm.py
config/calibration_loader.py
detectors/person_detector.py
detectors/pose_estimator.py
prediction_logger.py
run_config.py
```

구조 정리는 별도 작업으로 분리하는 것을 권장합니다.
