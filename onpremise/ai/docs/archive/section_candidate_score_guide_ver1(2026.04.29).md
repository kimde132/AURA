# Section Candidate 점수 계산 방식 ver1 (2026.04.29)

이 문서는 현재 AI 파이프라인에서 선반 칸(section) 후보를 계산하는 방식을 정리한 문서이다.

현재 section 후보 계산은 단일 프레임으로 확정하지 않고, ENTER부터 EXIT까지의 interaction session 동안 누적된 점수를 기반으로 EXIT 시점에 최종 후보를 산출한다.

관련 코드:
- `ai/logic/section_score_tracker.py`
- `ai/logic/candidate_estimator.py`
- `ai/logic/motion_trigger.py`
- `ai/pipeline/pipeline.py`
- `ai/config/thresholds.py`

---

## 1. 전체 흐름

```text
ENTER 발생
  -> CandidateEstimator session 시작

plotter active 상태
  -> 매 프레임 pose_result와 sections 입력
  -> section별 frame_score 계산
  -> 일정 시간 이상 연속된 interaction만 누적

EXIT 발생
  -> CandidateEstimator.finish_session()
  -> 누적 점수 기준 candidate_sections 산출
```

중요한 점:
- 손목이 section에 한 번 들어왔다고 바로 후보로 확정하지 않는다.
- 일정 시간 이상 같은 section에 대해 높은 점수가 유지되어야 유효 interaction으로 인정한다.
- 최종 candidate section은 EXIT 시점에 산출한다.

---

## 2. 사용되는 입력 데이터

### Pose 입력

`PoseEstimator.estimate(frame)`가 반환하는 관절 좌표를 사용한다.

현재 사용하는 keypoint:

```text
left_shoulder
right_shoulder
left_wrist
right_wrist
```

각 keypoint 형식:

```python
{
    "x": int,
    "y": int,
    "visibility": float,
}
```

### Section 입력

`config/sections.py`에 정의된 section bbox를 사용한다.

형식:

```python
{
    "id": "A-2",
    "bbox": [x1, y1, x2, y2],
}
```

---

## 3. 주요 threshold

현재 기준값은 `config/thresholds.py`에 있다.

```python
POSE_VISIBILITY_THRESHOLD = 0.5
FRAME_SECTION_SCORE_THRESHOLD = 0.5
REACH_SECTION_SCORE_THRESHOLD = 0.65
MIN_CONTINUOUS_REACH_SECONDS = 0.3
MIN_TOTAL_REACH_SECONDS = 0.5
CANDIDATE_SECTION_TOP_K = 2
MIN_SECTION_HIT_COUNT = 3

WRIST_INSIDE_SECTION_SCORE = 0.45
WRIST_DISTANCE_SCORE_WEIGHT = 0.25
ARM_DIRECTION_SCORE_WEIGHT = 0.30
ARM_DIRECTION_COSINE_THRESHOLD = 0.5
```

---

## 4. Frame Score 계산

프레임마다 모든 section에 대해 `frame_score`를 계산한다.

계산 위치:

```text
section_score_tracker.py
  -> _calculate_frame_score()
  -> _calculate_arm_score()
```

왼팔과 오른팔을 각각 검사한다.

```python
ARM_JOINTS = [
    ("left", "left_shoulder", "left_wrist"),
    ("right", "right_shoulder", "right_wrist"),
]
```

한 section에 대해 왼팔 점수와 오른팔 점수를 계산하고, 둘 중 더 높은 점수를 해당 section의 frame score로 사용한다.

---

## 5. 점수 구성 요소

### 5.1 손목이 section 안에 있는 경우

조건:
- wrist visibility >= `POSE_VISIBILITY_THRESHOLD`
- wrist point가 section bbox 내부

점수:

```text
+0.45
```

reason:

```text
wrist_inside_section
```

코드 위치:

```text
section_score_tracker.py -> _calculate_arm_score()
```

---

### 5.2 손목이 section 중심에 가까운 경우

조건:
- wrist visibility >= `POSE_VISIBILITY_THRESHOLD`
- 손목과 section 중심 사이의 거리가 가까울수록 점수 증가

계산 방식:

```text
section_center = ((x1 + x2) / 2, (y1 + y2) / 2)
half_diagonal = section bbox 대각선 길이 / 2
distance = wrist와 section_center 사이 거리
normalized_score = max(0, 1 - distance / half_diagonal)
distance_score = normalized_score * 0.25
```

점수:

```text
최대 +0.25
```

reason:

```text
wrist_near_section
```

코드 위치:

```text
section_score_tracker.py -> _wrist_distance_score()
```

---

### 5.3 팔 방향이 section을 향한 경우

조건:
- wrist visibility >= `POSE_VISIBILITY_THRESHOLD`
- shoulder visibility >= `POSE_VISIBILITY_THRESHOLD`
- 팔 방향과 section 방향의 cosine similarity가 기준 이상

사용 벡터:

```text
arm_vector = shoulder -> wrist
section_vector = shoulder -> section_center
```

cosine similarity:

```text
cosine = dot(arm_vector, section_vector) / (|arm_vector| * |section_vector|)
```

기준:

```python
ARM_DIRECTION_COSINE_THRESHOLD = 0.5
```

점수:

```text
최대 +0.30
```

계산:

```text
normalized = (cosine - 0.5) / (1.0 - 0.5)
direction_score = normalized * 0.30
```

reason:

```text
arm_direction_matched
```

코드 위치:

```text
section_score_tracker.py -> _arm_direction_score()
```

---

## 6. 최종 Frame Score

각 section의 frame score는 아래 세 점수를 합산한다.

