# AI Command Guide

Windows PowerShell 기준 AI 파트 명령어 레퍼런스입니다.

기준 위치:

```powershell
cd action_recognition
```

## 1. 기본 환경 명령어

### venv 생성

```powershell
py -3.11 -m venv venv
```

### venv 활성화

```powershell
.\venv\Scripts\activate
```

### Python 버전 확인

```powershell
python -V
```

### requirements 설치

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### GPU PyTorch 재설치 예시

```powershell
pip uninstall -y torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

### CUDA 확인

```powershell
python -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

예상 출력 예시:

```text
True
NVIDIA GeForce RTX 4050 Laptop GPU
```

### Hugging Face 로그인

```powershell
hf auth login
```

## 2. main.py 실행 명령어

### camera 실행

```powershell
.\venv\Scripts\python.exe main.py --source camera
```

### camera index 지정

```powershell
.\venv\Scripts\python.exe main.py --source camera --camera-index 0
```

### video 실행

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4
```

### all-frames 모드

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames
```

### realtime-skip 모드

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode realtime-skip
```

### realtime playback

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --realtime-playback true
```

### FPS 제한

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --fps-limit 10
```

### DEBUG 로그

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --log-level DEBUG
```

### Device Control API 비활성화 후 실행

현재 `main.py`에는 API 비활성화 CLI 옵션이 없습니다. 환경 변수 또는 `.env`를 사용합니다.

```powershell
$env:ENABLE_DEVICE_CONTROL_API = "false"
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames
```

다시 활성화:

```powershell
$env:ENABLE_DEVICE_CONTROL_API = "true"
```

## 3. Evaluation 명령어

### help

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py --help
```

### final-event 평가

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py --events logs\runs\2026-05-19_01-10-24_01_baseline\results
```

### final-event 평가 output 지정

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\2026-05-19_01-10-24_01_baseline\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output logs\runs\2026-05-19_01-10-24_01_baseline\final_event_evaluation.csv `
  --summary-output logs\runs\2026-05-19_01-10-24_01_baseline\final_event_evaluation_summary.json
```

### 최신 run 대상으로 final-event 평가

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events (Join-Path $run.FullName "results") `
  --ground-truth evaluation\ground_truth_events.csv `
  --output (Join-Path $run.FullName "final_event_evaluation.csv") `
  --summary-output (Join-Path $run.FullName "final_event_evaluation_summary.json")
```

### frame-log 평가

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\2026-05-19_01-10-24_01_baseline\prediction_log.csv `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output logs\runs\2026-05-19_01-10-24_01_baseline\frame_log_debug_evaluation.json
```

### 최신 run 대상으로 frame-log 평가

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred (Join-Path $run.FullName "prediction_log.csv") `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output (Join-Path $run.FullName "frame_log_debug_evaluation.json")
```

## 4. Test 명령어

### 전체 evaluation 테스트

```powershell
.\venv\Scripts\python.exe -m pytest evaluation
```

### verbose 실행

```powershell
.\venv\Scripts\python.exe -m pytest evaluation -v
```

### 특정 테스트 파일 실행

```powershell
.\venv\Scripts\python.exe -m pytest evaluation\test_evaluate_predictions.py
```

```powershell
.\venv\Scripts\python.exe -m pytest evaluation\test_vlm_result_helpers.py
```

```powershell
.\venv\Scripts\python.exe -m pytest evaluation\test_pipeline_plotter_flow.py
```

### 특정 테스트 케이스 실행 예시

```powershell
.\venv\Scripts\python.exe -m pytest evaluation\test_vlm_timing.py -v
```

## 5. Calibration 관련 명령어

### calibration tool 실행

```powershell
.\venv\Scripts\python.exe tools\calibration_tool.py
```

### calibration.json 존재 확인

```powershell
Test-Path config\calibration.json
```

### calibration.json 내용 확인

```powershell
Get-Content config\calibration.json
```

### calibration.json JSON 파싱 확인

```powershell
Get-Content config\calibration.json | ConvertFrom-Json
```

## 6. Monitoring 관련 명령어

### AI metrics endpoint 확인

`main.py` 실행 중 별도 PowerShell에서 확인합니다.

```powershell
Invoke-WebRequest http://localhost:9101/metrics | Select-Object -ExpandProperty Content
```

### Prometheus 실행

```powershell
.\tools\prometheus\prometheus.exe --config.file=monitoring\prometheus.yml
```

### Prometheus 설정 파일 확인

```powershell
Get-Content monitoring\prometheus.yml
```

## 7. logs/runs 확인 명령어

