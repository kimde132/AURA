# DCA (Device Control API) HTTP API

> 온프레미스 DCA가 외부 서비스에 노출하는 HTTP 엔드포인트 명세.
> MQTT(DCA ↔ Jetson) 규약은 별도 — [`../mqtt/protocol.md`](../mqtt/protocol.md).
> 기존 `ai_api_spec.md`(AI 협의용 발췌)는 본 문서로 흡수·정리되었다.

## 1. 메타

### Base URL

| 환경 | URL | 비고 |
|---|---|---|
| 개발 | `http://k14s302.p.ssafy.io:8001` | 외부 노출 |
| 운영(온프레미스) | `http://localhost:8001` | DCA 컨테이너 내부 |

### 호출자 목록

| 호출자 | 용도 | 인증 |
|---|---|---|
| SSS (기업 분석 서버) | 촬영 요청, 이동 명령, 이미지 forward | 없음 (온프레미스 신뢰망) |
| AI 서버 (고정 카메라) | 인원 감지 이벤트, 스캔 큐 등록 | 없음 |
| Jetson (플로터 제어 컴퓨터) | 촬영 JPEG 업로드 | 없음 |
| 클라우드 백엔드 / 관리자 | sections CRUD, 수동 스캔 트리거 | Bearer JWT (운영 시) |

### 인증

| 항목 | 개발 | 운영 |
|---|---|---|
| Mock 모드 | `DEVICE_MOCK_MODE=true` | `DEVICE_MOCK_MODE=false` |
| JWT 인증 | 스킵 (`JWT_SECRET=""`) | `Authorization: Bearer <token>` (sections 계열) |

### 공통 오류 응답

| HTTP | 의미 | 예시 |
|---|---|---|
| 422 | 요청 파라미터 누락·타입 오류 | FastAPI 기본 validation error |
| 401 | JWT 없음 또는 유효하지 않음 | `{"detail": "Authorization header missing"}` |
| 503 | MySQL 장애 | `{"detail": "SectionService unavailable"}` |
| 504 | MQTT 응답 타임아웃 | `{"success": false, "message": "..."}` |

### MQTT 타임아웃 (커밋된 액션별 한도)

| 액션 | 타임아웃 | 비고 |
|---|---|---|
| `goto_sec` / `goto_xy` | 60s | XY + Z 이동 합산 |
| `homing` | 30s | (0,0) 절대 이동 |
| `snap` | 10s | MQTT 응답 대기 |
| `z_home` / `move_z` | 5s | |
| `stop` / `set_home` / `get_position` | 3s | 즉시 응답 |

기본값 `MQTT_RESPONSE_TIMEOUT=10.0s`는 위 표에 없는 액션에만 적용. 상세는 [`../mqtt/protocol.md`](../mqtt/protocol.md).

### 엔드포인트 목록 (호출자별)

| # | 메서드 | 경로 | 호출자 | 인증 | 요약 |
|---|---|---|---|---|---|
| 1 | GET | `/` | 모두 | - | 헬스 체크 |
| 2 | POST | `/move` | SSS | - | XY/Z 이동 (방향 표기 양식 통합) |
| 3 | POST | `/set-position` | SSS | - | HOME / SECTION 기준점 이동 |
| 4 | GET | `/get-position` | SSS | - | 현재 XY 위치 조회 |
| 5 | POST | `/shot-image` | SSS | - | 촬영 후 JPEG 반환 |
| 6 | POST | `/event/access` | AI 서버 | - | 인원 감지 이벤트 수신 |
| 7 | POST | `/scan-queue` | AI 서버 / BE | - | 스캔 구역 큐 등록 |
| 8 | POST | `/internal/snap` | Jetson | - | 촬영 JPEG 업로드 |
| 9 | POST | `/sections` | BE/관리자 | JWT | 섹션 생성 |
| 10 | GET | `/sections` | BE/관리자 | JWT | 섹션 목록 조회 |
| 11 | GET | `/sections/{section_id}` | BE/관리자 | JWT | 단일 섹션 조회 |
| 12 | PUT | `/sections/{section_id}` | BE/관리자 | JWT | 섹션 수정 |
| 13 | DELETE | `/sections/{section_id}` | BE/관리자 | JWT | 섹션 삭제 |

