# AI 모니터링 Prometheus/Grafana 연결 확인 절차

> 이 문서는 초기/legacy monitoring 정리 문서입니다.
> 최신 운영 기준은 [docs/08_monitoring_guide.md](08_monitoring_guide.md)를 우선 참고하세요.

이 문서는 현재 1차 구현된 AI monitoring metric 기준으로 Prometheus와 Grafana 연결을 확인하는 절차를 정리한다.

## 1. 사전 확인

현재 AI 앱은 실행 시 Prometheus metrics endpoint를 연다.

```text
http://localhost:9101/metrics
```

Prometheus 설정 파일 위치:

```text
action_recognition/monitoring/prometheus.yml
```

Prometheus scrape target:

```yaml
targets: ["localhost:9101"]
```

현재 1차 구현 metric:

```text
ai_fps
ai_frame_process_seconds
yolo_inference_seconds
pose_inference_seconds
person_detected_total
person_not_detected_total
candidate_section_count
top_section_score
candidate_score_gap
vlm_request_seconds
vlm_success_total
vlm_error_total
vlm_queue_size
ai_pipeline_error_total
```

## 2. AI 앱 실행

Git Bash 또는 PowerShell에서 `ai` 폴더 기준으로 실행한다.

```bash
cd ai
```

가상환경 활성화:

```bash
venv\Scripts\activate
```

AI 앱 실행:

```bash
python main.py
```

정상 실행되면 AI 앱 내부에서 metrics 서버가 1회 시작된다.

```text
http://localhost:9101/metrics
```

주의:

```text
- metrics 서버는 main.py 시작 시 한 번만 실행된다.
- 프레임 루프 안에서 metrics 서버를 다시 실행하지 않는다.
- AI 앱이 종료되면 /metrics endpoint도 닫힌다.
```

## 3. /metrics 확인

AI 앱이 실행 중인 상태에서 새 터미널을 열고 확인한다.

```bash
curl http://localhost:9101/metrics
```

또는 브라우저에서 접속한다.

```text
http://localhost:9101/metrics
```

확인할 내용:

```text
ai_fps
ai_frame_process_seconds_bucket
yolo_inference_seconds_bucket
pose_inference_seconds_bucket
person_detected_total
person_not_detected_total
ai_pipeline_error_total
```

VLM은 실제 VLM 분석 작업이 큐에 들어가고 worker에서 처리될 때 값이 갱신된다.

```text
vlm_request_seconds
vlm_success_total
vlm_error_total
vlm_queue_size
```

## 4. Prometheus 실행

Prometheus 실행 파일이 PATH에 잡혀 있는 경우, `ai` 폴더 기준으로 실행한다.

```bash
prometheus --config.file=monitoring/prometheus.yml
```

PATH에 잡혀 있지 않다면 `prometheus.exe` 전체 경로를 사용한다.

예:

```bash
/c/tools/prometheus/prometheus.exe --config.file=monitoring/prometheus.yml
```

Prometheus 접속:

```text
http://localhost:9090
```

주의:

```text
- 현재 설정은 Prometheus를 로컬 바이너리로 직접 실행하는 기준이다.
- Docker로 Prometheus를 실행하는 경우 target이 localhost:9101이 아니라 host.docker.internal:9101이 될 수 있다.
- 현재 1차 구현 기준에서는 Docker 실행을 기본으로 보지 않는다.
```

## 5. Prometheus Targets UP 확인

Prometheus UI 접속 후 다음 메뉴로 이동한다.

```text
Status > Target health
```

또는 브라우저에서 직접 접속한다.

```text
http://localhost:9090/targets
```

확인할 target:

```text
job: local-ai-app
endpoint: http://localhost:9101/metrics
state: UP
```

`DOWN`인 경우 확인할 것:

```text
1. AI 앱이 실행 중인가?
2. http://localhost:9101/metrics 에 직접 접속되는가?
3. action_recognition/monitoring/prometheus.yml target이 localhost:9101인가?
4. Prometheus를 ai 폴더 기준으로 실행했는가?
5. 9101 포트를 다른 프로세스가 사용 중이지 않은가?
```

## 6. Prometheus에서 metric 검색

Prometheus UI의 query 입력창에서 다음 metric을 검색한다.

```promql
ai_fps
```

```promql
person_detected_total
```

```promql
yolo_inference_seconds_count
```

```promql
pose_inference_seconds_count
```

값이 나오면 Prometheus scrape가 정상 동작하는 것이다.

## 7. Grafana datasource 연결

Grafana를 실행한 뒤 접속한다.

```text
http://localhost:3000
```

Grafana에서 datasource를 추가한다.

```text
Connections > Data sources > Add data source
```

설정:

```text
Type: Prometheus
URL: http://localhost:9090
```

저장 및 테스트:

```text
Save & test
```

정상이라면 Prometheus datasource 연결 성공 메시지가 표시된다.

## 8. 기본 PromQL 목록

현재 FPS:

```promql
ai_fps
```

1분 평균 FPS:

```promql
avg_over_time(ai_fps[1m])
```

프레임 처리 평균 시간:

```promql
rate(ai_frame_process_seconds_sum[1m]) / rate(ai_frame_process_seconds_count[1m])
```

프레임 처리 p95 시간:

```promql
histogram_quantile(0.95, rate(ai_frame_process_seconds_bucket[1m]))
```

YOLO 평균 추론 시간:

```promql
rate(yolo_inference_seconds_sum[1m]) / rate(yolo_inference_seconds_count[1m])
```

YOLO p95 추론 시간:

```promql
histogram_quantile(0.95, rate(yolo_inference_seconds_bucket[1m]))
```

Pose 평균 추론 시간:

```promql
rate(pose_inference_seconds_sum[1m]) / rate(pose_inference_seconds_count[1m])
```

Pose p95 추론 시간:

```promql
histogram_quantile(0.95, rate(pose_inference_seconds_bucket[1m]))
```

사람 감지 누적 수:

```promql
person_detected_total
```

사람 미감지 누적 수:

```promql
person_not_detected_total
```

최근 1분 사람 감지 frame 비율:

```promql
rate(person_detected_total[1m]) / (rate(person_detected_total[1m]) + rate(person_not_detected_total[1m]))
```

후보 섹션 개수:

```promql
candidate_section_count
```

최고 후보 섹션 점수:

```promql
top_section_score
```

후보 섹션 점수 gap:

```promql
candidate_score_gap
```

VLM 평균 분석 시간:

```promql
rate(vlm_request_seconds_sum[1m]) / rate(vlm_request_seconds_count[1m])
```

VLM p95 분석 시간:

```promql
histogram_quantile(0.95, rate(vlm_request_seconds_bucket[1m]))
```

VLM 성공 수:

```promql
vlm_success_total
```

VLM 실패 수:

```promql
vlm_error_total
```

VLM 큐 크기:

```promql
vlm_queue_size
```

AI pipeline error 수:

```promql
ai_pipeline_error_total
```

최근 5분 AI pipeline error 증가량:

```promql
increase(ai_pipeline_error_total[5m])
```

## 9. 연결 확인 체크리스트

```text
[ ] AI 앱이 정상 실행되는가?
[ ] http://localhost:9101/metrics 접속이 되는가?
[ ] /metrics에서 ai_fps가 보이는가?
[ ] Prometheus가 monitoring/prometheus.yml로 실행되는가?
[ ] http://localhost:9090/targets 에서 local-ai-app이 UP인가?
[ ] Prometheus query에서 ai_fps 값이 나오는가?
[ ] Grafana datasource URL이 http://localhost:9090 인가?
[ ] Grafana Save & test가 성공하는가?
[ ] Grafana panel에서 기본 PromQL 값이 표시되는가?
```

