# 08. Monitoring Guide

이 문서는 AI runtime monitoring 구조와 Prometheus/Grafana 운영 흐름을 설명한다. 실행 명령어 모음이 아니라, 실제 코드 기준으로 어떤 metric이 어디서 생성되고 어떻게 관찰되는지 정리한 운영 문서이다.

기준 코드:

- `main.py`
- `monitoring/metrics.py`
- `monitoring/resource_metrics.py`
- `monitoring/prometheus.yml`
- `pipeline/pipeline.py`
- `utils/vlm_task.py`

## 1. Monitoring 구조 개요

AI 프로세스는 실행 시 Prometheus metrics endpoint를 연다. Prometheus는 이 endpoint를 주기적으로 scrape하고, Grafana는 Prometheus datasource를 통해 시각화한다.

```text
AI Runtime
  main.py
    |
    +-- monitoring.metrics.start_metrics_server(port=9101)
    +-- monitoring.resource_metrics.start_resource_metrics_collector()
    |
    v
http://localhost:9101/metrics
    |
    | scrape every 5s
    v
Prometheus
  monitoring/prometheus.yml
  http://localhost:9090
    |
    v
Grafana
  Prometheus datasource
  http://localhost:3000
```

Monitoring에서 보는 값은 runtime 상태를 빠르게 관찰하기 위한 것이다. 최종 AI 성능 평가는 `results/*_final_event.json`과 `evaluation/evaluate_predictions.py` 기준으로 수행한다.

## 2. Metrics Endpoint

endpoint:

```text
http://localhost:9101/metrics
```

`main.py`는 시작 시 다음 흐름으로 metrics server와 resource collector를 실행한다.

```text
main.py
  -> start_metrics_server(port=9101)
  -> start_resource_metrics_collector(interval_seconds=2)
  -> AIPipeline()
  -> frame loop
```

`monitoring/metrics.py`의 `start_metrics_server()`는 내부 flag와 lock을 사용해 같은 프로세스에서 metrics server가 중복 시작되지 않도록 한다.

### lifecycle

- AI 프로세스가 살아 있는 동안 `/metrics`가 열린다.
- AI 프로세스가 종료되면 `/metrics`도 닫힌다.
- Prometheus가 실행 중이어도 AI 프로세스가 꺼져 있으면 target은 `DOWN`이 된다.

## 3. Prometheus 설정

설정 파일:

```text
monitoring/prometheus.yml
```

현재 구조:

```yaml
global:
  scrape_interval: 5s

scrape_configs:
  - job_name: "local-ai-app"
    static_configs:
      - targets: ["localhost:9101"]
```

의미:

- `scrape_interval: 5s`: 5초마다 metric 수집
- `job_name: local-ai-app`: AI 프로세스 scrape job 이름
- `targets: ["localhost:9101"]`: 로컬 AI metrics endpoint

## 4. Prometheus 실행

PowerShell 기준:

```powershell
.\tools\prometheus\prometheus.exe --config.file=monitoring\prometheus.yml
```

Prometheus UI:

```text
http://localhost:9090
```

Prometheus binary는 `tools/prometheus/` 아래에 있다.

```text
tools/prometheus/prometheus.exe
tools/prometheus/promtool.exe
```

## 5. Target UP 확인

Prometheus 실행 후 target 상태를 확인한다.

```text
http://localhost:9090/targets
```

확인할 target:

```text
job: local-ai-app
endpoint: http://localhost:9101/metrics
state: UP
```

`DOWN`이면 아래 순서로 확인한다.

1. AI 프로세스가 실행 중인가?
2. `http://localhost:9101/metrics`에 직접 접속되는가?
3. `monitoring/prometheus.yml` target이 `localhost:9101`인가?
4. Prometheus를 `action_recognition` 기준 경로에서 실행했는가?
5. 9101 포트를 다른 프로세스가 사용 중인가?
6. Docker 환경이면 `localhost`가 컨테이너 내부를 가리키고 있지 않은가?

포트 사용 확인:

```powershell
netstat -ano | Select-String ":9101"
```

## 6. Runtime Metrics

이 섹션의 metric 이름은 실제 `monitoring/metrics.py`와 `monitoring/resource_metrics.py` 기준이다.

### FPS / frame 처리

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `processed_frames_total` | Counter | `AIPipeline.process_frame()`이 성공적으로 처리한 frame 수 | 실제 처리 FPS 계산 |
| `ai_frame_process_seconds` | Histogram | frame 전체 처리 latency | FPS 저하 원인 확인 |

