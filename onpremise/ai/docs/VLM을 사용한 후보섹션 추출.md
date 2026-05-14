# VLM 기반 후보 섹션 선정 로직 정리

## 1. 전체 목적

본 로직의 목적은 사람이 선반과 상호작용한 후, 실제 재고 변화가 발생했을 가능성이 있는 후보 섹션을 선정하는 것이다.

후보 섹션 선정에서는 정확히 하나의 섹션을 맞히는 것보다, 실제 변화가 발생한 섹션이 후보에서 누락되지 않도록 하는 것을 우선한다.

따라서 최종 후보 섹션은 MediaPipe 기반 후보와 VLM 기반 후보를 함께 활용하여 결정한다.

---

## 2. 전체 처리 흐름

```text
YOLO 사람 감지
        ↓
선반 plotter 진입 여부 판단
        ↓
VideoRecorder 녹화 시작
        ↓
YOLO + MediaPipe Pose로 접근/상호작용 여부 판단
        ↓
MediaPipe 관절 좌표 기반 섹션 점수 누적
        ↓
사람이 plotter에서 이탈
        ↓
이벤트 영상 저장
        ↓
MediaPipe 기반 후보 섹션 산출
        ↓
VLM 분석 요청
        ↓
VLM 후보 섹션 / 가려짐 정도 / 탐색 전략 반환
        ↓
MediaPipe 후보와 VLM 후보 병합
        ↓
최종 후보 섹션 확정
```

---

## 3. 단계별 상세 로직

## 3.1 YOLO 기반 사람 감지

YOLO는 프레임에서 사람을 감지하는 역할을 한다.

감지된 사람의 bounding box가 선반 plotter 영역과 겹치는지 확인한다.

```text
사람 bbox ∩ 선반 plotter != empty
```

위 조건을 만족하면 사람이 선반 영역에 진입한 것으로 판단한다.

### 역할

- 선반 plotter 진입 감지
- 이벤트 시작 조건 판단
- 녹화 시작 트리거 제공

---

## 3.2 선반 plotter 진입 시 녹화 시작

사람이 선반 plotter에 진입하면 `VideoRecorder`가 이벤트 영상을 녹화하기 시작한다.

이 영상은 이후 VLM이 분석할 입력 데이터로 사용된다.

### 목적

실시간 프레임 전체를 VLM에 바로 넣지 않고, 사람이 선반과 상호작용한 구간만 짧은 영상으로 저장한 뒤 후처리 분석하기 위함이다.

---

## 3.3 YOLO + MediaPipe Pose 기반 접근/상호작용 판단

사람이 plotter에 들어온 이후에는 YOLO와 MediaPipe Pose를 함께 사용하여 사람이 실제로 선반에 접근하거나 상호작용했는지 판단한다.

MediaPipe Pose는 사람의 주요 관절 좌표를 추출한다.

주요 관절 예시는 다음과 같다.

```text
shoulder
elbow
wrist
```

이 관절 좌표를 기반으로 손이나 팔이 선반 section과 가까워졌는지, 선반 방향으로 움직였는지 확인한다.

### 역할

- 사람이 단순히 지나간 것인지 판단
- 실제 선반 접근/상호작용 여부 판단
- section별 점수 계산을 위한 관절 좌표 제공

---

## 3.4 MediaPipe 기반 section 점수 누적

MediaPipe에서 추출한 관절 좌표를 사용하여 section별 점수를 계산한다.

예를 들어 다음 요소를 활용할 수 있다.

```text
손목 좌표가 section 내부에 있는지
손목과 section 중심 간 거리
어깨 → 손목 방향 벡터
팔꿈치/손목의 움직임 방향
section과 사람 bbox의 상대 위치
```

각 프레임마다 section별 점수를 누적하고, 이벤트가 끝난 뒤 점수가 높은 section을 MediaPipe 후보 섹션으로 선정한다.

### 예시

```json
{
  "A-1": 0.82,
  "A-2": 0.76,
  "B-1": 0.31
}
```

이 경우 `A-1`, `A-2`가 MediaPipe 기반 후보 섹션이 될 수 있다.

---

## 3.5 plotter 이탈 감지

사람 bbox가 더 이상 선반 plotter와 겹치지 않으면 plotter에서 이탈한 것으로 판단한다.

