# AI 서버 ↔ Device Control API 연동 API 명세서

> 대상: AI 서버팀 ↔ SSAFY 백엔드팀
> 기준: ADR-027/029/030/031/032/033/034 (2026-05-14)
> v5.1 수용 사항 전체 반영

## 변경 이력

| 버전 | 날짜 | 주요 변경 |
|------|------|---------|
| v5 | 2026-05-13 | 초안. event_type: PLOTTER_ENTER\|ZONE_EXIT. /set-position: sections: integer[] |
| v5.1 | 2026-05-13 | PLOTTER_EXIT 추가, plotter_id null 불가 확정 |
| final | 2026-05-14 | ZONE_ENTER 제거(ADR-033). /set-position → /scan-queue 분리(ADR-031). calibration push 구조(ADR-034). section_code S-1 형식(ADR-032) |

---

# 1. 전체 구조

```
AI 서버
  │
  ├─ POST /event/access  ── 플로터 접근/이탈 이벤트 + 현재 인원수 전달
  │
  └─ POST /scan-queue    ── 탐색할 section 목록 전달
      │
      ▼
Device Control API
  │
  ├─ plotter_id 기준 인원 상태 캐시(Redis) 갱신
  ├─ 클라우드 백엔드 relay
  ├─ section 탐색 큐 관리 및 순차 실행
  ├─ 인원 캐시 기준 이동 가능 여부 판단 + 일시정지/재개
  └─ Jetson으로 MQTT 이동 명령 전달
      │
      ▼
Jetson
  └─ 플로터 모터 제어 · 카메라 촬영 · 이미지 반환
```

---

# 2. 역할 분리 원칙

| 주체 | 역할 |
|------|------|
| AI 서버 | 판단 전담. 어느 section을 봐야 하는가, 사람이 있는가 없는가 |
| Device Control API | 제어 전담. 큐 실행, 일시정지/재개, 인원 캐시 기반 이동 판단 |
| Jetson | 실행 전담. 모터 제어, 촬영, 이미지 반환 |

---

# 3. API 목록

| API | 호출 주체 | 목적 |
|-----|----------|------|
| POST /event/access | AI 서버 | 플로터 접근/이탈 이벤트 및 인원수 전달 |
| POST /scan-queue | AI 서버 | 탐색할 section 목록 전달 |

⚠️ /set-position은 기업 analysis server 전용으로 재편됨 (ADR-031)
AI 서버는 반드시 /scan-queue를 사용할 것

---

# 4. 인원 상태 캐시 구조

```
POST /event/access 수신
→ plotter_id 기준 person_count Redis 캐시 갱신
→ 이후 모든 장비 제어 요청에서 캐시 참조

person_count > 0  → 이동 보류 (큐 대기)
person_count == 0 → 이동 실행
```

중요: PLOTTER_EXIT 수신 시 즉시 장비를 동작시키는 것이 아닙니다.
이벤트와 함께 전달된 current_person_count 값을 기준으로 이동 가능 여부를 판단합니다.

```
PLOTTER_EXIT 수신
  → current_person_count == 0 → 대기 중인 작업 재개
  → current_person_count > 0  → 이동 보류 유지
```

---

# 5. 단순 통행 처리 정책

단순히 Zone을 지나가는 사람은 장비 동작 차단 대상이 아닙니다.
장비 동작 차단은 특정 plotter에 실제 접근 중인 경우에만 적용됩니다.

```
단순 이동/통행           → 장비 동작 가능 (이벤트 미발송)
특정 plotter 접근 중     → 장비 동작 제한
장비 동작 중 접근 발생   → 현재 작업 완료 후 home 복귀 및 일시정지
```

plotter_id 결정 방식:
```
calibration.json의 plotter.points 폴리곤 영역 기준
기존 ROI 접근 기준 그대로 사용
  체류시간 2초 이상 or 모션 감지 → PLOTTER_ENTER 발송
  ROI = plotter 폴리곤 영역 (개념 동일, 명칭만 통일됨, ADR-032)
  매칭 없는 경우(단순 통행) → 이벤트 미발송

calibration.json 관리:
  AI 서버 기동 시 settings-sync 호출 시 calibration.json body에 포함
  SSAFY 백엔드가 수신 후 MongoDB calibrations 컬렉션에 upsert (ADR-034)
  AI 서버는 calibration.json 하나만 관리하면 됨
  변경 시 settings-sync 재호출로 자동 반영
```

