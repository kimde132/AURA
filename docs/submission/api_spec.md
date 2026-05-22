# API 명세 통합

> AURA 프로젝트 API 통합 명세 — Backend REST + DCA HTTP + DCA↔Jetson MQTT + 외부 SSS.
> 정본: `backend/app/api/v1/*.py`, `docs/api/*`

## 1. 개요

### 1-1. 시스템 구성과 API 계층

```
[클라이언트]
   │
   ├─ FE 브라우저 ── HTTPS ──┐
   │                         │
   ├─ AI 카메라(외부)        ├──▶ nginx :443 ──▶ Backend FastAPI :8000
   │                         │                       │
   ├─ 운영자 ─────────────────┘                       ▼
   │                                            MongoDB / MySQL / Redis / S3
[온프레미스]
   │
   ├─ AI 카메라 ── HTTP ──▶ DCA :8001
   │
   ├─ DCA ── MQTT ──▶ Mosquitto ──▶ Jetson 플로터
   │
   └─ DCA ── HTTPS ──▶ 외부 SSS (paymentinapp.iptime.org:9000)
```

### 1-2. API 카테고리

| # | API | 위치 | 사용자 |
|---|---|---|---|
| 1 | **Backend REST** | `https://k14s302.p.ssafy.io/api/v1/*` | FE 브라우저 |
| 2 | **Backend Internal** | `/api/v1/internal/*` | DCA·AI (네트워크 단계 신뢰) |
| 3 | **DCA HTTP** | `http://localhost:8001/*` | AI 카메라·운영자 |
| 4 | **DCA ↔ Jetson MQTT** | `plotter/cmd`, `plotter/res`, `plotter/state` | Jetson |
| 5 | **외부 SSS HTTP** | `http://paymentinapp.iptime.org:9000/*` | DCA가 호출 |

---

## 2. 공통 규약

### 2-1. Base URL
| 환경 | URL |
|---|---|
| 운영 | `https://k14s302.p.ssafy.io/api/v1` |
| DCA (온프레미스) | `http://<dca-host>:8001` |

### 2-2. 응답 envelope

모든 BE REST 응답은 `SuccessResponse[T]` 래퍼:

```json
{
  "data": { /* T 타입 */ },
  "message": "OK",
  "receivedAt": "2026-05-21T13:00:00+09:00"
}
```

에러:
```json
{
  "detail": "Internal server error"
}
```
+ HTTP status 코드 (400 / 401 / 403 / 404 / 422 / 500)

### 2-3. 필드 명명 규칙
- **응답**: camelCase (FE 친화). BE BaseModel이 자동 변환
- **요청**: snake_case 또는 camelCase 둘 다 허용
- **DB 컬럼**: snake_case
- **URL 파라미터**: snake_case (sku_id, section_id 등)

### 2-4. 인증

| 단계 | 방식 |
|---|---|
| 로그인 | `POST /auth/login` → access_token (JWT HS256) |
| 인증 | `Authorization: Bearer <token>` |
| 만료 | 1시간 (JWT_EXPIRE=3600) |
| 권한 | role + zone_permissions로 endpoint 별 분기 |

### 2-5. Accept-Language

| 헤더 | 동작 |
|---|---|
| `Accept-Language: ko` | sku_name·display_name 등 한국어 |
| `Accept-Language: en` | sku_name_en 우선 (없으면 ko fallback) |

### 2-6. 시간대
- 응답: ISO 8601 with timezone (KST `+09:00`)
- 요청: UTC 권장 (BE가 자동 변환)

### 2-7. 페이지네이션
```
GET /endpoint?page=1&limit=20
→ {data: {items: [...], total_count, page, limit}}
```

기본 `limit=20`, 최대 `limit=100`.

---

## 3. Backend REST API

운영 URL: `https://k14s302.p.ssafy.io/api/v1`. 정본: `backend/app/api/v1/router.py`, swagger UI: `/api/v1/docs`, OpenAPI JSON: `/api/v1/openapi.json`.