PromQL:

```promql
rate(processed_frames_total[1m])
```

```promql
rate(ai_frame_process_seconds_sum[1m]) / rate(ai_frame_process_seconds_count[1m])
```

```promql
histogram_quantile(0.95, rate(ai_frame_process_seconds_bucket[1m]))
```

### YOLO inference

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `yolo_inference_seconds` | Histogram | YOLO person detection inference latency | 사람 탐지 병목 확인 |
| `yolo_inference_total` | Counter | 실제 YOLO inference 실행 수 | YOLO 실행 FPS 계산 |
| `yolo_idle_inference_total` | Counter | plotter에 사람이 없는 idle 상태 YOLO 실행 수 | idle 모드 비용 확인 |
| `yolo_active_inference_total` | Counter | 사람이 plotter에 있는 active 상태 YOLO 실행 수 | active 모드 비용 확인 |
| `yolo_idle_mode` | Gauge | 현재 YOLO idle mode 여부 | target FPS 전환 확인 |
| `yolo_active_mode` | Gauge | 현재 YOLO active mode 여부 | target FPS 전환 확인 |
| `target_yolo_fps` | Gauge | 현재 목표 YOLO FPS | adaptive inference 상태 확인 |

PromQL:

```promql
rate(yolo_inference_total[1m])
```

```promql
rate(yolo_inference_seconds_sum[1m]) / rate(yolo_inference_seconds_count[1m])
```

```promql
histogram_quantile(0.95, rate(yolo_inference_seconds_bucket[1m]))
```

### Pose inference

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `pose_inference_seconds` | Histogram | MediaPipe Pose inference latency | pose 병목 확인 |
| `pose_inference_total` | Counter | 실제 Pose inference 실행 수 | pose 실행 FPS 계산 |
| `pose_active_inference_total` | Counter | pose active 상태에서 실행된 inference 수 | pose 활성 구간 확인 |
| `pose_active` | Gauge | Pose inference 활성 여부 | plotter 상태에 따른 pose on/off 확인 |
| `target_pose_fps` | Gauge | 현재 목표 Pose FPS | pose target FPS 확인 |

PromQL:

```promql
rate(pose_inference_total[1m])
```

```promql
rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])
```

```promql
histogram_quantile(0.95, rate(pose_inference_seconds_bucket[1m]))
```

### Person / plotter 상태

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `person_detected_total` | Counter | 사람 detection이 있었던 frame 수 | detection 흐름 확인 |
| `person_not_detected_total` | Counter | 사람 detection이 없었던 frame 수 | detection 누락/idle 구간 확인 |
| `plotter_person_present` | Gauge | 사람이 plotter 안에 있다고 판단되는지 여부 | enter/exit 상태 확인 |

PromQL:

```promql
rate(person_detected_total[1m])
```

```promql
rate(person_detected_total[1m]) / (rate(person_detected_total[1m]) + rate(person_not_detected_total[1m]))
```

### Candidate section metrics

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `candidate_section_count` | Gauge | 현재 또는 마지막 session candidate section 수 | 후보가 비거나 과도할 때 |
| `candidate_raw_count` | Gauge | duration/hit/score filtering 전 pose 후보 수 | filtering 전 후보 확인 |
| `candidate_filtered_count` | Gauge | filtering 후 pose 후보 수 | threshold 영향 확인 |
| `pose_candidate_section_count` | Gauge | VLM merge 전 MediaPipe pose 후보 수 | pose 단독 후보 확인 |
| `vlm_candidate_section_count` | Gauge | VLM이 반환한 후보 수 | VLM 후보 기여 확인 |
| `final_candidate_section_count` | Gauge | MediaPipe/VLM merge 후 최종 후보 수 | Device Control scan 후보 규모 확인 |
| `overlap_candidate_section_count` | Gauge | overlap 기반 후보 수 | `scan_overlap_area` 분석 |
| `overlap_area_strategy_used` | Gauge | 최근 merge에서 `scan_overlap_area` 사용 여부 | occlusion/overlap fallback 확인 |
| `overlap_area_fallback_used` | Gauge | overlap section이 없어 fallback 사용 여부 | overlap 후보 실패 확인 |
| `current_top_section_frame_score` | Gauge | 현재 frame/update의 최고 section score | frame-level score 확인 |
| `final_top_section_score` | Gauge | session 종료 시 최고 pose candidate 평균 score | 최종 pose 후보 신뢰도 확인 |
| `candidate_score_gap` | Gauge | 상위 후보 간 score gap | 후보 판단 명확성 확인 |
| `candidate_score_gap_cut_applied` | Gauge | score gap cut 적용 여부 | 후보 cut 동작 확인 |