이때 다음 조건을 함께 확인한다.

```text
사람이 plotter에 진입했는가?
접근/상호작용이 있었는가?
녹화된 이벤트 영상이 있는가?
```

조건을 만족하면 이벤트 영상을 저장하고 VLM 분석 큐에 넣는다.

---

## 3.6 이벤트 영상 저장

plotter 이탈 시점에 녹화를 종료하고, 사람이 선반과 상호작용한 구간의 영상을 저장한다.

이 영상은 VLM worker가 비동기로 분석한다.

### 저장 목적

- VLM 분석 입력
- 추후 디버깅 및 결과 검증
- 실험 로그 관리

---

## 3.7 VLM 분석 요청

저장된 이벤트 영상은 VLM task queue에 추가된다.

VLM은 전체 영상을 그대로 분석하지 않고, 영상에서 일부 대표 프레임을 샘플링하여 분석한다.

예시:

```text
전체 영상 → 최대 16프레임 균등 샘플링 → VLM 입력
```

이를 통해 VLM 연산 비용을 줄이면서도 영상 전체 흐름을 어느 정도 반영한다.

---

## 3.8 VLM의 역할

VLM은 최종 정답 section을 단독으로 결정하지 않는다.

VLM의 역할은 다음과 같다.

```text
1. 사람이 선반과 상호작용했는지 판단
2. pickup / restock / None 행동 분류
3. 재고 변화 가능성이 있는 후보 section 제안
4. 손/팔 가려짐 정도 판단
5. 후보 section을 얼마나 확장할지 search_strategy 제안
```

즉, VLM은 다음 역할을 수행한다.

```text
후보 섹션 제안기
+
가려짐 판단기
+
탐색 전략 결정 보조기
```

---

## 3.9 VLM 출력 스키마

VLM은 아래와 같은 JSON 형식으로 결과를 반환한다.

```json
{
  "action": "pickup",
  "candidate_sections": ["A-1", "A-2"],
  "occlusion_level": "medium",
  "search_strategy": "expand_candidates",
  "confidence": 0.72,
  "reason": "The hand is partially hidden but appears to interact near sections A-1 and A-2."
}
```

### 필드 설명

| 필드                 | 설명                                    |
| -------------------- | --------------------------------------- |
| `action`             | `pickup`, `restock`, `None` 중 하나     |
| `candidate_sections` | VLM이 판단한 후보 section 목록          |
| `occlusion_level`    | 손/팔 가려짐 정도                       |
| `search_strategy`    | 최종 후보를 어떻게 확장할지에 대한 전략 |
| `confidence`         | VLM 판단 신뢰도                         |
| `reason`             | 판단 근거 요약                          |

---

## 3.10 action 기준

| 값        | 의미                                                        |
| --------- | ----------------------------------------------------------- |
| `pickup`  | 사람이 선반에서 물건을 가져간 것으로 보이는 경우            |
| `restock` | 사람이 선반에 물건을 보충하거나 올려놓은 것으로 보이는 경우 |
| `None`    | 선반 상호작용이 없거나 행동이 불명확한 경우                 |

`action`이 `None`이면 VLM 후보 섹션은 비어 있어야 하며, 기본적으로 `search_strategy`는 `ignore`가 된다.

---

## 3.11 occlusion_level 기준

| 값       | 의미                                                                |
| -------- | ------------------------------------------------------------------- |
| `low`    | 손/팔이 충분히 보여 상호작용 section을 대략 특정 가능               |
| `medium` | 손/팔 일부가 가려졌지만 상호작용 영역을 어느 정도 추정 가능         |
| `high`   | 손/팔이 심하게 가려져 상호작용 section을 안정적으로 특정하기 어려움 |

중요한 점은 한쪽 팔이 안 보인다는 이유만으로 `high`로 판단하지 않는 것이다.

`high`는 실제 상호작용한 손/팔 또는 affected section을 특정하기 어려운 경우에만 사용한다.

---

## 3.12 search_strategy 기준

