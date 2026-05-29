# AI 성능 비교 실험 기준 및 Grafana 지표 가이드

> 이 문서는 초기/legacy experiment 정리 문서입니다.
> 최신 실험 기준은 [docs/09_experiment_guide.md](09_experiment_guide.md)를 우선 참고하세요.

## 1. 문서 개요

이 문서는 AI 파이프라인의 모델, 로직, 구조 변경에 따른 성능 차이를 비교하기 위한 실험 기준 문서이다.

현재 프로젝트의 AI 파이프라인은 다음 흐름으로 동작한다.

```text
YOLO 사람 탐지
→ MediaPipe Pose 관절 탐지
→ 후보섹션 계산
→ 영상 클립 생성
→ VLM 판단
```

본 실험의 목적은 단순히 “동작 여부”를 확인하는 것이 아니라, 다음 질문에 답하기 위함이다.

```text
1. 어떤 모델/방식이 가장 빠른가?
2. 어떤 설정이 GPU/VRAM/RAM을 가장 적게 사용하는가?
3. VLM이 전체 시스템에 어느 정도 부담을 주는가?
4. 후보섹션 판단이 안정적인가?
5. 현재 노트북 환경에서 실시간성, 안정성, 판단 품질을 균형 있게 만족하는 설정은 무엇인가?
```

Grafana는 실험 중 metric을 확인하는 도구이고, Excel은 실험 결과를 누적 기록하는 도구이다.

```text
Grafana
→ 실시간 상태 및 5분 구간 통계 확인

Excel
→ 실험 조건과 성능 결과 기록
```

실험 기준 시간은 5분으로 통일한다.

따라서 Excel에는 순간값이 아니라, 5분 구간 기준의 평균값, p95값, 최댓값, 누적값을 기록한다.

---

## 2. 실험 기록 원칙

실험할 때는 한 번에 하나의 조건만 변경한다.

예를 들어 VLM 프레임 수를 바꾸는 실험이라면, `max_new_tokens`, YOLO 모델, Pose threshold 등 다른 조건은 그대로 둔다.

잘못된 예:

```text
VLM 프레임 수 16 → 8
max_new_tokens 512 → 256
YOLO 모델 yolox-s → yolox-m
```

위처럼 여러 조건을 동시에 바꾸면 어떤 변경이 성능 변화의 원인인지 알기 어렵다.

올바른 예:

```text
실험 A: baseline
실험 B: VLM 프레임 수만 16 → 8
실험 C: max_new_tokens만 512 → 256
```

---

## 3. 실험조건 정리

### 3.1 YOLO 모델

| 항목              | 내용                                                        |
| ----------------- | ----------------------------------------------------------- |
| 의미              | 사람 객체 탐지에 사용하는 YOLO 모델                         |
| 예시 값           | `YOLOv8`, `YOLOv11`, custom model 등                        |
| 변경 시 예상 영향 | 모델에 따라 탐지 성능, 추론속도, GPU/VRAM 사용률이 달라진다 |
| Excel 기록 위치   | 실험조건 > YOLO > 모델                                      |

YOLO 모델은 사람 탐지를 담당한다.

모델이 무거워질수록 탐지 성능이 좋아질 수 있지만, 일반적으로 추론 시간이 증가하고 FPS가 떨어질 수 있다.

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 평균 FPS
- YOLO 추론시간 avg
- latency avg / p95
- GPU 평균 사용률
- VRAM 최대 사용률
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/detectors/person_detector.py, action_recognition/config/thresholds.py
- 함수명/상수명: PersonDetector._load_model(), PersonDetector._infer(), YOLOX_MODEL_NAME, YOLOX_CHECKPOINT_NAME, YOLO_CONFIDENCE_THRESHOLD
- line number: action_recognition/detectors/person_detector.py:15-17, 69-78, 88-95, 142 / action_recognition/config/thresholds.py:8
- 수정 예시: 같은 YOLOX 계열에서 모델을 바꾸려면 YOLOX_MODEL_NAME = "yolox-m", YOLOX_CHECKPOINT_NAME = "yolox_m.pth"처럼 변경하고 action_recognition/weights에 해당 checkpoint를 둔다. YOLOv8/YOLOv11 등 다른 계열은 현재 명시적 설정 없음 / 코드 구조 확인 필요.
```

---

### 3.2 YOLO 크기

| 항목              | 내용                                                                      |
| ----------------- | ------------------------------------------------------------------------- |
| 의미              | YOLO 모델의 크기 또는 버전                                                |
| 예시 값           | `n`, `s`, `m`, `l`, `x`                                                   |
| 변경 시 예상 영향 | 크기가 커질수록 정확도는 좋아질 수 있지만 속도와 리소스 사용량이 증가한다 |
| Excel 기록 위치   | 실험조건 > YOLO > 크기                                                    |

예를 들어 다음과 같이 해석할 수 있다.

```text
yolox-n = nano, 가장 가벼움
yolox-s = small
yolox-m = medium
```

일반적인 경향은 다음과 같다.

```text
모델 크기 증가
→ 탐지 안정성 증가 가능
→ YOLO 추론시간 증가
→ FPS 감소
→ VRAM 사용률 증가
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/detectors/person_detector.py
- 함수명/상수명: YOLOX_MODEL_NAME, YOLOX_CHECKPOINT_NAME, PersonDetector._load_model()
- line number: action_recognition/detectors/person_detector.py:15-16, 69-78
- 수정 예시: 현재 YOLOX_MODEL_NAME = "yolox-s", YOLOX_CHECKPOINT_NAME = "yolox_s.pth"이다. 크기 실험 시 "yolox-s" -> "yolox-m" 또는 "yolox-l"로 바꾸고 checkpoint 파일명도 함께 맞춘다.
```

---

### 3.3 Pose confidence threshold

| 항목              | 내용                                                                                       |
| ----------------- | ------------------------------------------------------------------------------------------ |
| 의미              | MediaPipe Pose가 관절을 신뢰할 수 있다고 판단하는 기준값                                   |
| 예시 값           | `0.3`, `0.5`, `0.7`                                                                        |
| 변경 시 예상 영향 | 낮추면 관절을 더 많이 잡지만 노이즈가 늘 수 있고, 높이면 확실한 관절만 잡지만 놓칠 수 있다 |
| Excel 기록 위치   | 실험조건 > POSE > confidence threshold                                                     |

이 값은 관절 탐지 결과를 얼마나 엄격하게 사용할지 결정한다.

```text
threshold 낮음
→ 더 많은 관절 탐지
→ 노이즈 증가 가능