---

# 6. 이벤트 전달 API

## Endpoint

```
POST /event/access
Host: {DEVICE_CONTROL_URL}
Content-Type: application/json
```

## 목적

```
출입 이력 기록
  PLOTTER_ENTER 이후 발생한 PLOTTER_EXIT만 유효 접근 이력으로 집계
  단순 Zone 통과는 카운팅하지 않음

인원 상태 캐시 갱신
  plotter_id 기준 current_person_count → Redis 캐시 저장
```

## Request Body

PLOTTER_ENTER:
```json
{
  "event_type": "PLOTTER_ENTER",
  "camera_id": "camera-001",
  "plotter_id": "plotter-001",
  "current_person_count": 1,
  "timestamp": "2026-05-13T06:30:00Z"
}
```

PLOTTER_EXIT:
```json
{
  "event_type": "PLOTTER_EXIT",
  "camera_id": "camera-001",
  "plotter_id": "plotter-001",
  "current_person_count": 0,
  "timestamp": "2026-05-13T06:30:05Z"
}
```

## Request 필드 설명

| 필드명 | 타입 | 필수 | 설명 |
|--------|------|------|------|
| event_type | string | ✅ | PLOTTER_ENTER \| PLOTTER_EXIT |
| camera_id | string | ✅ | 고정 카메라 식별자 (예: camera-001) |
| plotter_id | string | ✅ | 플로터 식별자 (예: plotter-001). null 불가 |
| current_person_count | integer | ✅ | 현재 plotter 영역 내 인원수 |
| timestamp | string | ✅ | UTC ISO 8601 (예: 2026-05-13T06:30:00Z) |

## event_type 처리 정책

| event_type | 설명 | Device Control API 처리 |
|------------|------|------------------------|
| PLOTTER_ENTER | 플로터 영역 진입 감지 | 인원 캐시 갱신 + 클라우드 relay + 딜레이 후 스캔 트리거 |
| PLOTTER_EXIT | 플로터 접근 후 이탈 확정 | 인원 캐시 갱신 + 클라우드 relay + 이동 가능 여부 재판단 |

## zone_id 처리

```
AI 서버는 camera_id + plotter_id만 전달 (zone_id 전달 안 함)
Device Control API가 camera_roi_mappings에서 zone_id, section_id 결정
```

## Response

```json
{ "status": "success", "message": "event received" }
{ "status": "fail",    "message": "invalid request" }
```

---

# 7. Section 탐색 API

## Endpoint

```
POST /scan-queue
Host: {DEVICE_CONTROL_URL}
Content-Type: application/json
```

⚠️ 기존 /set-position에서 변경됨 (ADR-031)

## 목적

```
AI 서버가 스캔이 필요한 section 목록 전달
→ Device Control API가 큐 등록 후 순차 실행
→ 인원 캐시 확인 후 이동 가능 시 Jetson MQTT 명령
→ 전체 완료 후 home 복귀
```

## Request Body

```json
{
  "sections": [1, 2, 3],
  "plotter_id": "plotter-001"
}
```

## Request 필드 설명

| 필드명 | 타입 | 필수 | 설명 |
|--------|------|------|------|
| sections | integer[] | ✅ | 탐색할 section_id 목록 (int, DB PK 기준) |
| plotter_id | string | ✅ | 탐색 대상 플로터 식별자 |

section_id는 settings-sync 응답의 section_mappings에서 조회:
```
section_code("S-1") → section_id(1) 변환 후 전달
```

## Response

```json
{ "status": "success", "message": "scan queued", "sections": [1, 2, 3], "plotter_id": "plotter-001" }
{ "status": "fail",    "message": "plotter not found" }
```

---

# 8. settings-sync

## Endpoint