PromQL:

```promql
final_candidate_section_count
```

```promql
max_over_time(final_candidate_section_count[5m])
```

```promql
max_over_time(final_top_section_score[5m])
```

```promql
max_over_time(candidate_score_gap[5m])
```

### VLM metrics

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `vlm_request_seconds` | Histogram | VLM 분석 latency | VLM 병목 확인 |
| `vlm_success_total` | Counter | 성공한 VLM 분석 수 | VLM 정상 처리량 확인 |
| `vlm_error_total` | Counter | 실패한 VLM 분석 수 | VLM 오류 증가 확인 |
| `vlm_queue_size` | Gauge | 현재 VLM queue 크기 | VLM backlog 확인 |
| `pending_vlm_tasks` | Gauge | queued 또는 in-progress VLM task 수 | 종료 전 drain 상태 확인 |
| `pending_event_count` | Gauge | VLM finalization 대기 event 수 | final_event 누락 원인 확인 |
| `finalized_event_count` | Counter | 저장 완료된 final event 수 | 최종 event 생성량 확인 |

PromQL:

```promql
rate(vlm_request_seconds_sum[1m]) / rate(vlm_request_seconds_count[1m])
```

```promql
histogram_quantile(0.95, rate(vlm_request_seconds_bucket[1m]))
```

```promql
max_over_time(vlm_queue_size[5m])
```

```promql
increase(vlm_error_total[5m])
```

```promql
increase(finalized_event_count[5m])
```

### Error metrics

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `ai_pipeline_error_total` | Counter | AI pipeline 처리 중 발생한 error 수 | 운영 안정성 확인 |

PromQL:

```promql
increase(ai_pipeline_error_total[5m])
```

### Resource usage metrics

`monitoring/resource_metrics.py`가 별도 daemon thread로 CPU/RAM/GPU metric을 수집한다. 기본 수집 간격은 `main.py`에서 `2`초로 설정한다.

| Metric | Type | 의미 | 언제 보는가 |
| --- | --- | --- | --- |
| `system_cpu_percent` | Gauge | 시스템 전체 CPU 사용률 | CPU 병목 확인 |
| `system_ram_percent` | Gauge | 시스템 전체 RAM 사용률 | 메모리 압박 확인 |
| `system_ram_used_mb` | Gauge | 시스템 전체 사용 RAM MB | 장시간 실행 메모리 확인 |
| `process_cpu_percent` | Gauge | AI process CPU 사용률 | AI process CPU 병목 확인 |
| `process_ram_used_mb` | Gauge | AI process RSS memory MB | AI process 메모리 증가 확인 |
| `gpu_util_percent` | Gauge | NVIDIA GPU utilization | GPU 병목 확인 |
| `gpu_memory_used_mb` | Gauge | GPU memory used MB | VRAM 사용량 확인 |
| `gpu_memory_total_mb` | Gauge | GPU memory total MB | VRAM 기준값 확인 |
| `gpu_memory_percent` | Gauge | GPU memory 사용률 | OOM 위험 확인 |
| `gpu_temperature_celsius` | Gauge | GPU 온도 | 장시간 운영 안정성 확인 |

GPU metric은 `pynvml` 초기화에 실패하면 비활성화된다. 이 경우 CPU/RAM metric은 계속 수집된다.

PromQL:

```promql
avg_over_time(system_cpu_percent[5m])
```

```promql
max_over_time(system_ram_percent[5m])
```

```promql
avg_over_time(gpu_util_percent[5m])
```

```promql
max_over_time(gpu_memory_percent[5m])
```

```promql
max_over_time(process_ram_used_mb[5m])
```

## 7. 주요 PromQL 빠른 참조

