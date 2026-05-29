# AI Pipeline Design

이 문서는 `action_recognition`의 AI 파이프라인 설계 의도를 설명합니다.

실행 방법 중심 문서는 아닙니다. 실제 처리 흐름, 후보 섹션(candidate section)을 사용하는 이유, VLM 보완 흐름, `final_event.json` 생성 및 평가 기준을 이해하기 위한 문서입니다.

기준 코드:

- `main.py`
- `pipeline/pipeline.py`
- `detectors/`
- `logic/`
- `utils/`
- `tools/vlm.py`
- `evaluation/evaluate_predictions.py`

## 1. 설계 요약

AI 파이프라인은 단일 프레임에서 바로 최종 섹션을 결정하지 않습니다.

대신 다음 순서로 점진적으로 후보를 좁힙니다.

1. YOLOX로 사람을 감지한다.
2. 사람이 plotter 안에 들어왔는지 판단한다.
3. plotter 안에 있을 때만 MediaPipe Pose를 사용한다.
4. 손목 위치, section까지의 거리, 팔 방향으로 frame-level section score를 계산한다.
5. session 동안 section score를 누적해 `pose_candidate_sections`를 만든다.
6. 접근이 확정된 session은 녹화하고, EXIT 시 VLM 분석을 비동기로 요청한다.
7. VLM 결과와 pose 후보를 병합해 `final_candidate_sections`를 만든다.
8. 최종 이벤트(final event)를 `results/*_final_event.json`으로 저장한다.
9. evaluation은 frame log가 아니라 `*_final_event.json`의 `final_candidate_sections`를 기준으로 수행한다.

핵심 의도:

- MediaPipe는 빠르고 구조화된 좌표를 주지만, occlusion과 애매한 손동작에서 한계가 있다.
- VLM은 느리지만 짧은 event clip 전체를 보고 action, 후보 섹션, occlusion, search strategy를 보완할 수 있다.
- 그래서 운영 결과는 top-1이 아니라 `final_candidate_sections`라는 후보 목록으로 남긴다.
- 후속 시스템은 이 후보 섹션들을 scan/search 대상으로 사용할 수 있다.

## 2. Architecture

```text
Camera / Video
      |
      v
main.py
      |
      v
VideoCaptureSource
      |
      v
AIPipeline.process_frame()
      |
      +--> YOLOX Person Detection
      |         |
      |         v
      |   Primary Person 선택
      |         |
      |         v
      |   Plotter Enter / Exit 판단
      |
      +--> MediaPipe Pose Estimation
      |         |
      |         v
      |   Section Score 계산
      |         |
      |         v
      |   Candidate Section 누적
      |
      +--> Event Recording
      |         |
      |         v
      |   recordings/person_primary_*.mp4
      |
      +--> VLM Task Queue
                |
                v
          tools/vlm.py
                |
                v
          VLM crop / response parsing
                |
                v
          candidate_merge.json
                |
                v
          final_event.json
                |
                v
          Device Control API /scan-queue
```

## 3. 단계별 흐름도

```text
[Frame 입력]
  |
  v
[YOLOX inference 실행 여부 판단]
  |
  v
[person detections]
  |
  v
[primary_detection 선택]
  |
  v
[active_plotter 선택]
  |
  +-- outside ------------------------+
  |                                   |
  |                                   v
  |                         pose 비활성화 / idle FPS
  |
  +-- inside -------------------------+
                                      |
                                      v
                           pose 활성화 / active FPS
                                      |
                                      v
                           MediaPipe keypoint 추정
                                      |
                                      v
                           section score 계산
                                      |
                                      v
                           reach_motion trigger 확인
                                      |
                                      v
                           candidate section 누적
                                      |
                                      v
                           EXIT 시 session 종료
                                      |
                                      v
                           녹화 저장 + VLM queue 등록
                                      |
                                      v
                           VLM 결과 + pose 후보 병합
                                      |
                                      v
                           final_event 저장
```

## 4. main.py 실행 흐름

`main.py`는 실행 orchestration을 담당합니다.

주요 역할:

- CLI argument 파싱
- logging 초기화
- Prometheus metrics server 시작
- Device Control `settings-sync` 호출
- `VideoCaptureSource` 생성
- `logs/runs/{run}/` 생성
- `PredictionLogger` 생성
- `AIPipeline` 생성
- frame loop 실행
- video 종료 시 pending VLM task drain
- resource cleanup