### 3-1. `/auth` — 인증

| Method | Path | 권한 | 설명 |
|---|---|---|---|
| POST | `/auth/login` | (anon) | 로그인. body `{username, password}` |
| POST | `/auth/logout` | 로그인 | |
| PATCH | `/auth/password` | 로그인 | 비밀번호 변경 |
| GET | `/auth/me` | 로그인 | 현재 사용자 + 4단계 접근 범위 |
| POST | `/auth/password-reset-requests` | (anon) | 비밀번호 리셋 요청 |

`/auth/me` 응답:
```json
{
  "user": {"user_id", "name", "email", "role"},
  "access_scope": {
    "customer_ids": ["C-1"],
    "region_ids":   ["R-1"],
    "site_id":      "site-001",
    "site_name":    "한사랑종합병원",
    "zone_ids":     ["zone-A","zone-B"]
  }
}
```

### 3-2. `/dashboard` — 대시보드

| Method | Path | 설명 |
|---|---|---|
| GET | `/dashboard/summary` | 알림 카드·재고·유통기한 카운트 |
| GET | `/dashboard/sku-movement` | SKU Movement Top 5 |
| GET | `/dashboard/validity-top` | Validity Top List |
| GET | `/dashboard/stock-watchlist` | Stock Watchlist (부족·과다·임박) |

### 3-3. `/inventory` — 재고

| Method | Path | 설명 |
|---|---|---|
| GET | `/inventory/stock` | SKU 목록 (search·status·sort·page) |
| GET | `/inventory/stock/{sku_id}` | SKU 단건 |
| GET | `/inventory/stock/{sku_id}/trend` | 재고 추이 (7일·30일) |
| GET | `/inventory/batches` | batch 목록 (sku 또는 section 필터) |
| GET | `/inventory/zones/{zone_id}/sections` | zone 내 섹션 목록 |
| GET | `/inventory/zones/{zone_id}/sections/{section_id}` | 섹션 상세 + Last Scan Information |
| GET | `/inventory/events` | inventory_events 목록 (picking·replenishment 이력) |
| GET | `/inventory/events/{event_id}/snapshots` | event 스냅샷 이미지 presigned URL |
| GET | `/inventory/skus` | SKU 목록 (FE Q-1 권한 분리) |
| POST | `/inventory/refill-requests` | 보충 요청 생성 (field_manager) |
| GET | `/inventory/refill-requests` | 보충 요청 목록 |
| POST | `/inventory/inbound` | 입고 등록 |
| POST | `/inventory/manual` | 수동 재고 조정 (감소) |

### 3-4. `/expiry` — 유통기한

| Method | Path | 설명 |
|---|---|---|
| GET | `/expiry/batches` | 유통기한 batch 목록 (sort=expiry_asc/desc, status 필터) |
| GET | `/expiry/risk-items` | 위험 SKU + chip 카운트 |
| GET | `/expiry/fefo/compliance` | FEFO 준수율 (일자별 시계열) |
| GET | `/expiry/fefo/violations` | FEFO 위반 목록 |
| GET | `/expiry/fefo/by-zone` | zone별 FEFO 위반 |

### 3-5. `/alerts` — 알림

| Method | Path | 설명 |
|---|---|---|
| GET | `/alerts` | 알림 목록 (status·alert_type 필터) |
| PATCH | `/alerts/{alert_id}` | 알림 상태 변경 (`read` / `in_process` / `completed`) |
| GET | `/alerts/settings` | 알림 임계값 설정 |
| PATCH | `/alerts/settings/{setting_id}` | 임계값 변경 |

### 3-6. `/analytics` — 통계

| Method | Path | 설명 |
|---|---|---|
| GET | `/analytics/consumption` | 월별 소비량 |
| GET | `/analytics/outbound-frequency` | SKU별 출고 빈도 |
| GET | `/analytics/zone-access` | zone별 사람 접근 통계 |
| GET | `/analytics/kpi` | KPI 시계열 (inventory_accuracy 등) |

