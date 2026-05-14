# AI 서버 ↔ Device Control API 연동 API 명세서

> 목적: AI 서버가 감지한 이벤트와 장비 이동 요청을 Device Control API로 전달하기 위한 API 연동 초안입니다.  
> 본 문서는 구현 코드가 아니라, 웹/AI/장치제어 파트 간 요청·응답 형식과 역할을 맞추기 위한 문서입니다.

---

# 1. 전체 구조

```text
AI 서버
  │
  ├─ POST /event/access
  │   └─ Plotter/Zone 이벤트 전달
  │
  └─ POST /set-position
      └─ 특정 section 이동 요청
          │
          ▼
Device Control API
  │
  ├─ 클라우드 백엔드 relay
  ├─ 장비 이동 가능 여부 판단
  └─ Jetson / 하드웨어 이동 명령 전달
```

---

# 2. 역할 분리

## AI 서버

AI 서버는 판단 정보를 생성합니다.

- Plotter 접근 감지
- Zone 이탈 감지
- 재고 변화 가능 section 판단
- 특정 section 이동 요청

## Device Control API

Device Control API는 실행과 중계 역할을 담당합니다.

- AI 서버 요청 수신
- 클라우드 백엔드로 이벤트 relay
- 현재 Plotter 인원수 기준으로 장비 이동 가능 여부 판단
- Jetson 또는 하드웨어 제어 서버로 이동 명령 전달

---

# 3. API 목록

| API                  | 목적                          |
| -------------------- | ----------------------------- |
| `POST /event/access` | AI 이벤트 전달                |
| `POST /set-position` | 특정 section 위치로 이동 요청 |

---

# 4. 이벤트 전달 API

## 4-1. Endpoint

```http
POST /event/access
```

---

## 4-2. 목적

AI 서버가 감지한 Plotter/Zone 이벤트를 Device Control API로 전달합니다.

---

## 4-3. Request Body 예시

### Plotter 접근 이벤트

```json
{
  "event_type": "PLOTTER_ENTER",
  "camera_id": "fixed-camera-01",
  "plotter_id": "plotter-03",
  "timestamp": "2026-05-12T15:30:05+09:00"
}
```

### Zone 이탈 이벤트

```json
{
  "event_type": "ZONE_EXIT",
  "camera_id": "fixed-camera-01",
  "plotter_id": null,
  "timestamp": "2026-05-12T15:30:00+09:00"
}
```

---

## 4-4. Request 필드 설명

| 필드명       | 타입   | 필수 여부 | 설명             |
| ------------ | ------ | --------- | ---------------- | -------------------------------------------- |
| `event_type` | string | 필수      | 이벤트 종류      |
| `camera_id`  | string | 필수      | 카메라 식별자    |
| `plotter_id` | string | null      | 조건부           | Plotter ID. Zone 이탈 이벤트에서는 null 가능 |
| `timestamp`  | string | 필수      | 이벤트 발생 시각 |

---

## 4-5. event_type 허용값

| event_type      | 설명              |
| --------------- | ----------------- |
| `PLOTTER_ENTER` | Plotter 접근 확정 |
| `ZONE_EXIT`     | Zone 이탈 확정    |

---

# 5. zone_id 처리 방식

AI 서버는 `zone_id`를 직접 보내지 않습니다.

현재 구조에서는 백엔드가 아래 정보를 기준으로 zone과 section을 매핑합니다.

```text
camera_id + plotter_id
→ zone_id
→ section_id
```

따라서 AI 서버는 다음 값만 전송합니다.

```text
camera_id
plotter_id
```

`zone_id`, `section_id`는 백엔드 또는 Device Control API 쪽에서 매핑합니다.

---

# 6. 이벤트 API Response

## 성공

```json
{
  "success": true,
  "message": "event received"
}
```

## 실패

```json
{
  "success": false,
  "message": "invalid request"
}
```

---

# 7. Section 이동 API

## 7-1. Endpoint

```http
POST /set-position
```

---

## 7-2. 목적

AI 서버가 특정 section 검사가 필요하다고 판단했을 때, Device Control API에 해당 section 위치로 이동 요청을 보냅니다.

또한 장비 이동 시 안전 확인을 위해 현재 Plotter 내 남아 있는 인원수를 함께 전달합니다.

예시:

```text
AI 분석 결과 Section 3 검사 필요
→ 현재 Plotter 내 인원수 확인
→ POST /set-position
→ Device Control API가 이동 가능 여부 판단
→ Jetson 또는 하드웨어 제어 로직에 이동 명령 전달
→ 장비가 Section 3 위치로 이동
```

---

## 7-3. Request Body 예시

```json
{
  "position_type": "SECTION",
  "section_no": 3,
  "current_person_count": 0
}
```

---

## 7-4. Request 필드 설명

| 필드명                 | 타입    | 필수 여부 | 설명                             |
| ---------------------- | ------- | --------- | -------------------------------- |
| `position_type`        | string  | 필수      | 이동 위치 타입                   |
| `section_no`           | integer | 조건부    | 이동할 section 번호              |
| `current_person_count` | integer | 필수      | 현재 Plotter 내 남아 있는 인원수 |

---

## 7-5. current_person_count 추가 이유

장비 이동 시 Plotter 안에 사람이 남아 있으면 안전 문제가 발생할 수 있습니다.

따라서 AI 서버는 이동 요청 시 현재 Plotter 내 인원수를 함께 전달합니다.

Device Control API는 이 값을 기준으로 아래처럼 처리할 수 있습니다.

```text
current_person_count > 0
→ 사람 있음
→ 장비 이동 보류

current_person_count == 0
→ 사람 없음
→ 장비 이동 가능
```

---

## 7-6. position_type 허용값

| 값        | 설명                     |
| --------- | ------------------------ |
| `SECTION` | 특정 section 위치로 이동 |
| `HOME`    | 초기 위치로 이동         |

---

## 7-7. Section 이동 API Response

## 성공

```json
{
  "status": "success",
  "message": "moved to SECTION 3",
  "position_type": "SECTION",
  "section_no": 3
}
```

## 실패

```json
{
  "status": "fail",
  "message": "failed to move to SECTION 3",
  "position_type": "SECTION",
  "section_no": 3
}
```

---

# 8. 전체 동작 흐름

## 8-1. Plotter 이벤트 발생 흐름

```text
1. AI 서버가 Plotter 접근 또는 Zone 이탈 감지
2. POST /event/access 요청
3. Device Control API가 이벤트 수신
4. 클라우드 백엔드로 이벤트 relay
```

---

## 8-2. Section 이동 흐름

```text
1. AI 서버가 재고 변화 가능 section 판단
2. 현재 Plotter 내 인원수 계산
3. POST /set-position 요청
4. Device Control API가 요청 수신
5. 현재 이동 가능 상태 확인
6. 사람이 남아 있지 않으면 Jetson 또는 하드웨어로 이동 명령 전달
7. 장비 이동 완료 후 결과 반환
```

---

# 9. 환경변수 협의안

AI 서버에서 필요한 환경변수 예시는 아래와 같습니다.

```env
DEVICE_CONTROL_URL=http://localhost:8001
DEVICE_CONTROL_TIMEOUT=3.0
CAMERA_ID=fixed-camera-01
```

---

# 10. 협의 필요 사항

| 항목                             | 내용                                                                              |
| -------------------------------- | --------------------------------------------------------------------------------- |
| `current_person_count` 기준 범위 | Plotter 기준인지, Zone 기준인지 명확화 필요                                       |
| 이동 보류 주체                   | Device Control API가 보류할지, AI 서버가 이동 요청 자체를 보내지 않을지 결정 필요 |
| `plotter_id` 명명 규칙           | 예: `plotter-01`, `plotter-02`, `plotter-03`                                      |
| `camera_id` 명명 규칙            | 예: `fixed-camera-01`                                                             |
| timestamp 기준                   | KST 또는 UTC 중 통일 필요                                                         |
| 중복 이벤트 처리                 | 같은 이벤트가 연속 발생할 때 deduplication 필요 여부                              |

---

# 11. 정리

AI 서버는 Device Control API로 두 종류의 요청을 보냅니다.

```text
1. POST /event/access
   - Plotter/Zone 이벤트 전달

2. POST /set-position
   - 특정 section 이동 요청
   - 현재 Plotter 내 인원수 전달
   - 실제 이동은 Device Control API와 Jetson이 담당
```

핵심 원칙은 다음과 같습니다.

```text
AI 서버 = 감지와 판단 정보 제공
Device Control API = 이벤트 중계와 장비 이동 실행
Jetson/하드웨어 = 실제 물리 동작 수행
```