`main.py`는 매 frame마다 다음 값을 계산해 `PredictionLogger.write_frame()`에 넘깁니다.

- `frame_idx`
- `timestamp_sec`
- `wall_elapsed_sec`
- `video_mode`
- `result`
- `processing_time_ms`
- skip 관련 정보

video mode에서는 종료 직후 바로 프로세스를 끝내지 않고 `pipeline.wait_for_pending_vlm_tasks(timeout=300)`를 호출합니다.

이 설계는 VLM task가 비동기로 동작하기 때문에, 영상이 끝난 뒤에도 `*_final_event.json` 저장이 완료될 때까지 기다리기 위한 것입니다.

## 5. YOLOX 기반 person detection

관련 파일:

- `detectors/person_detector.py`
- `config/thresholds.py`
- `pipeline/pipeline.py`

`PersonDetector`는 YOLOX 모델을 로드해 person class만 detection으로 변환합니다.

모델 경로:

- `weights/yolox_s.pth`
- fallback: root의 `yolox_s.pth`

주요 threshold:

```text
YOLO_CONFIDENCE_THRESHOLD = 0.85
```

파이프라인은 모든 frame에서 YOLOX를 항상 실행하지 않습니다.

현재 state에 따라 target FPS를 조절합니다.

- plotter 밖: `YOLO_IDLE_FPS`
- plotter 안 또는 접근 확정 상태: `YOLO_ACTIVE_FPS`

실행하지 않는 frame에서는 `last_detections`를 재사용합니다.

사람이 여러 명 감지되면 `_select_primary_detection()`에서 화면상 bbox area가 가장 큰 detection을 primary person으로 선택합니다.

## 6. Plotter enter / exit 판단

관련 파일:

- `logic/plotter_checker.py`
- `logic/approach_judge.py`
- `logic/exit_judge.py`
- `config/calibration_loader.py`

### active plotter 선택

`PlotterChecker.select_active_plotter()`는 detection bbox와 calibration plotter를 비교합니다.

선택 우선순위:

1. person bbox 중심점이 plotter polygon 내부에 있는 plotter
2. polygon 내부 후보가 없으면 bbox overlap ratio가 threshold 이상인 plotter

관련 threshold:

```text
PLOTTER_OVERLAP_THRESHOLD = 0.30
```

### enter / approach confirmed

`ApproachJudge.update_state()`는 상태를 다음처럼 관리합니다.

```text
outside -> inside -> approach_confirmed
```

동작:

- `outside` 상태에서 `is_inside=True`가 되면 `ENTER`
- `inside` 상태에서 dwell time이 `APPROACH_DWELL_SECONDS` 이상이면 `APPROACH_CONFIRMED`

관련 threshold:

```text
APPROACH_DWELL_SECONDS = 2.0
```

단, pipeline에는 dwell 기반 접근 확정 외에도 reach/motion 기반 접근 확정 흐름이 있습니다.

`MotionTrigger`가 reach motion을 감지하면 `inside` 상태를 `approach_confirmed`로 바꾸고 `APPROACH_CONFIRMED` 이벤트 정보를 생성합니다.

### exit

`ExitJudge`는 다음 조건을 exit 후보로 봅니다.

- person detection이 사라짐
- plotter overlap이 `EXIT_OVERLAP_THRESHOLD` 이하

관련 threshold:

```text
EXIT_OVERLAP_THRESHOLD = 0.0
EXIT_DWELL_SECONDS = 2.0
```

exit 후보 상태가 `EXIT_DWELL_SECONDS` 이상 유지되면 `EXIT`가 확정됩니다.

## 7. MediaPipe Pose Estimation

관련 파일:

- `detectors/pose_estimator.py`
- `config/settings.py`

Pose estimation은 사람이 active plotter 안에 있을 때만 활성화됩니다.

모델 경로:

```text
POSE_LANDMARKER_MODEL_PATH = "weights/pose_landmarker_full.task"
```

파이프라인은 pose도 매 frame마다 항상 실행하지 않고, `POSE_ACTIVE_FPS` 기준 interval을 둡니다.

실행하지 않는 frame에서는 `last_pose_result`를 재사용하고 `pose_tracking_reused=True`로 기록합니다.

사용 keypoint:

- left/right shoulder
- left/right elbow
- left/right wrist

Pose 결과는 section score 계산, motion trigger, 화면 draw, `prediction_log.csv` 기록에 사용됩니다.

