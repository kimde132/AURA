# 07. Evaluation Guide

이 문서는 AI 파이프라인의 평가 방식과 실험 흐름을 설명한다. 실행법 자체보다 `evaluation/evaluate_predictions.py`가 어떤 기준으로 결과를 읽고, 어떤 이유로 `final_event` 중심 평가를 사용하는지에 초점을 둔다.

관련 코드 위치:

- `evaluation/evaluate_predictions.py`
- `evaluation/ground_truth_events.csv`
- `evaluation/ground_truth_template.csv`
- `pipeline/pipeline.py`
- `utils/vlm_task.py`
- `utils/vlm_result.py`
- `prediction_logger.py`

## 1. 평가 설계 개요

이 프로젝트의 평가는 두 층으로 나뉜다.

| 구분 | 입력 | 목적 | 운영 기준 여부 |
| --- | --- | --- | --- |
| event-level evaluation | `results/*_final_event.json` | 최종 이벤트 단위 후보 섹션 평가 | 예 |
| frame-level debug evaluation | `prediction_log.csv` | 프레임 단위 후보/Top-1 디버깅 | 아니오 |

운영 결과는 프레임 하나의 판단이 아니라, 사람이 plotter에 진입하고 물건을 집거나 채운 뒤 퇴장한 하나의 이벤트 단위로 확정된다.

따라서 최종 평가는 `prediction_log.csv`가 아니라 `*_final_event.json`의 `final_candidate_sections`를 기준으로 한다.

### 왜 final_event 기준인가

`pipeline/pipeline.py`는 이벤트가 끝난 뒤 다음 정보를 합쳐 최종 결과를 만든다.

- pose 기반 후보: `pose_candidate_sections`
- VLM 기반 후보: `vlm_candidate_sections`
- overlap/neighbor merge 결과
- 최종 스캔 대상: `final_candidate_sections`
- VLM action: `vlm_result.action`
- VLM merge 전략: `vlm_search_strategy`

실제 Device Control API로 전달되는 스캔 후보도 `final_candidate_sections` 기반이다. 그래서 운영 품질은 event-level 결과로 판단해야 한다.

### 왜 Top-1이 아니라 candidate 방식인가

AI 파트의 목표는 한 섹션을 단정하는 것이 아니라, 실제 변화가 있었을 가능성이 높은 섹션 후보를 빠뜨리지 않는 것이다.

`evaluate_predictions.py`의 hit 판정은 다음과 같다.

```text
true_sections ⊆ final_candidate_sections 이면 hit
```

즉 정답 섹션이 최종 후보 목록 안에 모두 포함되면 성공이다. 이 설계는 scan/search 후보를 줄이면서도 recall을 우선하기 위한 방식이다.

## 2. Evaluation Pipeline

```text
test_videos/*.mp4
        |
        v
python main.py --source video ...
        |
        v
logs/runs/{run}/
        |
        +-- prediction_log.csv                 [frame debug]
        +-- recordings/*.mp4                   [VLM input]
        +-- results/*_candidate_merge.json     [merge debug]
        +-- results/*_final_event.json         [evaluation target]
        +-- vlm_timing_events.csv              [VLM timing]
        |
        v
python evaluation/evaluate_predictions.py --events logs/runs/{run}/results ...
        |
        +-- evaluation/final_event_evaluation.csv
        +-- evaluation/final_event_evaluation_summary.json
```

## 3. 전체 평가 흐름

1. 대표 영상 또는 실험 영상을 `main.py`로 실행한다.
2. `logs/runs/{run}/` 디렉토리가 생성된다.
3. 이벤트별 녹화와 VLM 분석이 끝나면 `results/*_final_event.json`이 생성된다.
4. `evaluation/evaluate_predictions.py`를 `final-event` 모드로 실행한다.
5. per-event CSV와 summary JSON을 확인한다.

영상 실행 후 바로 평가할 때는 VLM async task가 끝나 `*_final_event.json`이 저장되었는지 먼저 확인한다.

## 4. Final-Event Evaluation