```
POST /api/v1/internal/ai/settings-sync
Host: {BACKEND_URL}
Content-Type: application/json
```

## 호출 시점

```
1. AI 서버 기동 시 (항상)
2. calibration.json 변경 시
```

## Request Body

```json
{
  "site_id": "site-001",
  "camera_id": "camera-001",
  "calibration": {
    "plotters": [
      {
        "id": "plotter-001",
        "type": "plotter",
        "points": [[129,82],[425,88],[406,476],[113,476]]
      }
    ],
    "sections": [
      {
        "id": "S-1",
        "type": "section",
        "plotter_id": "plotter-001",
        "points": [[193,152],[251,158],[246,239],[193,228]]
      },
      {
        "id": "S-2",
        "type": "section",
        "plotter_id": "plotter-001",
        "points": [[257,159],[310,167],[304,253],[255,240]]
      }
    ],
    "camera_resolution": { "width": 640, "height": 480 }
  }
}
```

## Response

```json
{
  "timezone": "Asia/Seoul",
  "delay_sec": 5,
  "section_mappings": [
    { "section_code": "S-1", "section_id": 1, "section_no": 1 },
    { "section_code": "S-2", "section_id": 2, "section_no": 2 }
  ]
}
```

## 캐시 저장 항목

```
timezone         → UTC 변환 기준
delay_sec        → PLOTTER_ENTER 후 스캔 트리거 딜레이
section_mappings → section_code("S-1") → section_id(int) 변환용
calibration      → plotter 폴리곤 영역 (plotter_id 결정 기준)
```

---

# 9. timestamp 처리

```
AI 서버 기동 시  → settings-sync 호출 → timezone 수신 후 캐시 저장
평상시           → 캐시의 timezone 기준으로 UTC 변환 (클라우드 왕복 없음)
settings 변경 시 → 클라우드 백엔드가 AI 서버로 webhook push → 캐시 갱신
```

---

# 10. 환경변수

```env
DEVICE_CONTROL_URL=http://localhost:8001
DEVICE_CONTROL_TIMEOUT=3.0
CAMERA_ID=camera-001
BACKEND_URL=https://k14s302.p.ssafy.io/api/v1
SETTINGS_SYNC_URL=https://k14s302.p.ssafy.io/api/v1/internal/ai/settings-sync
```

---

# 11. 명명 규칙 (ADR-032)

| 식별자 | 형식 | 예시 |
|--------|------|------|
| camera_id | camera-{숫자} | camera-001 |
| plotter_id | plotter-{숫자} | plotter-001 |
| section_code | S-{숫자} (대문자) | S-1, S-2 |
| site_id | site-{숫자} | site-001 |
| zone_id | zone-{알파벳} | zone-A, zone-B |

---

# 12. 확정 사항 요약

| 항목 | 결정 | ADR |
|------|------|-----|
| event_type | PLOTTER_ENTER \| PLOTTER_EXIT (ZONE_EXIT 폐기) | ADR-033 |
| plotter_id | 필수, null 불가 | ADR-027 |
| /set-position → /scan-queue | AI 서버는 /scan-queue 사용 | ADR-031 |
| section_id 타입 | int (DB PK) | ADR-028/030 |
| section_code | S-1, S-2 형태 (calibration.json 기준) | ADR-030/032 |
| calibration 전달 | settings-sync body에 포함 | ADR-034 |
| plotter_id 결정 | calibration.json 폴리곤 기준 (AI 서버 자체 판단) | ADR-034 |
| 출입 집계 기준 | PLOTTER_ENTER 후 PLOTTER_EXIT만 유효 접근 | ADR-033 |
| 단순 통행 | 이벤트 미발송 | ADR-033 |

---

# 13. Post-MVP 고려사항

```
최적 경로 탐색
  현재: sections 전달 순서대로 실행
  향후: Device Control API 내부에서 x_mm/y_mm 기준 최적 순서 계산
        AI 서버 인터페이스 변경 없음

체류 시간 계산
  현재: PLOTTER_ENTER/EXIT 쌍으로 집계
  향후: dwell_time_sec 계산 후 클라우드 저장

```