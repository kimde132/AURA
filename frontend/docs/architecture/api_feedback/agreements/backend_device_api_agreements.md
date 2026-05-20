# Device / Scan API — Backend 통보·합의서

> **작성**: Backend (강동휘)
> **회신일**: 2026-05-19
> **대상 요청**: [requests/backend_device_api_coordination_note.md](../requests/backend_device_api_coordination_note.md) §3.0 (수동 스캔 트리거)
> **상태**: §3.0 단발 트리거 확정 / §3.1~§3.6 별도 회차로 분리
> **관련 ADR**: ADR-029(폐기) → **ADR-039 DCA 주도 스캔 루프** → **ADR-047 DCA DB 의존성 제거**

본 문서는 위 요청 §3.0 "웹에서 수동 스캔 트리거"에 대한 백엔드 측 설계 결정 통보입니다.
협의 항목 §3.1~§3.6(라이브뷰·calibration·retry 등)은 본 회차 범위 밖이며, 후속 회차로 분리합니다.

---

## 0. 먼저 — 자동 흐름 정정 (ADR-029 → ADR-039)

요청 §3.0 (1)에서 명시한 자동 흐름은 **ADR-029 시점 가정이며 현재 시스템과 다릅니다.**
ADR-039 결정에 따라 스캔 루프 주체가 SSS → **DCA**로 전환되었습니다.

### 현재 자동 흐름

```
[자동 흐름 — DCA 주도 루프, ADR-039]
 AI 서버 (고정 카메라)
   ├─ POST /event/access          → DCA  (PLOTTER_ENTER/EXIT, person_count 캐시)
   └─ POST /scan-queue            → DCA  (sections: [section_id], plotter_id)
        ↓
   DCA가 큐잉 + Jetson 제어(goto_sec / snap) + SSS /analyze/overview 호출
        ↓
   next_action 분기 루프 (MOVE_FRONT/BACK/UP_SECTION/RETRY)
        ↓
   SECTION_FINISH → DCA가 POST /internal/scan/result → 클라우드 백엔드
        ↓
   inventory_events MongoDB Change Stream → Socket.io `inventory_update`
        ↓
   프론트 대시보드
```

### 핵심 변경 요점

| 사실 | 의미 |
|---|---|
| **SSS는 stateless** | 모든 분석 호출에 `image` 필수. SSS는 이미지 저장도 pull도 안 함. `/move·/set-position·/shot-image`를 SSS가 호출하지 않음. |
| **DCA가 스캔 루프 주체** | `/scan-queue` 한 번 호출이면 DCA가 끝까지 진행 (이동·촬영·분석·재시도·결과 전송) |
| **ADR-029 충돌 우려는 해소됨** | 자동/수동 모두 동일한 `/scan-queue` 게이트로 흐름 → 양립 자연스러움 |
| **ADR-047 (DCA DB 의존성 제거)** | DCA는 MySQL/Redis 직접 접근 폐기. section 좌표는 BE `/internal/sections`로 조회. |

### `/move`, `/set-position`, `/shot-image` 엔드포인트의 현재 의미

- 자동 스캔 루프에서는 사용하지 않음
- **외부 클라이언트(대시보드) 수동 제어 / 캘리브레이션용** 으로 코드 유지
- 미래 SSS 주도 전환 시 재활용 가능

→ 시스템 다이어그램: [docs/diagrams/system_architecture.md](../../../../../docs/diagrams/system_architecture.md), 시퀀스: [docs/diagrams/scan_e2e_sequence.md](../../../../../docs/diagrams/scan_e2e_sequence.md)

---

## 1. 수동 스캔 트리거 — 합의 결과

운영자가 웹에서 "이 섹션 지금 한 번 스캔" 버튼을 누르면 → **자동 흐름과 동일한 `/scan-queue` 게이트에 진입**합니다.
`trigger_source` 만 다릅니다 (`"manual"` vs `"access"`).

### 1-1. 클라우드 백엔드 신규 엔드포인트

```
POST /api/v1/scans
Authorization: Bearer <JWT>
Content-Type: application/json

Request body
{
  "section_id": 123
}

Response 202 Accepted
{
  "scan_id": 1716098400000,
  "section_id": 123,
  "status": "accepted"
}
```

| 항목 | 값 |
|---|---|
| **인증** | JWT 필수. `site_id`, `zone_id`, `role`을 claim에서 추출 |
| **권한** | 운영 관리자 / 현장 관리자(JWT의 zone_id가 대상 section의 zone_id와 일치) |
| **scan_id** | **BE가 생성** (`int(time.time() * 1000)` 또는 ObjectId 등 — 내부 정책). 즉시 응답에 포함 |
| **trigger_source** | BE 서버측에서 `"manual"`로 강제 기록. FE는 body에 보내지 않음 |
| **plotter_id / zone_id** | BE가 `sections` 테이블에서 join으로 도출 → DCA `/scan-queue`에 전달 |