```text
frame_score =
    wrist_inside_section_score
  + wrist_distance_score
  + arm_direction_score
```

최대값은 1.0으로 제한된다.

```python
return min(1.0, score)
```

예시:

```text
손목이 section 안에 있음: +0.45
손목이 section 중심에 가까움: +0.20
팔 방향이 section을 향함: +0.25
frame_score = 0.90
```

---

## 7. Temporal Consistency 적용

단일 프레임 점수는 바로 누적하지 않는다.

먼저 frame score가 기준 이상인지 확인한다.

```python
FRAME_SECTION_SCORE_THRESHOLD = 0.5
```

조건:

```text
frame_score >= 0.5
```

이면 해당 section의 streak가 증가한다.

관리 값:

```python
current_streak_frames
current_streak_start_time
current_streak_duration
```

만약 frame score가 0.5 미만이면 streak는 초기화된다.

---

## 8. 유효 Interaction 인정 기준

streak가 일정 시간 이상 유지되어야 유효 interaction으로 인정한다.

```python
MIN_CONTINUOUS_REACH_SECONDS = 0.3
```

조건:

```text
current_streak_duration >= 0.3
```

이 조건을 만족한 이후에만 아래 값이 누적된다.

```python
total_score
total_valid_duration
hit_count
max_score
reasons
```

reason에는 다음 값이 추가된다.

```text
temporal_consistency
```

---

## 9. EXIT 시 Candidate 산출

EXIT 시점에 `CandidateEstimator.finish_session()`이 호출되고, 내부적으로 `SectionScoreTracker.finish()`가 실행된다.

candidate로 인정되려면 section 상태가 아래 조건 중 하나를 만족해야 한다.

```text
total_valid_duration >= MIN_TOTAL_REACH_SECONDS
```

또는

```text
hit_count >= MIN_SECTION_HIT_COUNT
```

현재 기준:

```python
MIN_TOTAL_REACH_SECONDS = 0.5
MIN_SECTION_HIT_COUNT = 3
```

즉, 충분한 시간 동안 유효 interaction이 누적되었거나, 유효 hit가 충분히 많아야 candidate가 된다.

---

## 10. Candidate Score 계산

최종 candidate score는 평균 frame score 기반이다.

```text
score = total_score / hit_count
```

단, 최대 1.0으로 제한한다.

```python
score = min(1.0, average_score)
```

반환 예:

```python
{
    "section_id": "A-2",
    "score": 0.949,
    "total_score": 3.796,
    "total_valid_duration": 0.7,
    "hit_count": 4,
    "reason": [
        "arm_direction_matched",
        "temporal_consistency",
        "wrist_inside_section",
        "wrist_near_section",
    ],
}
```

---

## 11. 후보 정렬과 Top-K

후보 section은 아래 기준으로 정렬된다.

```text
1. score 높은 순
2. total_valid_duration 긴 순
3. hit_count 많은 순
```

최종 반환 개수:

```python
CANDIDATE_SECTION_TOP_K = 2
```

즉, 최대 2개의 section 후보를 반환한다.

---

## 12. MotionTrigger와 CandidateEstimator의 차이

현재 section 점수 계산 로직은 두 곳에서 사용된다.

### MotionTrigger

목적:

```text
APPROACH_CONFIRMED를 발생시킬지 판단
```

질문:

```text
사람이 특정 section을 향해 손을 뻗었는가?
```

사용 조건:

```python
REACH_SECTION_SCORE_THRESHOLD = 0.65
MIN_CONTINUOUS_REACH_SECONDS = 0.3
```

결과:

```python
{
    "triggered": True,
    "trigger_type": "reach_motion",
    "confidence": 0.72,
    "target_section_id": "A-2",
    "used_hand": "right",
    "reason": [...],
}
```

### CandidateEstimator

목적:

```text
ENTER부터 EXIT까지 전체 session을 분석해 최종 candidate section 산출
```

질문:

```text
진입~이탈 전체 구간에서 어느 section과 상호작용했는가?
```

결과:

```python
candidate_sections = [...]
```

주의:
- MotionTrigger는 접근 확정용 신호이다.
- CandidateEstimator는 최종 재고 확인 후보 산출용이다.
- 두 로직은 같은 scoring 방식을 공유하지만, 목적과 반환 결과는 다르다.

---

## 13. Pipeline에서 호출되는 위치

### session 시작

```text
pipeline.py
  -> event == "ENTER"
  -> candidate_estimator.start_session(now)
```

### session 업데이트

```text
pipeline.py
  -> candidate_estimator.session_active
  -> plotter_state in {"inside", "approach_confirmed"}
  -> candidate_estimator.update_session(pose_result, sections, now)
```

### session 종료

```text
pipeline.py
  -> event == "EXIT"
  -> candidate_estimator.finish_session()
```

### 접근 없는 session 처리

현재 정책:

```text
접근 확정이 발생하지 않은 session은 EXIT 시 candidate_sections = []
```

즉, 내부적으로 candidate 점수가 계산되었더라도, 접근 확정이 없으면 재고 확인 대상으로 반환하지 않는다.

---

## 14. 읽어야 할 코드 순서

1. `ai/config/thresholds.py`
   - 점수 기준값과 가중치 확인

2. `ai/logic/section_score_tracker.py`
   - 실제 frame score 계산
   - temporal consistency 적용
   - EXIT 시 candidate 산출

3. `ai/logic/candidate_estimator.py`
   - ENTER~EXIT session 관리

4. `ai/logic/motion_trigger.py`
   - reach motion으로 APPROACH_CONFIRMED를 발생시키는 로직

5. `ai/pipeline/pipeline.py`
   - ENTER, plotter active, EXIT 시점에 각 로직이 호출되는 위치