---

## 2. SSS가 호출하는 엔드포인트

기업 분석 서버가 스캔 루프 안에서 DCA에 보내는 명령. 인원 감지 중(`person_count > 0`)이면 큐 대기, 아니면 즉시 실행 (큐 게이팅).

### 2-1. POST `/move` — XY/Z 이동

enterprise 방향 표기(`LEFT/RIGHT/UP/DOWN/FRONT/BACK`)와 MQTT 방향 표기(`+x/-x/+y/-y/+z/-z`)를 모두 수용.

- **XY 이동** (`LEFT/RIGHT/UP/DOWN` 또는 `+x/-x/+y/-y`): 인원 감지 중이면 큐 대기. 없으면 즉시 MQTT `goto_xy` 발행.
- **Z 이동** (`FRONT/BACK` 또는 `+z/-z`): 큐 미경유, 즉시 MQTT `move_z` 발행 (SSS retry 보조 액션).

| enterprise | MQTT | 설명 |
|---|---|---|
| `LEFT` | `-x` | X축 음방향 |
| `RIGHT` | `+x` | X축 양방향 |
| `UP` | `+y` | Y축 양방향 |
| `DOWN` | `-y` | Y축 음방향 |
| `FRONT` | `-z` | Z 감소 (카메라 근접) |
| `BACK` | `+z` | Z 증가 (overview 복귀) |

**Request (JSON)**

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `direction` | string | ✅ | enterprise/MQTT 방향. 대소문자 무관 |
| `distance_mm` | float | ✅ | 양수 |

```json
{ "direction": "RIGHT", "distance_mm": 100 }
```

**Response `200 OK`**
```json
{ "success": true, "direction": "+x", "distance_mm": 100 }
```

### 2-2. POST `/set-position` — HOME / SECTION 이동

`position_type`에 따라 분기. SECTION의 경우 section 좌표 DB 조회는 큐 진입 전에 수행하고 플로터 이동만 큐로 게이팅.

| `position_type` | MQTT 액션 |
|---|---|
| `HOME` | `homing` |
| `SECTION` | `goto_sec { type: "SECTION", num: section_no }` |
| `CUSTOM` | 미구현 → `success: false` |

**Request (JSON)**

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `position_type` | string | ✅ | `HOME` / `SECTION` / `CUSTOM` |
| `section_id` | int | SECTION 필수 | DB PK, 좌표 조회용 |
| `section_no` | int | SECTION 필수 | MQTT `goto_sec.num` 매핑 |

```json
{ "position_type": "SECTION", "section_id": 3, "section_no": 1 }
```

**Response — HOME**
```json
{ "success": true, "position_type": "HOME" }
```

**Response — SECTION**
```json
{
  "success": true,
  "position_type": "SECTION",
  "section_id": 3,
  "section_no": 1,
  "x_mm": 100.5,
  "y_mm": 50.0,
  "z_mm": 30.0
}
```

> `x_mm/y_mm/z_mm`은 MySQL `sections` 테이블 조회 결과. 실패 시 `null`.

### 2-3. GET `/get-position` — 현재 XY 위치 조회

**Request**: 파라미터 없음

**Response `200 OK`**
```json
{ "p_x": 140.5, "p_y": 90.0, "bool": true }
```

> MQTT `get_position` 응답을 그대로 반환. 상세는 [`../mqtt/protocol.md`](../mqtt/protocol.md).

### 2-4. POST `/shot-image` — 촬영 후 JPEG 반환

인원 감지 중이면 큐 대기. 없으면 즉시 MQTT `snap` 발행 → Jetson이 `/internal/snap`으로 JPEG 업로드 → 해당 바이트를 응답으로 반환.

**Request**: body 없음

**Response `200 OK`**
```
Content-Type: image/jpeg
<JPEG 바이너리>
```

> snap 흐름 상세는 [`../mqtt/protocol.md`](../mqtt/protocol.md).

---

## 3. AI 서버가 호출하는 엔드포인트

