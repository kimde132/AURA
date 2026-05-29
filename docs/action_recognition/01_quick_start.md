# AI Quick Start

처음 받은 개발자가 `action_recognition`을 빠르게 실행하기 위한 최소 절차입니다.

기준 위치:

```powershell
cd action_recognition
```

## 1. 준비물 체크

- Python 3.11.x
- NVIDIA GPU 권장
- Hugging Face 계정 및 `nvidia/Cosmos-Reason2-2B` 접근 권한
- 테스트 영상: `test_videos\01_baseline.mp4`
- 모델 파일:
  - `weights\yolox_s.pth`
  - `weights\pose_landmarker_full.task`

## 2. 가상환경 생성

```powershell
py -3.11 -m venv venv
.\venv\Scripts\activate
python -V
```

`Python 3.11.x`가 출력되어야 합니다.

## 3. 패키지 설치

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

GPU PyTorch가 맞지 않으면 재설치합니다.

```powershell
pip uninstall -y torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

CUDA 확인:

```powershell
python -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

## 4. 모델 파일 배치

아래 경로에 파일이 있어야 합니다.

```text
weights\yolox_s.pth
weights\pose_landmarker_full.task
```

확인:

```powershell
Test-Path weights\yolox_s.pth
Test-Path weights\pose_landmarker_full.task
```

둘 다 `True`여야 합니다.

## 5. Hugging Face 로그인

VLM 모델은 gated model입니다. 먼저 접근 권한을 받은 뒤 로그인합니다.

```powershell
hf auth login
```

모델:

```text
nvidia/Cosmos-Reason2-2B
```

네트워크가 막혀 있거나 권한이 없으면 `main.py` 실행 중 VLM 로드에서 실패합니다.

## 6. .env 설정

로컬 빠른 실행에서는 Device Control API를 끄는 것을 권장합니다.

`.env` 파일 생성:

```powershell
Copy-Item .env.example .env
```

`.env`에서 아래 값을 설정합니다.

```env
ENABLE_DEVICE_CONTROL_API=false
```

이 설정을 켜면 `/event/access`, `/scan-queue`, `settings-sync` API 호출을 시도합니다.

## 7. 테스트 영상 실행

대표 영상:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

정상 실행 시 마지막에 다음 흐름이 보여야 합니다.

```text
Video input ended.
[VLM] Waiting for pending VLM tasks before shutdown.
[VLM] Pending VLM tasks drained. Final event results are saved.
```

주의:

- `main.py`는 `cv2.imshow()`를 사용합니다.
- GUI 창을 띄울 수 없는 headless 환경에서는 실행이 막힐 수 있습니다.

## 8. logs/runs 결과 확인

최신 run 폴더 확인:

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
Get-ChildItem $run.FullName
```

필수 파일 확인:

```powershell
Test-Path (Join-Path $run.FullName "run_config.json")
Test-Path (Join-Path $run.FullName "prediction_log.csv")
Test-Path (Join-Path $run.FullName "vlm_timing_events.csv")
Test-Path (Join-Path $run.FullName "vlm_timing_summary.json")
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
Get-ChildItem (Join-Path $run.FullName "recordings") -Filter "*.mp4"
```

기대 구조:

```text
logs\runs\{run}\
  run_config.json
  prediction_log.csv
  prediction_debug_summary.json
  vlm_timing_events.csv
  vlm_timing_summary.json
  recordings\
  results\
```

## 9. Evaluation 실행

최신 run의 `results`를 평가합니다.

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1

.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events (Join-Path $run.FullName "results") `
  --ground-truth evaluation\ground_truth_events.csv `
  --output (Join-Path $run.FullName "final_event_evaluation.csv") `
  --summary-output (Join-Path $run.FullName "final_event_evaluation_summary.json")
```

결과 확인:

```powershell
Get-ChildItem $run.FullName -Filter "final_event_evaluation*"
```

평가 스크립트 도움말:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py --help
```

## 10. 테스트 실행

코드 테스트:

```powershell
.\venv\Scripts\python.exe -m pytest evaluation
```

기대 결과:

```text
118 passed
```

## 11. 실행 산출물 git 확인

실행 산출물은 git에 잡히면 안 됩니다.

```powershell
git status --short
git status --short --ignored
```

정상 상태:

- `git status --short`에 `logs/`, `recordings/`, `results/`가 나오지 않음
- `git status --short --ignored`에는 `!! logs/`처럼 ignored로 표시될 수 있음

## 12. 자주 발생하는 문제

### VLM 모델 로드 실패

증상:

```text
Failed to load VLM model: nvidia/Cosmos-Reason2-2B
```

확인:

- Hugging Face 로그인 여부
- `nvidia/Cosmos-Reason2-2B` 접근 승인 여부
- 네트워크 접근 가능 여부
- 로컬 캐시 존재 여부

### YOLOX 모델 파일 없음

증상:

```text
yolox_s.pth 파일을 찾을 수 없음
```

확인:

```powershell
Test-Path weights\yolox_s.pth
```

### MediaPipe pose model 파일 없음

확인:

```powershell
Test-Path weights\pose_landmarker_full.task
```

### CUDA가 False

확인:

```powershell
python -c "import torch; print(torch.cuda.is_available())"
```

필요하면 GPU용 PyTorch를 다시 설치합니다.

### Device Control API timeout

빠른 로컬 실행에서는 `.env`에 아래 값을 둡니다.

```env
ENABLE_DEVICE_CONTROL_API=false
```

### OpenCV 창 문제

`main.py`는 `cv2.imshow()`를 사용합니다. 원격/headless 환경에서는 디스플레이 설정이 필요합니다.

### Windows 콘솔 인코딩 로그 오류

외부 API 응답에 일부 Unicode 문자가 포함되면 CP949 콘솔에서 logging error가 날 수 있습니다. 로컬 빠른 실행에서는 `ENABLE_DEVICE_CONTROL_API=false`로 우회할 수 있습니다.
