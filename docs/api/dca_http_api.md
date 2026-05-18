# DCA HTTP API 명세서

> 최종 업데이트: 2026-05-16

---

# 1. 문서 목적

본 문서는 DCA(Device Control API)가 외부 서비스에 노출하는 HTTP 엔드포인트를 정의합니다.

DCA HTTP API의 호출 주체는 세 가지입니다.

- **기업 분석 서버 (SSS)** — 촬영 요청, 이동 요청, 분석 이미지 forward
- **AI 서버 (고정 카메라)** — 선반 접근 인원 감지 이벤트 전송, 스캔 큐 등록
- **Jetson** — 촬영 완료 JPEG 업로드 (`/internal/snap`)

MQTT 통신 규약은 **mqtt_api.md** 참조.

---

# 2. 용어 정의

| 용어 | 설명 |
| --- | --- |
| DCA | Device Control API. 온프레미스 백엔드 서버 `:8001` |
| SSS | 기업 분석 서버. OCR/바코드 판독 담당. DCA는 이미지를 SSS로 forward |
| AI 서버 | 고정 카메라 기반 선반 접근 인원 감지 서버 |
| Jetson | 플로터에 탑재된 제어 컴퓨터. MQTT로 DCA와 통신 |
| section_id | 섹션 DB PK (AUTO_INCREMENT) |
| section_no | MQTT `goto_sec` 명령에 전달되는 섹션 번호 |
| person_count | DCA가 asyncio in-memory dict에 캐싱하는 현재 감지 인원 수 (ADR-047) |

---

# 3. 환경 정보

| 항목 | 개발 | 운영 |
| --- | --- | --- |
| DCA 주소 | `http://k14s302.p.ssafy.io:8001` | `http://localhost:8001` |
| Mock 모드 | `DEVICE_MOCK_MODE=true` | `DEVICE_MOCK_MODE=false` |
| 인증 | JWT 스킵 (`JWT_SECRET=""`) | `Authorization: Bearer <token>` |

---

# 4. 공통 사항

## 4-1. 오류 응답

| HTTP | 의미 | 예시 |
| --- | --- | --- |
| 422 | 요청 파라미터 누락·타입 오류 | FastAPI 기본 validation error |
| 401 | JWT 없음 또는 유효하지 않음 | `{"detail": "Authorization header missing"}` |
| 503 | MySQL 장애 | `{"detail": "SectionService unavailable"}` |
| 504 | MQTT 응답 타임아웃 | `{"success": false, "message": "..."}` |

## 4-2. MQTT 타임아웃

MQTT 명령 응답을 기다리다 초과하면 `504 Gateway Timeout`으로 응답합니다.

액션별 개별 타임아웃 적용 (`mqtt_api.md §11-2` 기반):

| 액션 | 타임아웃 | 비고 |
| --- | --- | --- |
| `goto_sec` / `goto_xy` | 60s | XY 이동 + Z 이동 합산 |
| `homing` | 30s | (0,0) 절대 이동 |
| `snap` | 10s | MQTT 응답 대기 |
| `z_home` / `move_z` | 5s | |
| `stop` / `set_home` / `get_position` | 3s | 즉시 응답 |

기본값(`MQTT_RESPONSE_TIMEOUT=10.0s`)은 위 테이블에 없는 액션에만 적용.

---

# 5. 엔드포인트 목록

| # | 메서드 | 경로 | 호출 주체 | 요약 |
| --- | --- | --- | --- | --- |
| 1 | GET | `/` | 모두 | 헬스 체크 |
| 2 | POST | `/move` | SSS | XY/Z 이동 (enterprise 방향 표기 지원) |
| 3 | POST | `/set-position` | SSS | 기준점 이동 |
| 4 | GET | `/get-position` | SSS | 현재 XY 위치 조회 |
| 5 | POST | `/shot-image` | SSS | 촬영 후 JPEG 반환 |
| 6 | POST | `/scan-queue` | AI 서버 | 스캔 구역 큐 등록 |
| 7 | POST | `/internal/snap` | Jetson | 촬영 JPEG 수신 |
| 8 | POST | `/event/access` | AI 서버 | 인원 감지 이벤트 수신 |
| 9 | POST | `/sections` | 클라우드/관리자 | 섹션 생성 (JWT 필요) |
| 10 | GET | `/sections` | 클라우드/관리자 | 섹션 목록 조회 |
| 11 | GET | `/sections/{section_id}` | 클라우드/관리자 | 단일 섹션 조회 |
| 12 | PUT | `/sections/{section_id}` | 클라우드/관리자 | 섹션 수정 |
| 13 | DELETE | `/sections/{section_id}` | 클라우드/관리자 | 섹션 삭제 |