AI 서버는 고정 카메라로 사람의 plotter 접근을 감지해 (1) 이벤트를 DCA에 알리고 (2) 스캔 대상 section을 DCA에 큐잉한다.

> AI 서버는 추가로 BE의 `POST /api/v1/internal/ai/settings-sync`도 호출하지만 이는 DCA가 아니라 클라우드 백엔드 엔드포인트다. AI ↔ BE 컨트랙트는 ADR-034 및 backend 측 문서 참조.

### 3-1. POST `/event/access` — 인원 감지 이벤트 수신

**역할 비교: `/event/access` vs `/scan-queue`**

| | `/scan-queue` | `/event/access` |
|---|---|---|
| 목적 | **무엇을 할지** — 스캔 대상 섹션 지정 | **언제 해도 되는지** — 안전 게이트 제어 |
| 동작 | DCA가 goto_sec → snap → analyze 루프 실행 | person_count 캐시 갱신, 0이 되면 큐 drain |
| 스캔 트리거 | 직접 (person_count=0이면 즉시) | 간접 (PLOTTER_EXIT 후 큐 drain) |

```
AI: /scan-queue { sections:[1] }    ← "1번 섹션 스캔해줘" (예약)
AI: /event/access { PLOTTER_ENTER } ← "사람 들어옴" → 큐 대기
AI: /event/access { PLOTTER_EXIT }  ← "사람 나감"  → 큐 drain → 스캔 실행
```

**Request (JSON)**

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `event_type` | string | ✅ | `PLOTTER_ENTER` / `PLOTTER_EXIT` / `ZONE_EXIT` |
| `camera_id` | string | ✅ | 고정 카메라 식별자 |
| `plotter_id` | string | — | 없으면 `MQTT_PLOTTER_ID` 기본값 |
| `current_person_count` | int | — | 기본 0 |
| `timestamp` | datetime | ✅ | UTC ISO 8601 |

```json
{
  "event_type": "PLOTTER_EXIT",
  "camera_id": "fixed-camera-01",
  "plotter_id": "plotter-1",
  "current_person_count": 0,
  "timestamp": "2026-05-16T10:30:00+09:00"
}
```

**event_type별 처리**

| `event_type` | person_count 캐시 | 큐 재개 | 클라우드 relay |
|---|---|---|---|
| `PLOTTER_ENTER` | 갱신 | — | ❌ 생략 |
| `PLOTTER_EXIT` | 갱신 | count==0 시 | ✅ `ZONE_EXIT`로 변환 |
| `ZONE_EXIT` | 갱신 | count==0 시 | ✅ `ZONE_EXIT`로 변환 |

**Response `202 Accepted`**
```json
{ "accepted": true }
```

> **relay 실패 정책**: 클라우드 전송 실패 시 재시도 없이 `log.warning`만 기록하고 drop. fire-and-forget. DCA의 `202` 응답은 relay 성공 여부와 무관.

### 3-2. POST `/scan-queue` — 스캔 구역 큐 등록

AI 서버 또는 BE가 스캔 대상 섹션 목록을 제출. 인원 감지 중이면 큐에 등록, 없으면 즉시 수락. HTTP 응답은 즉시 반환 (fire-and-forget).

**호출 주체별 분기**
- 자동 흐름: AI 서버가 직접 호출 (`trigger_source` 생략 → `"access"`)
- 수동 흐름: BE의 `POST /api/v1/scans`가 내부 호출 (`trigger_source="manual"`, `scan_id` 외부 주입)

**Request (JSON)**

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `sections` | list[int] | ✅ | 대상 `section_id` 목록 (DB PK 기준 int) — 현재는 첫 섹션만 처리 |
| `plotter_id` | string | ✅ | 플로터 식별자 |
| `zone_id` | string | — | 미지정 시 `settings.ZONE_ID` |
| `scan_id` | int | — | BE가 생성한 값을 외부 주입. 미지정 시 DCA 자체 생성 |
| `trigger_source` | string | — | `"access"`(기본) / `"manual"` |