threshold 높음
→ 더 확실한 관절만 사용
→ 관절 미탐 증가 가능
```

후보섹션 로직은 손목, 팔꿈치, 어깨 등 관절 좌표에 의존하기 때문에 Pose threshold는 후보섹션 품질에도 영향을 준다.

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- Pose 추론시간 avg
- 후보섹션 최고 score
- 후보섹션 score gap
- 사람 감지/미감지 흐름
- 실제 후보섹션 판단 품질
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/detectors/pose_estimator.py, action_recognition/config/thresholds.py
- 함수명/상수명: PoseEstimator._create_landmarker(), POSE_VISIBILITY_THRESHOLD, min_pose_detection_confidence, min_pose_presence_confidence, min_tracking_confidence
- line number: action_recognition/detectors/pose_estimator.py:64, 73-75, 110, 136 / action_recognition/config/thresholds.py:13
- 수정 예시: MediaPipe 자체 confidence는 action_recognition/detectors/pose_estimator.py의 min_pose_detection_confidence=0.5 등을 0.3/0.7로 변경한다. 후보섹션에서 관절 visibility를 신뢰하는 기준은 action_recognition/config/thresholds.py의 POSE_VISIBILITY_THRESHOLD = 0.5를 변경한다.
```

---

### 3.4 후보섹션 top-k 개수

| 항목              | 내용                                                                                     |
| ----------------- | ---------------------------------------------------------------------------------------- |
| 의미              | 후보섹션을 몇 개까지 유지하거나 VLM 판단 대상으로 넘길지 결정하는 값                     |
| 예시 값           | `1`, `3`, `5`                                                                            |
| 변경 시 예상 영향 | 값이 작으면 판단이 단순해지고, 값이 크면 후보 누락은 줄지만 후처리 부담이 증가할 수 있다 |
| Excel 기록 위치   | 실험조건 > 후보섹션 > top-k 개수                                                         |

top-k는 후보섹션 중 점수가 높은 상위 K개를 선택하는 방식이다.

```text
top-k 작음
→ 후보가 적음
→ 판단이 간단함
→ 정답 후보를 놓칠 수 있음

top-k 큼
→ 후보가 많음
→ 정답 후보 포함 가능성 증가
→ VLM 판단이나 후처리 복잡도 증가
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 후보섹션 최고 score
- 후보섹션 score gap
- VLM 요청시간 avg
- VLM queue size max
- 실제 후보섹션 정답 여부
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/config/thresholds.py, action_recognition/logic/section_score_tracker.py
- 함수명/상수명: CANDIDATE_SECTION_TOP_K, SectionScoreTracker.finish()
- line number: action_recognition/config/thresholds.py:18 / action_recognition/logic/section_score_tracker.py:100-123
- 수정 예시: 최종 후보 개수를 바꾸려면 CANDIDATE_SECTION_TOP_K = 3을 1 또는 5로 변경한다. 현재 finish()에서 정렬된 candidates[:CANDIDATE_SECTION_TOP_K]를 반환한다.
```

---

### 3.5 후보섹션 threshold 방식

| 항목              | 내용                                                       |
| ----------------- | ---------------------------------------------------------- |
| 의미              | 후보섹션으로 인정할 최소 점수 기준                         |
| 예시 값           | `score >= 0.5`, `score >= 0.7`                             |
| 변경 시 예상 영향 | threshold가 낮으면 후보가 많아지고, 높으면 후보가 줄어든다 |
| Excel 기록 위치   | 실험조건 > 후보섹션 > threshold 방식                       |

threshold는 후보섹션을 걸러내는 기준이다.

```text
threshold 낮음
→ 후보섹션 수 증가
→ 정답 후보 누락 가능성 감소
→ 오탐 증가 가능

threshold 높음
→ 후보섹션 수 감소
→ 오탐 감소 가능
→ 정답 후보 누락 가능
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 후보섹션 최고 score
- 후보섹션 score gap
- 후보섹션 개수
- 실제 후보섹션 정답 여부
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/config/thresholds.py, action_recognition/logic/section_score_tracker.py
- 함수명/상수명: FRAME_SECTION_SCORE_THRESHOLD, MIN_CONTINUOUS_REACH_SECONDS, MIN_TOTAL_REACH_SECONDS, MIN_SECTION_HIT_COUNT, SectionScoreTracker.update(), SectionScoreTracker.finish()
- line number: action_recognition/config/thresholds.py:14, 16-19 / action_recognition/logic/section_score_tracker.py:50-77, 100-123
- 수정 예시: 프레임 단위 후보 인정 기준은 FRAME_SECTION_SCORE_THRESHOLD = 0.5를 0.7처럼 변경한다. 세션 종료 후보 필터는 MIN_TOTAL_REACH_SECONDS, MIN_SECTION_HIT_COUNT를 조정한다.
```