## 8. Section score 계산 방식

관련 파일:

- `logic/section_score_tracker.py`
- `logic/candidate_estimator.py`

`SectionScoreTracker`는 각 section에 대해 frame-level score를 계산하고 session 단위로 누적합니다.

한 frame에서 section score는 왼팔/오른팔 중 더 높은 arm score를 사용합니다.

score 구성 요소:

1. 손목이 section bbox 안에 있는지
2. 손목이 section 중심에 가까운지
3. 어깨에서 손목으로 향하는 팔 방향이 section 중심 방향과 유사한지

관련 threshold/weight:

```text
FRAME_SECTION_SCORE_THRESHOLD = 0.45
WRIST_INSIDE_SECTION_SCORE = 0.45
WRIST_DISTANCE_SCORE_WEIGHT = 0.25
ARM_DIRECTION_SCORE_WEIGHT = 0.30
ARM_DIRECTION_COSINE_THRESHOLD = 0.5
WRIST_SCORING_VISIBILITY_THRESHOLD = 0.35
SHOULDER_SCORING_VISIBILITY_THRESHOLD = 0.5
```

### wrist memory

손목 visibility가 낮아지는 짧은 구간을 완화하기 위해 wrist memory를 사용합니다.

`WRIST_MEMORY_MAX_MISSING_FRAMES` 이하로 손목 visibility가 부족하면 직전 visible wrist 좌표를 재사용할 수 있습니다.

```text
WRIST_MEMORY_MAX_MISSING_FRAMES = 2
```

이 값은 `prediction_log.csv`의 `left_wrist_memory_reused`, `right_wrist_memory_reused` 계열 정보에도 반영됩니다.

## 9. Candidate section 생성 흐름

관련 파일:

- `logic/candidate_estimator.py`
- `logic/section_score_tracker.py`

session 시작:

```text
ENTER
  -> CandidateEstimator.start_session()
  -> SectionScoreTracker.reset()
```

session 중:

```text
pose_result + sections + now
  -> CandidateEstimator.update_session()
  -> SectionScoreTracker.update()
```

session 종료:

```text
EXIT
  -> CandidateEstimator.finish_session()
  -> pose_candidate_sections 생성
```

`finish()`는 다음 조건으로 후보를 필터링합니다.

- 충분한 reach duration 또는 hit count
- 평균 score가 final threshold 이상
- score gap이 크면 뒤쪽 후보를 cut
- 최대 후보 개수 제한

관련 threshold:

```text
MIN_CONTINUOUS_REACH_SECONDS = 0.3
MIN_TOTAL_REACH_SECONDS = 0.5
MIN_SECTION_HIT_COUNT = 3
FINAL_SECTION_SCORE_THRESHOLD = 0.5
CANDIDATE_SCORE_GAP_THRESHOLD = 0.25
MAX_CANDIDATE_SECTIONS = 5
```

설계 의도:

- 단일 frame top section은 흔들릴 수 있다.
- 손목 keypoint는 occlusion, blur, motion에 취약하다.
- session 전체에서 반복적으로 의미 있는 score를 받은 section을 후보로 남긴다.
- top-1 대신 후보 목록을 남겨 recall을 우선한다.

## 10. Reach/motion 기반 이벤트 시작

관련 파일:

- `logic/motion_trigger.py`

`MotionTrigger`는 별도의 `SectionScoreTracker`를 사용해 reach motion을 감지합니다.

조건:

- top section score가 `REACH_SECTION_SCORE_THRESHOLD` 이상
- streak duration이 `MIN_CONTINUOUS_REACH_SECONDS` 이상
- 같은 section에 대해 이미 trigger된 적 없음

관련 threshold:

```text
REACH_SECTION_SCORE_THRESHOLD = 0.65
MIN_CONTINUOUS_REACH_SECONDS = 0.3
```

trigger 결과:

```json
{
  "triggered": true,
  "trigger_type": "reach_motion",
  "target_section_id": "S-1",
  "used_hand": "left",
  "confidence": 0.7
}
```

pipeline에서는 이 trigger가 발생하면 `plotter_state`를 `approach_confirmed`로 바꾸고 `PLOTTER_ENTER` access event를 queue합니다.

## 11. Event recording

관련 파일:

- `utils/video_recorder.py`
- `pipeline/pipeline.py`