---

# 6. 엔드포인트 상세

## 6-1. `GET /` — 헬스 체크

**응답 `200 OK`**
```json
{ "status": "ok", "mode": "mock" }
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `status` | string | 항상 `"ok"` |
| `mode` | string | `"mock"` 또는 `"live"` |

---

## 6-2. `POST /move` — XY/Z 이동

enterprise 방향 표기(`LEFT/RIGHT/UP/DOWN/FRONT/BACK`) 또는 MQTT 방향 표기(`+x/-x/+y/-y/+z/-z`) 모두 수용.

- **XY 이동** (`LEFT/RIGHT/UP/DOWN` 또는 `+x/-x/+y/-y`): 인원 감지 중이면 큐 대기. 없으면 즉시 MQTT `goto_xy` 발행.
- **Z 이동** (`FRONT/BACK` 또는 `+z/-z`): 큐 미경유, 즉시 MQTT `move_z` 발행. (SSS retry 보조 액션)

| enterprise 방향 | MQTT 방향 | 설명 |
| --- | --- | --- |
| `LEFT` | `-x` | X축 음방향 |
| `RIGHT` | `+x` | X축 양방향 |
| `UP` | `+y` | Y축 양방향 |
| `DOWN` | `-y` | Y축 음방향 |
| `FRONT` | `-z` | Z 감소 (카메라 근접) |
| `BACK` | `+z` | Z 증가 (overview 복귀) |

**요청 Body (JSON)**
```json
{ "direction": "RIGHT", "distance_mm": 100 }
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `direction` | string | ✅ | enterprise 또는 MQTT 방향 표기 (대소문자 무관) |
| `distance_mm` | float | ✅ | 이동 거리 (mm). 양수 |

**응답 `200 OK`**
```json
{ "success": true, "direction": "+x", "distance_mm": 100 }
```

---

## 6-3. `POST /set-position` — 기준점 이동

인원 감지 중(`person_count > 0`)이면 큐 대기. 없으면 즉시 실행. (`/move`와 동일한 정책)
section 좌표 DB 조회는 큐 진입 전에 수행. 플로터 이동 명령만 큐로 게이팅.

`position_type`에 따라 homing 또는 섹션 이동.

| `position_type` | MQTT 액션 |
| --- | --- |
| `HOME` | `homing` |
| `SECTION` | `goto_sec { type: "SECTION", num: section_no }` |
| `CUSTOM` | 미구현 |