---

### 3.6 후보섹션 벡터 가중치

| 항목              | 내용                                                         |
| ----------------- | ------------------------------------------------------------ |
| 의미              | 후보섹션 점수를 계산할 때 각 요소에 부여하는 중요도          |
| 예시 값           | `방향 0.5 / 거리 0.3 / 겹침 0.2`                             |
| 변경 시 예상 영향 | 어떤 요소를 더 중요하게 볼지에 따라 후보섹션 순위가 달라진다 |
| Excel 기록 위치   | 실험조건 > 후보섹션 > 벡터 가중치                            |

후보섹션 점수는 여러 요소를 조합해서 계산할 수 있다.

예를 들어 다음 요소들이 사용될 수 있다.

```text
- 어깨에서 손목까지의 방향 벡터
- 손목과 섹션 사이의 거리
- 손목 좌표가 섹션 plotter 안에 들어왔는지 여부
```

가중치를 바꾸면 후보섹션 판단 기준이 달라진다.

```text
방향 가중치 증가
→ 팔이 향하는 방향을 더 중요하게 봄

거리 가중치 증가
→ 손목과 섹션의 물리적 거리를 더 중요하게 봄

plotter 겹침 가중치 증가
→ 손목이 섹션 내부에 들어왔는지를 더 중요하게 봄
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 후보섹션 최고 score
- 후보섹션 score gap
- 실제 후보섹션 정답 여부
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/config/thresholds.py, action_recognition/logic/section_score_tracker.py
- 함수명/상수명: WRIST_INSIDE_SECTION_SCORE, WRIST_DISTANCE_SCORE_WEIGHT, ARM_DIRECTION_SCORE_WEIGHT, ARM_DIRECTION_COSINE_THRESHOLD, SectionScoreTracker._calculate_arm_score(), _wrist_distance_score(), _arm_direction_score()
- line number: action_recognition/config/thresholds.py:21-24 / action_recognition/logic/section_score_tracker.py:151-170, 186-207
- 수정 예시: 방향 벡터 비중을 높이려면 ARM_DIRECTION_SCORE_WEIGHT = 0.30을 0.45로 올리고, 거리 비중은 WRIST_DISTANCE_SCORE_WEIGHT = 0.25를 0.10처럼 낮춘다. 전체 score가 과도하게 커지지 않도록 가중치 합을 함께 관리한다.
```

---

### 3.7 후보섹션 거리 계산 방식

| 항목              | 내용                                                   |
| ----------------- | ------------------------------------------------------ |
| 의미              | 손목 또는 관절 좌표와 섹션 사이의 거리를 계산하는 방식 |
| 예시 값           | `중심점 거리`, `경계까지 최단거리`, `plotter 내부 여부`    |
| 변경 시 예상 영향 | 거리 계산 방식에 따라 후보섹션 점수와 순위가 달라진다  |
| Excel 기록 위치   | 실험조건 > 후보섹션 > 거리 계산 방식                   |

거리 계산 방식 예시는 다음과 같다.

```text
중심점 거리
→ 계산이 단순함
→ 큰 섹션에서는 실제 접촉 위치와 차이가 날 수 있음

경계까지 최단거리
→ 실제 손과 섹션의 가까움을 더 잘 반영 가능
→ 계산이 조금 복잡함

plotter 내부 여부
→ 빠르고 단순함
→ 세밀한 거리 차이는 반영하기 어려움
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 후보섹션 최고 score
- 후보섹션 score gap
- 실제 후보섹션 정답 여부
- 후보섹션 계산 시간은 현재 계측 확인이 필요한 보류 지표이다.
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/logic/section_score_tracker.py
- 함수명/상수명: SectionScoreTracker._wrist_distance_score(), _section_center(), _point_inside_bbox(), _calculate_arm_score()
- line number: action_recognition/logic/section_score_tracker.py:151-170, 177-195
- 수정 예시: 현재는 section bbox 중심점과 손목 사이의 정규화 거리 기반이다. 경계까지 최단거리 방식으로 실험하려면 _wrist_distance_score() 내부의 center_x/center_y 기반 계산을 bbox 경계 거리 계산으로 교체한다. 현재 명시적 설정값으로 방식 전환하는 옵션은 없음 / 코드 구조 확인 필요.
```

---

### 3.8 VLM 프레임 수

| 항목              | 내용                                                                                |
| ----------------- | ----------------------------------------------------------------------------------- |
| 의미              | VLM에 입력으로 전달할 샘플링 프레임 개수                                            |
| 예시 값           | `8`, `16`, `32`                                                                     |
| 변경 시 예상 영향 | 프레임 수가 많을수록 행동 정보는 늘지만 VLM 요청시간과 VRAM 사용률이 증가할 수 있다 |
| Excel 기록 위치   | 실험조건 > VLM > 프레임 수                                                          |

VLM은 영상 전체를 그대로 이해하는 것이 아니라, 입력된 프레임들을 기반으로 판단한다.