기본 모드는 `final-event`이다.

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\2026-05-19_01-10-24_01_baseline\results `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output evaluation\final_event_evaluation.csv `
  --summary-output evaluation\final_event_evaluation_summary.json
```

`--events`에는 단일 `*_final_event.json` 파일 또는 `*_final_event.json` 파일을 포함한 디렉토리를 지정할 수 있다. 디렉토리를 지정하면 하위에서 `*_final_event.json`을 재귀적으로 찾는다.

### 평가 대상 필드

`evaluate_final_event()`는 최종 후보를 아래 필드에서 읽는다.

```text
final_candidate_sections
```

함께 기록되는 분석 필드는 다음과 같다.

- `pose_candidate_sections`
- `vlm_candidate_sections`
- `vlm_search_strategy`
- `vlm_occlusion_level`
- `vlm_confidence`
- `vlm_fallback_used`
- `vlm_result.action`

### Hit 판정

정답이 있는 경우:

```text
true_sections가 final_candidate_sections에 모두 포함되면 hit = true
```

정답이 비어 있는 경우:

```text
final_candidate_sections가 비어 있으면 hit = true
```

여러 정답 섹션이 있는 이벤트는 모든 정답 섹션이 후보에 포함되어야 hit가 된다.

## 5. Frame-Log Debug Evaluation

`frame-log` 모드는 `prediction_log.csv`를 사용한다. 이 모드는 운영 평가가 아니라 디버깅용이다.

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\2026-05-19_01-10-24_01_baseline\prediction_log.csv `
  --ground-truth evaluation\ground_truth_template.csv `
  --output evaluation\frame_log_debug_evaluation.json
```

이 모드는 ground truth의 시간 구간(`start_sec`, `end_sec`) 안에 있는 frame-level 예측을 모아 다음을 계산한다.

- `candidate_hit_rate`
- `top1_accuracy`
- `false_positive_count`
- `false_negative_count`
- `fallback_match_rate`

`prediction_log.csv`는 프레임별 상태 추적용이다. VLM merge 이후의 최종 후보가 아니므로 최종 운영 성능 판단에는 사용하지 않는다.

## 6. Ground Truth 구조

### Event-Level Ground Truth

기본 파일은 `evaluation/ground_truth_events.csv`이다.

현재 event-level ground truth 예시:

```csv
video_name,event_index,start_time,end_time,true_sections,true_action,notes
01_baseline.mp4,1,00:18,00:24,S-1,pickup,00:20
01_baseline.mp4,2,00:33,00:41,S-2,restock,00:37
```

주요 컬럼:

| 컬럼 | 설명 |
| --- | --- |
| `video_name` | `final_event.json`의 `video_name`과 매칭 |
| `source_video_path` | 있으면 `source_video_path` 기준 매칭에 사용 |
| `event_id` | 있으면 가장 우선되는 매칭 키 |
| `event_index` | 같은 영상 내 n번째 이벤트 매칭 |
| `start_time`, `end_time` | 시간 범위 매칭 fallback에 사용 |
| `true_sections` | 정답 섹션 목록 |
| `true_action` | `vlm_result.action`과 비교 |
| `notes` | 사람이 보는 메모, 평가 로직에는 직접 사용되지 않음 |

`true_sections`는 다음 형식을 처리할 수 있다.

```text
S-1
S-1,S-2
["S-1", "S-2"]
```

`true_action`은 문자열 그대로 비교된다. 비어 있거나 `NONE`, `None`, `null` 계열이면 action 평가는 제외된다.

### Frame-Level Ground Truth

`frame-log` 모드는 legacy interval 형식도 지원한다.

```csv
scenario,video_path,start_sec,end_sec,event_type,expected_section,expected_candidate_sections,expected_fallback,note
debug,sample.mp4,0.0,2.0,APPROACH_CONFIRMED,S-1,["S-1"],false,sample
```

주요 컬럼:

- `start_sec`
- `end_sec`
- `expected_section`
- `expected_candidate_sections`
- `expected_fallback`

## 7. Event Matching 구조

`match_events_to_ground_truth()`는 ground truth row와 final event를 다음 순서로 매칭한다.