### 1-2. 내부 호출 (BE → DCA)

```
POST /scan-queue  (DCA :8001)
Content-Type: application/json

{
  "scan_id": 1716098400000,     // ← 신규: BE가 생성한 scan_id를 외부 주입
  "sections": [123],
  "plotter_id": "plotter-1",
  "zone_id": "zone-A"
}
```

DCA `ScanQueueRequest` 스키마에 `scan_id?: int` 옵션 필드를 추가합니다(미지정 시 종전대로 DCA 자체 생성).

### 1-3. 에러 모델

| HTTP | 의미 |
|---|---|
| 202 | 수락. 즉시 큐잉 또는 즉시 실행 (DCA가 person_count 게이팅으로 흡수) |
| 403 | JWT zone_id != section.zone_id (현장 관리자) 또는 권한 없음 |
| 404 | section_id 없음 |
| 504 | DCA `/scan-queue` 응답 timeout |
| 500 | 그 외 (DCA 미연결 등) |

> **409 (동일 plotter 진행 중) 는 사용하지 않습니다.** DCA가 person_count 큐로 자동 흡수하므로 BE는 통과 후 위임합니다.

---

## 2. 스캔 진행 전파 — Socket.io `scan_state` 채널 신설

DCA가 스캔 진행 단계마다 BE로 push하고, BE가 Socket.io로 emit합니다.

### 2-1. Socket.io 이벤트 계약

```
event: scan_state

payload
{
  "scan_id":        1716098400000,
  "section_id":     123,
  "plotter_id":     "plotter-1",
  "zone_id":        "zone-A",
  "status":         "accepted" | "moving" | "scanning" | "analyzing" | "finished" | "error",
  "trigger_source": "manual" | "access",
  "current_action": "MOVE_UP_SECTION",   // 진행 중일 때 (optional)
  "error_message":  "...",                // status=error 일 때
  "ts":             "2026-05-19T10:00:00Z"
}
```

| status | 발생 시점 |
|---|---|
| `accepted` | BE `POST /scans` 수락 직후, 또는 AI 자동 트리거 수신 후 DCA 큐잉 직후 |
| `moving` | DCA가 goto_sec 또는 MOVE_* next_action 실행 중 |
| `scanning` | DCA가 snap(촬영) 직후 ~ SSS 호출 직전 |
| `analyzing` | DCA가 SSS `/analyze/overview` 또는 `/analyze/retry` 응답 대기 중 |
| `finished` | SECTION_FINISH 처리 완료 (이후 `inventory_update` 도 별개로 emit) |
| `error` | snap 실패 / MAX_ITERATIONS 초과 / SSS 분석 실패 등 |

### 2-2. DCA → BE 내부 push 엔드포인트

```
POST /api/v1/internal/scan/state  (BE :8000)
Content-Type: application/json

{
  "scan_id":        1716098400000,
  "section_id":     123,
  "plotter_id":     "plotter-1",
  "zone_id":        "zone-A",
  "status":         "moving",
  "current_action": "goto_sec",
  "ts":             "2026-05-19T10:00:00Z"
}
```

- 인증: 내부 네트워크 신뢰 (별도 토큰 미적용 — `/internal/*` 정책 동일)
- 처리: `scan_sessions` MongoDB doc의 `status_history[]`에 push + 최신 `status` upsert → Change Stream → Socket.io emit

### 2-3. MongoDB `scan_sessions` 스키마 보강

```jsonc
{
  "_id":          "scan:1716098400000",
  "scan_id":      1716098400000,
  "section_id":   123,
  "zone_id":      "zone-A",
  "trigger_source": "manual",          // ← 신규
  "status":       "finished",          // ← 신규 (최신 상태)
  "status_history": [                  // ← 신규
    { "status": "accepted",  "ts": "..." },
    { "status": "moving",    "ts": "..." },
    { "status": "scanning",  "ts": "..." },
    { "status": "analyzing", "ts": "..." },
    { "status": "finished",  "ts": "..." }
  ],
  // 기존 finished 시 집계 필드 (status_total_quantity 등) 그대로 유지
}
```

---

## 3. FE 영향

| 모듈 | 변경 |
|---|---|
| `src/api/scanApi.js` | `POST /api/v1/scans` 호출 클라이언트 신설. `apiClient` 위에서 단일 baseURL 사용 |
| `src/store/scanStore.js` | Socket.io `scan_state` 이벤트 수신 + 상태 머신 갱신 |
| Section Console 화면 | 수동 트리거 버튼 → `POST /scans` 호출 후 `scan_id` 보관 → `scan_state` 수신하여 진행 표시 |
| Dashboard | 기존 `inventory_update` 이벤트 그대로 |

> 옵션 A(클라우드 백엔드 프록시) 단일 선택. 옵션 B(LAN 직접 호출)는 사외 접근·보안 사유로 채택하지 않습니다.

---

