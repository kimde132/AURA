# 09. Experiment Guide

이 문서는 AI 성능 실험과 비교 실험을 재현 가능하게 운영하기 위한 기준 문서이다. 실험의 핵심은 "무엇을 바꿨고, 어떤 지표가 어떻게 달라졌는지"를 같은 조건에서 비교하는 것이다.

기준 코드:

- `main.py`
- `pipeline/pipeline.py`
- `config/thresholds.py`
- `detectors/person_detector.py`
- `detectors/pose_estimator.py`
- `tools/vlm.py`
- `monitoring/metrics.py`
- `monitoring/resource_metrics.py`
- `evaluation/evaluate_predictions.py`

## 1. 실험 목적

AI 파이프라인 실험은 단순히 실행 성공 여부를 확인하는 작업이 아니다. 다음 질문에 답하기 위한 반복 가능한 비교 과정이다.

- 처리 FPS가 충분한가?
- frame 처리 latency가 안정적인가?
- YOLO/Pose/VLM 중 어느 단계가 병목인가?
- GPU/VRAM/RAM 사용량이 장시간 운영 가능한 수준인가?
- VLM latency가 event 처리량을 따라갈 수 있는가?
- VLM queue backlog가 쌓이지 않는가?
- candidate section 품질이 유지되는가?
- final-event evaluation recall이 유지되는가?
- error/fallback이 증가하지 않는가?

성능 실험은 runtime metric과 evaluation metric을 함께 봐야 한다. FPS가 좋아도 recall이 낮으면 좋은 설정이 아니고, recall이 높아도 VLM queue가 계속 쌓이면 운영 설정으로는 위험하다.

## 2. 실험 원칙

### 한 번에 하나의 조건만 변경

한 실험에서는 하나의 조건만 바꾼다.

나쁜 예:

```text
MAX_FRAMES 8 -> 4
MAX_NEW_TOKENS 256 -> 128
YOLOX_MODEL_NAME yolox-s -> yolox-m
```

좋은 예:

```text
Experiment A: baseline
Experiment B: MAX_FRAMES만 8 -> 4
Experiment C: MAX_NEW_TOKENS만 256 -> 128
```

여러 조건을 동시에 바꾸면 FPS, latency, recall 변화의 원인을 분리할 수 없다.

### baseline 유지

항상 기준 실험을 먼저 실행한다.

baseline에 기록할 것:

- git commit 또는 작업 시점
- 실행 명령어
- test video
- calibration 파일 상태
- VLM 관련 상수
- threshold 값
- evaluation 결과
- Prometheus metric 구간

### 동일 조건 고정

비교 실험에서는 아래 조건을 고정한다.

- 동일 영상
- 동일 calibration
- 동일 `.env`
- 동일 GPU/PC
- 동일 실행 mode
- 동일 evaluation ground truth
- 동일 Prometheus scrape interval

## 3. Experiment Workflow

```text
Choose baseline
    |
    v
Run main.py with fixed video/mode
    |
    v
logs/runs/{run}/ 생성
    |
    +-- runtime logs
    +-- final_event.json
    +-- vlm_timing_events.csv
    |
    v
Prometheus/Grafana 5m metric 확인
    |
    v
evaluation/evaluate_predictions.py 실행
    |
    v
Record experiment result
    |
    v
Change exactly one condition
    |
    v
Repeat and compare
```

## 4. 기본 실험 실행 흐름

### 1. baseline 실행

```powershell
$env:ENABLE_DEVICE_CONTROL_API="false"
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode all-frames `
  --log-level INFO
```

### 2. latest run 확인

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$run.FullName
```

### 3. final event 확인

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
```

### 4. evaluation 실행

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events (Join-Path $run.FullName "results") `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output (Join-Path $run.FullName "final_event_evaluation.csv") `
  --summary-output (Join-Path $run.FullName "final_event_evaluation_summary.json")
```

### 5. VLM timing 확인

```powershell
Get-Content (Join-Path $run.FullName "vlm_timing_summary.json")
```

### 6. Prometheus/Grafana metric 확인

Prometheus:

```text
http://localhost:9090
```

Grafana:

```text
http://localhost:3000
```

## 5. 추천 실험 순서

실험은 병목과 품질 영향을 큰 단위에서 작은 단위로 좁혀가는 편이 좋다.