```json
{
  "sections": [1, 2, 3],
  "plotter_id": "plotter-1",
  "zone_id": "zone-A",
  "scan_id": 1716098400000,
  "trigger_source": "manual"
}
```

**Response `202 Accepted` — 즉시 수락**
```json
{
  "scan_id": 1716098400000,
  "status": "accepted",
  "message": "즉시 스캔을 시작합니다",
  "sections": [1, 2, 3],
  "plotter_id": "plotter-1",
  "trigger_source": "manual"
}
```

**Response `202 Accepted` — 큐 대기**
```json
{
  "scan_id": 1716098400000,
  "status": "queued",
  "message": "인원 감지 중 — 대기 큐에 등록되었습니다",
  "sections": [1, 2, 3],
  "plotter_id": "plotter-1",
  "trigger_source": "manual"
}
```

> **scan_state push (ADR-039)**: DCA는 스캔 진행 단계마다 BE의 `POST /api/v1/internal/scan/state`로 상태를 push한다. 상태값: `accepted` → `moving` → `scanning` → `analyzing` → `finished` / `error`.

---

## 4. Jetson이 호출하는 엔드포인트

### 4-1. POST `/internal/snap` — 촬영 JPEG 수신

Jetson이 `snap` MQTT 명령 완료 후 촬영 JPEG를 업로드. MQTT `snap` 응답과 `image_name`으로 매칭해 Future resolve.

**Request `multipart/form-data`**

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `image_name` | string | ✅ | MQTT snap 응답의 `image_name`. 형식 `YYYYMMDDhhmmss` |
| `file` | file | ✅ | RGB JPEG 바이너리 |

**Response 케이스**

| 상황 | `status` | `message` |
|---|---|---|
| 정상 수신 | `"success"` | `"image received"` |
| HTTP가 MQTT보다 먼저 도착 | `"success"` | `"image buffered"` |
| 알 수 없는 image_name | `"fail"` | `"unknown image_name"` |
| 중복 수신 | `"fail"` | `"duplicate delivery"` |

```json
{ "status": "success", "message": "image received" }
```

> HTTP가 MQTT보다 먼저 도착하면 `_image_buffer`에 적재. 이후 `shot_image()` Future 등록 시 버퍼에서 자동 소비.

---

## 5. BE/관리자가 호출하는 엔드포인트 (JWT)

섹션 마스터 CRUD. 운영 시 Bearer JWT 필요.

### 5-1. POST `/sections` — 생성

**Request (JSON)**

| 필드 | 타입 | 필수 | 비고 |
|---|---|---|---|
| `section_name` | string | ✅ | |
| `section_no` | int | ✅ | MQTT `goto_sec.num` 매핑 |
| `zone_id` | string | ✅ | |
| `plotter_id` | string | — | 담당 플로터 |
| `x_mm` / `y_mm` / `z_mm` | float | — | 좌표 (mm) |
| `camera_id` | string | — | 연관 카메라 |

```json
{
  "section_name": "A-01",
  "section_no": 1,
  "zone_id": "zone-a",
  "plotter_id": "plotter-1",
  "x_mm": 100.5,
  "y_mm": 50.0,
  "z_mm": 30.0,
  "camera_id": "cam-01"
}
```

**Response `201 Created`**
```json
{
  "section_id": 1,
  "section_name": "A-01",
  "section_no": 1,
  "zone_id": "zone-a",
  "plotter_id": "plotter-1",
  "x_mm": 100.5,
  "y_mm": 50.0,
  "z_mm": 30.0,
  "camera_id": "cam-01",
  "created_at": "2026-05-16T10:00:00",
  "updated_at": null
}
```

### 5-2. GET `/sections` — 목록 조회

**Query**

| 파라미터 | 타입 | 비고 |
|---|---|---|
| `zone_id` | string | 생략 시 전체 반환 |

**Response `200 OK`**
```json
[
  { "section_id": 1, "section_name": "A-01", "section_no": 1, "...": "..." }
]
```

### 5-3. GET `/sections/{section_id}` — 단일 조회

**Path**: `section_id` (int)

**Response `200 OK`** — 단일 섹션 객체 (5-1 응답과 동일 형태)

### 5-4. PUT `/sections/{section_id}` — 수정