**요청 Body (JSON)**
```json
{
  "position_type": "SECTION",
  "section_id": 3,
  "section_no": 1
}
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `position_type` | string | ✅ | `HOME` / `SECTION` / `CUSTOM` |
| `section_id` | int | SECTION 시 필수 | DB PK. 좌표 조회에 사용 |
| `section_no` | int | SECTION 시 필수 | MQTT `goto_sec.num` 매핑값 |

**응답 — HOME**
```json
{ "success": true, "position_type": "HOME" }
```

**응답 — SECTION**
```json
{
  "success":       true,
  "position_type": "SECTION",
  "section_id":    3,
  "section_no":    1,
  "x_mm":          100.5,
  "y_mm":          50.0,
  "z_mm":          30.0
}
```

> `x_mm / y_mm / z_mm`: MySQL `sections` 테이블에서 조회. 조회 실패 시 `null`.
> `CUSTOM`은 미구현 — `success: false` 반환.

---

## 6-4. `GET /get-position` — 현재 XY 위치 조회

**요청**: 파라미터 없음

**응답 `200 OK`**
```json
{ "p_x": 140.5, "p_y": 90.0, "bool": true }
```

> MQTT `get_position` 응답을 그대로 반환. 상세 → **mqtt_api.md §9-7**

---

## 6-5. `POST /shot-image` — 촬영 후 JPEG 반환

인원 감지 중이면 큐 대기. 없으면 즉시 MQTT `snap` 발행.
Jetson이 `/internal/snap`으로 JPEG를 업로드하면 해당 바이트를 응답.

**요청**: body 없음

**응답 `200 OK`**
```
Content-Type: image/jpeg
<JPEG 바이너리>
```

> snap 흐름 상세 → **mqtt_api.md §9-6**

---

## 6-6. `POST /scan-queue` — 스캔 구역 큐 등록

> **`/scan-queue` vs `/event/access` 역할 비교**
>
> | | `/scan-queue` | `/event/access` |
> | --- | --- | --- |
> | 호출 목적 | **무엇을 할지** — 스캔 대상 섹션 지정 | **언제 해도 되는지** — 안전 게이트 제어 |
> | 동작 | DCA가 goto_sec → snap → analyze 루프 실행 | person_count 캐시 갱신, 0이 되면 큐 drain |
> | 스캔 트리거 | 직접 트리거 (person_count=0이면 즉시) | 간접 트리거 (PLOTTER_EXIT 후 큐 drain) |
>
> ```
> AI: /scan-queue { sections:[1] }    ← "1번 섹션 스캔해줘" (예약)
> AI: /event/access { PLOTTER_ENTER } ← "사람 들어옴" → 큐 대기
> AI: /event/access { PLOTTER_EXIT }  ← "사람 나감"  → 큐 drain → 스캔 실행
> ```

AI 서버 또는 클라우드 백엔드(BE)가 스캔 대상 섹션 목록을 제출.
인원 감지 중이면 큐에 등록, 없으면 즉시 수락. HTTP 응답은 즉시 반환 (fire-and-forget).

> **호출 주체**
> - 자동 흐름: AI 서버가 직접 호출 (`trigger_source` 생략 → `"access"`)
> - 수동 흐름: 클라우드 백엔드의 `POST /api/v1/scans`가 내부적으로 호출 (`trigger_source="manual"`, `scan_id` 외부 주입)

**요청 Body (JSON)**
```json
{ "sections": [1, 2, 3], "plotter_id": "plotter-1", "zone_id": "zone-A",
  "scan_id": 1716098400000, "trigger_source": "manual" }
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `sections` | list[int] | ✅ | 스캔 대상 section_id 목록 (현재는 첫 섹션만 처리) |
| `plotter_id` | string | ✅ | 플로터 식별자 |
| `zone_id` | string | ❌ | 미지정 시 `settings.ZONE_ID` 사용 |
| `scan_id` | int | ❌ | BE가 생성한 scan_id를 외부 주입. 미지정 시 DCA가 자체 생성 |
| `trigger_source` | string | ❌ | `"access"`(기본) / `"manual"` |

**응답 `202 Accepted` — 즉시 수락**
```json
{
  "scan_id":        1716098400000,
  "status":         "accepted",
  "message":        "즉시 스캔을 시작합니다",
  "sections":       [1, 2, 3],
  "plotter_id":     "plotter-1",
  "trigger_source": "manual"
}
```

**응답 `202 Accepted` — 큐 대기**
```json
{
  "scan_id":        1716098400000,
  "status":         "queued",
  "message":        "인원 감지 중 — 대기 큐에 등록되었습니다",
  "sections":       [1, 2, 3],
  "plotter_id":     "plotter-1",
  "trigger_source": "manual"
}
```

> **scan_state push (ADR-039)**: DCA는 스캔 진행 단계마다 클라우드 백엔드
> `POST /api/v1/internal/scan/state`로 상태를 push한다.
> 상태값: `accepted` → `moving` → `scanning` → `analyzing` → `finished` / `error`

---

## 6-7. `POST /internal/snap` — Jetson JPEG 수신

Jetson이 `snap` 명령 완료 후 촬영 JPEG를 업로드. MQTT `snap` 응답과 `image_name`으로 매칭하여 Future resolve.

**요청 `multipart/form-data`**

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `image_name` | string | ✅ | MQTT snap 응답의 `image_name`. 형식: `YYYYMMDDhhmmss` |
| `file` | file | ✅ | RGB JPEG 바이너리 |

**응답 케이스**

| 상황 | `status` | `message` |
| --- | --- | --- |
| 정상 수신 | `"success"` | `"image received"` |
| HTTP가 MQTT보다 먼저 도착 | `"success"` | `"image buffered"` |
| 알 수 없는 image_name | `"fail"` | `"unknown image_name"` |
| 중복 수신 | `"fail"` | `"duplicate delivery"` |