### 최신 run 찾기

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
```

### 최신 run 파일 목록

```powershell
Get-ChildItem $run.FullName
```

### prediction_log.csv 확인

```powershell
Get-Content (Join-Path $run.FullName "prediction_log.csv") -TotalCount 5
```

### final_event 확인

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
```

### final_event 내용 확인

```powershell
$finalEvent = Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json" | Select-Object -First 1
Get-Content $finalEvent.FullName
```

### recordings 확인

```powershell
Get-ChildItem (Join-Path $run.FullName "recordings") -Filter "*.mp4"
```

### VLM timing 로그 확인

```powershell
Get-Content (Join-Path $run.FullName "vlm_timing_events.csv") -TotalCount 5
```

### VLM timing summary 확인

```powershell
Get-Content (Join-Path $run.FullName "vlm_timing_summary.json")
```

### run 산출물 확장자별 개수/크기

```powershell
Get-ChildItem $run.FullName -Recurse -File |
  Group-Object Extension |
  Select-Object Name,Count,@{Name="TotalKB";Expression={[math]::Round((($_.Group | Measure-Object Length -Sum).Sum/1KB),1)}}
```

## 8. Git 정리 관련 명령어

### 일반 status

```powershell
git status --short
```

### ignored 포함 확인

```powershell
git status --short --ignored
```

### 특정 파일 ignore 규칙 확인

```powershell
git check-ignore -v logs\runs\2026-05-19_01-10-24_01_baseline\prediction_log.csv
```

### tracking 중인 대용량 파일 확인

```powershell
git ls-files | ForEach-Object {
  if (Test-Path -LiteralPath $_) {
    $item = Get-Item -LiteralPath $_
    [PSCustomObject]@{Path=$_; MB=[math]::Round($item.Length/1MB,2)}
  }
} | Sort-Object MB -Descending | Select-Object -First 30
```

### git rm --cached 예시

주의: 로컬 파일은 남기고 git tracking에서만 제외합니다. 실행 전 팀 합의 또는 제출 정책 확인이 필요합니다.

```powershell
git rm --cached tools\prometheus\prometheus.exe
git rm --cached tools\prometheus\promtool.exe
```

확인:

```powershell
git status --short
```

## 9. Troubleshooting용 명령어

### weight 파일 존재 확인

```powershell
Test-Path weights\yolox_s.pth
Test-Path weights\pose_landmarker_full.task
```

### weight 파일 크기 확인

```powershell
Get-ChildItem weights | Select-Object Name,@{Name="MB";Expression={[math]::Round($_.Length/1MB,2)}}
```

### root fallback 모델 확인

```powershell
Test-Path yolo26n.pt
Test-Path yolox_s.pth
Test-Path pose_landmarker_full.task
```

### Hugging Face cache 확인

```powershell
Test-Path "$env:USERPROFILE\.cache\huggingface"
Get-ChildItem "$env:USERPROFILE\.cache\huggingface" -Force
```

### Hugging Face 로그인 상태 확인

```powershell
hf auth whoami
```

### CUDA 확인

```powershell
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.version.cuda)"
```

### GPU 이름 확인

```powershell
python -c "import torch; print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

### 포트 9101 사용 확인

```powershell
Get-NetTCPConnection -LocalPort 9101 -ErrorAction SilentlyContinue
```

### Python import 확인

```powershell
.\venv\Scripts\python.exe -c "from pipeline.pipeline import AIPipeline; print('ok')"
```

### evaluation script import 확인

```powershell
.\venv\Scripts\python.exe -c "from evaluation.evaluate_predictions import evaluate_final_events; print('ok')"
```

## 10. 자주 사용하는 조합 예시

### 빠른 로컬 테스트

```powershell
cd action_recognition
.\venv\Scripts\activate
$env:ENABLE_DEVICE_CONTROL_API = "false"
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

### 실행 후 최신 run 확인

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
Get-ChildItem $run.FullName
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
```

### 실행 후 evaluation까지 진행

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1

.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events (Join-Path $run.FullName "results") `
  --ground-truth evaluation\ground_truth_events.csv `
  --output (Join-Path $run.FullName "final_event_evaluation.csv") `
  --summary-output (Join-Path $run.FullName "final_event_evaluation_summary.json")

Get-ChildItem $run.FullName -Filter "final_event_evaluation*"
```

### DEBUG + all-frames 실행

```powershell
$env:ENABLE_DEVICE_CONTROL_API = "false"
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode all-frames `
  --log-level DEBUG
```

### 테스트 + git 상태 확인

```powershell
.\venv\Scripts\python.exe -m pytest evaluation
git status --short
git status --short --ignored
```

### 최신 run의 주요 결과만 빠르게 보기

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json" | Select-Object Name,Length,LastWriteTime
Get-Content (Join-Path $run.FullName "vlm_timing_summary.json")
```