```text
프레임 수 증가
→ 행동 정보 증가
→ 판단 품질 향상 가능
→ VLM 요청시간 증가
→ VRAM 사용률 증가 가능

프레임 수 감소
→ 요청시간 감소
→ VRAM 사용률 감소 가능
→ 행동 순간을 놓칠 수 있음
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- VLM 요청시간 avg
- VRAM 최대 사용률
- VLM queue size max
- 실제 VLM 결과 품질
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/tools/vlm.py
- 함수명/상수명: MAX_FRAMES, _sample_frame_indices(), _load_sampled_frames(), analyze_video()
- line number: action_recognition/tools/vlm.py:18, 42-55, 72-89, 91-118
- 수정 예시: VLM 입력 프레임 수 실험은 MAX_FRAMES = 16을 8 또는 32로 변경한다. analyze_video()에서 균등 샘플링된 프레임만 VLM 입력으로 전달한다.
```

---

### 3.9 VLM max_new_tokens

| 항목              | 내용                                                            |
| ----------------- | --------------------------------------------------------------- |
| 의미              | VLM이 생성할 수 있는 최대 출력 토큰 수                          |
| 예시 값           | `256`, `512`, `1024`                                            |
| 변경 시 예상 영향 | 값이 클수록 긴 reasoning 출력이 가능하지만 생성 시간이 증가한다 |
| Excel 기록 위치   | 실험조건 > VLM > max_new_tokens                                 |

VLM은 한 번에 최종 답을 바로 내는 것이 아니라, 토큰을 하나씩 생성한다.

```text
max_new_tokens 증가
→ 긴 reasoning 가능
→ 출력 길이 증가
→ VLM 요청시간 증가

max_new_tokens 감소
→ 출력 짧아짐
→ 응답 빨라짐
→ reasoning이 부족하거나 JSON이 잘릴 수 있음
```

너희 프로젝트에서는 긴 설명보다 최종 JSON 결과가 더 중요하므로, 너무 큰 값은 비효율적일 수 있다.

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- VLM 요청시간 avg
- VLM 실패 수
- 실제 VLM 결과 품질
- JSON 파싱 성공 여부
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/tools/vlm.py
- 함수명/상수명: MAX_NEW_TOKENS, analyze_video(), model.generate()
- line number: action_recognition/tools/vlm.py:19, 91, 164
- 수정 예시: 출력 길이 실험은 MAX_NEW_TOKENS = 512를 256 또는 1024로 변경한다. 실제 적용 지점은 model.generate(..., max_new_tokens=MAX_NEW_TOKENS)이다.
```

---

### 3.10 VLM prompt

| 항목              | 내용                                                       |
| ----------------- | ---------------------------------------------------------- |
| 의미              | VLM에게 어떤 방식으로 판단하고 출력하라고 지시하는 문장    |
| 예시 값           | `reasoning 포함`, `JSON only`, `section/action only`       |
| 변경 시 예상 영향 | prompt에 따라 출력 품질, 출력 길이, 파싱 안정성이 달라진다 |
| Excel 기록 위치   | 실험조건 > VLM > prompt                                    |

prompt는 VLM 결과 품질에 큰 영향을 준다.

예를 들어 다음과 같은 방식이 가능하다.

```text
reasoning 포함
→ 판단 근거 확인 가능
→ 출력 길이 증가
→ 요청시간 증가 가능

JSON only
→ 출력 짧음
→ 파싱 쉬움
→ 판단 근거 확인 어려움

section/action only
→ 가장 단순함
→ 빠를 수 있음
→ 오류 분석이 어려움
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- VLM 요청시간 avg
- VLM 실패 수
- 실제 VLM 결과 품질
- JSON 파싱 성공 여부
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/tools/vlm.py
- 함수명/상수명: analyze_video(), messages, system prompt, user prompt
- line number: action_recognition/tools/vlm.py:91, 123-142
- 수정 예시: reasoning 포함 여부나 JSON only 실험은 messages 내부 system content 또는 user text를 변경한다. 예를 들어 <think>...</think> 요구 문장을 제거하고 "Return only valid JSON inside <answer> tags."처럼 축소할 수 있다.
```

---

### 3.11 VLM 동기/비동기

| 항목              | 내용                                                                                                     |
| ----------------- | -------------------------------------------------------------------------------------------------------- |
| 의미              | VLM 분석을 메인 AI 루프와 같은 흐름에서 처리할지, 별도 worker에서 처리할지                               |
| 예시 값           | `동기`, `비동기`                                                                                         |
| 변경 시 예상 영향 | 동기는 구조가 단순하지만 FPS가 크게 떨어질 수 있고, 비동기는 FPS 유지에 유리하지만 queue 관리가 필요하다 |
| Excel 기록 위치   | 실험조건 > 구조 > vlm 동기, 비동기                                                                       |

동기 방식:

```text
프레임 처리 중 VLM 요청
→ VLM 끝날 때까지 메인 루프 대기
→ FPS 저하 가능
```

비동기 방식:

```text
VLM 작업을 queue에 넣음
→ worker thread가 별도 처리
→ 메인 루프 FPS 유지 가능
→ queue가 쌓일 수 있음
```

현재 프로젝트에서는 VLM이 무겁기 때문에 비동기 구조가 더 적합하다.

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 평균 FPS
- latency avg / p95
- VLM queue size max
- VLM 요청시간 avg
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/pipeline/pipeline.py, action_recognition/utils/vlm_task.py
- 함수명/상수명: run_vlm_analysis(), vlm_queue, vlm_worker(), threading.Thread
- line number: action_recognition/pipeline/pipeline.py:338 / action_recognition/utils/vlm_task.py:14, 17, 77, 84, 92
- 수정 예시: 현재 VLM은 run_vlm_analysis()가 tuple payload를 queue에 넣고 daemon worker thread가 처리하는 비동기 구조다. 동기/비동기 전환용 명시적 설정값은 없음 / 코드 구조 확인 필요. 동기 실험은 pipeline.py에서 run_vlm_analysis() 호출 대신 직접 analyze_video()를 호출하는 별도 실험 브랜치로 분리하는 것을 권장한다.
```