```json
{ "status": "success", "message": "image received" }
```

> HTTP가 MQTT보다 먼저 도착하는 경우 `_image_buffer`에 적재. 이후 `shot_image()` Future 등록 시 버퍼에서 자동 소비.

---

## 6-8. `POST /event/access` — 인원 감지 이벤트 수신

AI 서버(고정 카메라)로부터 선반 접근 인원 감지 이벤트 수신.

**요청 Body (JSON)**
```json
{
  "event_type":           "PLOTTER_EXIT",
  "camera_id":            "fixed-camera-01",
  "plotter_id":           "plotter-1",
  "current_person_count": 0,
  "timestamp":            "2026-05-16T10:30:00+09:00"
}
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `event_type` | string | ✅ | `PLOTTER_ENTER` / `PLOTTER_EXIT` / `ZONE_EXIT` |
| `camera_id` | string | ✅ | 고정 카메라 식별자 |
| `plotter_id` | string | — | 플로터 식별자. 없으면 `MQTT_PLOTTER_ID` 기본값 |
| `current_person_count` | int | — | 현재 감지 인원 수. 기본값 `0` |
| `timestamp` | datetime | ✅ | ISO 8601 형식 |

**이벤트 타입별 처리**

| `event_type` | person_count 캐시 | 큐 재개 | 클라우드 relay |
| --- | --- | --- | --- |
| `PLOTTER_ENTER` | 갱신 | — | ❌ 생략 |
| `PLOTTER_EXIT` | 갱신 | count==0 시 | ✅ `ZONE_EXIT`로 변환 |
| `ZONE_EXIT` | 갱신 | count==0 시 | ✅ `ZONE_EXIT`로 변환 |

**응답 `202 Accepted`**
```json
{ "accepted": true }
```

> **relay 실패 정책**: 클라우드 전송 실패 시 재시도 없이 `log.warning`만 기록하고 drop. 의도된 설계 (fire-and-forget). DCA의 `202` 응답은 relay 성공 여부와 무관.

---

## 6-9. `POST /sections` — 섹션 생성

**인증**: `Authorization: Bearer <JWT>` (운영 시 필수)

**요청 Body (JSON)**
```json
{
  "section_name": "A-01",
  "section_no":   1,
  "zone_id":      "zone-a",
  "plotter_id":   "plotter-1",
  "x_mm":         100.5,
  "y_mm":         50.0,
  "z_mm":         30.0,
  "camera_id":    "cam-01"
}
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `section_name` | string | ✅ | 섹션 이름 |
| `section_no` | int | ✅ | MQTT `goto_sec.num` 매핑값 |
| `zone_id` | string | ✅ | 구역 식별자 |
| `plotter_id` | string | — | 담당 플로터 |
| `x_mm` | float | — | X 좌표 (mm) |
| `y_mm` | float | — | Y 좌표 (mm) |
| `z_mm` | float | — | Z 촬영 거리 (mm) |
| `camera_id` | string | — | 연관 카메라 |

**응답 `201 Created`**
```json
{
  "section_id":   1,
  "section_name": "A-01",
  "section_no":   1,
  "zone_id":      "zone-a",
  "plotter_id":   "plotter-1",
  "x_mm":         100.5,
  "y_mm":         50.0,
  "z_mm":         30.0,
  "camera_id":    "cam-01",
  "created_at":   "2026-05-16T10:00:00",
  "updated_at":   null
}
```

---

## 6-10. `GET /sections` — 섹션 목록 조회

**인증**: Bearer JWT (운영 시)

**Query Parameter**

| 파라미터 | 타입 | 설명 |
| --- | --- | --- |
| `zone_id` | string | 필터링할 구역 ID. 생략 시 전체 반환 |

**응답 `200 OK`**
```json
[
  { "section_id": 1, "section_name": "A-01", "section_no": 1, ... },
  { "section_id": 2, "section_name": "A-02", "section_no": 2, ... }
]
```

---

## 6-11. `GET /sections/{section_id}` — 단일 섹션 조회

**인증**: Bearer JWT (운영 시)

**Path Parameter**

| 파라미터 | 타입 | 설명 |
| --- | --- | --- |
| `section_id` | int | 섹션 DB PK |