`ENTER` 이벤트가 발생하면 `VideoRecorder("primary", recordings_dir, fps=5)`가 생성됩니다.

recording은 session 동안 frame을 저장하고, `EXIT` 시 다음 중 하나를 수행합니다.

- `approach_confirmed=True`: `self.recorder.save()`로 mp4 저장 후 VLM 분석 요청
- `approach_confirmed=False`: `self.recorder.cleanup()`으로 정리하고 VLM을 호출하지 않음

녹화 결과:

```text
logs/runs/{run}/recordings/person_primary_{HHMMSS}.mp4
```

이 clip은 VLM 분석의 입력이 됩니다.

## 12. VLM task queue 처리

관련 파일:

- `utils/vlm_task.py`
- `tools/vlm.py`
- `pipeline/pipeline.py`

VLM은 frame loop를 막지 않기 위해 queue 기반 worker thread에서 처리합니다.

queue 등록:

```text
run_vlm_analysis(
  vlm_model,
  vlm_processor,
  video_path,
  person_id="primary",
  result_dir,
  pose_candidates,
  all_sections,
  overlap_sections,
  event_metadata,
  event_id,
  on_complete=self._handle_vlm_complete
)
```

worker 흐름:

```text
vlm_queue
  -> vlm_worker()
  -> _analyze_and_merge()
  -> analyze_video()
  -> extract_json_from_output()
  -> normalize_vlm_result()
  -> merge_candidate_sections()
  -> _save_merge_result()
  -> callback(event_id, merge_payload)
```

에러가 발생하면 `_save_default_result()`를 통해 기본 VLM 결과를 저장하고, pose 후보를 final 후보로 유지합니다.

video mode 종료 시 `wait_for_pending_vlm_tasks()`로 queue와 pending event가 모두 비워질 때까지 기다립니다.

## 13. VLM crop 전략

관련 파일:

- `tools/vlm.py`
- `utils/vlm_crop.py`
- `config/settings.py`

VLM은 전체 영상을 그대로 보는 대신 active plotter 중심으로 crop을 시도합니다.

설정:

```text
ENABLE_VLM_PLOTTER_CROP = true
VLM_CROP_MARGIN_RATIO = 0.2
```

처리 흐름:

1. `analyze_video()`가 PyAV로 video frame을 샘플링한다.
2. `_apply_vlm_plotter_crop()`이 calibration에서 plotter와 section을 찾는다.
3. `crop_frame_for_vlm()`으로 plotter/section 주변 crop을 만든다.
4. crop metadata를 `vlm_crop` 및 `vlm_timing_events.csv`에 남긴다.

fallback:

- crop disabled
- frame 없음
- plotter/section 정보 부족
- crop 중 예외 발생

이 경우 full frame 또는 가능한 fallback frame을 사용합니다.

설계 의도:

- VLM 입력에서 실제 상호작용 영역을 강조한다.
- section label과 plotter 주변 정보를 더 잘 보이게 한다.
- 불필요한 화면 영역을 줄여 VLM 판단 집중도를 높인다.

## 14. VLM response parsing

관련 파일:

- `tools/vlm.py`
- `utils/vlm_result.py`

`tools/vlm.py`의 prompt는 VLM이 다음 JSON 필드를 반환하도록 요구합니다.

```json
{
  "action": "pickup",
  "candidate_sections": ["S-1"],
  "occlusion_level": "medium",
  "search_strategy": "expand_candidates",
  "confidence": 0.72
}
```

허용 값:

- `action`: `pickup`, `restock`, `None`
- `occlusion_level`: `low`, `medium`, `high`
- `search_strategy`: `use_candidates`, `expand_candidates`, `scan_overlap_area`, `scan_all_sections`, `ignore`

`extract_json_from_output()`는 `<answer>...</answer>` 안의 JSON을 우선 추출합니다.

태그가 없으면 마지막 JSON-like block 추출을 시도합니다.

추출 결과는 `normalize_vlm_result()`로 정규화됩니다.

정규화 규칙:

- invalid action은 `None`
- action이 `None`이면 `candidate_sections=[]`, `search_strategy="ignore"`
- invalid search strategy는 action/occlusion에 따라 기본값 지정
- confidence는 0.0~1.0으로 clamp
- legacy 숫자 section은 가능한 경우 `all_sections` 순서로 변환

## 15. Candidate merge 흐름

관련 파일:

- `utils/vlm_result.py`
- `utils/vlm_task.py`
- `pipeline/pipeline.py`

