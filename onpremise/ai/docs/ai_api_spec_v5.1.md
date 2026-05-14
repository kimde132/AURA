아래 부분들만 수정하면 돼.
기존 문서 구조나 역할 분리는 그대로 유지하고, 필요한 부분만 바꾼 버전으로 정리할게.

---

# 수정 사항 정리

## 1. `ZONE_EXIT` → `PLOTTER_EXIT` 변경

전체 문서에서 아래 표현 변경:

| 기존             | 수정                |
| ---------------- | ------------------- |
| `ZONE_EXIT`      | `PLOTTER_EXIT`      |
| Zone 이탈        | Plotter 이탈        |
| Zone 이탈 이벤트 | Plotter 이탈 이벤트 |

---

# 2. 역할 분리 섹션 수정

기존:

```text
- 고정 카메라 영상 기반 이벤트 감지 (PLOTTER_ENTER / ZONE_EXIT)
```

수정:

```text
- 고정 카메라 영상 기반 이벤트 감지 (PLOTTER_ENTER / PLOTTER_EXIT)
```

---

기존:

```text
- ZONE_EXIT 수신 시 일시정지된 큐 재개
```

수정:

```text
- PLOTTER_EXIT 수신 시 현재 인원 상태 재확인 후 일시정지된 큐 재개
```

---

# 3. API 목록 수정

기존:

```text
POST /event/access | Zone 이탈/선반 접근 이벤트 및 인원수 전달
```

수정:

```text
POST /event/access | Plotter 접근/이탈 이벤트 및 인원수 전달
```

---

# 4. 이벤트 전달 API 목적 수정

기존:

```text
출입 이력 기록
Zone 이탈(ZONE_EXIT) 이력을 클라우드 백엔드에 relay하여 누적합니다.
```

수정:

```text
출입 이력 기록

단순 Zone 통과는 출입 기록으로 사용하지 않습니다.

PLOTTER_ENTER 이후 발생한 PLOTTER_EXIT만
유효 접근 이력으로 간주하며,
해당 plotter가 속한 zone의 접근 카운트를 증가시킵니다.

즉:

- 단순 이동/통과는 카운팅하지 않음
- 실제 선반 접근 후 이탈한 경우만 집계
```

---

# 5. event_type 표 수정

기존:

| event_type      | 설명           |
| --------------- | -------------- |
| `PLOTTER_ENTER` | 선반 접근 확정 |
| `ZONE_EXIT`     | Zone 이탈 확정 |

수정:

| event_type      | 설명                   |
| --------------- | ---------------------- |
| `PLOTTER_ENTER` | 선반 접근 확정         |
| `PLOTTER_EXIT`  | 선반 접근 후 이탈 확정 |

---

# 6. Request Body 예시 수정

기존:

```json
{
  "event_type": "ZONE_EXIT",
  "camera_id": "fixed-camera-01",
  "plotter_id": null,
  "current_person_count": 0,
  "timestamp": "2026-05-13T06:30:05Z"
}
```

수정:

```json
{
  "event_type": "PLOTTER_EXIT",
  "camera_id": "fixed-camera-01",
  "plotter_id": "plotter-01",
  "current_person_count": 0,
  "timestamp": "2026-05-13T06:30:05Z"
}
```

---

# 7. Request 필드 설명 수정

기존:

```text
plotter_id | ZONE_EXIT 시 null 가능
```

수정:

```text
plotter_id | 접근/이탈 대상 plotter 식별자
```

---

# 8. event_type 처리 정책 수정

기존:

| event_type      | 설명           | Device Control API 처리                                 |
| --------------- | -------------- | ------------------------------------------------------- |
| `PLOTTER_ENTER` | 선반 접근 확정 | 인원 캐시 갱신 + 클라우드 relay + 딜레이 후 스캔 트리거 |
| `ZONE_EXIT`     | Zone 이탈 확정 | 인원 캐시 갱신 + 클라우드 relay + 일시정지 큐 재개      |

수정:

| event_type      | 설명                   | Device Control API 처리                                 |
| --------------- | ---------------------- | ------------------------------------------------------- |
| `PLOTTER_ENTER` | 선반 접근 확정         | 인원 캐시 갱신 + 클라우드 relay + 딜레이 후 스캔 트리거 |
| `PLOTTER_EXIT`  | 선반 접근 후 이탈 확정 | 인원 캐시 갱신 + 클라우드 relay + 이동 가능 여부 재판단 |

---

# 9. 가장 중요한 정책 설명 추가

이 부분은 이벤트 API 목적 아래쪽이나
사람 감지 처리 정책 아래쪽에 추가 추천.

추가 내용:

```text
중요:
PLOTTER_EXIT 발생 시 즉시 장비를 동작시키는 것은 아닙니다.

Device Control API는 이벤트와 함께 전달받은
current_person_count 값을 기준으로
실제 이동 가능 여부를 판단합니다.

즉:

PLOTTER_EXIT 발생
→ current_person_count 확인

current_person_count > 0
→ 아직 사람이 남아 있음
→ 이동 보류 유지

current_person_count == 0
→ 사람이 모두 이탈
→ 이동 가능
→ 일시정지된 작업 재개
```

---

# 10. 단순 통과 허용 정책 추가

현재 문서 의도상 이 내용 매우 중요함.

추가 추천 위치:

- "출입 이력 기록" 설명 아래
- 또는 "사람 감지 처리 정책" 아래

추가 문구:

```text
단순히 Zone을 지나가는 사람은
장비 동작 차단 대상으로 간주하지 않습니다.

장비 동작 차단은
특정 plotter에 실제 접근 중인 경우에만 적용됩니다.

즉:

- 단순 이동/통행 → 장비 동작 가능
- 특정 plotter 접근 중 → 장비 동작 제한
- 장비 동작 중 접근 발생 → 현재 작업 완료 후 home 복귀 및 일시정지
```

---

# 11. 탐색 중 사람 감지 흐름 수정

기존:

```text
이후 ZONE_EXIT 수신
→ 일시정지된 큐 재개
```

수정:

```text
이후 PLOTTER_EXIT 수신
→ current_person_count 재확인
→ 0명일 경우 일시정지된 큐 재개
```

---

# 12. 마지막 정리 섹션 수정

기존:

```text
POST /event/access
  - Zone 이탈/선반 접근 이벤트 전달 (PLOTTER_ENTER / ZONE_EXIT)
```

수정:

```text
POST /event/access
  - Plotter 접근/이탈 이벤트 전달 (PLOTTER_ENTER / PLOTTER_EXIT)
```

---

이 정도만 수정하면 현재 문서 구조를 유지하면서도:

```text
- 단순 통행은 무시
- 실제 선반 접근만 추적
- 안전 판단은 current_person_count 기반
- 접근 종료(PLOTTER_EXIT)는 이동 가능 여부 재판단 트리거
```

라는 현재 정책이 정확하게 반영돼.