---

### 3.12 프레임 스킵

| 항목              | 내용                                                             |
| ----------------- | ---------------------------------------------------------------- |
| 의미              | 모든 프레임을 처리하지 않고 일정 간격으로 프레임을 건너뛰는 설정 |
| 예시 값           | `1`, `2`, `5`                                                    |
| 변경 시 예상 영향 | 스킵이 커질수록 연산량은 줄지만 행동 순간을 놓칠 수 있다         |
| Excel 기록 위치   | 실험조건 > 구조 > 프레임 스킵                                    |

프레임 스킵은 실시간성을 높이기 위해 사용할 수 있다.

```text
frame skip = 1
→ 모든 프레임 처리
→ 정보 손실 적음
→ 연산량 큼

frame skip = 2
→ 2프레임마다 처리
→ 연산량 감소
→ 약간의 정보 손실 가능

frame skip = 5
→ 5프레임마다 처리
→ 연산량 크게 감소
→ 빠른 행동을 놓칠 가능성 증가
```

실험 시 확인해야 할 주요 지표는 다음과 같다.

```text
- 평균 FPS
- latency avg / p95
- YOLO 추론시간 avg
- Pose 추론시간 avg
- 실제 판단 품질
```

실제 수정 위치:

```text
Codex 확인:
- 파일 경로: action_recognition/main.py, action_recognition/pipeline/pipeline.py
- 함수명/상수명: main(), AIPipeline.process_frame()
- line number: action_recognition/main.py:26-38 / action_recognition/pipeline/pipeline.py:289
- 수정 예시: 현재 프레임 스킵을 제어하는 명시적 설정 없음 / 코드 구조 확인 필요. 실험하려면 main.py의 루프에 FRAME_SKIP = 2 같은 상수를 추가하고 frame_count % FRAME_SKIP == 0일 때만 pipeline.process_frame(frame)을 호출하도록 구현한다. VLM 녹화 FPS는 별도 설정인 self.recorder_fps = 5와 혼동하지 않는다.
```

---

### 3.13 변경 사항

| 항목            | 내용                                               |
| --------------- | -------------------------------------------------- |
| 의미            | 해당 실험에서 baseline 대비 무엇을 바꿨는지 기록   |
| 예시 값         | `VLM 프레임 수 16 → 8`, `max_new_tokens 512 → 256` |
| Excel 기록 위치 | 실험조건 > 변경 사항                               |

변경 사항에는 실험의 핵심 변경 내용을 간단히 기록한다.

예:

```text
baseline
VLM 프레임 수 16 → 8
max_new_tokens 512 → 256
prompt JSON only 적용
YOLOX-n → YOLOX-s
```

---

## 4. 성능지표 정리

본 실험의 리소스 지표는 Grafana 대시보드 기준에 맞춰 CPU, GPU, RAM, VRAM 모두 사용률(%) 중심으로 기록한다.
따라서 Excel에는 MB 단위 사용량이 아니라 5분 구간의 평균 사용률 또는 최대 사용률을 기록한다.

### 4.1 평균 FPS

| 항목            | 내용                                                                |
| --------------- | ------------------------------------------------------------------- |
| 의미            | 5분 실험 구간 동안 AI 파이프라인이 평균적으로 초당 처리한 프레임 수 |
| 값 해석         | 높을수록 좋다                                                       |
| Grafana 위치    | Overview > 평균 FPS                                                 |
| PromQL          | `avg_over_time(ai_fps[5m])`                                         |
| Excel 기록 위치 | 성능지표 > 속도지표 > 평균 FPS                                      |

FPS는 실시간성을 판단하는 핵심 지표이다.

```text
FPS 높음
→ 화면 처리 흐름이 부드러움
→ 실시간성 좋음

FPS 낮음
→ 화면이 끊김
→ 연산량이 시스템에 부담
```

단, FPS만 높다고 좋은 시스템은 아니다.
탐지 품질과 판단 품질도 함께 봐야 한다.

---

### 4.2 latency avg

| 항목            | 내용                                                                                |
| --------------- | ----------------------------------------------------------------------------------- |
| 의미            | 5분 동안 프레임 1개를 처리하는 데 걸린 평균 시간                                    |
| 값 해석         | 낮을수록 좋다                                                                       |
| Grafana 위치    | Pipeline Latency > 전체 프레임 처리 시간(avg)                                       |
| PromQL          | `rate(ai_frame_process_seconds_sum[5m]) / rate(ai_frame_process_seconds_count[5m])` |
| Excel 기록 위치 | 성능지표 > 속도지표 > latency avg                                                   |

전체 latency는 AI 파이프라인의 총 처리 시간을 나타낸다.

```text
latency 낮음
→ 프레임 하나를 빠르게 처리

latency 높음
→ 전체 파이프라인이 느림
```

---

### 4.3 latency p95