## 4. 범위 분리 안내 (§3.1~§3.6)

본 회차에서는 §3.0 단발 트리거만 합의합니다.
아래 항목은 후속 회차로 분리합니다.

| 항목 | 분리 사유 |
|---|---|
| §3.1 라이브뷰 (`/shot-image` JPEG 스트리밍) | DCA `/shot-image`는 외부 클라이언트(대시보드) 수동 제어용으로 코드 존재. 클라우드 프록시 신설 시 이미지 응답 방식(바이너리 vs S3 URL) 별도 결정 필요 |
| §3.2 next_action 진행 단계 노출 | 본 회차 §2(`scan_state` 5단계)로 대체 — 추가 세분화는 후속 |
| §3.3 Scan 데이터 계약 (scan_items / inventory_snapshots / summary) | 자동 흐름 SECTION_FINISH 결과 처리와 통합 검토 필요 |
| §3.4 Section CRUD 권한 / site_id 위치 | 본 회차에서는 수동 트리거 권한만 합의. Section CRUD는 별도 |
| §3.5 retry / 에러 알림 채널 | retry는 DCA 주도 루프 내부 동작이므로 FE 노출 정책 별도 |
| §3.6 Calibration 저장 위치 | ADR-034 B안 적용 중 (`/internal/ai/settings-sync`). 별도 회차 |

---

## 5. 구현 일정

| 단계 | 결과물 |
|---|---|
| 본 노트 합의 후 즉시 | DCA `ScanQueueRequest.scan_id` 추가 + 단계별 BE push 호출 5건 |
|  | BE `POST /api/v1/scans` + `POST /api/v1/internal/scan/state` + Socket.io emit |
|  | `scan_sessions` 컬렉션 스키마 보강 (`trigger_source`, `status`, `status_history[]`) |
| 합의 후 | `docs/api/dca_http_api.md` + `docs/project/04_api_endpoints.md` 갱신 |

본 노트에 추가 의견 있으면 회신 부탁드립니다. 의견 없으면 위 일정대로 진행합니다.

---

## 6. 원 요청 흡수 (requests/backend_device_api_coordination_note.md — 2026-05-19 합본)

> 본 agreement 가 단일 진실. 아래는 원 요청(FE, 김보경 2026-05-13 작성·05-17 우선순위 갱신)의 핵심을 흡수한 요약이며, **원본 `requests/backend_device_api_coordination_note.md` 삭제는 BK 수행**(snapshot_agreements §4 패턴 동일).

**원 요청 배경/목적**: 프론트는 현장 장비 FastAPI(로컬망)를 직접 못 부름. 데모 라인 "웹 버튼 → 플로터 섹션 이동·촬영 → 스캔 → 재고변화 → 대시보드 실시간". 그 시작점(웹 수동 스캔 트리거) endpoint·인증·계약 합의가 병목이라 §3.0 으로 우선 협의 요청.

**원 요청 §2 옵션 (FE 제시)** → **backend §1·§3 으로 옵션 A 확정**:
- A 클라우드 백엔드 프록시(권장) — ✅ 채택 (`POST /api/v1/scans`)
- B 프론트가 장비 FastAPI 직접 호출 — ✗ 기각(사외 접근·보안)
- C Mock-First 병행 — FE 측 진행 방식(여전히 유효, 회신 무관 동작)

**원 요청 §3.0 질문 → backend 답 매핑**:
- (1) "자동 흐름 이해 맞나?" → §0: ADR-029 가정 *틀림*, ADR-039 DCA 주도로 정정
- (2) "자동 흐름에 올라타는 최소 단발 트리거" → §1: `POST /api/v1/scans {section_id}` 동일 게이트
- (3) "ADR-029 양립 가능? trigger_source 구분?" → §1: ADR-029 폐기로 충돌 해소. `trigger_source`는 **BE가 manual 강제**(FE 미전송). 권한=운영/현장관리자(zone 일치)
- (4) "이번엔 §3.0 만, 나머지 추후" → §4: §3.1~§3.6 후속 회차 분리 확정

**원 요청 §3.1~§3.6 (후속 회차로 이월 — 본 agreement §4 에 분리 명시)**:
- §3.1 경로/이미지 응답 · §3.2 scan 상태 전파(→본 §2 scan_state 로 1차 충족) · §3.3 Section/Scan 데이터 계약 · §3.4 인증·권한(**Section CRUD 권한 = C-2/Q-6 와 연결, 미확정**) · §3.5 에러·재시도 · §3.6 Calibration(ADR-034 B안)

**FE 작업 분기(원 §4)** = 본 agreement §3 으로 대체: `scanApi.js`·`scanStore.js`·Section Console.

> **흡수 완료.** 원본 `requests/backend_device_api_coordination_note.md` 는 본 문서로 단일화됨 → 삭제 BK 수행. 후속 회차(§3.1~§3.6) 협의는 신규 request 로 별도 작성.