### 3-7. `/monitoring` — AI 모니터링

| Method | Path | 설명 |
|---|---|---|
| GET | `/monitoring/motion-logs` | AI 인식 품질 로그 |
| GET | `/monitoring/detection-metrics` | fps·accuracy 시계열 |
| GET | `/monitoring/scan-logs` | 스캔 실패 로그 |

### 3-8. `/admin` — 관리자 (super_admin / ops_manager)

| Method | Path | 설명 |
|---|---|---|
| GET | `/admin/users` | 사용자 목록 |
| POST | `/admin/users` | 사용자 생성 |
| PATCH | `/admin/users/{user_id}` | 사용자 수정 |
| GET | `/admin/users/{user_id}/permissions` | zone 권한 |
| POST | `/admin/users/{user_id}/permissions` | 권한 부여 |
| DELETE | `/admin/users/{user_id}/permissions/{zone_id}` | 권한 회수 |
| GET | `/admin/skus` | SKU 목록 (관리자) |
| POST | `/admin/skus` | SKU 생성 |
| GET | `/admin/users/password-reset-requests` | 비밀번호 리셋 요청 목록 |
| PATCH | `/admin/users/password-reset-requests/{id}` | 처리 |
| **POST** | **`/admin/alerts/trigger-stock`** | **재고 알림 잡 수동 트리거 (시연·디버그)** |
| **POST** | **`/admin/alerts/trigger-expiry`** | **유통기한 알림 잡 수동 트리거** |

### 3-9. `/scope` — 권한 범위

| Method | Path | 설명 |
|---|---|---|
| GET | `/scope/customers` | super_admin 접근 가능 고객사 |
| GET | `/scope/regions` | 접근 가능 region |
| GET | `/scope/sites` | 접근 가능 site |
| GET | `/scope/zones` | 접근 가능 zone |

### 3-10. `/events` — zone access 이벤트

| Method | Path | 설명 |
|---|---|---|
| POST | `/events/access` | (Internal) DCA가 relay하는 PLOTTER_EXIT 등 |
| GET | `/events/access` | 이벤트 목록 |

### 3-11. `/scans` — 운영자 수동 스캔

| Method | Path | 설명 |
|---|---|---|
| POST | `/scans` | 운영자가 수동으로 스캔 트리거. BE가 scan_id 생성 후 DCA `/scan-queue` 호출 (ADR-047) |
| GET | `/scans/{scan_id}` | scan 진행 상태 |

### 3-12. `/internal` — DCA/AI 전용 (네트워크 단계 신뢰)

| Method | Path | 설명 |
|---|---|---|
| POST | `/internal/scan/result` | DCA → BE 스캔 결과 전송 (process_scan_result) |
| POST | `/internal/scan/item-update` | DCA → BE 스캔 아이템 retry 결과 |
| POST | `/internal/scan/state` | DCA → BE scan_state push (라이프사이클) |
| POST | `/internal/scan/{scan_id}/image` | DCA → BE 이미지 multipart 업로드 → S3 |
| GET | `/internal/sections` | DCA가 BE에서 section 메타 조회 |
| POST | `/internal/ai/settings-sync` | AI 서버가 BE 설정 동기화 |

---

## 4. DCA HTTP API (port 8001)

운영 EC2 내부 또는 온프레미스. 정본: `docs/api/dca/http_api.md`, `onpremise/embedded/device_control_api/app/api/v1/*.py`.

### 4-1. `/event/access` — AI 이벤트 수신 (ADR-029)

| Method | Path | 설명 |
|---|---|---|
| POST | `/event/access` | PLOTTER_ENTER / PLOTTER_EXIT 이벤트. AI 카메라 호출 |

요청:
```json
{
  "event_type": "PLOTTER_ENTER" | "PLOTTER_EXIT",
  "camera_id": "camera-001",
  "plotter_id": "plotter-001",
  "current_person_count": 1,
  "timestamp": "2026-05-21T13:00:00Z"
}
```
응답: `202 Accepted`.

