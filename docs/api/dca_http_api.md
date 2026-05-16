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
| person_count | DCA가 Redis에 캐싱하는 현재 감지 인원 수 |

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
| 2 | POST | `/stop` | SSS | 즉시 정지 + homing |
| 3 | POST | `/move` | SSS | XY 이동 |
| 4 | POST | `/move-z` | SSS | Z축 이동 |
| 5 | POST | `/set-position` | SSS | 기준점 이동 |
| 6 | GET | `/get-position` | SSS | 현재 XY 위치 조회 |
| 7 | POST | `/shot-image` | SSS | 촬영 후 JPEG 반환 |
| 8 | POST | `/scan-queue` | AI 서버 | 스캔 구역 큐 등록 |
| 9 | POST | `/analyze/overview` | SSS | overview 분석 forward |
| 10 | POST | `/analyze/retry` | SSS | retry 분석 forward |
| 11 | POST | `/internal/snap` | Jetson | 촬영 JPEG 수신 |
| 12 | POST | `/event/access` | AI 서버 | 인원 감지 이벤트 수신 |
| 13 | POST | `/sections` | 클라우드/관리자 | 섹션 생성 (JWT 필요) |
| 14 | GET | `/sections` | 클라우드/관리자 | 섹션 목록 조회 |
| 15 | GET | `/sections/{section_id}` | 클라우드/관리자 | 단일 섹션 조회 |
| 16 | PUT | `/sections/{section_id}` | 클라우드/관리자 | 섹션 수정 |
| 17 | DELETE | `/sections/{section_id}` | 클라우드/관리자 | 섹션 삭제 |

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

## 6-2. `POST /stop` — 즉시 정지 + homing

MQTT `stop` 발행 후 `homing` 발행. stop 실패 시에도 homing은 반드시 실행.

**요청**: body 없음

**응답 `200 OK`**
```json
{ "success": true, "stopped": true, "homing_success": true }
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `success` | bool | `stopped && homing_success` |
| `stopped` | bool | MQTT `stop` 성공 여부 |
| `homing_success` | bool | MQTT `homing` 성공 여부 |

---

## 6-3. `POST /move` — XY 이동

인원 감지 중(`person_count > 0`)이면 큐 대기. 없으면 즉시 MQTT `goto_xy` 발행.

**요청 Body (JSON)**
```json
{ "direction": "+x", "distance_mm": 100 }
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `direction` | string | ✅ | `+x` / `-x` / `+y` / `-y` |
| `distance_mm` | int | ✅ | 이동 거리 (mm). 양수 |

**응답 `200 OK`**
```json
{ "success": true, "direction": "+x", "distance_mm": 100 }
```

---

## 6-4. `POST /move-z` — Z축 이동

MQTT `move_z` 발행. person_count 확인 없이 즉시 실행.

