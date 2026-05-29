# AI Troubleshooting Runbook

이 문서는 `action_recognition` 운영/실험 중 자주 만나는 문제를 빠르게 좁히기 위한 runbook입니다.

기준 환경:

```powershell
cd action_recognition
.\venv\Scripts\activate
```

## 빠른 체크리스트

문제가 생기면 아래 순서로 먼저 확인합니다.

```powershell
# 1. Python / venv
python -V

# 2. CUDA
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.version.cuda)"

# 3. 필수 모델 파일
Test-Path weights\yolox_s.pth
Test-Path weights\pose_landmarker_full.task

# 4. Hugging Face 로그인
hf auth whoami

# 5. 최신 run
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
Get-ChildItem $run.FullName

# 6. 최종 이벤트
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"

# 7. VLM timing
Get-Content (Join-Path $run.FullName "vlm_timing_summary.json") -ErrorAction SilentlyContinue

# 8. git 산출물 추적 여부
git status --short
```

## logs/runs 기반 디버깅 우선순위

최신 run을 잡습니다.

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
```

우선순위:

1. 운영 결과 확인: `results/*_final_event.json`
2. 병합 과정 확인: `results/*_candidate_merge.json`
3. VLM 원문 확인: `results/person_primary_*.txt`
4. VLM 정규화 결과 확인: `results/person_primary_*.json`
5. frame-level 상태 확인: `prediction_log.csv`
6. pose/candidate 요약 확인: `prediction_debug_summary.json`
7. VLM 성능 확인: `vlm_timing_events.csv`, `vlm_timing_summary.json`
8. 실제 clip 확인: `recordings/*.mp4`

## 1. VLM 모델 로드 실패

운영 영향도: 높음

### 증상

```text
Failed to load VLM model: nvidia/Cosmos-Reason2-2B
```

또는:

```text
Hugging Face request failed
Max retries exceeded
Cannot send a request, as the client has been closed
```

### 가능한 원인

- Hugging Face gated model 접근 권한 없음
- `hf auth login` 미수행
- 네트워크 차단
- 로컬 Hugging Face cache 없음
- 모델/processor 일부만 cache되어 있음

### 확인 방법

```powershell
hf auth whoami
Test-Path "$env:USERPROFILE\.cache\huggingface"
Get-ChildItem "$env:USERPROFILE\.cache\huggingface" -Force
```

대표 실행으로 재현:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

### 해결 방법

```powershell
hf auth login
```

- Hugging Face에서 `nvidia/Cosmos-Reason2-2B` 접근 승인을 확인합니다.
- 네트워크가 제한된 환경이면 모델/processor cache가 준비된 환경에서 실행합니다.
- 네트워크 차단이 의심되면 권한 있는 환경에서 한 번 실행해 cache를 준비합니다.

### 관련 로그/파일

- 콘솔 로그
- `tools/vlm.py` model loading log
- Hugging Face cache directory

### 관련 코드 위치

- `tools/vlm.py`
- `pipeline/pipeline.py`

## 2. torch.cuda.is_available() == False

운영 영향도: 높음

### 증상

```powershell
python -c "import torch; print(torch.cuda.is_available())"
```

출력:

```text
False
```

### 가능한 원인

- CPU 전용 PyTorch 설치
- CUDA 버전과 PyTorch wheel mismatch
- NVIDIA driver/CUDA runtime 문제
- GPU 없는 환경

### 확인 방법

```powershell
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.version.cuda)"
python -c "import torch; print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

### 해결 방법

GPU용 PyTorch 재설치 예시:

```powershell
pip uninstall -y torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

### 관련 로그/파일

- console output
- `detectors.person_detector` startup log

### 관련 코드 위치

- `detectors/person_detector.py`
- `tools/vlm.py`

## 3. YOLOX weight 파일 없음

운영 영향도: 높음

### 증상

YOLOX 모델 파일을 찾을 수 없다는 `FileNotFoundError`가 발생합니다.

### 가능한 원인

- `weights/yolox_s.pth` 없음
- fallback 경로인 root `yolox_s.pth`도 없음
- 파일명이 다름

### 확인 방법

```powershell
Test-Path weights\yolox_s.pth
Test-Path yolox_s.pth
Get-ChildItem weights
```

### 해결 방법

`yolox_s.pth`를 아래 위치 중 하나에 둡니다.

```text
weights/yolox_s.pth
yolox_s.pth
```

권장 위치:

```text
weights/yolox_s.pth
```

### 관련 로그/파일

- console traceback
- `weights/`

### 관련 코드 위치

- `detectors/person_detector.py`

## 4. MediaPipe pose model 파일 없음

운영 영향도: 높음

### 증상

MediaPipe Pose Landmarker model 파일을 찾을 수 없다는 `FileNotFoundError`가 발생합니다.

### 가능한 원인

- `weights/pose_landmarker_full.task` 없음
- `config.settings.POSE_LANDMARKER_MODEL_PATH` 경로가 실제 파일과 불일치

### 확인 방법

```powershell
Test-Path weights\pose_landmarker_full.task
Test-Path pose_landmarker_full.task
```

### 해결 방법

모델 파일을 권장 위치에 둡니다.

```text
weights/pose_landmarker_full.task
```

### 관련 로그/파일

- console traceback
- `weights/`

### 관련 코드 위치

- `detectors/pose_estimator.py`
- `config/settings.py`

## 5. final_event.json 생성 안 됨

운영 영향도: 높음

### 증상

`prediction_log.csv`나 `recordings/`는 있는데 `results/*_final_event.json`이 없습니다.

### 가능한 원인

- `approach_confirmed=False`라서 recorder가 cleanup되고 VLM 호출이 안 됨
- EXIT 이벤트가 확정되지 않음
- VLM task가 pending 상태에서 프로세스가 종료됨
- VLM 처리 중 예외 발생
- video 종료 후 queue drain이 완료되지 않음

### 확인 방법

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
Get-ChildItem (Join-Path $run.FullName "recordings") -Filter "*.mp4"
Get-Content (Join-Path $run.FullName "prediction_log.csv") -TotalCount 5
```

frame log에서 이벤트 흐름 확인:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Select-Object frame_idx,timestamp_sec,candidate_sections,vlm_called,final_candidate_sections |
  Select-Object -First 50
```

### 해결 방법

- video mode에서는 정상 종료 로그에 queue drain 완료가 있는지 확인합니다.

```text
[VLM] Pending VLM tasks drained. Final event results are saved.
```

- 접근 확정이 안 된 영상이면 `final_event.json`이 없을 수 있습니다.
- VLM 에러가 있으면 VLM fallback 항목을 확인합니다.

### 관련 로그/파일

- `prediction_log.csv`
- `recordings/*.mp4`
- console log
- `results/*_candidate_merge.json`

### 관련 코드 위치

- `pipeline/pipeline.py`
- `utils/vlm_task.py`
- `utils/video_recorder.py`

## 6. prediction_log.csv는 생성되는데 final_event가 없음

운영 영향도: 중간~높음

### 증상

```text
logs/runs/{run}/prediction_log.csv exists
logs/runs/{run}/results/*_final_event.json missing
```

### 가능한 원인

- frame loop는 돌았지만 session이 `APPROACH_CONFIRMED`까지 가지 않음
- 사람이 plotter 안에 들어오지 않음
- EXIT 확정 전 종료
- VLM pending task가 완료되지 않음

### 확인 방법

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Select-Object frame_idx,person_detected,pose_detected,candidate_sections,vlm_called,final_candidate_sections |
  Select-Object -First 100
```

recordings 확인:

```powershell
Get-ChildItem (Join-Path $run.FullName "recordings") -Filter "*.mp4"
```

### 해결 방법

- 테스트 영상에 실제 접근/이탈 이벤트가 있는지 확인합니다.
- calibration이 맞는지 확인합니다.
- VLM task drain 로그를 확인합니다.

### 관련 로그/파일

- `prediction_log.csv`
- `recordings/`
- console log

### 관련 코드 위치

- `logic/approach_judge.py`
- `logic/motion_trigger.py`
- `logic/exit_judge.py`
- `pipeline/pipeline.py`

## 7. candidate section이 비어 있음

운영 영향도: 중간

### 증상

`pose_candidate_sections`, `final_candidate_sections`가 비어 있습니다.

### 가능한 원인

- pose가 감지되지 않음
- 손목 visibility가 낮음
- section score가 threshold 미만
- wrist/shoulder keypoint가 부족함
- calibration section bbox가 실제 화면과 맞지 않음
- reach duration/hit count 조건 미달

### 확인 방법

summary 확인:

```powershell
Get-Content (Join-Path $run.FullName "prediction_debug_summary.json")
```

frame log 확인:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Select-Object -First 50 frame_idx,pose_detected,pose_missing_reason,section_score,top_section,candidate_sections
```

score below threshold 확인:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Where-Object { $_.score_below_threshold -eq "true" } |
  Select-Object -First 20 frame_idx,pose_missing_reason,section_score,top_section
```

### 해결 방법

- `config/calibration.json`이 실제 화면 좌표와 맞는지 확인합니다.
- `recordings/*.mp4`에서 손/팔이 보이는지 확인합니다.
- threshold 조정은 코드 변경 사항이므로 별도 검토 후 진행합니다.

### 관련 로그/파일

- `prediction_log.csv`
- `prediction_debug_summary.json`
- `recordings/*.mp4`
- `config/calibration.json`

### 관련 코드 위치

- `logic/section_score_tracker.py`
- `logic/candidate_estimator.py`
- `logic/motion_trigger.py`
- `config/thresholds.py`

## 8. VLM fallback 발생

운영 영향도: 중간

### 증상

`vlm_fallback_used=true` 또는 `fallback_reason`이 기록됩니다.

### 가능한 원인

- VLM JSON parse 실패
- `<answer>...</answer>` 형식 불일치
- invalid response
- VLM 분석 중 예외
- 영상 frame load 실패
- token truncation 의심

### 확인 방법

```powershell
Select-String -Path (Join-Path $run.FullName "results\*_final_event.json") -Pattern "vlm_fallback"
Get-ChildItem (Join-Path $run.FullName "results") -Filter "person_primary_*.txt"
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_candidate_merge.json"
```

raw response 확인:

```powershell
$raw = Get-ChildItem (Join-Path $run.FullName "results") -Filter "person_primary_*.txt" | Select-Object -First 1
Get-Content $raw.FullName
```

timing/token 확인:

```powershell
Import-Csv (Join-Path $run.FullName "vlm_timing_events.csv") |
  Select-Object event_id,answer_closed,max_token_truncated_suspected,generated_token_count,raw_response_char_length
```

### 해결 방법

- raw VLM response가 JSON 형식인지 확인합니다.
- token truncation이 의심되면 VLM 응답 길이와 `answer_closed`를 확인합니다.
- VLM 모델/네트워크 문제가 있으면 VLM 모델 로드 실패 항목을 확인합니다.
- fallback 시 final 후보는 pose 후보 중심으로 유지됩니다.

### 관련 로그/파일

- `results/person_primary_*.txt`
- `results/person_primary_*.json`
- `results/*_candidate_merge.json`
- `results/*_final_event.json`
- `vlm_timing_events.csv`

### 관련 코드 위치

- `tools/vlm.py`
- `utils/vlm_task.py`
- `utils/vlm_result.py`

## 9. VLM이 너무 느림

운영 영향도: 중간~높음

### 증상

- 영상 종료 후 VLM pending drain이 오래 걸림
- `total_analyze_video_seconds`가 큼
- final_event 저장이 늦음

### 가능한 원인

- `generate_seconds` 병목
- frame sampling이 느림
- crop 처리 지연
- GPU 메모리 부족으로 CPU offload 발생
- VLM model loading/processor overhead

### 확인 방법

summary:

```powershell
Get-Content (Join-Path $run.FullName "vlm_timing_summary.json")
```

event별 timing:

```powershell
Import-Csv (Join-Path $run.FullName "vlm_timing_events.csv") |
  Select-Object event_id,total_analyze_video_seconds,video_load_seconds,frame_sample_seconds,crop_seconds,processor_seconds,generate_seconds,decode_seconds
```

느린 generate 찾기:

```powershell
Import-Csv (Join-Path $run.FullName "vlm_timing_events.csv") |
  Sort-Object {[double]$_.generate_seconds} -Descending |
  Select-Object -First 5 event_id,generate_seconds,total_analyze_video_seconds,sampled_frame_count,crop_used
```

### 해결 방법

- crop이 사용됐는지 확인합니다.
- GPU 사용 상태를 확인합니다.
- VLM 속도 개선은 모델/토큰/프레임 정책 변경이므로 별도 작업으로 분리합니다.

### 관련 로그/파일

- `vlm_timing_events.csv`
- `vlm_timing_summary.json`
- console log

### 관련 코드 위치

- `tools/vlm.py`
- `utils/vlm_timing.py`
- `utils/vlm_task.py`

## 10. Device Control API timeout

운영 영향도: 낮음~중간

### 증상

```text
API request failed endpoint=/event/access
Read timed out
settings-sync failed; continuing with cached/default settings
```

### 가능한 원인

- Device Control API 서버 응답 지연
- 네트워크 문제
- `DEVICE_CONTROL_TIMEOUT`이 짧음
- 외부 API 접근 차단

### 확인 방법

현재 env 확인:

```powershell
Get-Content .env
```

main 종료 summary 확인:

```text
Device Control API summary: enabled=... api_enqueue_count=... api_sent_count=... api_failed_count=...
```

### 해결 방법

로컬 실험에서는 API 비활성화:

```powershell
$env:ENABLE_DEVICE_CONTROL_API = "false"
```

또는 `.env`:

```env
ENABLE_DEVICE_CONTROL_API=false
```

운영에서는 서버 상태와 timeout 설정을 확인합니다.

주의:

- 현재 worker queue는 비동기 전송을 수행합니다.
- `_post()` 실패 시 해당 request를 자동 재시도하는 별도 retry 로직은 코드상 보이지 않습니다.
- 실패는 warning과 `api_failed_count`로 남고 pipeline은 계속 진행됩니다.

### 관련 로그/파일

- console log
- `.env`

### 관련 코드 위치

- `api/device_control.py`
- `pipeline/pipeline.py`
- `config/settings.py`

## 11. Prometheus metrics 접근 안 됨

운영 영향도: 낮음~중간

### 증상

```powershell
Invoke-WebRequest http://localhost:9101/metrics
```

실패 또는 연결 거부.

### 가능한 원인

- `main.py` 프로세스가 실행 중이 아님
- metrics server 시작 전 확인
- 포트 9101 사용 불가
- 방화벽/네트워크 제한

### 확인 방법

포트 확인:

```powershell
Get-NetTCPConnection -LocalPort 9101 -ErrorAction SilentlyContinue
```

metrics 확인:

```powershell
Invoke-WebRequest http://localhost:9101/metrics | Select-Object -ExpandProperty Content
```

### 해결 방법

- `main.py` 실행 중에 확인합니다.
- 포트 충돌이 있는지 확인합니다.
- 현재 코드의 metrics port는 `main.py`의 `METRICS_PORT = 9101`입니다.

### 관련 로그/파일

- console log
- `monitoring/prometheus.yml`

### 관련 코드 위치

- `main.py`
- `monitoring/metrics.py`

## 12. OpenCV GUI 문제

운영 영향도: 중간

### 증상

- `cv2.imshow()` 관련 오류
- headless 환경에서 창 표시 실패
- GUI 없는 서버에서 실행 중단

### 가능한 원인

- 디스플레이 없는 환경
- OpenCV GUI backend 없음
- 원격 세션에서 GUI 권한 없음

### 확인 방법

`main.py`는 frame loop에서 다음 창을 띄웁니다.

```text
YOLO + MediaPipe Pose
```

### 해결 방법

- GUI 가능한 로컬/원격 데스크톱 환경에서 실행합니다.
- headless 대응은 코드 수정 범위이므로 별도 작업으로 분리합니다.

### 관련 로그/파일

- console traceback

### 관련 코드 위치

- `main.py`

## 13. Windows CP949 logging error

운영 영향도: 낮음

### 증상

```text
UnicodeEncodeError: 'cp949' codec can't encode character '\u2014'
--- Logging error ---
```

### 가능한 원인

- Windows 콘솔 인코딩이 CP949
- 외부 API response에 em dash 같은 Unicode 문자가 포함됨
- logger가 콘솔 stream에 출력하는 중 encoding error 발생

### 확인 방법

실제 확인된 케이스:

- Device Control `/scan-queue` response message에 `\u2014` 포함
- logging error 발생
- 프로세스 자체는 계속 실행됨

### 해결 방법

로컬 실험에서는 Device Control API 비활성화:

```powershell
$env:ENABLE_DEVICE_CONTROL_API = "false"
```

또는 UTF-8 콘솔 사용:

```powershell
chcp 65001
```

주의:

- 코드 수정 없이 가능한 우회는 API 비활성화 또는 콘솔 인코딩 변경입니다.

### 관련 로그/파일

- console log

### 관련 코드 위치

- `api/device_control.py`
- `utils/logger.py`

## 14. git status에 logs/ 결과물이 잡힘

운영 영향도: 낮음

### 증상

```powershell
git status --short
```

출력에 `logs/`, `recordings/`, `results/`, `*.mp4`, `*.json` 산출물이 보입니다.

### 가능한 원인

- `.gitignore` 누락
- 이미 tracking된 파일
- repo root와 현재 작업 디렉토리 기준 혼동

### 확인 방법

```powershell
git status --short
git status --short --ignored
git check-ignore -v logs\runs\{run}\prediction_log.csv
```

tracking 여부 확인:

```powershell
git ls-files logs recordings results test_videos weights
```

### 해결 방법

`.gitignore` 확인 후, 이미 tracking된 산출물은 `git rm --cached`를 사용합니다.

주의: 로컬 파일은 남기고 git tracking에서만 제거합니다. 팀 합의 후 실행합니다.

```powershell
git rm --cached tools\prometheus\prometheus.exe
git rm --cached tools\prometheus\promtool.exe
```

### 관련 로그/파일

- `.gitignore`
- git index

### 관련 코드 위치

- 해당 없음

## 15. evaluation 결과가 이상함

운영 영향도: 중간

### 증상

- expected와 다른 recall
- missing event가 많음
- extra predicted event가 많음
- label mismatch warning 발생

### 가능한 원인

- ground truth의 `video_name`이 final_event의 `video_name`과 다름
- `event_index` mismatch
- `source_video_path` mismatch
- `final_candidate_sections`가 비어 있음
- frame-log용 ground truth를 final-event 평가에 사용

### 확인 방법

final event 필드 확인:

```powershell
$event = Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json" | Select-Object -First 1
Get-Content $event.FullName
```

ground truth 확인:

```powershell
Get-Content evaluation\ground_truth_events.csv -TotalCount 5
```

evaluation 실행:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events (Join-Path $run.FullName "results") `
  --ground-truth evaluation\ground_truth_events.csv `
  --output (Join-Path $run.FullName "final_event_evaluation.csv") `
  --summary-output (Join-Path $run.FullName "final_event_evaluation_summary.json")
```

### 해결 방법

- `video_name`, `event_index`, `source_video_path`를 맞춥니다.
- final-event 평가는 `evaluation/ground_truth_events.csv` 기준으로 수행합니다.
- frame-level ground truth는 `--mode frame-log`에서만 사용합니다.

### 관련 로그/파일

- `results/*_final_event.json`
- `evaluation/ground_truth_events.csv`
- `final_event_evaluation.csv`
- `final_event_evaluation_summary.json`

### 관련 코드 위치

- `evaluation/evaluate_predictions.py`

## 16. prediction_log와 final_event 결과가 다름

운영 영향도: 낮음~중간

### 증상

`prediction_log.csv`의 후보와 `final_event.json`의 `final_candidate_sections`가 다릅니다.

### 가능한 원인

- `prediction_log.csv`는 frame-level debug log
- `final_event.json`은 event-level 결과
- VLM 비동기 처리 후 후보가 병합/확장됨
- `candidate_merge.json`에서 VLM strategy가 적용됨

### 확인 방법

frame log:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Select-Object -First 50 frame_idx,candidate_sections,pose_candidate_sections,vlm_candidate_sections,final_candidate_sections,vlm_search_strategy
```

final event:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json" |
  Select-Object Name
```

merge result:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_candidate_merge.json"
```

### 해결 방법

- 최종 판단은 `final_event.json`을 기준으로 합니다.
- 차이가 나는 이유는 `candidate_merge.json`에서 `merge_strategy`, `vlm_candidate_sections`, `overlap_sections`를 확인합니다.

### 관련 로그/파일

- `prediction_log.csv`
- `results/*_candidate_merge.json`
- `results/*_final_event.json`

### 관련 코드 위치

- `prediction_logger.py`
- `pipeline/pipeline.py`
- `utils/vlm_result.py`

## 17. realtime-skip에서 frame 누락이 많음

운영 영향도: 낮음~중간

### 증상

`prediction_log.csv`에서 `skipped_frames`가 크거나 `is_frame_skipped=true`가 자주 보입니다.

### 가능한 원인

- processing FPS가 원본 video FPS보다 낮음
- VLM/model loading 등으로 초반 처리 지연
- CPU/GPU 성능 부족

### 확인 방법

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Where-Object { [int]($_.skipped_frames -as [int]) -gt 0 } |
  Select-Object -First 30 frame_idx,timestamp_sec,skipped_frames,skipped_from_frame,skipped_to_frame,processing_time_ms,fps
```

video summary console log 확인:

```text
processed_frames
skipped_frames
average_processing_fps
```

### 해결 방법

- 정확도 확인 실험은 `--video-mode all-frames`로 실행합니다.
- 실시간성 확인 목적일 때만 `realtime-skip`을 사용합니다.
- `--fps-limit` 사용 여부를 확인합니다.

### 관련 로그/파일

- `prediction_log.csv`
- console video summary

### 관련 코드 위치

- `main.py`
- `input_source.py`

## 18. calibration 이상

운영 영향도: 높음

### 증상

- 사람이 plotter 안에 있는데 outside로 판단
- candidate section이 계속 비어 있음
- section label이 예상과 다름
- warning: invalid calibration 또는 default calibration 사용

### 가능한 원인

- `config/calibration.json` 없음
- JSON parse error
- calibration schema invalid
- plotter/section id 형식 불일치
- section의 `plotter_id`가 실제 plotter id와 연결되지 않음
- 실제 카메라 화면과 calibration 좌표 불일치

### 확인 방법

파일 존재:

```powershell
Test-Path config\calibration.json
```

JSON 확인:

```powershell
Get-Content config\calibration.json | ConvertFrom-Json
```

기본 fallback 확인:

```powershell
Get-Content config\sections.py
```

### 해결 방법

calibration tool 실행:

```powershell
.\venv\Scripts\python.exe tools\calibration_tool.py
```

주의:

- `config/calibration.json`이 없거나 invalid이면 `config/sections.py` 기반 default calibration을 사용합니다.
- default calibration은 실제 카메라 위치와 맞지 않을 수 있습니다.

### 관련 로그/파일

- `config/calibration.json`
- `config/sections.py`
- console warning
- `prediction_log.csv`

### 관련 코드 위치

- `config/calibration_loader.py`
- `logic/plotter_checker.py`
- `logic/section_manager.py`
- `tools/calibration_tool.py`