### 4-2. `/scan-queue` — 스캔 트리거 (ADR-039)

| Method | Path | 설명 |
|---|---|---|
| POST | `/scan-queue` | AI 서버 또는 BE가 스캔 시작. person_count 게이팅 후 즉시·대기 처리 |

요청:
```json
{
  "sections": [1, 2],
  "plotter_id": "plotter-001",
  "zone_id": "zone-A",
  "scan_id": 1716200000001,   // (선택) BE 외부 주입 시
  "trigger_source": "access" | "manual"
}
```
응답:
```json
{
  "scan_id": 1716200000001,
  "status": "queued" | "accepted",
  "message": "...",
  "sections": [1, 2],
  "plotter_id": "plotter-001",
  "trigger_source": "access"
}
```

### 4-3. `/internal/snap` — Jetson → DCA 이미지 업로드

Jetson이 촬영 후 multipart로 이미지 push. DCA가 SSS·BE에 분기.

### 4-4. `/plotter/*` — 수동 조작 (운영자)

| Method | Path | 설명 |
|---|---|---|
| POST | `/plotter/move` | XY 이동 |
| POST | `/plotter/set-position` | 섹션 이동 |
| POST | `/plotter/shot-image` | 수동 촬영 |
| POST | `/plotter/stop` | 즉시 정지 |
| POST | `/plotter/home` | 홈 복귀 |
| GET | `/plotter/position` | 현재 좌표 조회 |

person_count > 0이면 큐에 대기, == 0이면 즉시 실행.

### 4-5. `/sections` — 섹션 정보

| Method | Path | 설명 |
|---|---|---|
| GET | `/sections/{section_id}` | DCA가 BE에서 section 좌표·메타 조회 (cache) |

### 4-6. `/debug` — 디버그 (개발)

| Method | Path | 설명 |
|---|---|---|
| GET | `/debug/queue/{plotter_id}` | 큐 상태 + section 스냅샷 |
| GET | `/debug/person-count/{plotter_id}` | 현재 person_count |

### 4-7. `/` — 헬스체크

| Method | Path | 설명 |
|---|---|---|
| GET | `/` | `{status: "ok", mode: "live"}` |

---

## 5. DCA ↔ Jetson MQTT 규약

정본: `docs/api/mqtt/protocol.md`.

### 5-1. 브로커
| 항목 | 값 |
|---|---|
| 호스트 | `k14s302.p.ssafy.io:1883` (운영) |
| 인증 | username `s302`, password `1` (`allow_anonymous=true`라 클라이언트 인증 정보는 옵션) |
| 프로토콜 | MQTT 3.1.1 (paho-mqtt v2) |

### 5-2. 토픽

| 토픽 | 방향 | QoS | Retain | 용도 |
|---|---|---|---|---|
| `plotter/cmd` | DCA → Jetson | 1 | false | 명령 |
| `plotter/res` | Jetson → DCA | 1 | false | 응답 (T_ID echo) |
| `plotter/state` | Jetson → DCA | 0 | true | 200ms 주기 상태 |

### 5-3. 명령 포맷 (`plotter/cmd`)

```json
{
  "T_ID": "<uuid4>",
  "P_ID": "plotter-001",
  "action": "<액션 이름>",
  "param": { ... }
}
```

### 5-4. 응답 포맷 (`plotter/res`)

```json
{
  "T_ID": "<echo>",
  "bool": true | false,
  "error": "<사유>",
  ...액션별 추가 필드
}
```

### 5-5. 액션 목록