**요청 Body (JSON)**
```json
{ "direction": "+z", "distance_mm": 15.0 }
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `direction` | string | ✅ | `"+z"` 빼기 / `"-z"` 밀착 |
| `distance_mm` | float | ✅ | 이동 거리 (mm). 양수 |

**응답 `200 OK`**
```json
{ "success": true, "direction": "+z", "distance_mm": 15.0 }
```

> MQTT `move_z` 실패 케이스 → **mqtt_api.md §9-8**

---

## 6-5. `POST /set-position` — 기준점 이동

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

## 6-6. `GET /get-position` — 현재 XY 위치 조회

**요청**: 파라미터 없음

**응답 `200 OK`**
```json
{ "p_x": 140.5, "p_y": 90.0, "bool": true }
```

> MQTT `get_position` 응답을 그대로 반환. 상세 → **mqtt_api.md §9-7**

---

## 6-7. `POST /shot-image` — 촬영 후 JPEG 반환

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

## 6-8. `POST /scan-queue` — 스캔 구역 큐 등록

AI 서버가 스캔 대상 섹션 목록을 제출.
인원 감지 중이면 큐에 등록, 없으면 즉시 수락. HTTP 응답은 즉시 반환 (fire-and-forget).

**요청 Body (JSON)**
```json
{ "sections": [1, 2, 3], "plotter_id": "plotter-1" }
```

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `sections` | list[int] | ✅ | 스캔 대상 section_id 목록 |
| `plotter_id` | string | ✅ | 플로터 식별자 |

**응답 `200 OK` — 즉시 수락**
```json
{
  "status":     "accepted",
  "message":    "즉시 스캔을 시작합니다",
  "sections":   [1, 2, 3],
  "plotter_id": "plotter-1"
}
```

**응답 `200 OK` — 큐 대기**
```json
{
  "status":     "queued",
  "message":    "인원 감지 중 — 대기 큐에 등록되었습니다",
  "sections":   [1, 2, 3],
  "plotter_id": "plotter-1"
}
```

---

## 6-9. `POST /analyze/overview` — overview 분석 forward

이미지 + 컨텍스트를 SSS로 forward. SSS 응답의 `next_action`에 따라 DCA가 후속 처리:

- `MOVE_FRONT` / `MOVE_BACK` → DCA가 직접 Z축 이동 실행 후 응답
- `SECTION_FINISH` → scan_items 집계 후 클라우드 전송
- 그 외 (`MOVE_*`, `RETRY` 등) → SSS 응답 그대로 반환. 후속 처리는 SSS가 직접 `/move` 등 호출

**요청 `multipart/form-data`**

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `image` | file | ✅ | RGB JPEG |
| `scan_id` | int | ✅ | 스캔 세션 식별자 |
| `section_id` | int | ✅ | 섹션 DB PK |
| `frame_id` | int | — | 프레임 번호. 기본값 `0` |
| `zone_id` | string | — | 구역 식별자. 기본값 `""` |
| `x_mm` | float | — | 현재 X 좌표 |
| `y_mm` | float | — | 현재 Y 좌표 |
| `z_mm` | float | — | 현재 Z 좌표 |
| `camera_id` | string | — | 카메라 식별자 |
| `calibration_id` | string | — | 캘리브레이션 식별자 |

**응답 `200 OK`**
```json
{
  "scan_id":             101,
  "mode":                "overview",
  "section_id":          3,
  "frame_id":            0,
  "next_action":         "SECTION_FINISH",
  "next_action_mm":      0.0,
  "reason":              null,
  "target_item_id":      null,
  "retry_target_ids":    [],
  "detected_item_count": 5,
  "read_success_count":  4,
  "read_fail_count":     1,
  "items":               [...],
  "confirmed_items":     [...],
  "pending_items":       [...],
  "retry_items":         [...],
  "skipped_items":       [...]
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `next_action` | string | `SECTION_FINISH` / `RETRY` / `MOVE_RIGHT` / `MOVE_LEFT` / `MOVE_UP` / `MOVE_DOWN` / `MOVE_FRONT` / `MOVE_BACK` |
| `next_action_mm` | float | 이동 거리 (mm). MOVE_* 시 사용 |
| `target_item_id` | int\|null | retry 대상 item_id. RETRY 시 채워짐 |
| `retry_target_ids` | list[int] | 재시도 필요 item_id 목록 |
| `confirmed_items` | list | save_status=CONFIRMED 아이템 |
| `pending_items` | list | save_status=PENDING 아이템 |
| `retry_items` | list | save_status=RETRY_REQUIRED 아이템 |
| `skipped_items` | list | save_status=SKIPPED 아이템 |

> `read_success`(`false`)와 `item`(`null`)은 동일 모델 공유로 인해 응답 JSON에 항상 포함되나 overview에서는 의미 없음. retry 전용 필드.

**`AnalysisItem` 구조**

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `item_id` | int | 아이템 식별자 |
| `barcode` | string\|null | 판독된 바코드 |
| `expiry_date` | string\|null | 유통기한. `YYYY-MM-DD` |
| `read_success` | bool | 판독 성공 여부 |
| `read_method` | string\|null | `"barcode"` / `"ocr"` / null |
| `quantity` | int | 수량. 기본값 `1` |
| `save_status` | string\|null | `CONFIRMED` / `PENDING` / `RETRY_REQUIRED` / `SKIPPED` |
| `column_status` | string\|null | `SAFE_COLUMN` / `RETRY_COLUMN` / `CLIPPED_COLUMN` / `PAST_CLIPPED_COLUMN` |

---

## 6-10. `POST /analyze/retry` — retry 분석 forward

특정 아이템 재촬영 이미지를 SSS로 forward.

- `MOVE_FRONT` / `MOVE_BACK` → DCA가 직접 Z축 이동 실행
- `SECTION_FINISH` → 집계 후 클라우드 전송

**요청 `multipart/form-data`**

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `image` | file | ✅ | RGB JPEG |
| `scan_id` | int | ✅ | 스캔 세션 식별자 |
| `section_id` | int | ✅ | 섹션 DB PK |
| `target_item_id` | int | ✅ | 재시도 대상 아이템 ID |
| `retry_count` | int | ✅ | 현재 재시도 횟수 |
| `zone_id` | string | — | 구역 식별자. 기본값 `""` |
| `x_mm` | float | — | 현재 X 좌표 |
| `y_mm` | float | — | 현재 Y 좌표 |
| `z_mm` | float | — | 현재 Z 좌표 |
| `camera_id` | string | — | 카메라 식별자 |
| `calibration_id` | string | — | 캘리브레이션 식별자 |
| `overview_x_mm` | float | — | overview 촬영 당시 X 좌표 |
| `overview_y_mm` | float | — | overview 촬영 당시 Y 좌표 |
| `overview_z_mm` | float | — | overview 촬영 당시 Z 좌표 |

**응답 `200 OK`**
```json
{
  "scan_id":        101,
  "mode":           "retry",
  "section_id":     3,
  "frame_id":       0,
  "next_action":    "SECTION_FINISH",
  "next_action_mm": 0.0,
  "read_success":   true,
  "item": { "item_id": 7, "barcode": "4901234567890", "read_success": true, ... }
}
```

> retry 응답에서 유효한 필드: `read_success`, `item`. overview 전용 필드(`items`, `detected_item_count` 등)는 빈 값.

---

## 6-11. `POST /internal/snap` — Jetson JPEG 수신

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

## 6-12. `POST /event/access` — 인원 감지 이벤트 수신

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

## 6-13. `POST /sections` — 섹션 생성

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

## 6-14. `GET /sections` — 섹션 목록 조회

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

## 6-15. `GET /sections/{section_id}` — 단일 섹션 조회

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

## 6-16. `PUT /sections/{section_id}` — 섹션 수정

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

## 6-17. `DELETE /sections/{section_id}` — 섹션 삭제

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
  ├─ POST /set-position { position_type:"SECTION", section_id:3, section_no:1 }
  │   → MQTT goto_sec { num:"1" }
  │
  ├─ POST /shot-image
  │   → MQTT snap → Jetson POST /internal/snap → JPEG 반환
  │
  └─ POST /analyze/overview (image + 메타)
       → SSS forward → next_action 확인
       │
       ├─ MOVE_RIGHT  →  POST /move { direction:"+x", distance_mm:N }
       ├─ MOVE_FRONT  →  DCA 내부 move_z 자동 처리
       ├─ RETRY
       │    POST /shot-image → POST /analyze/retry
       └─ SECTION_FINISH  ──────────────────────────► DCA 내부 집계 + 클라우드 전송
```

---

## 7-2. 인원 감지 + 큐 재개 흐름

```
[AI 서버]
  │
  ├─ POST /event/access { event_type:"PLOTTER_ENTER", current_person_count:1 }
  │   → person_count=1 캐시
  │   → 이후 /move · /shot-image · /set-position 요청 큐 대기
  │
  └─ POST /event/access { event_type:"PLOTTER_EXIT", current_person_count:0 }
      → person_count=0 캐시
      → 대기 큐 drain (등록 순서대로 순차 실행)
      → 클라우드 ZONE_EXIT relay (fire-and-forget)
```

> `/stop`과 `/move-z`는 큐 미경유 — 각각 최우선 긴급 명령, SSS retry 보조 액션으로 즉시 실행.

---

# 8. 변경 이력

| 날짜 | 변경 내용 |
| --- | --- |
| 2026-05-16 | 초안 작성. 전체 엔드포인트 정의 |
| 2026-05-16 | mqtt_api.md 스타일 기준 재작성. sections 응답 flat화. `data` 래퍼 제거. 이벤트 타입별 처리 표 추가. /internal/snap 응답 케이스 표로 정리 |
| 2026-05-16 | `homed` → `homing_success`. `/set-position` MQTT 액션 매핑 표 추가. overview `read_success`/`item` retry 전용 명시. `/event/access` relay 실패 drop 정책 명시 |
| 2026-05-16 | 코드 반영 — `get_position` flat화. `set_home` 추가. `stop → z_home → homing` 시퀀스. `snap` 직후 `z_home` 자동 호출. z_home 실패 시 후속 동작 계속 진행 |
| 2026-05-16 | `goto_sec` param.num 포맷 수정 (`"SECTION:1"` → `"1"`). MQTT 액션별 타임아웃 표 추가 (goto_sec 60s 등). `/set-position` 큐 게이팅 추가 — `/move`와 동일 정책, 큐 미경유 엔드포인트 명시. §7-2 흐름도 `/set-position` 포함으로 업데이트 |