| 값                  | 의미                                               |
| ------------------- | -------------------------------------------------- |
| `use_candidates`    | MediaPipe/VLM 후보 섹션만 검사                     |
| `expand_candidates` | 후보 섹션 주변 인접 섹션까지 확장                  |
| `scan_overlap_area` | 사람 bbox와 선반 영역이 겹친 section 중심으로 검사 |
| `scan_all_sections` | 위치 특정이 어려우므로 해당 선반 전체 section 검사 |
| `ignore`            | 상호작용이 없으므로 VLM 후보를 사용하지 않음       |

---

## 4. 최종 후보 섹션 병합 로직

최종 후보 섹션은 MediaPipe 후보와 VLM 후보를 병합하여 결정한다.

기본 원칙은 다음과 같다.

```text
final_candidates = MediaPipe 후보 ∪ VLM 후보
```

다만 VLM의 `search_strategy`에 따라 후보 범위를 확장한다.

---

## 4.1 ignore

```text
VLM action == None
또는 search_strategy == ignore
```

이 경우 VLM 후보는 사용하지 않는다.

단, MediaPipe에서 이미 강한 후보가 존재한다면 해당 후보는 유지한다.

```text
final_candidates = pose_candidates
```

---

## 4.2 use_candidates

VLM이 후보 섹션을 비교적 명확하게 판단한 경우이다.

```text
final_candidates = pose_candidates ∪ vlm_candidate_sections
```

---

## 4.3 expand_candidates

후보 section은 보이지만 인접 section 가능성도 있는 경우이다.

```text
final_candidates = pose_candidates
                 ∪ vlm_candidate_sections
                 ∪ neighbor_sections
```

예시:

```text
후보: A-2
확장 후보: A-1, A-2, A-3
```

---

## 4.4 scan_overlap_area

손/팔이 일부 가려졌지만, 사람의 몸이나 팔이 선반의 특정 영역과 겹치는 경우이다.

이 경우 사람 bbox와 section bbox의 겹침 정도를 기준으로 후보 section을 추가한다.

```text
final_candidates = pose_candidates
                 ∪ vlm_candidate_sections
                 ∪ overlap_sections
```

현재 bbox 기반 overlap 계산이 없다면 임시로 `expand_candidates`와 동일하게 처리할 수 있다.

---

## 4.5 scan_all_sections

상호작용은 있었지만 손/팔이 심하게 가려져 위치를 특정하기 어려운 경우이다.

이 경우 누락 방지를 위해 해당 선반의 모든 section을 후보로 설정한다.

```text
final_candidates = all_sections_in_shelf
```

---

## 5. 최종 후보 선정 예시

## 예시 1. 관절이 잘 보이는 경우

### MediaPipe 결과

```json
{
  "pose_candidates": ["A-2"]
}
```

### VLM 결과

```json
{
  "action": "pickup",
  "candidate_sections": ["A-2", "A-3"],
  "occlusion_level": "low",
  "search_strategy": "use_candidates",
  "confidence": 0.81
}
```

### 최종 후보

```json
{
  "final_candidates": ["A-2", "A-3"]
}
```

---

## 예시 2. 일부 가려짐이 있는 경우

### MediaPipe 결과

```json
{
  "pose_candidates": ["A-2"]
}
```

### VLM 결과

```json
{
  "action": "pickup",
  "candidate_sections": ["A-2"],
  "occlusion_level": "medium",
  "search_strategy": "expand_candidates",
  "confidence": 0.68
}
```

### 최종 후보

```json
{
  "final_candidates": ["A-1", "A-2", "A-3"]
}
```

---

## 예시 3. 팔이 심하게 가려진 경우

### MediaPipe 결과

```json
{
  "pose_candidates": []
}
```

### VLM 결과

```json
{
  "action": "pickup",
  "candidate_sections": [],
  "occlusion_level": "high",
  "search_strategy": "scan_all_sections",
  "confidence": 0.54
}
```

### 최종 후보

```json
{
  "final_candidates": ["A-1", "A-2", "A-3", "A-4"]
}
```

---

## 예시 4. VLM은 상호작용 없음, MediaPipe 후보 있음

### MediaPipe 결과

```json
{
  "pose_candidates": ["B-1"]
}
```

### VLM 결과

```json
{
  "action": "None",
  "candidate_sections": [],
  "occlusion_level": "low",
  "search_strategy": "ignore",
  "confidence": 0.42
}
```

### 최종 후보

```json
{
  "final_candidates": ["B-1"]
}
```