| 목적 | PromQL |
| --- | --- |
| 처리 FPS | `rate(processed_frames_total[1m])` |
| frame latency avg | `rate(ai_frame_process_seconds_sum[1m]) / rate(ai_frame_process_seconds_count[1m])` |
| frame latency p95 | `histogram_quantile(0.95, rate(ai_frame_process_seconds_bucket[1m]))` |
| YOLO avg | `rate(yolo_inference_seconds_sum[1m]) / rate(yolo_inference_seconds_count[1m])` |
| Pose avg | `rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])` |
| VLM avg | `rate(vlm_request_seconds_sum[1m]) / rate(vlm_request_seconds_count[1m])` |
| VLM queue max | `max_over_time(vlm_queue_size[5m])` |
| AI error 증가 | `increase(ai_pipeline_error_total[5m])` |
| VLM error 증가 | `increase(vlm_error_total[5m])` |
| GPU 평균 사용률 | `avg_over_time(gpu_util_percent[5m])` |
| VRAM 최대 사용률 | `max_over_time(gpu_memory_percent[5m])` |
| RAM 최대 사용률 | `max_over_time(system_ram_percent[5m])` |
| 최종 후보 수 | `final_candidate_section_count` |
| 최종 event 생성 수 | `increase(finalized_event_count[5m])` |

## 8. Grafana Datasource 연결

Grafana 접속:

```text
http://localhost:3000
```

Datasource 추가:

```text
Connections > Data sources > Add data source
```

설정:

```text
Type: Prometheus
URL: http://localhost:9090
```

저장:

```text
Save & test
```

정상 연결되면 Grafana에서 Prometheus query를 panel에 사용할 수 있다.

## 9. 실제 운영 확인 흐름

1. AI 실행

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

2. metrics endpoint 직접 확인

```powershell
Invoke-WebRequest http://localhost:9101/metrics | Select-Object -ExpandProperty Content
```

3. Prometheus 실행

```powershell
.\tools\prometheus\prometheus.exe --config.file=monitoring\prometheus.yml
```

4. Target 확인

```text
http://localhost:9090/targets
```

5. PromQL 확인

```promql
rate(processed_frames_total[1m])
```

6. Grafana panel 확인

```text
http://localhost:3000
```

## 10. Monitoring 기반 디버깅 흐름

### FPS 저하

먼저 frame latency와 stage별 inference latency를 분리해서 본다.

```promql
rate(processed_frames_total[1m])
```

```promql
rate(ai_frame_process_seconds_sum[1m]) / rate(ai_frame_process_seconds_count[1m])
```

```promql
rate(yolo_inference_seconds_sum[1m]) / rate(yolo_inference_seconds_count[1m])
```

```promql
rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])
```

해석:

- frame latency만 높고 YOLO/Pose가 낮으면 draw, logging, video IO, VLM queue interaction을 본다.
- YOLO latency가 높으면 GPU 상태와 YOLO target FPS를 본다.
- Pose latency가 높으면 pose active 구간과 CPU 사용률을 본다.

### VLM queue 증가

```promql
vlm_queue_size
```

```promql
pending_vlm_tasks
```

```promql
rate(vlm_request_seconds_sum[1m]) / rate(vlm_request_seconds_count[1m])
```

해석:

- queue가 계속 증가하면 VLM 처리 속도가 event 생성 속도를 따라가지 못하는 상태다.
- `pending_event_count`도 같이 높으면 `final_event.json` 저장이 VLM 완료를 기다리고 있을 가능성이 있다.
- `vlm_timing_events.csv`와 `vlm_timing_summary.json`로 어느 단계가 느린지 추가 확인한다.

### VLM 병목

```promql
histogram_quantile(0.95, rate(vlm_request_seconds_bucket[5m]))
```

```promql
avg_over_time(gpu_util_percent[5m])
```

```promql
max_over_time(gpu_memory_percent[5m])
```

해석:

- GPU/VRAM 사용률이 높고 VLM latency가 높으면 VLM generate 또는 model memory 병목 가능성이 크다.
- GPU 사용률은 낮은데 VLM latency가 높으면 video load, processor, CPU-side preprocessing, disk IO를 함께 본다.

### error 증가

```promql
increase(ai_pipeline_error_total[5m])
```

```promql
increase(vlm_error_total[5m])
```

해석:

- `ai_pipeline_error_total`이 증가하면 frame loop나 pipeline 처리 예외를 로그에서 확인한다.
- `vlm_error_total`이 증가하면 Hugging Face model load, VLM parsing, timeout, GPU memory 문제를 확인한다.

### pose inference 이상

```promql
pose_active
```

```promql
rate(pose_inference_total[1m])
```

```promql
rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])
```

해석:

- 사람이 plotter에 있는데 `pose_active=0`이면 plotter enter 판단 또는 detection 상태를 본다.
- `pose_active=1`인데 inference total이 증가하지 않으면 pose target FPS 또는 frame skip 상태를 확인한다.
- pose latency가 튀면 CPU/RAM 사용률과 OpenCV display 환경도 함께 확인한다.