| action | 설명 | param |
|---|---|---|
| `goto_xy` | XY 상대 이동 | `{dir: "+x"\|"-x"\|"+y"\|"-y", dist: mm}` |
| `goto_sec` | 섹션 이동 (XY) | `{type: "SECTION", num: "1"}` |
| `move_z` | Z 상대 이동 | `{dir: "+z"\|"-z", dist: mm}` |
| `z_home` | Z 원점 복귀 | `{}` |
| `snap` | 촬영 + JPEG HTTP 전송 | `{}` |
| `homing` | XY (0,0) 절대 이동 | `{}` |
| `set_home` | 현재 위치를 (0,0)으로 리셋 | `{}` |
| `stop` | 즉시 정지 (최우선) | `{}` |
| `get_position` | XY 좌표 조회 | `{}` |

### 5-6. 명령 우선순위
```
1. stop (최우선)
2. homing
3. 일반 (goto_*, snap, move_z 등)

이동 ↔ snap 사이 선점 금지
snap 중 중단 불가
```

### 5-7. 좌표계
- **XY (CoreXY)**: 좌하단 `(0,0)`, `+X` 우, `+Y` 위. 단위 mm
- **Z (카메라 서보)**: `z=0` 선반 밀착, `+z` 멀어짐. 단위 mm. 안전 범위 [0, 55mm]

---

## 6. 외부 SSS (Section Scan Server) API

정본: `docs/api/sss/external_api.md`. 외부 기업 제공 (`paymentinapp.iptime.org:9000`).

### 6-1. 통신 규약
- HTTP POST + `multipart/form-data`
- 이미지를 `image` field로 업로드 + 메타 form fields

### 6-2. 엔드포인트

#### `POST /analyze/overview`

| field | 타입 | 비고 |
|---|---|---|
| `image` | file (jpg) | 촬영 이미지 |
| `scan_id` | string | DCA가 str 변환 |
| `section_id` | string | int → str |
| `frame_id` | string | snap 카운터 |
| `x_mm`, `y_mm`, `z_mm` | string | (선택) |
| `camera_id`, `calibration_id` | string | (선택) |

응답 `AnalysisResponse` JSON:
```json
{
  "scan_id": 1716200000001,
  "mode": "overview",
  "section_id": 1,
  "frame_id": 1,
  "next_action": "SECTION_FINISH" | "MOVE_FRONT" | "MOVE_BACK"
              | "MOVE_LEFT" | "MOVE_RIGHT" | "MOVE_UP" | "MOVE_DOWN"
              | "NEXT_AREA" | "MOVE_RIGHT_SECTION" | "MOVE_UP_SECTION",
  "next_action_mm": 30.0,
  "detected_item_count": 4,
  "read_success_count": 4,
  "read_fail_count": 0,
  "items": [...],
  "confirmed_items": [...],
  "pending_items": [...],
  "retry_items": [...],
  "skipped_items": [...],
  "confirmed_count": 4,
  "pending_count": 0,
  "retry_count": 0,
  "skipped_count": 0,
  "retry_target_ids": []
}
```

#### `POST /analyze/retry`

| field | 타입 | 비고 |
|---|---|---|
| `image` | file | 기존 이미지 재사용 가능 |
| `scan_id`, `section_id` | string | |
| `target_item_id` | string | overview의 retry_target_ids[i] |
| `retry_count` | string | 1-based 시도 횟수 |
| `frame_id`, `overview_x_mm` 등 | (선택) | |

응답: `AnalysisResponse` (mode="retry").

### 6-3. AnalysisItem 스키마

```json
{
  "item_id": 1,
  "sku_id": null,                  // SSS는 안 반환. DCA·BE가 매핑 후 채움
  "barcode": "8809999999999",
  "expiry_date": "2026-08-20",     // 'YYYY-MM-DD'
  "read_success": true,
  "read_method": "barcode" | "ocr",
  "quantity": 1,
  "save_status": "CONFIRMED" | "PENDING" | "RETRY_REQUIRED" | "SKIPPED",
  "needs_retry": false,
  "retry_count": 0,
  // 위치·bbox 정보 (생략)
}
```

### 6-4. DCA next_action 처리