| 항목            | 내용                                                                  |
| --------------- | --------------------------------------------------------------------- |
| 의미            | 5분 동안 대부분의 프레임이 이 시간 이하로 처리되었다는 기준값         |
| 값 해석         | 낮을수록 좋다                                                         |
| Grafana 위치    | Pipeline Latency > 전체 프레임 처리 시간(p95)                         |
| PromQL          | `histogram_quantile(0.95, rate(ai_frame_process_seconds_bucket[5m]))` |
| Excel 기록 위치 | 성능지표 > 속도지표 > latency p95                                     |

p95는 순간적인 끊김을 보기 위한 지표이다.

```text
평균 latency는 낮은데 p95가 높음
→ 평소에는 빠르지만 가끔 크게 느려짐
→ 화면 끊김 가능성
```

---

### 4.4 YOLO 추론시간 avg

| 항목            | 내용                                                                            |
| --------------- | ------------------------------------------------------------------------------- |
| 의미            | 5분 동안 YOLO 사람 탐지에 걸린 평균 시간                                        |
| 값 해석         | 낮을수록 좋다                                                                   |
| Grafana 위치    | Pipeline Latency > YOLO 평균 추론 시간                                          |
| PromQL          | `rate(yolo_inference_seconds_sum[5m]) / rate(yolo_inference_seconds_count[5m])` |
| Excel 기록 위치 | 성능지표 > 속도지표 > YOLO 추론시간 avg                                         |

YOLO 추론시간은 사람 탐지 모델의 부담을 보여준다.

```text
YOLO 추론시간 증가
→ 사람 탐지가 병목일 가능성
→ 모델 크기 축소 또는 frame skip 검토
```

---

### 4.5 Pose 추론시간 avg

| 항목            | 내용                                                                            |
| --------------- | ------------------------------------------------------------------------------- |
| 의미            | 5분 동안 MediaPipe Pose 관절 탐지에 걸린 평균 시간                              |
| 값 해석         | 낮을수록 좋다                                                                   |
| Grafana 위치    | Pipeline Latency > Pose 평균 추론 시간                                          |
| PromQL          | `rate(pose_inference_seconds_sum[5m]) / rate(pose_inference_seconds_count[5m])` |
| Excel 기록 위치 | 성능지표 > 속도지표 > Pose 추론시간 avg                                         |

Pose 추론시간은 관절 탐지 단계의 부담을 보여준다.

```text
Pose 추론시간 증가
→ 관절 탐지가 병목일 가능성
```

---

### 4.6 VLM 요청시간 avg

| 항목            | 내용                                                                              |
| --------------- | --------------------------------------------------------------------------------- |
| 의미            | 5분 동안 VLM 분석 1회에 걸린 평균 시간                                            |
| 값 해석         | 낮을수록 좋다                                                                     |
| Grafana 위치    | VLM > VLM 평균 요청 시간                                                          |
| PromQL          | `increase(vlm_request_seconds_sum[5m]) / increase(vlm_request_seconds_count[5m])` |
| Excel 기록 위치 | 성능지표 > 속도지표 > VLM 요청시간 avg                                            |

VLM은 호출 빈도가 낮고 처리 시간이 길기 때문에 `rate`보다 `increase` 기반 평균을 사용한다.

```text
VLM 요청시간 높음
→ 프레임 수, max_new_tokens, prompt, VLM 모델 크기 조정 필요
```

VLM p95는 현재 핵심 Excel 기록 항목에서 제외한다.
VLM은 호출 빈도가 낮고 histogram bucket 설정에 따라 p95 해석이 불안정할 수 있으므로,
실험 기록에는 `VLM 요청시간 avg`를 우선 사용한다.
필요 시 VLM p95는 Grafana 참고용 패널로만 확인한다.

---

### 4.7 GPU 평균 사용률

| 항목            | 내용                                                              |
| --------------- | ----------------------------------------------------------------- |
| 의미            | 5분 동안 GPU가 평균적으로 얼마나 사용되었는지                     |
| 값 해석         | 너무 낮으면 GPU 활용이 부족할 수 있고, 너무 높으면 병목일 수 있다 |
| Grafana 위치    | Resource Usage > GPU 사용률 avg                                   |
| PromQL          | `avg_over_time(gpu_util_percent[5m])`                             |
| Excel 기록 위치 | 성능지표 > 리소스 지표 > GPU 평균 사용률                          |

GPU 사용률은 모델 추론이 GPU에 얼마나 부담을 주는지 보여준다.

```text
GPU 사용률 높음 + FPS 낮음
→ GPU 병목 가능성

GPU 사용률 낮음 + FPS 낮음
→ CPU/전처리/IO 병목 가능성
```

---

### 4.8 VRAM 최대 사용률

| 항목            | 내용                                                 |
| --------------- | ---------------------------------------------------- |
| 의미            | 5분 동안 GPU 메모리 사용률이 가장 높았던 순간의 비율 |
| 값 해석         | 낮을수록 안정적이다                                  |
| Grafana 위치    | Resource Usage > VRAM 사용률 max                     |
| PromQL          | `max_over_time(gpu_memory_percent[5m])`              |
| Excel 기록 위치 | 성능지표 > 리소스 지표 > VRAM 최대 사용률            |

VRAM은 GPU 메모리 사용률을 의미하며, AI 모델 실행 안정성을 판단하는 핵심 지표이다.

```text
VRAM 최대 사용률이 90% 이상
→ GPU 메모리 한계에 가까움
→ OOM 또는 시스템 불안정 위험

VRAM 최대 사용률이 낮음
→ GPU 메모리 여유가 있음
→ 장시간 실행 안정성 측면에서 유리
```

---

### 4.9 RAM 최대 사용률