```text
1. event_id
2. video_name + event_index
3. source_video_path + event_index
4. start_time/end_time 범위
5. video_name 단독 unique match
6. source_video_path 단독 unique match
7. legacy row_order fallback
8. missing_event 생성
```

이미 사용된 final event는 다시 매칭하지 않는다. 이 방식은 한 영상에 여러 이벤트가 있을 때 중복 매칭을 막기 위한 것이다.

### event_index를 쓰는 이유

같은 영상에서 여러 번 물건을 집거나 채우면 `video_name`만으로는 어떤 final event가 어떤 정답 row에 대응되는지 알 수 없다.

`event_index`는 같은 영상 안에서 이벤트 순서를 고정해 중복 매칭과 순서 혼동을 줄인다.

## 8. Evaluation Output

### final_event_evaluation.csv

event-level per-row 결과 파일이다.

주요 컬럼:

- `event_id`
- `video_name`
- `source_video_path`
- `gt_event_index`
- `final_event_index`
- `match_method`
- `extra_predicted_event`
- `true_sections`
- `final_candidate_sections`
- `hit`
- `candidate_count`
- `extra_candidate_count`
- `pose_candidate_sections`
- `vlm_candidate_sections`
- `vlm_search_strategy`
- `vlm_occlusion_level`
- `vlm_confidence`
- `vlm_fallback_used`
- `true_action`
- `predicted_action`
- `action_evaluated`
- `action_hit`
- `missing_event`
- `label_mismatch_warning`
- `source_path`

### final_event_evaluation_summary.json

전체 요약 결과이다.

주요 필드:

- `total_events`
- `hit_count`
- `recall`
- `average_candidate_count`
- `average_extra_candidate_count`
- `vlm_fallback_count`
- `matched_event_count`
- `missing_event_count`
- `extra_predicted_event_count`
- `unmatched_final_event_count`
- `label_mismatch_warning_count`
- `strategy_summary`

`strategy_summary`는 `vlm_search_strategy`별 count, hit_count, recall을 제공한다.

### frame_log_debug_evaluation.json

`frame-log` 모드 출력이다.

주요 필드:

- `mode`
- `note`
- `metrics`
- `counts`
- `intervals`

`note`에는 이 결과가 final candidate-section evaluation이 아니라 frame-level debug data라는 설명이 포함된다.

## 9. 주요 지표 해석

| 지표 | 의미 |
| --- | --- |
| `recall` | ground truth 이벤트 중 `true_sections`가 최종 후보에 포함된 비율 |
| `candidate_count` | 이벤트별 최종 후보 섹션 수 |
| `extra_candidate_count` | 정답이 아닌 추가 후보 수 |
| `hit` | 해당 이벤트의 정답 섹션이 후보에 포함되었는지 |
| `vlm_fallback_count` | VLM 분석 실패/파싱 실패 등으로 fallback이 사용된 수 |
| `strategy_summary` | VLM merge 전략별 recall |
| `missing_event_count` | ground truth는 있는데 final event가 없는 수 |
| `extra_predicted_event_count` | final event는 있는데 ground truth row가 없는 수 |

이 평가는 precision보다 recall을 우선한다. 후보 섹션 수가 너무 커지면 `average_candidate_count`와 `average_extra_candidate_count`로 확인한다.

## 10. VLM 영향 평가

Final-event 평가 CSV에는 pose 후보, VLM 후보, 최종 후보가 함께 기록된다.

```text
pose_candidate_sections
vlm_candidate_sections
final_candidate_sections
vlm_search_strategy
vlm_fallback_used
```

확인 관점:

- pose 후보에는 없지만 VLM 후보 또는 merge 후 후보에 정답이 들어왔는가
- `vlm_fallback_used=true`인 이벤트에서 pose 후보만으로 hit가 유지되는가
- `scan_overlap_area`, `expand_candidates`, `scan_all_sections` 전략에서 후보 수가 과도하게 늘지 않는가
- occlusion 상황에서 VLM이 후보 보강에 기여했는가

VLM merge 상세 원인은 `results/*_candidate_merge.json`에서 확인한다.

## 11. 실험 Workflow 예시

### baseline 영상