| 값 | DCA 동작 |
|---|---|
| `SECTION_FINISH` | 섹션 스캔 종료. 집계 후 BE로 scan/result 전송 |
| `MOVE_FRONT` | Z 감소 후 재촬영 + overview 재호출 |
| `MOVE_BACK` | Z 증가 후 재촬영 + overview 재호출 |
| `MOVE_LEFT` / `RIGHT` / `UP` / `DOWN` | XY 이동 후 재촬영 |
| `NEXT_AREA` / `MOVE_*_SECTION` | XY 이동(+x/+y) 후 재촬영 |
| `null` / `""` | SECTION_FINISH와 동일 |
| 그 외 미정의 | WARN 로깅 후 SECTION_FINISH 강제 |

재촬영 후 `retry_target_ids` 유무로 추가 분기:
- 비어있음 → `analyze_overview` 계속
- 있음 → 각 target_item_id별 `analyze_retry` (MAX_RETRY=3)

---

## 7. 에러 응답

### 7-1. 공통 HTTP 코드
| 코드 | 의미 | 응답 본문 |
|---|---|---|
| 200 | OK | `{data, message, receivedAt}` |
| 201 | Created | 동일 |
| 400 | Bad Request | `{detail: "<사유>"}` |
| 401 | Unauthorized | JWT 검증 실패 |
| 403 | Forbidden | 권한 부족 (role·zone_permission) |
| 404 | Not Found | 리소스 없음 |
| 422 | Validation Error | Pydantic 검증 실패 (필드 단위) |
| 500 | Internal | 처리 실패 (backend exception_handler가 CORS 헤더 보장) |

### 7-2. 422 응답 형식
```json
{
  "detail": [
    {"loc": ["body","sku_id"], "msg": "field required", "type": "value_error.missing"}
  ]
}
```

---

## 8. 실시간 통신 — Socket.io

### 8-1. 연결
```javascript
const socket = io('https://k14s302.p.ssafy.io', {
  auth: {site_id: 'site-001'},
  path: '/socket.io/'
});
```

BE가 connect 시 `sio.enter_room(sid, f"site_{site_id}")` — site별 격리.

### 8-2. 서버 → 클라이언트 이벤트

| 이벤트 | 데이터 | 트리거 |
|---|---|---|
| `inventory_update` | `{type: "inventory_event" \| "batches", data: {...}}` | MongoDB Change Stream (inventory_events insert / batches insert/update/replace) |
| `alert` | `{type: "alert", data: {...}}` | MongoDB Change Stream (alerts insert) |
| `scan_state` | `{scan_id, section_id, status, ...}` | DCA가 scan_state push 시 |

### 8-3. 클라이언트 → 서버
없음 (one-way subscription).

---

## 9. Rate Limit·Quota
현재 미적용 (개발·시연 환경). 운영 본격 시 nginx layer에 도입 검토.

---

## 10. 변경 이력

| 날짜 | 변경 |
|---|---|
| 2026-05-19 | 초안 작성 (BE 60+ endpoint) |
| 2026-05-20 | scan_id INT 통일, expiry_date string, admin debug endpoint 추가 |
| 2026-05-21 | /inventory/skus 권한 분리, /inventory/events에 scan_id 노출, 산출물 제출용 통합 |

---

## 11. 관련 ADR

- ADR-009 — 알림 발송 (Pushgateway 미활용 결정)
- ADR-012 — 알림 발송 조건 (rank-based + auto-close)
- ADR-015 — plotter-section N:M
- ADR-016 — DCA 분리 배포
- ADR-024/036 — Z·retry 정책
- ADR-027/034 — 카메라 ROI 매핑
- ADR-028 — section_id INT 통일
- ADR-029 — DCA 인원 게이팅
- ADR-033 — event_type 정의
- ADR-039 — SSS enterprise 메인 + DCA 주도 루프
- ADR-041 — 절대값 reconcile
- ADR-042 — 초기 스캔 분기
- ADR-044 — batch by expiry_date
- ADR-047 — 운영자 수동 스캔 통합