| 항목            | 내용                                               |
| --------------- | -------------------------------------------------- |
| 의미            | 5분 동안 시스템 RAM을 가장 많이 사용한 순간의 비율 |
| 값 해석         | 낮을수록 안정적이다                                |
| Grafana 위치    | Resource Usage > RAM 사용률 max                    |
| PromQL          | `max_over_time(system_ram_percent[5m])`            |
| Excel 기록 위치 | 성능지표 > 리소스 지표 > RAM 최대 사용률           |

RAM 사용률은 전체 시스템 메모리 압박을 보여준다.

```text
RAM 사용률 높음
→ 장시간 실행 시 시스템 불안정 가능성
```

---

### 4.10 에러 수

| 항목            | 내용                                      |
| --------------- | ----------------------------------------- |
| 의미            | 5분 동안 AI 파이프라인에서 발생한 에러 수 |
| 값 해석         | 낮을수록 좋고, 0이 가장 좋다              |
| Grafana 위치    | Stability > 최근 5분 AI Pipeline Error    |
| PromQL          | `increase(ai_pipeline_error_total[5m])`   |
| Excel 기록 위치 | 성능지표 > 안정성 지표 > 에러 수          |

에러 수는 안정성 판단 지표이다.

```text
에러 수 0
→ 해당 조건에서 안정적으로 실행됨

에러 수 증가
→ 해당 조건은 안정성 문제가 있을 수 있음
```

---

### 4.11 queue size max

| 항목            | 내용                                            |
| --------------- | ----------------------------------------------- |
| 의미            | 5분 동안 VLM queue가 가장 많이 쌓인 순간의 크기 |
| 값 해석         | 낮을수록 좋다                                   |
| Grafana 위치    | VLM > 최대 VLM Queue 크기                       |
| PromQL          | `max_over_time(vlm_queue_size[5m])`             |
| Excel 기록 위치 | 성능지표 > 안정성 지표 > queue size max         |

queue size는 VLM 처리 속도가 작업 생성 속도를 따라가는지 확인하는 지표이다.

```text
queue size가 계속 증가
→ VLM 병목
→ 프레임 수, max_new_tokens, VLM 호출 빈도 조정 필요
```

---

### 4.12 후보섹션 최고 score

| 항목            | 내용                                             |
| --------------- | ------------------------------------------------ |
| 의미            | 5분 동안 후보섹션 점수 중 가장 높게 나온 값      |
| 값 해석         | 높을수록 후보섹션 판단 확신이 높다고 볼 수 있다  |
| Grafana 위치    | Detection & Candidate Logic > 최고 후보섹션 점수 |
| PromQL          | `max_over_time(top_section_score[5m])`           |
| Excel 기록 위치 | 성능지표 > 판단 품질 지표 > 후보섹션 최고 score  |

후보섹션 score는 벡터 기반 후보섹션 판단의 확신도를 보여준다.

단, score가 높다고 무조건 정답인 것은 아니다.
실제 영상과 함께 수동으로 검증해야 한다.

---

### 4.13 후보섹션 score gap

| 항목            | 내용                                                    |
| --------------- | ------------------------------------------------------- |
| 의미            | 5분 동안 1등 후보와 2등 후보의 점수 차이가 가장 컸던 값 |
| 값 해석         | 높을수록 후보섹션 판단이 명확하다고 볼 수 있다          |
| Grafana 위치    | Detection & Candidate Logic > Score Gap                 |
| PromQL          | `max_over_time(candidate_score_gap[5m])`                |
| Excel 기록 위치 | 성능지표 > 판단 품질 지표 > 후보섹션 score gap          |

score gap은 후보섹션 판단의 명확성을 나타낸다.

```text
score gap 큼
→ 1등 후보가 2등보다 확실히 앞섬

score gap 작음
→ 후보섹션 판단이 애매함
```

---

### 4.14 평가

| 항목            | 내용                                                                   |
| --------------- | ---------------------------------------------------------------------- |
| 의미            | 실험 결과에 대한 최종 수동 평가                                        |
| 예시 값         | `적합`, `부적합`, `속도 좋음/품질 낮음`, `VLM 느림`, `후보섹션 불안정` |
| Grafana 위치    | 없음                                                                   |
| PromQL          | 없음                                                                   |
| Excel 기록 위치 | 성능지표 > 평가                                                        |

평가는 숫자 지표만으로 판단하기 어려운 내용을 사람이 직접 기록하는 항목이다.

예:

```text
FPS는 높지만 VLM 결과가 틀림
→ 속도는 좋으나 판단 품질 부족

VLM 정확도는 좋지만 queue가 계속 쌓임
→ 판단 품질은 좋으나 운영성 부족
```

---

## 5. Grafana PromQL 정리

본 실험은 5분 기준으로 기록한다.