merge 입력:

- `pose_candidates`
- `vlm_result`
- `all_sections`
- `overlap_sections`

기본 원칙:

- pose 후보는 기본 final 후보 set에 들어간다.
- VLM search strategy에 따라 후보를 추가/확장한다.
- 순서는 `all_sections` 기준으로 정렬한다.

strategy별 동작:

```text
ignore
  -> pose_candidates만 사용

use_candidates
  -> pose_candidates + vlm_candidate_sections

expand_candidates
  -> pose_candidates + vlm_candidate_sections + 인접 section

scan_overlap_area
  -> overlap_sections가 있으면 pose + vlm + overlap
  -> overlap_sections가 없으면 pose + vlm + 인접 section

scan_all_sections
  -> all_sections 전체
```

설계 의도:

- VLM이 명확한 후보를 주면 후보 목록에 추가한다.
- VLM이 인접 섹션 가능성을 말하면 주변 section까지 확장한다.
- occlusion으로 손 위치가 가려지면 person/body overlap 영역을 fallback 후보로 사용한다.
- localization이 어려우면 전체 section scan으로 recall을 확보한다.

## 16. Overlap fallback

관련 파일:

- `logic/overlap_sections.py`
- `pipeline/pipeline.py`
- `utils/vlm_result.py`

`compute_overlap_sections()`는 마지막으로 plotter 안에 있던 person bbox와 section bbox의 겹침을 계산합니다.

기본 `min_overlap_ratio`:

```text
0.05
```

overlap 기준:

```text
intersection_area / section_area >= min_overlap_ratio
```

VLM이 `search_strategy="scan_overlap_area"`를 반환하면 overlap 후보를 merge에 사용합니다.

overlap section이 없으면 `overlap_area_fallback_used=True`가 될 수 있으며, merge는 VLM 후보와 인접 section 확장으로 fallback합니다.

occlusion 대응 의도:

- 손/팔이 가려져 MediaPipe가 흔들릴 수 있다.
- VLM이 occlusion을 보고 scan overlap area를 제안할 수 있다.
- 이때 사람 bbox와 section bbox의 overlap을 이용해 최소한의 scan 범위를 확보한다.

## 17. final_candidate_sections 결정

`final_candidate_sections`는 최종 scan/search 후보 섹션 목록입니다.

결정 흐름:

```text
pose_candidate_sections
  + vlm_candidate_sections
  + overlap_sections / neighbor sections / all_sections
  -> final_candidate_sections
```

단, VLM이 호출되지 않는 경우:

- `approach_confirmed=False`
- 녹화 clip이 저장되지 않음
- `vlm_status="not_called"`
- `final_candidate_sections = pose_candidate_sections`

VLM이 실패하는 경우:

- `vlm_fallback_used=True`
- `final_candidate_sections = pose_candidate_sections`
- fallback reason이 merge/final event에 기록됨

VLM이 성공하는 경우:

- `vlm_status="completed"`
- `vlm_search_strategy`에 따라 최종 후보가 확장될 수 있음
- `vlm_used_for_final_candidates=True`는 VLM strategy가 `ignore`가 아니고 fallback이 아닐 때 true가 될 수 있음

## 18. candidate_merge.json과 final_event.json 차이

### candidate_merge.json

파일:

```text
results/person_primary_{HHMMSS}_candidate_merge.json
```

생성 위치:

- `utils/vlm_task._save_merge_result()`

성격:

- VLM 분석과 후보 병합의 중간 결과
- VLM crop/timing metadata 포함 가능
- merge strategy와 fallback 여부 확인에 유용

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

### final_event.json

파일:

```text
results/event_{timestamp}_{id}_final_event.json
```

생성 위치:

- `pipeline.AIPipeline._save_final_event_result()`

성격:

- 운영/evaluation 기준 최종 이벤트
- event metadata와 final 후보를 함께 저장
- Device Control `/scan-queue` 전송 기준

주요 필드:

- `event_id`
- `event_index`
- `event_type`
- `plotter_id`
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

정리:

- `candidate_merge.json`은 VLM/merge 디버그 산출물입니다.
- `final_event.json`은 운영 결과와 평가 기준 산출물입니다.

## 19. final_event 생성 흐름

관련 파일:

- `pipeline/pipeline.py`

EXIT 시점의 기본 이벤트 정보:

```text
_confirm_exit()
  -> event_type="EXIT"
  -> plotter_id
  -> previous_state
  -> exit_reason
  -> exit_duration
  -> approach_confirmed
  -> approach_section
```

이후 pipeline은 다음 정보를 추가합니다.

- `event_id`
- `event_index`
- `video_name`
- `source_video_path`
- `pose_candidate_sections`
- `vlm_status`
- 초기 `final_candidate_sections`

VLM이 호출되는 경우:

```text
_store_pending_event()
run_vlm_analysis(... on_complete=_handle_vlm_complete)
```

VLM 완료 callback:

```text
_handle_vlm_complete()
  -> pending event 조회
  -> _finalize_event_with_merge()
  -> _save_final_event_result()
  -> _send_scan_queue_for_event()
```

최종 저장:

```text
logs/runs/{run}/results/{event_id}_final_event.json
```

## 20. prediction_log.csv 기록 목적

관련 파일:

- `prediction_logger.py`
- `main.py`

`prediction_log.csv`는 frame-level debug log입니다.

주요 목적:

- person/pose 감지 여부 확인
- YOLO/Pose inference 실행 여부 확인
- target FPS와 실제 처리 FPS 확인
- section score와 top section 확인
- 후보 섹션 변화 추적
- VLM 호출 여부 및 final 후보 반영 여부 확인
- skipped frame 확인

중요:

`prediction_log.csv`는 최종 성능 평가 기준이 아닙니다.

이 파일은 frame-level 내부 상태를 확인하기 위한 디버그 로그이며, 최종 후보는 VLM task 완료 후 `final_event.json`에 저장됩니다.

## 21. VLM timing 측정 목적

관련 파일:

- `utils/vlm_timing.py`
- `utils/vlm_task.py`
- `tools/vlm.py`

VLM은 상대적으로 느린 단계이므로 이벤트별 timing을 별도로 기록합니다.

파일:

```text
vlm_timing_events.csv
vlm_timing_summary.json
```

측정 항목:

- video load
- frame sample
- crop
- process vision info
- processor
- generate
- decode
- total analyze video

추가 metadata:

- sampled frame count
- crop 사용 여부
- crop area ratio
- raw response length
- generated token count
- max token truncation 의심 여부

설계 의도:

- VLM 병목 구간을 확인한다.
- crop 전략이 실제로 사용됐는지 확인한다.
- token limit 때문에 응답이 잘렸는지 의심할 수 있다.
- event별 VLM 처리 시간을 비교해 운영 성능을 판단한다.

## 22. Evaluation이 final_event 기준인 이유

관련 파일:

- `evaluation/evaluate_predictions.py`
- `evaluation/README.md`

현재 기본 evaluation mode는 `final-event`입니다.

이유:

1. 최종 후보는 frame 단위가 아니라 event 단위로 확정된다.
2. MediaPipe 후보만으로 끝나지 않고 VLM 분석과 merge가 뒤따른다.
3. `prediction_log.csv`는 VLM 완료 전 frame 상태를 기록할 수 있다.
4. 운영에서 scan 대상이 되는 값은 `final_candidate_sections`다.
5. `final_event.json`에는 `video_name`, `event_index`, `source_video_path` 등 ground truth 매칭에 필요한 event metadata가 있다.

따라서 최종 성능 평가는 다음을 기준으로 합니다.

```text
results/*_final_event.json
  -> final_candidate_sections
```

`frame-log` mode는 디버깅용입니다.

## 23. Device Control API 연동 흐름

관련 파일:

- `api/device_control.py`
- `pipeline/pipeline.py`
- `main.py`

시작 시:

```text
device_control_client.sync_settings()
```

역할:

- calibration 정보를 backend/device control 쪽으로 전송
- section code와 section id mapping cache 획득

접근 이벤트:

```text
APPROACH_CONFIRMED
  -> send_access_event(event_type="PLOTTER_ENTER")

EXIT
  -> send_access_event(event_type="PLOTTER_EXIT")
```

최종 후보 전송:

```text
final_event 생성
  -> final_candidate_sections 존재
  -> send_scan_queue(section_codes=final_candidate_sections, plotter_id=...)
```

전송은 queue worker를 통해 비동기로 처리됩니다.

API 실패/timeout이 발생해도 AI pipeline은 계속 진행하며 warning과 stats를 남깁니다.

로컬 실험에서는 `.env`에 다음 설정을 두면 API 호출을 끌 수 있습니다.