```powershell
$env:ENABLE_DEVICE_CONTROL_API="false"
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode all-frames `
  --log-level INFO
```

평가:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\{run}\results `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output evaluation\final_event_evaluation.csv `
  --summary-output evaluation\final_event_evaluation_summary.json
```

### all-frames와 realtime-skip 비교

all-frames:

```powershell
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode all-frames `
  --log-level INFO
```

realtime-skip:

```powershell
.\venv\Scripts\python.exe main.py `
  --source video `
  --video-path test_videos\01_baseline.mp4 `
  --video-mode realtime-skip `
  --log-level INFO
```

비교할 파일:

- `results/*_final_event.json`
- `results/*_candidate_merge.json`
- `prediction_debug_summary.json`
- `vlm_timing_events.csv`
- `final_event_evaluation_summary.json`

### VLM timing 확인

```powershell
Get-Content logs\runs\{run}\vlm_timing_events.csv
Get-Content logs\runs\{run}\vlm_timing_summary.json
```

### candidate merge 확인

```powershell
Get-ChildItem logs\runs\{run}\results\*_candidate_merge.json
Get-ChildItem logs\runs\{run}\results\*_final_event.json
```

## 12. 최신 Run 자동 평가

가장 최근 run을 찾아 평가한다.

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events (Join-Path $run.FullName "results") `
  --ground-truth evaluation\ground_truth_events.csv `
  --output evaluation\final_event_evaluation.csv `
  --summary-output evaluation\final_event_evaluation_summary.json
```

결과 확인:

```powershell
Get-Content evaluation\final_event_evaluation_summary.json
Get-Content evaluation\final_event_evaluation.csv
```

## 13. 실험 시 주의사항

### realtime-skip 영향

`--video-mode realtime-skip`은 처리 지연이 발생하면 프레임을 건너뛴다. 이벤트 타이밍, pose 누락, candidate 누적량이 달라질 수 있다.

정확한 재현 실험은 먼저 `all-frames`로 수행하고, 운영 유사 조건 비교가 필요할 때 `realtime-skip`을 별도로 실행한다.

### calibration 영향

calibration이 틀리면 plotter 진입/퇴장, section score, VLM crop, overlap fallback이 모두 영향을 받는다.

평가 결과가 갑자기 나빠졌다면 먼저 `config/calibration.json`과 `prediction_log.csv`의 plotter/section 관련 필드를 함께 본다.

### VLM async 처리

VLM 분석은 queue로 처리된다. `main.py`는 영상 종료 시 `wait_for_pending_vlm_tasks(timeout=300)`로 대기하지만, 강제 종료하거나 timeout이 발생하면 `*_final_event.json`이 누락될 수 있다.

### final_event 생성 전 종료

`prediction_log.csv`만 있고 `results/*_final_event.json`이 없다면 final-event 평가는 정상적으로 수행될 수 없다. 이 경우 먼저 VLM pending, recorder cleanup, approach confirmation 여부를 확인한다.

## 14. 디버깅 흐름

### 평가 결과가 이상할 때

1. `evaluation/final_event_evaluation_summary.json`에서 `missing_event_count`, `extra_predicted_event_count`, `label_mismatch_warning_count`를 확인한다.
2. `evaluation/final_event_evaluation.csv`에서 `match_method`와 `hit=false` row를 확인한다.
3. 해당 row의 `source_path`로 `*_final_event.json`을 연다.
4. 같은 event의 `*_candidate_merge.json`을 확인한다.
5. 필요하면 `prediction_log.csv`에서 해당 시간대 frame-level 후보를 확인한다.

### final_event가 비어 있거나 없음

확인할 파일:

```powershell
Get-ChildItem logs\runs\{run}\results\*_final_event.json
Get-ChildItem logs\runs\{run}\recordings\*.mp4
Get-Content logs\runs\{run}\prediction_debug_summary.json
```

가능한 원인:

- `approach_confirmed`가 되지 않아 VLM이 호출되지 않음
- VLM queue drain 전에 종료됨
- recorder가 저장할 이벤트 구간을 만들지 못함
- 모델 로드 또는 VLM 분석 실패

### candidate mismatch

확인 순서:

```powershell
Get-Content logs\runs\{run}\results\*_candidate_merge.json
Get-Content logs\runs\{run}\results\*_final_event.json
Get-Content logs\runs\{run}\prediction_log.csv
```

볼 필드:

- `pose_candidate_sections`
- `vlm_candidate_sections`
- `final_candidate_sections`
- `vlm_search_strategy`
- `vlm_fallback_used`
- `overlap_sections`

### event_index mismatch

`final_event_evaluation.csv`에서 다음 필드를 본다.

- `gt_event_index`
- `final_event_index`
- `match_method`
- `event_id`
- `video_name`

같은 영상에서 이벤트 수가 다르면 `missing_event` 또는 `extra_predicted_event`가 발생한다.

## 15. 운영 평가 vs 디버그 평가

| 용도 | 기준 파일 | 사용 시점 |
| --- | --- | --- |
| 운영 기준 평가 | `results/*_final_event.json` | 제출/성능 비교/최종 실험 |
| 내부 분석 | `results/*_candidate_merge.json` | VLM merge 또는 fallback 원인 분석 |
| frame-level debug | `prediction_log.csv` | pose/section score/candidate 누적 문제 분석 |
| VLM 성능 분석 | `vlm_timing_events.csv`, `vlm_timing_summary.json` | VLM 병목, crop 효과, token truncation 확인 |

제출 전 성능 수치는 final-event evaluation summary를 기준으로 정리한다. frame-log 결과는 원인을 좁히는 보조 자료로만 사용한다.

## 16. 자주 쓰는 평가 명령어

도움말:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py --help
```

final-event 기본 평가:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\{run}\results `
  --ground-truth evaluation\ground_truth_events.csv
```

final-event 출력 경로 지정:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\{run}\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output evaluation\final_event_evaluation.csv `
  --summary-output evaluation\final_event_evaluation_summary.json
```

frame-log debug 평가:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\{run}\prediction_log.csv `
  --ground-truth evaluation\ground_truth_template.csv `
  --output evaluation\frame_log_debug_evaluation.json
```

pytest:

```powershell
.\venv\Scripts\python.exe -m pytest evaluation
```

## 17. 평가 결과를 읽는 기준

권장 확인 순서:

1. `recall`
2. `missing_event_count`
3. `extra_predicted_event_count`
4. `average_candidate_count`
5. `average_extra_candidate_count`
6. `vlm_fallback_count`
7. `strategy_summary`
8. `label_mismatch_warning_count`

해석 예시:

- `recall`이 낮고 `missing_event_count`가 높으면 이벤트 생성 자체를 먼저 본다.
- `recall`이 낮고 `missing_event_count`가 0이면 candidate 계산 또는 VLM merge를 본다.
- `average_candidate_count`가 높으면 후보가 과하게 넓어진 것이다.
- `vlm_fallback_count`가 높으면 VLM response parsing, timeout, model/crop 상태를 본다.
- `label_mismatch_warning_count`가 높으면 ground truth 섹션 라벨 체계와 calibration/fallback section 라벨이 섞였는지 확인한다.

## 18. 왜 이렇게 평가하는가

이 시스템은 재고 변화가 있었을 가능성이 높은 선반 구역을 Device Control API에 넘기는 것이 핵심이다. 단일 frame에서 가장 높은 section 하나를 맞추는 모델이 아니라, 이벤트 전체에서 충분히 신뢰할 수 있는 scan 후보를 만드는 파이프라인이다.

그래서 평가도 다음 원칙을 따른다.

- 이벤트 단위 결과를 본다.
- 최종 운영 필드인 `final_candidate_sections`를 본다.
- 정답 섹션을 후보에서 빠뜨리지 않는 recall을 우선한다.
- 후보가 너무 넓어지는 문제는 `candidate_count`와 `extra_candidate_count`로 별도 관리한다.
- VLM은 pose 단독 한계를 보완하는 구성 요소이므로 `pose_candidate_sections`, `vlm_candidate_sections`, `final_candidate_sections`를 함께 비교한다.