1. `all-frames` baseline
2. `realtime-skip` 비교
3. `--fps-limit` 비교
4. YOLO model/size 변경
5. Pose threshold 변경
6. candidate threshold 변경
7. candidate top-k / max candidate 변경
8. VLM `MAX_FRAMES` 변경
9. VLM `MAX_NEW_TOKENS` 변경
10. VLM prompt 변경

각 단계는 이전 단계에서 가장 안정적인 baseline을 기준으로 하나씩 비교한다.

## 6. 실제 수정 위치

실험 전에는 현재 값과 변경 값을 반드시 기록한다.

| 실험 항목 | 코드 위치 | 실제 상수/옵션 |
| --- | --- | --- |
| YOLO model/size | `detectors/person_detector.py` | `YOLOX_MODEL_NAME`, `YOLOX_CHECKPOINT_NAME` |
| YOLO confidence | `config/thresholds.py` | `YOLO_CONFIDENCE_THRESHOLD` |
| Pose visibility | `config/thresholds.py` | `POSE_VISIBILITY_THRESHOLD`, `WRIST_SCORING_VISIBILITY_THRESHOLD`, `SHOULDER_SCORING_VISIBILITY_THRESHOLD` |
| MediaPipe detector confidence | `detectors/pose_estimator.py` | `min_pose_detection_confidence`, `min_pose_presence_confidence`, `min_tracking_confidence` |
| frame score threshold | `config/thresholds.py` | `FRAME_SECTION_SCORE_THRESHOLD` |
| reach trigger threshold | `config/thresholds.py` | `REACH_SECTION_SCORE_THRESHOLD`, `MIN_CONTINUOUS_REACH_SECONDS` |
| final candidate filtering | `config/thresholds.py` | `FINAL_SECTION_SCORE_THRESHOLD`, `MIN_TOTAL_REACH_SECONDS`, `MIN_SECTION_HIT_COUNT` |
| candidate gap/top cap | `config/thresholds.py` | `CANDIDATE_SCORE_GAP_THRESHOLD`, `MAX_CANDIDATE_SECTIONS` |
| legacy top-k constant | `config/thresholds.py` | `CANDIDATE_SECTION_TOP_K` |
| VLM frame count | `tools/vlm.py` | `MAX_FRAMES` |
| VLM output token | `tools/vlm.py` | `MAX_NEW_TOKENS` |
| VLM crop | `tools/vlm.py`, `.env` | `ENABLE_VLM_PLOTTER_CROP`, `VLM_CROP_MARGIN_RATIO` |
| video mode | `main.py` | `--video-mode all-frames`, `--video-mode realtime-skip` |
| FPS limit | `main.py` | `--fps-limit` |
| queue drain | `pipeline/pipeline.py` | `wait_for_pending_vlm_tasks(timeout=300)` |

주의:

- `CANDIDATE_SECTION_TOP_K`는 현재 `config/thresholds.py`에 남아 있지만, `logic/section_score_tracker.py`의 최종 cap은 `MAX_CANDIDATE_SECTIONS`를 사용한다.
- VLM runtime sampling은 `tools/vlm.py`의 `MAX_FRAMES`, `MAX_NEW_TOKENS`를 기준으로 기록한다.

## 7. 핵심 Runtime Metrics

Metric 이름은 실제 `monitoring/metrics.py`, `monitoring/resource_metrics.py` 기준이다.

| 목적 | Metric | 해석 |
| --- | --- | --- |
| 처리 FPS | `processed_frames_total` | `rate()`로 실제 처리 FPS 계산 |
| frame latency | `ai_frame_process_seconds` | 전체 frame 처리 시간 |
| YOLO latency | `yolo_inference_seconds` | YOLO inference 병목 확인 |
| Pose latency | `pose_inference_seconds` | MediaPipe Pose 병목 확인 |
| VLM latency | `vlm_request_seconds` | VLM 분석 시간 |
| VLM backlog | `vlm_queue_size` | VLM queue 적체 여부 |
| 최종 후보 수 | `final_candidate_section_count` | scan 후보가 과도한지 확인 |
| pose 후보 신뢰도 | `final_top_section_score` | session 종료 시 최고 pose candidate 평균 score |
| 후보 점수 gap | `candidate_score_gap` | 후보 판단 명확성 |
| GPU 사용률 | `gpu_util_percent` | GPU 병목 여부 |
| VRAM 사용률 | `gpu_memory_percent` | OOM 위험 |
| RAM 사용률 | `system_ram_percent` | 시스템 메모리 압박 |
| pipeline error | `ai_pipeline_error_total` | 안정성 |
| VLM error | `vlm_error_total` | VLM 실패 증가 |
| final event 생성 | `finalized_event_count` | 최종 event 저장 수 |