**Path**: `section_id` (int)

**Request (JSON)** — 모든 필드 선택적

```json
{
  "section_name": "A-01-updated",
  "section_no": 2,
  "plotter_id": "plotter-2",
  "x_mm": 120.0,
  "y_mm": 60.0,
  "z_mm": 25.0,
  "camera_id": "cam-02"
}
```

**Response `200 OK`** — 갱신된 섹션 객체

### 5-5. DELETE `/sections/{section_id}` — 삭제

**Path**: `section_id` (int). body 없음.

**Response `200 OK`**
```json
{ "message": "deleted" }
```

---

## 6. 헬스 체크

### 6-1. GET `/` — 헬스 체크

**Response `200 OK`**

| 필드 | 타입 | 비고 |
|---|---|---|
| `status` | string | 항상 `"ok"` |
| `mode` | string | `"mock"` 또는 `"live"` |

```json
{ "status": "ok", "mode": "mock" }
```

---

## 7. 큐 게이팅·인원 캐시 정책

### 7-1. person_count 캐시 (ADR-047)

```
POST /event/access 수신
→ plotter_id 기준 person_count를 asyncio in-memory dict로 캐싱
→ 이후 모든 장비 제어 요청에서 캐시 참조

person_count > 0  → 이동 보류 (큐 대기)
person_count == 0 → 이동 실행
```

PLOTTER_EXIT 수신 시 즉시 동작이 아니라 **이벤트와 함께 전달된 `current_person_count` 값을 기준으로 이동 가능 여부 판단**:

```
PLOTTER_EXIT
  → current_person_count == 0 → 대기 작업 재개
  → current_person_count > 0  → 이동 보류 유지
```

### 7-2. 단순 통행 처리 정책 (ADR-033)

장비 동작 차단은 **특정 plotter에 실제 접근 중인 경우에만** 적용된다. 단순히 zone을 통과하는 사람은 차단 대상이 아님.

```
단순 이동/통행         → 장비 동작 가능 (이벤트 미발송)
특정 plotter 접근 중   → 장비 동작 제한
장비 동작 중 접근 발생 → 현재 작업 완료 후 home 복귀 및 일시정지
```

plotter_id 결정 방식:
- AI 서버가 calibration.json의 `plotter.points` 폴리곤 영역 기준으로 자체 판단 (ADR-034)
- 사람 BB 중심점이 plotter 폴리곤 내에 포함 → 해당 `plotter_id` 사용
- 매칭 없는 경우 → 이벤트 미발송 (단순 통행으로 처리)

### 7-3. 큐 미경유 엔드포인트

- `/move`의 **Z 이동** (`FRONT/BACK`, `+z/-z`) — 즉시 실행
- 그 외 SSS·AI의 이동·촬영 요청은 모두 큐 게이팅 적용

---

## 8. 운용 시나리오

### 8-1. SSS 주도 스캔 흐름

```
[SSS]
  │
  ├─ /set-position { position_type:"SECTION", section_id:3, section_no:1 }
  │   → MQTT goto_sec { num:"1" }
  │
  ├─ /shot-image
  │   → MQTT snap → Jetson /internal/snap → JPEG 반환
  │
  └─ (DCA 내부) SSS /analyze/overview 호출 → next_action 확인
       │
       ├─ MOVE_RIGHT  → /move { direction:"RIGHT", distance_mm:N }
       ├─ MOVE_FRONT  → /move { direction:"FRONT", distance_mm:N }
       ├─ RETRY       → /shot-image → (DCA 내부) /analyze/retry
       └─ SECTION_FINISH → DCA 내부 집계 + 클라우드 전송
```

SSS API 상세는 [`../sss/external_api.md`](../sss/external_api.md).

### 8-2. AI 인원 감지 + 큐 재개 흐름

```
[AI 서버]
  │
  ├─ /event/access { PLOTTER_ENTER, current_person_count:1 }
  │   → person_count=1 캐시
  │   → 이후 /move · /shot-image · /set-position 요청 큐 대기
  │
  └─ /event/access { PLOTTER_EXIT, current_person_count:0 }
      → person_count=0 캐시
      → 대기 큐 drain (등록 순서대로 순차 실행)
      → 클라우드 ZONE_EXIT relay (fire-and-forget)
```