**응답 `200 OK`**
```json
{ "section_id": 1, "section_name": "A-01", "section_no": 1, ... }
```

---

## 6-12. `PUT /sections/{section_id}` — 섹션 수정

**인증**: Bearer JWT (운영 시)

**Path Parameter**: `section_id` (int)

**요청 Body (JSON)** — 모든 필드 선택적
```json
{
  "section_name": "A-01-updated",
  "section_no":   2,
  "plotter_id":   "plotter-2",
  "x_mm":         120.0,
  "y_mm":         60.0,
  "z_mm":         25.0,
  "camera_id":    "cam-02"
}
```

**응답 `200 OK`**
```json
{ "section_id": 1, "section_name": "A-01-updated", ... }
```

---

## 6-13. `DELETE /sections/{section_id}` — 섹션 삭제

**인증**: Bearer JWT (운영 시)

**Path Parameter**: `section_id` (int)

**요청**: body 없음

**응답 `200 OK`**
```json
{ "message": "deleted" }
```

---

# 7. 운용 시나리오

## 7-1. SSS 주도 스캔 흐름

```
[SSS]
  │
  ├─ /set-position { position_type:"SECTION", section_id:3, section_no:1 }
  │   → MQTT goto_sec { num:"1" }
  │
  ├─ /shot-image
  │   → MQTT snap → Jetson /internal/snap → JPEG 반환
  │
  └─ (DCA 내부) /analyze/overview → next_action 확인
       │
       ├─ MOVE_RIGHT  →  /move { direction:"RIGHT", distance_mm:N }
       ├─ MOVE_FRONT  →  /move { direction:"FRONT", distance_mm:N }
       ├─ RETRY
       │    /shot-image → (DCA 내부) /analyze/retry
       └─ SECTION_FINISH  ──────────────────────────► DCA 내부 집계 + 클라우드 전송
```

---

## 7-2. 인원 감지 + 큐 재개 흐름

```
[AI 서버]
  │
  ├─ /event/access { event_type:"PLOTTER_ENTER", current_person_count:1 }
  │   → person_count=1 캐시
  │   → 이후 /move · /shot-image · /set-position 요청 큐 대기
  │
  └─ /event/access { event_type:"PLOTTER_EXIT", current_person_count:0 }
      → person_count=0 캐시
      → 대기 큐 drain (등록 순서대로 순차 실행)
      → 클라우드 ZONE_EXIT relay (fire-and-forget)
```

> `/move`의 FRONT/BACK(Z축)은 큐 미경유 즉시 실행.

---

# 8. 변경 이력

| 날짜 | 변경 내용 |
| --- | --- |
| 2026-05-16 | 초안 작성. 전체 엔드포인트 정의 |
| 2026-05-16 | mqtt_api.md 스타일 기준 재작성. sections 응답 flat화. `data` 래퍼 제거. 이벤트 타입별 처리 표 추가. /internal/snap 응답 케이스 표로 정리 |
| 2026-05-16 | `homed` → `homing_success`. `/set-position` MQTT 액션 매핑 표 추가. overview `read_success`/`item` retry 전용 명시. `/event/access` relay 실패 drop 정책 명시 |
| 2026-05-16 | 코드 반영 — `get_position` flat화. `set_home` 추가. `stop → z_home → homing` 시퀀스. `snap` 직후 `z_home` 자동 호출. z_home 실패 시 후속 동작 계속 진행 |
| 2026-05-16 | `goto_sec` param.num 포맷 수정 (`"SECTION:1"` → `"1"`). MQTT 액션별 타임아웃 표 추가 (goto_sec 60s 등). `/set-position` 큐 게이팅 추가 — `/move`와 동일 정책, 큐 미경유 엔드포인트 명시. §7-2 흐름도 `/set-position` 포함으로 업데이트 |
| 2026-05-19 | `/move-z` 엔드포인트 제거. `/stop`·`/analyze/overview`·`/analyze/retry` SSS 비호출 확인 → 목록 및 상세 섹션 삭제. `/move`에 enterprise 방향 표기(LEFT/RIGHT/UP/DOWN/FRONT/BACK) 추가. FRONT/BACK은 내부적으로 MQTT move_z 호출, 큐 미경유. §5 목록·§6·§7-1 흐름도 전면 반영 |