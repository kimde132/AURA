# Logging and Outputs

이 문서는 `action_recognition` 실행 시 생성되는 runtime 산출물과 로그 구조를 설명합니다.

핵심 기준:

- 운영/evaluation 기준 파일: `results/*_final_event.json`
- frame-level 디버그 파일: `prediction_log.csv`
- VLM/merge 디버그 파일: `results/*_candidate_merge.json`, `results/person_primary_*.txt`, `results/person_primary_*.json`
- VLM 성능 분석 파일: `vlm_timing_events.csv`, `vlm_timing_summary.json`

## 1. logs/runs 구조

`main.py` 실행 시 `run_config.create_run_dir()`가 run directory를 생성합니다.

run directory naming:

```text
logs/runs/{YYYY-MM-DD_HH-MM-SS}_{label}/
```

label 규칙:

- `--source camera`: `camera`
- `--source video --video-path test_videos\01_baseline.mp4`: `01_baseline`
- 같은 이름이 이미 있으면 `_1`, `_2` suffix를 붙임

### 전체 구조

```text
logs/
  runs/
    2026-05-19_01-10-24_01_baseline/
      run_config.json                         [운영 참고]
      prediction_log.csv                      [디버그]
      prediction_debug_summary.json           [디버그]
      vlm_timing_events.csv                   [성능/디버그]
      vlm_timing_summary.json                 [성능/디버그]

      recordings/
        person_primary_011048.mp4             [VLM 입력]

      results/
        person_primary_011048.txt             [VLM raw/debug]
        person_primary_011048.json            [VLM normalized/debug]
        person_primary_011048_candidate_merge.json
                                                [merge debug]
        event_1779120656061_301c0914_final_event.json
                                                [운영/evaluation 기준]
```

## 2. run_config.json

표시: `[운영 참고]`

생성 위치:

```text
logs/runs/{run}/run_config.json
```

생성 코드:

- `run_config.write_run_config()`

역할:

- 실행 당시 입력, FPS, 모델명, threshold, API 설정 snapshot
- 같은 run을 해석하거나 재현할 때 기준 정보로 사용

주요 섹션:

- `run`
- `input`
- `fps`
- `yolo`
- `mediapipe_pose`
- `plotter_and_session`
- `candidate_section`
- `vlm`
- `settings`

이 파일을 언제 보는가?

- 특정 run이 어떤 영상/카메라로 실행됐는지 확인할 때
- threshold가 어떤 값으로 기록됐는지 확인할 때
- FPS 제한, recorder FPS, source FPS를 확인할 때

## 3. prediction_log.csv

표시: `[디버그]`

생성 위치:

```text
logs/runs/{run}/prediction_log.csv
```

생성 코드:

- `prediction_logger.PredictionLogger`
- `main.py` frame loop에서 매 frame 기록

### 목적

`prediction_log.csv`는 frame-level debug log입니다.

프레임마다 다음 상태를 확인할 수 있습니다.

- person detection 여부
- pose detection 여부
- YOLO/Pose inference 실행 여부
- pose tracking reuse 여부
- section score
- frame-level candidate section 상태
- VLM 호출 여부
- processing time / FPS
- skipped frame 정보

### 주요 컬럼

입력/시간:

- `frame_idx`
- `timestamp_sec`
- `wall_elapsed_sec`
- `video_mode`

감지/추론:

- `person_detected`
- `pose_detected`
- `yolo_inference_executed`
- `pose_inference_executed`
- `pose_tracking_reused`

FPS/latency:

- `target_yolo_fps`
- `target_pose_fps`
- `actual_display_fps`
- `actual_processing_fps`
- `yolo_inference_ms`
- `pose_inference_ms`
- `pose_draw_ms`
- `section_scoring_ms`
- `prediction_logging_ms`
- `total_frame_process_ms`
- `processing_time_ms`
- `fps`

pose/keypoint debug:

- `left_wrist_visibility`
- `right_wrist_visibility`
- `left_elbow_visibility`
- `right_elbow_visibility`
- `left_shoulder_visibility`
- `right_shoulder_visibility`
- `left_wrist_missing`
- `right_wrist_missing`
- `left_elbow_missing`
- `right_elbow_missing`
- `left_wrist_memory_reused`
- `right_wrist_memory_reused`
- `pose_missing_reason`

candidate/VLM:

- `section_score`
- `score_below_threshold`
- `candidate_sections`
- `pose_candidate_sections`
- `vlm_candidate_sections`
- `final_candidate_sections`
- `vlm_search_strategy`
- `vlm_occlusion_level`
- `vlm_confidence`
- `vlm_fallback_used`
- `overlap_sections`
- `overlap_area_fallback_used`
- `top_section`
- `section_scores`
- `fallback_used`
- `vlm_called`

skip:

- `skipped_frames`
- `is_frame_skipped`
- `skipped_from_frame`
- `skipped_to_frame`

### 이 파일을 언제 보는가?

- frame별 감지 흐름이 이상할 때
- pose가 왜 빠지는지 확인할 때
- section score가 threshold를 넘지 못하는 이유를 볼 때
- FPS/latency 병목을 볼 때
- `realtime-skip`에서 frame skip 여부를 볼 때

### final evaluation 기준이 아닌 이유

`prediction_log.csv`는 frame 단위 상태 기록입니다.

하지만 실제 최종 후보는 다음 과정을 거쳐 event 단위로 확정됩니다.

```text
frame-level section score
  -> session-level pose_candidate_sections
  -> VLM task
  -> candidate merge
  -> final_candidate_sections
  -> final_event.json
```

VLM은 비동기 task로 처리되므로 frame log 시점에는 최종 결과가 아직 확정되지 않았을 수 있습니다.

따라서 최종 성능 평가는 `results/*_final_event.json` 기준입니다.

## 4. prediction_debug_summary.json

표시: `[디버그]`

생성 위치:

```text
logs/runs/{run}/prediction_debug_summary.json
```

생성 코드:

- `PredictionLogger.close()`
- `settings.DEBUG`가 true일 때 summary 저장

### 저장되는 요약 정보

frame count:

- `total_frames`
- `pose_enabled_frames`
- `pose_detected_frames`
- `pose_missing_frames`
- `pose_tracking_reused_frames`

landmark missing count:

- `left_wrist_missing_count`
- `right_wrist_missing_count`
- `left_elbow_missing_count`
- `right_elbow_missing_count`

visibility summary:

- `wrist_visibility.avg/min/max`
- `elbow_visibility.avg/min/max`

candidate/score summary:

- `section_score_zero_count`
- `section_score_below_threshold_count`
- `candidate_empty_event_count`
- `candidate_missing_frame_count`
- `wrist_memory_reuse_count`

pose missing reason:

- `pose_missing_reasons`

### 이 파일을 언제 보는가?

- 전체 run에서 pose가 얼마나 자주 감지됐는지 빠르게 볼 때
- wrist/elbow visibility가 낮았는지 볼 때
- candidate가 비어 있는 event가 있었는지 볼 때
- frame log 전체를 열기 전에 요약 상태를 볼 때

## 5. recordings/*.mp4

표시: `[VLM 입력]`

생성 위치:

```text
logs/runs/{run}/recordings/person_primary_{HHMMSS}.mp4
```

생성 코드:

- `utils/video_recorder.py`
- `pipeline.AIPipeline.process_frame()`

### 언제 저장되는가?

`ENTER` 이벤트가 발생하면 recorder가 시작됩니다.

`EXIT` 시점에:

- `approach_confirmed=True`: `recorder.save()`로 mp4 저장
- `approach_confirmed=False`: `recorder.cleanup()`으로 정리하고 저장하지 않음

즉, 접근이 확정된 session만 VLM 분석용 clip으로 저장됩니다.

### 역할

- VLM의 입력 영상
- event-level 분석 단위
- raw frame log와 final event 사이를 연결하는 증거 자료

### 이 파일을 언제 보는가?

- VLM 판단이 이상할 때 실제 clip을 확인할 때
- `final_candidate_sections`가 예상과 다를 때 event 구간을 확인할 때
- occlusion이 있었는지 눈으로 확인할 때

## 6. results/person_primary_*.txt

표시: `[VLM raw/debug]`

생성 위치:

```text
logs/runs/{run}/results/person_primary_{HHMMSS}.txt
```

생성 코드:

- `utils.vlm_task._analyze_and_merge()`

역할:

- VLM raw response 원문 저장
- `<answer>...</answer>` 포함 여부 확인
- JSON parse 실패 원인 확인

이 파일을 언제 보는가?

- VLM이 이상한 형식으로 답했을 때
- `vlm_fallback_used=True`가 발생했을 때
- VLM prompt 출력 형식을 검증할 때

## 7. results/person_primary_*.json

표시: `[VLM normalized/debug]`

생성 위치:

```text
logs/runs/{run}/results/person_primary_{HHMMSS}.json
```

생성 코드:

- `utils.vlm_task._analyze_and_merge()`
- `tools.vlm.extract_json_from_output()`
- `utils.vlm_result.normalize_vlm_result()`

역할:

- VLM raw response에서 추출/정규화한 결과 저장

주요 필드:

- `action`
- `candidate_sections`
- `occlusion_level`
- `search_strategy`
- `confidence`
- `reason`

이 파일을 언제 보는가?

- VLM 결과가 normalization 후 어떻게 바뀌었는지 확인할 때
- action이 `None`으로 바뀌면서 candidate가 비었는지 확인할 때
- `search_strategy`가 무엇으로 정규화됐는지 볼 때

## 8. results/*_candidate_merge.json

표시: `[merge debug]`

생성 위치:

```text
logs/runs/{run}/results/person_primary_{HHMMSS}_candidate_merge.json
```

생성 코드:

- `utils.vlm_task._save_merge_result()`
- `utils.vlm_result.merge_candidate_sections()`

### 역할

VLM 분석 결과와 pose 후보가 어떻게 병합됐는지 확인하는 디버그 산출물입니다.

`final_event.json`보다 VLM/merge 내부 정보를 더 많이 포함합니다.

주요 필드:

- `pose_candidate_sections`
- `vlm_candidate_sections`
- `overlap_sections`
- `final_candidate_sections`
- `vlm_result`
- `merge_strategy`
- `overlap_area_fallback_used`
- `vlm_used_for_final_candidates`
- `vlm_fallback_used`
- `vlm_crop`
- `vlm_timing`
- `fallback_reason`

### 이 파일을 언제 보는가?

- `final_candidate_sections`가 왜 확장됐는지 확인할 때
- VLM 후보가 pose 후보에 추가됐는지 확인할 때
- `scan_overlap_area`, `scan_all_sections` 같은 strategy 동작을 확인할 때
- overlap fallback 여부를 확인할 때

## 9. results/*_final_event.json

표시: `[운영/evaluation 기준]`

생성 위치:

```text
logs/runs/{run}/results/event_{timestamp}_{id}_final_event.json
```

생성 코드:

- `pipeline.AIPipeline._save_final_event_result()`

### 역할

최종 이벤트(final event) 결과입니다.

운영 판단, evaluation, Device Control `/scan-queue` 전송 기준이 됩니다.

주요 필드:

- `event_id`
- `event_index`
- `event_type`
- `plotter_id`
- `previous_state`
- `exit_reason`
- `exit_duration`
- `approach_confirmed`
- `approach_section`
- `video_name`
- `source_video_path`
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

### final_candidate_sections 의미

`final_candidate_sections`는 최종 scan/search 후보 섹션 목록입니다.

결정 흐름:

```text
pose_candidate_sections
  + vlm_candidate_sections
  + overlap_sections / neighbor sections / all_sections
  -> final_candidate_sections
```

### Device Control API와의 관계

`final_candidate_sections`가 존재하면 pipeline은 다음 API를 queue합니다.

```text
/scan-queue
```

전송 시 `section_codes=final_candidate_sections`, `plotter_id=event_info.plotter_id`를 사용합니다.

중복 전송 방지를 위해 `scan_queue_sent_event_ids`가 사용됩니다.

### 이 파일을 언제 보는가?

- 운영 결과를 확인할 때
- evaluation 입력으로 사용할 때
- Device Control에 어떤 section이 전달됐는지 확인할 때
- 최종 후보가 pose/VLM 중 무엇의 영향을 받았는지 확인할 때

## 10. vlm_timing_events.csv

표시: `[성능/디버그]`

생성 위치:

```text
logs/runs/{run}/vlm_timing_events.csv
```

생성 코드:

- `utils.vlm_timing.record_vlm_timing()`
- `utils.vlm_task._analyze_and_merge()`
- `tools.vlm.analyze_video()`

### 목적

VLM event별 처리 시간을 기록합니다.

VLM은 전체 pipeline에서 무거운 단계이므로, 어떤 단계가 느린지 분리해서 확인하기 위한 로그입니다.

### 주요 컬럼

event metadata:

- `event_id`
- `event_index`
- `video_name`
- `video_path`

sampling/generation:

- `sampled_frame_count`
- `max_frames`
- `max_new_tokens`
- `raw_response_char_length`
- `generated_token_count`
- `answer_closed`
- `max_token_truncated_suspected`
- `processor_includes_device_move`

crop metadata:

- `crop_used`
- `crop_area_ratio`
- `crop_width`
- `crop_height`
- `original_width`
- `original_height`

timing:

- `video_load_seconds`
- `frame_sample_seconds`
- `crop_seconds`
- `process_vision_info_seconds`
- `processor_seconds`
- `generate_seconds`
- `decode_seconds`
- `total_analyze_video_seconds`

### 이 파일을 언제 보는가?

- VLM이 느릴 때
- crop이 실제 사용됐는지 확인할 때
- sampled frame 수가 기대와 맞는지 확인할 때
- token truncation 의심 여부를 확인할 때

## 11. vlm_timing_summary.json

표시: `[성능/디버그]`

생성 위치:

```text
logs/runs/{run}/vlm_timing_summary.json
```

생성 코드:

- `utils.vlm_timing._write_summary()`
- `utils.vlm_timing.summarize_vlm_timing()`

### 의미

`vlm_timing_events.csv`의 aggregate summary입니다.

주요 필드:

- `count`
- `avg_sampled_frame_count`
- `avg_crop_area_ratio`
- `avg_raw_response_char_length`
- `max_token_truncation_count`
- `timings`

`timings`에는 각 단계별 통계가 들어갑니다.

```json
{
  "avg": 1.23,
  "min": 0.98,
  "max": 1.56
}
```

### 이 파일을 언제 보는가?

- run 전체의 VLM 평균 처리 시간을 볼 때
- 가장 느린 단계가 무엇인지 빠르게 확인할 때
- event별 CSV를 열기 전에 전체 경향을 볼 때

## 12. 운영용 로그 vs 디버그 로그 구분

### 운영 기준 파일

운영/evaluation에서 가장 중요한 파일:

```text
results/*_final_event.json
```

운영 참고 파일:

```text
run_config.json
recordings/*.mp4
```

운영 판단 핵심 필드:

- `event_id`
- `event_index`
- `plotter_id`
- `final_candidate_sections`
- `vlm_search_strategy`
- `vlm_fallback_used`
- `overlap_area_fallback_used`

### 디버깅 시 확인 파일

```text
prediction_log.csv
prediction_debug_summary.json
results/person_primary_*.txt
results/person_primary_*.json
results/*_candidate_merge.json
vlm_timing_events.csv
vlm_timing_summary.json
```

### 평가 기준 파일

기본 evaluation 기준:

```text
results/*_final_event.json
```

frame debug evaluation 기준:

```text
prediction_log.csv
```

주의:

`prediction_log.csv`는 최종 평가 기준이 아니라 frame-level 디버그 기준입니다.

## 13. Evaluation output 파일

`evaluation/evaluate_predictions.py` 실행 시 생성되는 파일입니다.

### final_event_evaluation.csv

표시: `[evaluation output]`

생성 예:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --events logs\runs\{run}\results `
  --ground-truth evaluation\ground_truth_events.csv `
  --output logs\runs\{run}\final_event_evaluation.csv `
  --summary-output logs\runs\{run}\final_event_evaluation_summary.json
```

역할:

- event별 평가 결과 CSV
- true section과 `final_candidate_sections` 비교
- match method, hit 여부, candidate count 확인

### final_event_evaluation_summary.json

표시: `[evaluation output]`

역할:

- final-event 평가 요약
- recall, candidate count, strategy-level summary 확인

### frame_log_debug_evaluation.json

표시: `[debug evaluation output]`

생성 예:

```powershell
.\venv\Scripts\python.exe evaluation\evaluate_predictions.py `
  --mode frame-log `
  --pred logs\runs\{run}\prediction_log.csv `
  --ground-truth evaluation\ground_truth_baseline.csv `
  --output logs\runs\{run}\frame_log_debug_evaluation.json
```

역할:

- `prediction_log.csv` frame-level debug 평가 결과
- 최종 성능 판단보다는 내부 흐름 점검용

## 14. runtime 산출물 git 관리

runtime 산출물은 git에 포함하지 않는 것이 원칙입니다.

대표 제외 대상:

```text
logs/
recordings/
results/
outputs/
test_videos/
weights/*.pth
weights/*.pt
weights/*.task
tools/prometheus/data/
```

현재 `.gitignore`는 runtime 로그, 영상, 결과 파일, 모델 weight, Prometheus runtime data를 제외하도록 관리합니다.

확인 명령어:

```powershell
git status --short
git status --short --ignored
```

ignore 규칙 확인:

```powershell
git check-ignore -v logs\runs\{run}\prediction_log.csv
git check-ignore -v logs\runs\{run}\results\event_xxx_final_event.json
```

주의:

- `.gitignore`는 이미 tracking된 파일을 자동 제거하지 않습니다.
- 이미 tracking된 대용량 바이너리는 `git rm --cached`가 필요할 수 있습니다.
- `git rm --cached`는 팀 합의 후 실행합니다.

예:

```powershell
git rm --cached tools\prometheus\prometheus.exe
git rm --cached tools\prometheus\promtool.exe
```

## 15. 실제 디버깅 흐름 예시

### final_event가 이상할 때

1. 최종 이벤트 확인:

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
```

2. final event 내용 확인:

```powershell
$event = Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json" | Select-Object -First 1
Get-Content $event.FullName
```

3. 병합 과정 확인:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_candidate_merge.json"
```

확인할 필드:

- `pose_candidate_sections`
- `vlm_candidate_sections`
- `overlap_sections`
- `final_candidate_sections`
- `merge_strategy`
- `vlm_fallback_used`
- `overlap_area_fallback_used`

### VLM fallback이 발생했을 때

1. final event에서 fallback 여부 확인:

```powershell
Select-String -Path (Join-Path $run.FullName "results\*_final_event.json") -Pattern "vlm_fallback"
```

2. raw VLM response 확인:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "person_primary_*.txt"
```

3. normalized VLM result 확인:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "person_primary_*.json"
```

4. merge debug 확인:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_candidate_merge.json"
```

확인할 필드:

- `fallback_reason`
- `vlm_result.reason`
- `vlm_fallback_used`
- `final_candidate_sections`

### timing이 느릴 때

1. summary 확인:

```powershell
Get-Content (Join-Path $run.FullName "vlm_timing_summary.json")
```

2. event별 timing 확인:

```powershell
Import-Csv (Join-Path $run.FullName "vlm_timing_events.csv") |
  Select-Object event_id,total_analyze_video_seconds,video_load_seconds,frame_sample_seconds,crop_seconds,processor_seconds,generate_seconds,decode_seconds
```

3. generate 단계가 느린 event 찾기:

```powershell
Import-Csv (Join-Path $run.FullName "vlm_timing_events.csv") |
  Sort-Object {[double]$_.generate_seconds} -Descending |
  Select-Object -First 5 event_id,generate_seconds,total_analyze_video_seconds
```

### pose/candidate가 비어 있을 때

1. summary 확인:

```powershell
Get-Content (Join-Path $run.FullName "prediction_debug_summary.json")
```

2. frame log에서 pose/candidate 관련 컬럼 확인:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Select-Object -First 20 frame_idx,person_detected,pose_detected,pose_missing_reason,section_score,top_section,candidate_sections
```

3. score below threshold frame 확인:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Where-Object { $_.score_below_threshold -eq "true" } |
  Select-Object -First 20 frame_idx,pose_missing_reason,section_score,top_section
```

### Device Control 전송 후보 확인

`/scan-queue`는 `final_candidate_sections` 기준으로 전송됩니다.

확인:

```powershell
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Where-Object { $_.api_enqueued -ne "0" } |
  Select-Object frame_idx,timestamp_sec,api_enqueued,candidate_sections,final_candidate_sections
```

최종 기준은 반드시 `results/*_final_event.json`에서 다시 확인합니다.

## 16. 파일별 빠른 판단표

| 파일 | 구분 | 기준성 | 언제 보는가 |
|---|---|---:|---|
| `run_config.json` | 운영 참고 | 높음 | run 설정 확인 |
| `prediction_log.csv` | 디버그 | 낮음 | frame별 내부 상태 확인 |
| `prediction_debug_summary.json` | 디버그 | 낮음 | pose/candidate 요약 확인 |
| `recordings/*.mp4` | VLM 입력 | 중간 | event clip 육안 확인 |
| `results/person_primary_*.txt` | VLM raw | 낮음 | VLM 응답 원문 확인 |
| `results/person_primary_*.json` | VLM normalized | 중간 | VLM 결과 정규화 확인 |
| `results/*_candidate_merge.json` | merge debug | 중간 | 후보 병합 과정 확인 |
| `results/*_final_event.json` | 운영/evaluation | 높음 | 최종 결과 확인 |
| `vlm_timing_events.csv` | 성능/디버그 | 중간 | event별 VLM 시간 확인 |
| `vlm_timing_summary.json` | 성능/디버그 | 중간 | run 전체 VLM 시간 요약 |
| `final_event_evaluation.csv` | evaluation output | 높음 | event별 평가 결과 |
| `final_event_evaluation_summary.json` | evaluation output | 높음 | 평가 요약 |
| `frame_log_debug_evaluation.json` | debug evaluation | 낮음 | frame log 평가 |