### candidate section 이상

```promql
candidate_section_count
```

```promql
pose_candidate_section_count
```

```promql
vlm_candidate_section_count
```

```promql
final_candidate_section_count
```

해석:

- pose 후보는 있는데 final 후보가 과도하면 VLM strategy와 merge를 확인한다.
- pose 후보가 계속 0이면 calibration, wrist visibility, section score threshold를 확인한다.
- final 후보가 너무 많으면 `scan_all_sections`, `expand_candidates`, `overlap_area_fallback_used`를 확인한다.

## 11. 운영 Metric vs Debug Log

| 구분 | 사용 대상 | 장점 | 한계 |
| --- | --- | --- | --- |
| Prometheus metric | runtime 상태, latency, queue, resource 관찰 | 실시간/시계열 확인 가능 | event 세부 원인까지는 부족 |
| `prediction_log.csv` | frame-level debug | pose/section/frame 상태 확인 가능 | 최종 evaluation 기준 아님 |
| `results/*_candidate_merge.json` | VLM/merge debug | 후보 병합 원인 확인 가능 | 실시간 시계열 관찰에는 부적합 |
| `results/*_final_event.json` | 운영/evaluation 결과 | 최종 scan 후보 확인 | latency/resource 원인 분석에는 부족 |
| `vlm_timing_events.csv` | VLM 단계별 timing | VLM 병목 상세 분석 | Prometheus처럼 실시간 dashboard는 아님 |

운영 중 빠른 상태 판단은 Prometheus/Grafana를 먼저 보고, 원인 분석은 `logs/runs/{run}/` 산출물로 내려간다.

## 12. 운영 시 주의사항

### metrics port 충돌

`main.py`는 `9101` 포트에서 metrics server를 시작한다. 이미 다른 프로세스가 사용 중이면 metrics server 시작에 실패할 수 있다.

```powershell
netstat -ano | Select-String ":9101"
```

### Prometheus data directory

Prometheus runtime data는 아래에 생성될 수 있다.

```text
tools/prometheus/data/
```

이 디렉토리는 runtime 산출물이므로 git에 포함하지 않는 것이 맞다.

### Docker 환경 차이

로컬 실행 기준 target은 `localhost:9101`이다.

Prometheus를 Docker container에서 실행하면 `localhost`는 container 자신을 의미할 수 있다. 이 경우 host AI process를 보려면 환경에 따라 `host.docker.internal:9101` 같은 target 조정이 필요할 수 있다.

현재 AI 문서는 로컬 Windows PowerShell 실행 기준을 우선한다.

### metrics server lifecycle

- metrics server는 AI 프로세스 내부에서 시작된다.
- AI 프로세스를 재시작하면 metric counter도 새 프로세스 기준으로 다시 시작된다.
- Prometheus에는 이전 scrape data가 남아 있을 수 있으므로 실험 구간을 해석할 때 시간 범위를 정확히 맞춘다.

## 13. Git 관리

gitignore 대상 권장:

```gitignore
tools/prometheus/data/
```

대용량 binary:

```text
tools/prometheus/prometheus.exe
tools/prometheus/promtool.exe
```

두 파일은 Prometheus 실행 binary이다. repo에 이미 tracking되어 있다면 제외 정책을 정한 뒤 `git rm --cached`가 필요할 수 있다. 단, 제출/인수인계 정책에 따라 binary를 포함해야 할 수도 있으므로 실제 tracking 제외는 별도 확인 후 진행한다.

관련 runtime 산출물:

```text
logs/
outputs/
recordings/
results/
```

이 파일들은 monitoring 결과 분석에 참고할 수 있지만, 운영 실행 산출물이므로 일반적으로 git tracking 대상이 아니다.

## 14. 빠른 체크리스트

```text
[ ] AI process 실행 중
[ ] http://localhost:9101/metrics 접속 가능
[ ] Prometheus 실행 중
[ ] http://localhost:9090/targets 에서 local-ai-app UP
[ ] rate(processed_frames_total[1m]) 값 확인
[ ] yolo_inference_seconds / pose_inference_seconds 값 확인
[ ] vlm_queue_size / pending_vlm_tasks 값 확인
[ ] ai_pipeline_error_total 증가 여부 확인
[ ] Grafana datasource가 http://localhost:9090 을 가리킴
[ ] Prometheus data directory가 git에 잡히지 않음
```