## 8. 주요 PromQL

5분 비교 실험에서는 같은 시간 범위를 기준으로 값을 본다.

### FPS

```promql
rate(processed_frames_total[1m])
```

5분 평균:

```promql
avg_over_time(rate(processed_frames_total[1m])[5m:])
```

### frame latency

avg:

```promql
rate(ai_frame_process_seconds_sum[1m]) / rate(ai_frame_process_seconds_count[1m])
```

p95:

```promql
histogram_quantile(0.95, rate(ai_frame_process_seconds_bucket[1m]))
```

### YOLO / Pose / VLM avg latency

YOLO:

```promql
rate(yolo_inference_seconds_sum[1m]) / rate(yolo_inference_seconds_count[1m])
```

Pose:

```promql
rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])
```

VLM:

```promql
rate(vlm_request_seconds_sum[1m]) / rate(vlm_request_seconds_count[1m])
```

### VLM queue

```promql
max_over_time(vlm_queue_size[5m])
```

```promql
max_over_time(pending_vlm_tasks[5m])
```

### resource

GPU:

```promql
avg_over_time(gpu_util_percent[5m])
```

VRAM:

```promql
max_over_time(gpu_memory_percent[5m])
```

RAM:

```promql
max_over_time(system_ram_percent[5m])
```

### error

```promql
increase(ai_pipeline_error_total[5m])
```

```promql
increase(vlm_error_total[5m])
```

### candidate

```promql
max_over_time(final_candidate_section_count[5m])
```

```promql
max_over_time(final_top_section_score[5m])
```

```promql
max_over_time(candidate_score_gap[5m])
```

## 9. Evaluation 기준

Runtime metric은 속도와 안정성을 보여준다. AI 판단 품질은 evaluation 결과로 본다.

기본 평가:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\{run}\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output logs\runs\{run}\final_event_evaluation.csv `
  --summary-output logs\runs\{run}\final_event_evaluation_summary.json
```

중요 지표:

| 지표 | 의미 |
| --- | --- |
| `recall` | 정답 section이 `final_candidate_sections`에 포함된 비율 |
| `candidate_count` | 이벤트별 최종 후보 수 |
| `extra_candidate_count` | 정답이 아닌 추가 후보 수 |
| `strategy_summary` | `vlm_search_strategy`별 count/hit/recall |
| `vlm_fallback_count` | VLM fallback 사용 횟수 |
| `missing_event_count` | ground truth는 있는데 final event가 없는 수 |
| `extra_predicted_event_count` | final event는 있는데 ground truth와 매칭되지 않은 수 |

`frame-log` 평가는 debug용이다.

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\{run}\prediction_log.csv `
  --ground-truth evaluation\ground_truth_template.csv `
  --output logs\runs\{run}\frame_log_debug_evaluation.json