```env
ENABLE_DEVICE_CONTROL_API=false
```

## 24. runtime logs/runs 구조

`main.py` 실행 시 `run_config.create_run_dir()`가 run directory를 만듭니다.

구조:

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

각 파일의 역할:

- `run_config.json`: 실행 당시 설정 snapshot
- `prediction_log.csv`: frame-level debug log
- `prediction_debug_summary.json`: prediction log summary
- `vlm_timing_events.csv`: VLM event-level timing log
- `vlm_timing_summary.json`: VLM timing summary
- `recordings/*.mp4`: VLM 입력 event clip
- `results/person_primary_*.txt`: VLM raw response
- `results/person_primary_*.json`: normalized VLM result
- `results/*_candidate_merge.json`: VLM/pose 후보 병합 디버그 결과
- `results/*_final_event.json`: 운영/evaluation 기준 최종 이벤트

## 25. 운영 흐름과 실험/debug 흐름 구분

### 운영 흐름

운영 결과를 판단할 때 우선 보는 파일:

```text
results/*_final_event.json
```

운영에서 중요한 필드:

- `event_id`
- `event_index`
- `plotter_id`
- `final_candidate_sections`
- `vlm_search_strategy`
- `vlm_fallback_used`
- `overlap_area_fallback_used`

Device Control API로 scan queue를 보낼 때도 `final_candidate_sections`가 기준입니다.

### 실험/debug 흐름

디버깅할 때 보는 파일:

```text
prediction_log.csv
vlm_timing_events.csv
results/*_candidate_merge.json
results/person_primary_*.txt
```

사용 목적:

- frame별 감지/pose/score 확인
- VLM raw response 확인
- JSON parse 및 normalization 결과 확인
- candidate merge strategy 확인
- VLM latency 확인

## 26. MediaPipe 단독 한계와 VLM 보완 목적

MediaPipe 기반 candidate section은 빠르고 구조화된 좌표를 제공합니다.

하지만 다음 상황에서는 한계가 있습니다.

- 손목 keypoint가 가려짐
- 손/팔이 빠르게 움직임
- bbox 기반 section과 실제 손 위치가 애매함
- 여러 section 근처를 지나감
- pickup/restock 여부를 keypoint만으로 판단하기 어려움

VLM은 event clip 전체를 보고 다음 정보를 보완합니다.

- 실제 shelf interaction이 있었는지
- action이 `pickup`, `restock`, `None` 중 무엇인지
- 후보 섹션이 어디인지
- occlusion level이 어느 정도인지
- scan strategy를 어떻게 잡을지

따라서 이 시스템은 MediaPipe를 빠른 1차 후보 생성기로 사용하고, VLM을 event-level 후보 보정기로 사용합니다.

## 27. Occlusion 대응 방식

코드 기준 occlusion 대응은 여러 단계로 나뉩니다.

### 1. Wrist memory

짧은 손목 visibility 저하는 `SectionScoreTracker`의 wrist memory가 완화합니다.

### 2. Candidate list 유지

top-1 하나만 저장하지 않고 후보 목록을 유지합니다.

### 3. VLM occlusion_level

VLM은 `occlusion_level`을 반환합니다.

허용 값:

```text
low
medium
high
```

### 4. VLM search_strategy

occlusion이 심하면 VLM은 다음 strategy를 반환할 수 있습니다.

```text
scan_overlap_area
scan_all_sections
```

### 5. overlap fallback

`scan_overlap_area`에서 overlap section이 있으면 해당 section을 final 후보에 추가합니다.

overlap section이 없으면 인접 section 확장으로 fallback합니다.

## 28. 설계상 중요한 불변 조건

현재 코드 흐름에서 유지해야 할 중요한 조건입니다.

- `tools/vlm.py`는 운영 파이프라인에서 직접 사용된다.
- `prediction_log.csv`는 디버그 로그이며 최종 평가 기준이 아니다.
- `final_event.json`은 VLM 완료 후 저장될 수 있으므로 video 종료 시 queue drain이 필요하다.
- `final_candidate_sections`는 scan 대상 후보 목록이다.
- `config/calibration.json` 경로는 `config/calibration_loader.py`에 고정되어 있다.
- 모델 파일은 `weights/` 경로 기준으로 탐색된다.
- `logs/runs/`는 runtime 산출물이며 git tracking 대상이 아니다.