| 항목                | PromQL                                                                              |
| ------------------- | ----------------------------------------------------------------------------------- |
| 평균 FPS            | `avg_over_time(ai_fps[5m])`                                                         |
| latency avg         | `rate(ai_frame_process_seconds_sum[5m]) / rate(ai_frame_process_seconds_count[5m])` |
| latency p95         | `histogram_quantile(0.95, rate(ai_frame_process_seconds_bucket[5m]))`               |
| YOLO 추론시간 avg   | `rate(yolo_inference_seconds_sum[5m]) / rate(yolo_inference_seconds_count[5m])`     |
| Pose 추론시간 avg   | `rate(pose_inference_seconds_sum[5m]) / rate(pose_inference_seconds_count[5m])`     |
| VLM 요청시간 avg    | `increase(vlm_request_seconds_sum[5m]) / increase(vlm_request_seconds_count[5m])`   |
| CPU 평균 사용률     | `avg_over_time(system_cpu_percent[5m])`                                             |
| GPU 평균 사용률     | `avg_over_time(gpu_util_percent[5m])`                                               |
| VRAM 최대 사용률    | `max_over_time(gpu_memory_percent[5m])`                                             |
| RAM 최대 사용률     | `max_over_time(system_ram_percent[5m])`                                             |
| 에러 수             | `increase(ai_pipeline_error_total[5m])`                                             |
| VLM 실패 수         | `increase(vlm_error_total[5m])`                                                     |
| queue size max      | `max_over_time(vlm_queue_size[5m])`                                                 |
| 후보섹션 최고 score | `max_over_time(top_section_score[5m])`                                              |
| 후보섹션 score gap  | `max_over_time(candidate_score_gap[5m])`                                            |

---

## 6. 실험 진행 방법

1. 기준 설정을 정한다.
2. AI 앱, Prometheus, Grafana를 실행한다.
3. 변경 조건을 하나만 적용한다.
4. 5분 동안 동일한 조건으로 실행한다.
5. Grafana에서 5분 기준 통계값을 확인한다.
6. Excel에 실험조건과 성능지표를 기록한다.
7. 실제 영상 결과와 VLM 결과를 확인해 평가를 작성한다.
8. 다음 실험에서는 하나의 조건만 바꿔 반복한다.

---

## 7. 추천 실험 순서

### 1단계: Baseline 측정

현재 설정을 기준값으로 기록한다.

### 2단계: VLM 프레임 수 변경

예:

```text
16 → 8 → 32
```

확인 지표:

```text
VLM 요청시간 avg
VRAM 최대 사용률
queue size max
평가
```

### 3단계: VLM max_new_tokens 변경

예:

```text
512 → 256 → 1024
```

확인 지표:

```text
VLM 요청시간 avg
VLM 실패 수
평가
```

### 4단계: VLM prompt 변경

예:

```text
reasoning 포함
JSON only
```

확인 지표:

```text
VLM 요청시간 avg
VLM 실패 수
평가
```

### 5단계: YOLO 모델/크기 변경

예:

```text
yolox-n → yolox-s
```

확인 지표:

```text
평균 FPS
YOLO 추론시간 avg
GPU 평균 사용률
VRAM 최대 사용률
평가
```

### 6단계: Pose confidence threshold 변경

예:

```text
0.3 → 0.5 → 0.7
```

확인 지표:

```text
Pose 추론시간 avg
후보섹션 최고 score
후보섹션 score gap
평가
```

### 7단계: 후보섹션 조건 변경

예:

```text
top-k 변경
threshold 변경
벡터 가중치 변경
거리 계산 방식 변경
```

확인 지표:

```text
후보섹션 최고 score
후보섹션 score gap
VLM 요청시간 avg
평가
```

### 8단계: 프레임 스킵 변경

예:

```text
1 → 2 → 5
```

확인 지표:

```text
평균 FPS
latency avg
latency p95
평가
```

---

## 8. 주의사항

후보섹션 계산 시간(candidate_section_seconds)은 현재 Grafana에서 No data가 발생할 수 있으므로 핵심 실험 기록 항목에서는 제외한다.
추후 metric 수집이 정상화되면 별도 성능지표로 추가한다.

- FPS, GPU 사용률, RAM 사용률 같은 순간값을 Excel에 기록하지 않는다.
- Excel에는 5분 구간 기준 통계값을 기록한다.
- 한 번에 하나의 조건만 변경한다.
- VLM은 호출 빈도가 낮기 때문에 평균 요청시간은 `increase` 기반 PromQL을 사용한다.
- 후보섹션 score와 score gap은 Grafana에서 5분 구간 max 값을 기록하되, 실제 정답 여부는 반드시 영상으로 수동 확인한다.
- timeout 수는 현재 별도 metric이 없다면 기록하지 않는다.
- dropped frame은 현재 구현되어 있지 않다면 기록하지 않는다.
- 실험 중 Prometheus, Grafana, AI 앱 중 하나라도 꺼지면 해당 실험 데이터는 신뢰하기 어렵다.
- VRAM 사용률이 한계에 가까운 조건은 장시간 실행 시 불안정할 수 있다.

---

## 9. 최종 평가 기준

최종적으로 좋은 설정은 단일 지표만으로 결정하지 않는다.

아래 기준을 종합해서 판단한다.

```text
1. 평균 FPS가 충분히 높은가?
2. latency avg/p95가 낮고 안정적인가?
3. YOLO/Pose/VLM 중 특정 단계가 과도하게 느리지 않은가?
4. CPU/GPU/RAM/VRAM 사용률이 장시간 실행 가능한 수준인가?
5. VLM queue가 계속 쌓이지 않는가?
6. 에러가 발생하지 않는가?
7. 후보섹션 score와 score gap이 안정적인가?
8. 실제 영상 기준으로 VLM 판단 결과가 맞는가?
```

실험 결과 예시:

```text
VLM 프레임 수를 16에서 8로 줄였을 때
VLM 요청시간과 VRAM 사용률은 감소했지만,
행동 판단이 불안정해졌다면 최종 설정으로는 부적합할 수 있다.
```

반대로:

```text
VLM 프레임 수를 줄여도 결과 품질이 유지되고
FPS, VLM 요청시간, VRAM 사용률이 개선된다면
해당 설정은 현재 환경에 더 적합하다고 판단할 수 있다.
```