> `/move`의 FRONT/BACK(Z축)은 큐 미경유 즉시 실행.

---

## 9. 명명 규칙 (ADR-032)

| 식별자 | 형식 | 예시 |
|---|---|---|
| `camera_id` | `camera-{숫자}` | `camera-001` |
| `plotter_id` | `plotter-{숫자}` | `plotter-001` |
| `section_code` | `S-{숫자}` (대문자) | `S-1`, `S-2` |
| `site_id` | `site-{숫자}` | `site-001` |
| `zone_id` | `zone-{알파벳}` | `zone-A`, `zone-B` |

---

## 10. 확정 사항 / Post-MVP

| 항목 | 결정 | 출처 |
|---|---|---|
| `event_type` | `PLOTTER_ENTER` \| `PLOTTER_EXIT` (`ZONE_EXIT`은 DCA 내부 변환 전용) | ADR-033 |
| `plotter_id` | 필수, null 불가 | ADR-027 |
| `/set-position` vs `/scan-queue` | AI 서버는 `/scan-queue` 사용, `/set-position`은 SSS 전용 | ADR-031 |
| `section_id` 타입 | int (DB PK) | ADR-028/030 |
| `section_code` 형식 | `S-1`, `S-2` (calibration.json 기준) | ADR-030/032 |
| calibration 전달 | settings-sync body에 포함 (AI → BE) | ADR-034 |
| `plotter_id` 결정 | calibration.json 폴리곤 기준 (AI 서버 자체 판단) | ADR-034 |
| 출입 집계 | `PLOTTER_ENTER` 후 `PLOTTER_EXIT`만 유효 접근 | ADR-033 |
| 단순 통행 | 이벤트 미발송 | ADR-033 |

### Post-MVP
- **최적 경로 탐색**: 현재 `sections` 전달 순서대로 실행. 향후 DCA 내부에서 `x_mm/y_mm` 기준 최적 순서 계산 (AI 서버 인터페이스 변경 없음)
- **체류 시간 계산**: 현재 `PLOTTER_ENTER/EXIT` 쌍으로 집계. 향후 `dwell_time_sec` 계산 후 클라우드 저장

---

## 11. 변경 이력

| 날짜 | 변경 내용 |
|---|---|
| 2026-05-16 | dca_http_api.md 초안 작성. 전체 엔드포인트 정의 |
| 2026-05-16 | mqtt_api.md 스타일 기준 재작성. sections 응답 flat화. `data` 래퍼 제거. 이벤트 타입별 처리 표 추가. /internal/snap 응답 케이스 표로 정리 |
| 2026-05-16 | `homed` → `homing_success`. `/set-position` MQTT 액션 매핑 표 추가. overview `read_success`/`item` retry 전용 명시. `/event/access` relay 실패 drop 정책 명시 |
| 2026-05-16 | 코드 반영 — `get_position` flat화. `set_home` 추가. `stop → z_home → homing` 시퀀스. `snap` 직후 `z_home` 자동 호출 |
| 2026-05-16 | `goto_sec` param.num 포맷 수정. MQTT 액션별 타임아웃 표 추가 (goto_sec 60s 등). `/set-position` 큐 게이팅 추가. §7-2 흐름도 `/set-position` 포함 |
| 2026-05-19 | `/move-z` 엔드포인트 제거. `/stop`·`/analyze/overview`·`/analyze/retry` SSS 비호출 확인 → 삭제. `/move`에 enterprise 방향 표기(LEFT/RIGHT/UP/DOWN/FRONT/BACK) 추가. FRONT/BACK은 내부적으로 MQTT move_z 호출, 큐 미경유 |
| 2026-05-19 | `docs/api/dca/http_api.md`로 이전 (디렉토리화 + 도메인명). `ai_api_spec.md` 흡수 (호출자별 섹션 구조로 재편). SSS API 부분은 [`../sss/external_api.md`](../sss/external_api.md)로 분리 완료 |