MediaPipe가 이미 강한 후보를 산출했다면 VLM이 `None`이라고 판단해도 MediaPipe 후보는 유지한다.

---

## 6. 결과 저장

VLM 분석 결과는 다음 파일로 저장한다.

```text
results/<video_name>.txt
results/<video_name>.json
results/<video_name>_candidate_merge.json
```

### 원본 응답

```text
results/<video_name>.txt
```

VLM이 생성한 원본 응답 전체를 저장한다.

### 정규화된 VLM 결과

```text
results/<video_name>.json
```

프롬프트 결과를 파싱하고, 새 스키마에 맞게 정규화한 결과를 저장한다.

### 최종 후보 병합 결과

```text
results/<video_name>_candidate_merge.json
```

MediaPipe 후보, VLM 후보, 최종 후보 병합 결과를 저장한다.

---

## 7. 설계 원칙

## 7.1 Recall 우선

재고 변화 감지에서는 실제 변화가 발생한 section이 후보에서 빠지는 것이 가장 큰 문제이다.

따라서 후보 섹션 선정에서는 precision보다 recall을 우선한다.

```text
조금 더 많이 검사하더라도 실제 변화 section을 누락하지 않는 것이 중요하다.
```

---

## 7.2 VLM 단독 판단 금지

VLM은 환경에 따라 결과가 달라질 수 있으므로 단독 정답 결정자로 사용하지 않는다.

```text
VLM = 후보 확장 및 예외 상황 보조
MediaPipe = 관절 좌표 기반 정량 후보
```

---

## 7.3 MediaPipe 후보 보존

VLM이 `None`을 반환하더라도 MediaPipe에서 강한 후보가 있다면 이를 무조건 삭제하지 않는다.

이는 VLM 오판으로 인한 후보 누락을 방지하기 위함이다.

---

## 7.4 가려짐 상황 단계적 대응

관절이 보이지 않는다고 바로 전체 section을 검사하지 않는다.

대신 아래 순서로 확장한다.

```text
후보 섹션 사용
→ 후보 주변 확장
→ 겹친 영역 검사
→ 전체 section 검사
```

---

## 8. 향후 개선 사항

## 8.1 section id 체계 정리

현재 section id가 `A-1`, `B-1`처럼 문자열 기반일 경우, 숫자만 추출하면 서로 다른 section이 같은 번호로 충돌할 수 있다.

따라서 최종 후보 section은 문자열 label 기반으로 유지하는 것이 안전하다.

```json
{
  "candidate_sections": ["A-1", "B-1"]
}
```

---

## 8.2 scan_overlap_area 구현

현재 `scan_overlap_area`가 bbox 기반으로 완전히 구현되어 있지 않다면, 추후 사람 bbox와 section bbox의 overlap을 계산해야 한다.

예시 기준:

```text
person_bbox와 section_bbox가 일정 비율 이상 겹치면 해당 section을 후보로 추가
```

---

## 8.3 실제 재고 변화 검사 로직과 연결

현재 VLM 결과가 파일로만 저장된다면, 이후에는 `final_candidates`가 실제 재고 변화 검사 API 또는 후속 분석 로직으로 전달되도록 연결해야 한다.

---

## 8.4 FPS 제한 및 연산 최적화

YOLO, MediaPipe, VLM을 모두 사용하는 경우 연산 부하가 크기 때문에 추론 FPS 제한이 필요하다.

예상 방향:

```text
YOLO: 5~10 FPS
MediaPipe Pose: 10~15 FPS
VLM: 이벤트 종료 후 비동기 분석
```

---

## 9. 최종 요약

본 로직은 YOLO로 사람의 선반 plotter 진입을 감지하고, MediaPipe Pose로 관절 기반 후보 section 점수를 계산한 뒤, plotter 이탈 후 저장된 이벤트 영상을 VLM으로 분석하여 후보 section을 보완하는 구조이다.

최종 후보 section은 MediaPipe 후보와 VLM 후보를 합집합으로 병합하며, VLM의 `search_strategy`에 따라 인접 section, 겹친 영역, 전체 section까지 확장할 수 있다.

핵심 목적은 단일 section을 정확히 맞히는 것이 아니라, 실제 재고 변화가 발생한 section이 후보에서 누락되지 않도록 하는 것이다.