```

최종 실험 성능 비교는 `final-event` evaluation을 기준으로 한다.

## 10. 운영 Metric과 Evaluation Metric 차이

| 구분 | 기준 파일/metric | 목적 |
| --- | --- | --- |
| 운영 metric | Prometheus metrics | 속도, latency, queue, resource, error 확인 |
| VLM timing | `vlm_timing_events.csv`, `vlm_timing_summary.json` | VLM 내부 단계별 병목 확인 |
| evaluation | `*_final_event.json`, `evaluate_predictions.py` | final candidate 품질 확인 |
| frame debug | `prediction_log.csv` | pose/section/frame 상태 원인 분석 |

좋은 실험 결과는 두 조건을 동시에 만족해야 한다.

```text
1. runtime metric 안정
2. final-event evaluation 품질 유지
```

## 11. 실험 결과 해석

### FPS는 좋은데 recall이 낮음

가능한 원인:

- `realtime-skip`으로 중요한 frame 누락
- candidate threshold가 너무 높음
- calibration 불일치
- VLM 후보 보강 실패

확인:

- `final_event_evaluation_summary.json`
- `prediction_debug_summary.json`
- `prediction_log.csv`
- `results/*_candidate_merge.json`

### queue는 안정적인데 VLM latency가 큼

가능한 해석:

- event 수가 적어 backlog는 없지만, event 하나당 VLM 처리 시간이 길다.
- 실시간 운영에서는 이벤트가 몰릴 때 queue가 증가할 수 있다.

확인:

```promql
rate(vlm_request_seconds_sum[1m]) / rate(vlm_request_seconds_count[1m])
```

```promql
max_over_time(vlm_queue_size[5m])
```

추가로 `vlm_timing_events.csv`에서 `generate_seconds`, `video_load_seconds`, crop metadata를 본다.

### candidate_count가 과도함

가능한 원인:

- `MAX_CANDIDATE_SECTIONS`가 큼
- `FINAL_SECTION_SCORE_THRESHOLD`가 낮음
- `CANDIDATE_SCORE_GAP_THRESHOLD`가 너무 큼
- VLM `scan_all_sections` 또는 `expand_candidates`가 자주 발생

확인:

- `average_candidate_count`
- `average_extra_candidate_count`
- `strategy_summary`
- `final_candidate_section_count`

### VLM fallback 증가

가능한 원인:

- VLM response JSON parsing 실패
- model generate timeout 또는 exception
- token truncation
- GPU/VRAM 문제

확인:

- `vlm_fallback_count`
- `vlm_error_total`
- `results/person_primary_*.txt`
- `results/person_primary_*.json`
- `results/*_candidate_merge.json`

### GPU는 여유인데 CPU bottleneck

가능한 원인:

- MediaPipe Pose CPU 처리 부담
- OpenCV display/draw 비용
- video decode 또는 disk IO
- logging 비용

확인:

```promql
avg_over_time(gpu_util_percent[5m])
```

```promql
avg_over_time(system_cpu_percent[5m])
```

```promql
rate(ai_frame_process_seconds_sum[1m]) / rate(ai_frame_process_seconds_count[1m])
```

## 12. 실험 시 주의사항

### realtime-skip 영향

`--video-mode realtime-skip`은 늦은 frame을 건너뛰므로 FPS와 latency는 좋아 보일 수 있다. 대신 pose/candidate 누적에 필요한 frame이 줄어 recall이 낮아질 수 있다.

정확도 비교는 `all-frames`를 먼저 기준으로 삼고, 운영 유사성 비교에서 `realtime-skip`을 별도로 본다.

### calibration 영향

calibration이 바뀌면 plotter enter/exit, section score, overlap fallback, VLM crop이 모두 달라진다.

비교 실험 중에는 `config/calibration.json`을 고정한다.

### VLM async 영향

VLM은 queue 기반으로 비동기 처리된다. 실험 종료 전 queue drain이 끝나야 `*_final_event.json`이 모두 저장된다.

확인:

```powershell
Get-ChildItem logs\runs\{run}\results\*_final_event.json
Get-Content logs\runs\{run}\vlm_timing_summary.json
```

### metrics reset timing

Prometheus counter는 AI 프로세스 재시작 시 새로 시작된다. Prometheus에는 이전 scrape data가 남을 수 있으므로 Grafana 시간 범위를 실험 구간에 맞춘다.

### scrape interval

현재 `monitoring/prometheus.yml`은 `scrape_interval: 5s`이다. 짧은 실험에서는 scrape point가 적어 값이 불안정할 수 있다.

실험 비교는 최소 수 분 단위로 보는 것이 안정적이다.

### VLM queue drain 완료 여부

`main.py` video mode 종료 시 `pipeline.wait_for_pending_vlm_tasks(timeout=300)`로 pending VLM task drain을 기다린다.

강제 종료하거나 timeout이 발생하면 evaluation 결과가 누락될 수 있다.

## 13. 추천 실험 기록 템플릿

```markdown
## Experiment

- 실험명:
- 날짜/시간:
- git 상태/commit:
- 목적:
- 변경 조건:
- baseline 대비 차이:
- 실행 명령어:
- 영상:
- video mode:
- calibration:
- ground truth:

## Runtime Metrics

- FPS:
- frame latency avg:
- frame latency p95:
- YOLO avg:
- Pose avg:
- VLM avg:
- VLM queue max:
- pending VLM tasks max:
- GPU avg:
- VRAM max:
- RAM max:
- AI error increase:
- VLM error increase:

## Evaluation

- total_events:
- recall:
- average_candidate_count:
- average_extra_candidate_count:
- vlm_fallback_count:
- missing_event_count:
- extra_predicted_event_count:
- strategy_summary:

## Artifacts

- run dir:
- final_event_evaluation.csv:
- final_event_evaluation_summary.json:
- vlm_timing_summary.json:
- notes:

## 판단

- 속도:
- 품질:
- 안정성:
- 채택 여부:
- 다음 실험:
```

## 14. 실제 실험 예시

### all-frames vs realtime-skip

목적:

- frame skip이 runtime 성능과 recall에 미치는 영향 확인

baseline:

```powershell
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode all-frames `
  --log-level INFO
```

비교:

```powershell
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode realtime-skip `
  --log-level INFO
```

볼 지표:

- `rate(processed_frames_total[1m])`
- `ai_frame_process_seconds`
- `recall`
- `missing_event_count`
- `average_candidate_count`

### VLM MAX_FRAMES 변경

수정 위치:

```text
tools/vlm.py
MAX_FRAMES = 8
```

목적:

- VLM 입력 frame 수가 latency와 판단 품질에 미치는 영향 확인

볼 지표:

- `vlm_request_seconds`
- `vlm_queue_size`
- `gpu_memory_percent`
- `recall`
- `vlm_fallback_count`
- `strategy_summary`
- `vlm_timing_summary.json`

### VLM MAX_NEW_TOKENS 변경

수정 위치:

```text
tools/vlm.py
MAX_NEW_TOKENS = 256
```

목적:

- 출력 token 제한이 VLM 응답 안정성과 latency에 미치는 영향 확인

볼 지표:

- `vlm_request_seconds`
- `vlm_error_total`
- `vlm_fallback_count`
- `results/person_primary_*.txt`
- `vlm_timing_events.csv`의 `max_token_truncated_suspected`

### candidate threshold 변경

수정 위치:

```text
config/thresholds.py
FRAME_SECTION_SCORE_THRESHOLD
FINAL_SECTION_SCORE_THRESHOLD
MIN_TOTAL_REACH_SECONDS
MIN_SECTION_HIT_COUNT
```

목적:

- pose 기반 후보가 너무 비거나 너무 넓어지는 문제 조정

볼 지표:

- `pose_candidate_section_count`
- `final_candidate_section_count`
- `final_top_section_score`
- `candidate_score_gap`
- `average_candidate_count`
- `average_extra_candidate_count`
- `recall`

### candidate top cap 변경

수정 위치:

```text
config/thresholds.py
MAX_CANDIDATE_SECTIONS
```

목적:

- 후보 recall과 scan 후보 수 사이의 균형 확인

볼 지표:

- `final_candidate_section_count`
- `average_candidate_count`
- `average_extra_candidate_count`
- `recall`

주의:

```text
CANDIDATE_SECTION_TOP_K는 현재 legacy 호환 성격의 상수이며,
최종 cap은 SectionScoreTracker.finish()에서 MAX_CANDIDATE_SECTIONS를 사용한다.
```

### FPS limit 변경

실행 예:

```powershell
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode all-frames `
  --fps-limit 10 `
  --log-level INFO
```

목적:

- 입력 처리 속도 제한이 runtime 안정성과 candidate 품질에 미치는 영향 확인

볼 지표:

- `rate(processed_frames_total[1m])`
- `ai_frame_process_seconds`
- `pose_candidate_section_count`
- `recall`
- `missing_event_count`

## 15. 최종 판단 기준

실험 결과는 단일 지표로 결정하지 않는다.

채택 가능한 설정:

- FPS가 목표 수준에 가깝다.
- frame latency p95가 과도하게 튀지 않는다.
- VLM queue가 계속 증가하지 않는다.
- GPU/VRAM/RAM 사용량이 장시간 운영 가능한 수준이다.
- `ai_pipeline_error_total`, `vlm_error_total` 증가가 없다.
- final-event recall이 baseline과 같거나 개선된다.
- candidate count가 운영 가능한 범위다.
- VLM fallback이 과도하게 증가하지 않는다.

기각해야 하는 설정:

- FPS는 좋아졌지만 recall이 크게 떨어진다.
- recall은 유지되지만 candidate가 너무 넓어진다.
- queue가 계속 증가한다.
- VRAM 사용률이 한계에 가깝다.
- final_event 누락이 증가한다.
- error/fallback이 증가한다.

## 16. 제출 전 권장 실험 세트

최종 제출 전 최소 권장 세트:

1. `01_baseline.mp4` all-frames
2. `01_baseline.mp4` realtime-skip
3. occlusion 영상 all-frames
4. fast motion 영상 all-frames
5. 최종 설정으로 full evaluation
6. Prometheus/Grafana 5분 안정성 확인
7. `vlm_timing_summary.json` 확인
8. `final_event_evaluation_summary.json` 확인

제출용 수치는 다음을 함께 남긴다.

- 실행 명령어
- run directory
- final-event evaluation summary
- VLM timing summary
- 주요 PromQL 값
- 변경한 실험 조건

