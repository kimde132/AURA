# Backend 협의·확인 회신 (Backend → Frontend)

> Frontend의 `requests/backend_followup_request.md` (11개 Q) 회신.
> 작성: 2026-05-19, Backend.
> 구현 항목은 본 PR 내 코드 변경 + 단위 검증 완료. 회신만 항목은 의도/일정/방향 회신.

---

## 빠른 분류

| Q | 처리 결과 | 본 PR 변경 |
|---|---|---|
| Q-1 | ✅ **backfill SQL + 문서 정정 완료** (운영 적용은 작성자 직접) | infra/mysql/migrations/* + 03_db_schema.md |
| **Q-2** | ✅ **옵션 A 채택 — 구현 완료** | inventory_service / inventory_repo / scan_repo |
| Q-3 | 의도 회신 (현 설계 유지) | 없음 |
| **Q-4** | ✅ **구현 완료** | inventory_repo.find_sections* |
| Q-5 | 작성자 후속 (운영 1줄 insert 검증 예정) | 없음 |
| Q-6 | ✅ **구현 완료** (BaseModel + Generic 응답 첫 도입 endpoint) | admin.py / admin_service.py / admin_repo.py / models/admin.py + common.py Generic |
| Q-7 | 일정 회신 (MVP 데모 전 ship 완료 — 이미 머지) | 없음 |
| **Q-8** | ✅ **구현 완료** (+ 정규화 후속 회귀 1건 동반 정정) | scans.py |
| Q-9 | 인지·동의 (지금 액션 0) | 없음 |
| **Q-10** | ✅ **구현 완료** | inventory.py / inventory_service.get_events |
| Q-11 | 의견 회신 — 방안 B 선호 (구현은 별도 일정) | 없음 |

---

## 항목별 회신

### Q-1. customer/region seed (운영) — ✅ backfill SQL 작성 완료

**진단 결과 확정**: FE 안내(*"코드/schema 변경 불필요 — 데이터만"*) 정확. 검증:
- BE `auth_repo.get_user_by_id`가 이미 `customers → regions → sites` LEFT JOIN으로 customer_id/region_id/name까지 응답에 채움 (`admin_repo.py:35-53`).
- dev `infra/mysql/init/02_data.sql`은 customers(`C-1: AURA Hospital Group`), regions(`R-1: Korea`), sites.region_id 연결 모두 OK.
- → **운영 EC2 DB가 옛 시점에 init되어 customers/regions가 비어 있는 게 원인**. 신규 init 시는 02_data.sql로 자동 backfill.

**처리**:
- `infra/mysql/migrations/20260519_customer_region_backfill.sql` 신규 — 멱등 backfill SQL(`INSERT IGNORE` + `UPDATE WHERE region_id IS NULL`). 재실행 안전. 검증 쿼리 3종 포함.
- `docs/project/03_db_schema.md` 정정 — 테이블 목록 15개 → 20개(누락 5건 추가), customers→regions→sites→zones→sections 계층 구조 명시.

**운영 적용**: 작성자가 운영 EC2에서 직접 실행 (시점 별도). 적용 후 V1·V2 검증 쿼리로 4단계 JOIN 정상 확인 → `/auth/me`에 customer_ids/region_ids 자동 포함 → FE TopBar 4단계 breadcrumb 자동 복원.

### Q-2. scan 요약 4값 — ✅ 옵션 A로 구현

**선택**: 옵션 A — `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답에 `scan_summary` 필드 포함.

**응답 시그니처**:
```jsonc
{
  // 기존 필드 …
  "scan_summary": {
    "section_total_quantity": 12,
    "identified_quantity": 11,
    "unknown_quantity": 1,
    "last_scan_at": "2026-05-19T03:20:00Z",
    "scan_delta": 3      // 직전 scan 대비 section_total_quantity 차이. 이전 scan 부재 시 null
  }
  // scan 이력 없는 섹션은 "scan_summary": null
}
```

**근거 데이터**: BE `scan_sessions` 컬렉션의 가장 최근 `status="FINISHED"` doc + 직전 1개. `internal_service.process_scan_result`가 이미 `section_total_quantity / identified_quantity / unknown_quantity / finished_at` 필드를 채우고 있어 신규 데이터 수집 없음.

**구현**:
- `inventory_repo.find_latest_section_scan_summary(site_id, section_id)` 신규
- `inventory_service.get_zone_section_detail`이 호출 + 응답에 포함
- (보조) `scan_repo.find_latest_finished_sessions_for_section(...)` 메서드도 같이 신설 (테스트·재사용용)

FE 측 mock-first 흐름은 유지하고 실 API 응답에 자동 정합됩니다.

### Q-3. 수동 보정 +정정 경로 — 의도 회신

`inventory_service.manual_adjust`의 `delta > 0` 거절은 **의도된 설계**. 이유:
- (+) 정정도 결국 새 batch 발생 — `expiry_date` 필수. 그게 없는 채로 SKU 총량만 +N 하면 ADR-044 batch 단위(`(section_id, sku_id, expiry_date)`) 정합 깨짐.
- `/inventory/inbound`는 expiry_date(또는 lot)을 받도록 설계되어 있어 +정정의 *유일한 정상 경로*.
- AI undercount 정정 시 운영자가 실사로 batch 라벨에서 `expiry_date` 확보한다는 전제 정합.

**FE 안내 문구**: "수량 증가는 New Inbound (유통기한 입력) 사용" 1줄 그대로 OK. 별도 경로(예: manual에 expiry 동반 +보정) 계획 없음 — inbound 겸용이 최종 설계.

### Q-4. section_code 응답 추가 — ✅ 구현 완료

`inventory_repo.find_sections` / `find_sections_by_zone` SELECT 컬럼에 `s.section_code` 추가. inventory_service의 두 응답에도 `section_code` 키 포함:
- `GET /inventory/zones/{zone_id}/sections` items[].section_code
- `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답 section_code

운영 시 `section_code`가 `S-{section_id}` 패턴과 다른 *커스텀 값*으로 들어가면 자동 정합. FE 폴백(`'S-'+id`)도 그대로 두셔도 됩니다 — 응답에 값이 있으면 우선 사용되도록.

### Q-5. socket emit 1줄 검증

검증 자체는 **이번 PR 외 작성자 단독 후속**. 사용자가 운영 EC2에서:
```javascript
db.inventory_events.insertOne({
  site_id: "<운영 site>",
  event_type: "picking",
  zone_id: "<zone>",
  section_id: <int>,
  sku_id: "<sku>",
  before_qty: 10, after_qty: 9, delta_qty: -1,
  created_at: new Date()
});
```
실행 후 backend 로그에서 `inventory_update` emit 1회 확인 예정. 결과는 별도 통지. dev mock 모드는 그대로 동작 — FE 코드 변경 없음.

### Q-6. Section 등록 endpoint — ✅ 구현 완료 (admin 라우터 신설)

**경로** (FE `zoneApi.createSection`의 실 endpoint):
```
POST   /api/v1/admin/sections            section 생성
GET    /api/v1/admin/sections?zone_id=…  section 목록 (zone 필터 옵셔널)
GET    /api/v1/admin/sections/{id}       단일 조회
PUT    /api/v1/admin/sections/{id}       수정 (sections + plotter_sections 필드 동시 처리)
DELETE /api/v1/admin/sections/{id}       삭제 (plotter_sections 연쇄 삭제 후 sections)
```

**권한**: `super_admin` + `ops_manager`. field_manager는 마스터 등록 권한 없음 (WMS 도메인 표준 정합).

**Request 스키마** (`POST /admin/sections`):
```jsonc
{
  "section_name": "SEC-A1",
  "zone_id": "zone-A",
  "section_no": 1,              // 필수 — plotter_sections.section_no
  "plotter_id": "plotter-001",  // 옵셔널 — 미지정 시 plotter_sections INSERT 안 함 (zone-only section)
  "section_code": null,         // 미지정 시 S-{section_no} 자동 생성
  "priority": 1,
  "x_mm": 100.5, "y_mm": 50.0, "z_mm": 30.0,
  "camera_id": null
}
```

**Response 시그니처** (Pydantic BaseModel + Generic 명시 — 본 PR이 BaseModel 전환의 *첫 도입 endpoint*):
```
SuccessResponse[SectionAdminItem]  — POST/GET/{id}/PUT
SuccessResponse[SectionAdminListResponse]  — GET list
SuccessResponse                    — DELETE
```
SectionAdminItem 필드: `section_id, section_name, section_code, zone_id, section_no?, plotter_id?, priority?, x_mm?, y_mm?, z_mm?, camera_id?, last_scanned_at?, is_active, created_at, updated_at`.

**정규화 정합**: ADR-015 sections 정규화로 section_no/plotter_id는 plotter_sections에 분리되어 있음. service가 payload를 분리해서 `sections` INSERT + `plotter_sections` UPSERT.

**장비 좌표 자동 주입**은 본 회차 범위 밖 — 향후 device 회차에서 DCA `/internal/sections/{section_id}` 좌표 조회 흐름과 연결 검토.

**SuccessResponse Generic**: `common.py`의 SuccessResponse를 `Generic[T]`로 변경. 기존 141건 비명시 사용처(`response_model=SuccessResponse`)는 T가 Any로 해결되어 무영향. **전반 BaseModel 응답 전환은 별도 plan(`basemodel_response_migration.md`)으로 추적**.

### Q-7. scan 트리거 배포 시점

**이미 ship 완료**. `POST /api/v1/scans` + `POST /internal/scan/state` + Socket.io `scan_state`는 이전 MR (`5bc0e4d feat: 운영자 수동 스캔 트리거 및 scan_state push 구현`)로 master 머지 완료. MVP 데모(05-21) 전 운영 EC2에 배포되어 있는 상태.

FE 측 `SCAN_API_BACKEND_READY=true` 전환 가능 — 다만 본 PR의 Q-8 정정이 운영 배포 후에 토글하는 게 안전 (role 차단 회피).

### Q-8. scans.py role 상수 — ✅ 구현 완료

`_MANUAL_TRIGGER_ROLES = {"super_admin", "ops_manager", "field_manager"}`로 정정. 권한 분기:
- `super_admin`, `ops_manager`: zone 제한 없음
- `field_manager`: JWT `zone_id`가 section의 `zone_id`와 일치해야 통과 (기존 `site_admin` 위치)
- `ai_monitor`: 권한 없음 (수동 트리거 불가)

**추가 정정**: scans.py의 `_resolve_section`이 `sections.plotter_id`를 직접 SELECT하던 부분이 ADR-015 정규화로 깨져 있어 **plotter_sections JOIN으로 동반 정정** (별도 회귀였습니다 — Q-8과 같이 한 커밋에 처리).

### Q-9. Company Management Post-MVP

인지·동의. multi-tenant 사업 요구 발생 시 ②(편집) 단계부터 정식 논의 합의. 그 전까지 backend 액션 0. 응답 구조 ①(통합 endpoint `GET /companies/overview`)는 미래 시점에 결정 — frontend가 흡수 가능하다는 안내 반영.

### Q-10. /inventory/events display_name — ✅ 구현 완료

`GET /inventory/events` 응답 items[]에 다음 필드 모두 추가/유지:
- **`display_name`** (Q-10 요청. FEFO와 동일 패턴. `Accept-Language` 헤더로 ko/en 분기)
- `sku_name` (기존 필드, 하위 호환으로 유지)

구현:
- 라우터에 `lang: str = Depends(get_language)` 추가 (다른 inventory 엔드포인트와 동일 패턴)
- service에 `lang` 인자 + `_resolve_display_name(sku, lang)` 호출

FE의 렌더 `?? skuName` 우선 1줄 전환만 하시면 됩니다.

### Q-11. AI Monitoring (08) — 의견 회신

방안 B(POST → DB → 일반 API) 선호. 이유:
- 인프라 변경량 적음 (Pushgateway 보안그룹·Grafana nginx URL·`:3000` 충돌 모두 회피)
- 다른 BE-FE 패턴(Q-2 scan_summary 등)과 정합 — `GET /internal/ai/status` 같은 일반 endpoint로 통일
- 운영자 가치(*"AI 동작하는지"*)에 집중 — 엔지니어 FPS/VRAM 풀 대시보드는 AI측 로컬 유지(AI측 의도 정합)

**구현 일정**: 본 PR 범위 밖. 마감 후 일정 잡아 다음 진행:
1. POST 받는 형식 합의 (FE 출발 스키마 제안 환영) — `POST /internal/ai/status { ts, fps, vlm_queue, ... }`
2. BE 수신 핸들러 + 최근 1행 보관 (별도 MongoDB 컬렉션 또는 단일 doc)
3. `GET /internal/ai/status` 응답
4. FE 패널 wiring

방안 A는 현재 보류. 추후 엔지니어 대시보드 호스팅 요구가 들어오면 그때 재검토.

---

## 본 PR 외 후속

| 작업 | 책임 |
|---|---|
| Q-1 운영 EC2 SQL 실행 (`infra/mysql/migrations/20260519_customer_region_backfill.sql`) | 작성자 직접 — 코드/문서는 준비 완료 |
| Q-5 socket emit 1줄 검증 | 작성자 단독 |
| Q-6 장비 좌표 자동 주입 (등록 시 plotter 현재 좌표 채움) | 후속 device 회차 — endpoint·권한·계약은 본 PR 완료 |
| Q-11 방안 B 구현 (POST endpoint + 핸들러 + 응답) | 마감 후 일정 |

## 회신 메타

- 회신 작성: 2026-05-19
- 본 PR 머지 시점: TBD
- 추가 문의·재논의 필요 시 본 파일에 갱신 또는 `requests/`에 신규 항목 추가

---

## 2026-05-21 후속 — 통합 flow audit 결과 FE 협의 사항 3건

BE에서 BE↔DCA↔AI↔FE 7 흐름 contract 정합 검증(audit) 진행 결과, FE 측 변경이 필요한 3건 발견. 모두 **1~수 줄 변경**이며 BE는 이미 준비 완료. FE 팀 협의 부탁드립니다.

### F3-1 + F4-2 — 수동 스캔 트리거 실연결 (한 묶음)

**현 상태**: BE는 `POST /scans` ship 완료(2026-05-20 Q-7), 그러나 FE는 mock 모드 고정으로 BE 미호출.

| 위치 | 현재 | 필요 변경 |
|---|---|---|
| `frontend/src/api/scanApi.js:18` | `export const SCAN_API_BACKEND_READY = false;` | `true`로 변경 (코드 주석에 "ship 시 한 줄" 명시) |
| `frontend/src/store/scanStore.js:62` `wireSocket()` | 정의됨, 호출 없음 (dormant) | 앱 초기화 시점에 `scanStore.wireSocket()` 호출 활성화 |

**확인 사항**: 활성화 후 운영 환경에서 `POST /scans` 응답 `{scan_id, section_id, status: "accepted"}` 수신 + Socket.io `scan_state` 단계별 push 정상 수신 확인.

### F6-1 잔여 — section detail scan_summary 필드명 정합

**BE 처리 완료**: `SectionDetailResponse` 응답 구조를 nested `scan_summary` 객체 → **평탄 5 필드**로 변경 (2026-05-21 머지 예정).

**FE 변경 필요 1줄**:

| 위치 | 현재 | 필요 변경 |
|---|---|---|
| `frontend/src/components/zone/SectionDetailPage.js:362` | `detail.deltaVsPrevScan` | `detail.scanDelta` (BE 필드명 `scan_delta` 정합) |

**BE 응답 형태 (camelCase 변환 후)**:
```js
{
  data: {
    sectionId, sectionName, sectionCode,  // 기존 필드
    ...,
    sectionTotalQuantity,   // ← FE detail.sectionTotalQuantity로 평탄 접근 가능 (변경 없음)
    identifiedQuantity,
    unknownQuantity,
    lastScanAt,
    scanDelta,              // ← 이 필드명만 FE detail.deltaVsPrevScan에서 detail.scanDelta로 변경
  }
}
```

다른 4 필드(`sectionTotalQuantity`/`identifiedQuantity`/`unknownQuantity`/`lastScanAt`)는 FE 코드가 이미 평탄 접근하므로 BE 평탄화 후 자동 작동.

### 진행 안내

- **BE 측 변경 모두 머지 후 협의 예정**: 2026-05-21 audit fix MR 머지 후 FE 작업 진행하시면 됩니다.
- F3-1·F4-2 활성화로 운영에서 처음 실제 BE/DCA 흐름이 작동하게 됩니다. 활성화 직후 BE 로그(`POST /api/v1/scans`)·socket emit 빈도 확인 권장.
- 회신·재논의는 본 파일 또는 `requests/`에 추가해 주세요.

### 참고 docs

- BE audit 본문: `docs/plan/integration_flow_audit.md` (BE repo)
- 결정 ADR: ADR-030(section identifier), ADR-039(SSS integration), ADR-033(event_type)

---

## 원 요청 흡수 요약 (Frontend → Backend, snapshot)

> 본 agreement 가 이제 단일 진실. 아래는 원 요청(`requests/backend_followup_request.md`, 2026-05-17~05-19 작성, BK)의 Q별 **프론트 측 배경·요청 톤**을 응축한 스냅샷. **원본 삭제는 BK 수행**(snapshot_agreements §4 패턴 동일). 후속 협의 필요 시 신규 request 별도 작성.

**원 요청 톤(공통)**: FE 가 모든 화면을 mock-first 로 먼저 완성한 상태에서 발견·정리. 데모/마감 비차단(mock 폴백 보유). 단 "안 막힘 ≠ 안 해도 됨" — 실 연결·운영엔 backend 구현/회신 필요. "이렇게 해주세요" 가 아닌 **"현재 FE 상태 + backend 현황 중요성 + 선택지"** 형태로 요청.

**Q별 응축**:

| Q | FE 측 배경·요청 톤 | 우선순위 |
|---|---|---|
| Q-1 | 실배포 breadcrumb 4단계→site 단일 축소(`/auth/me` customer_ids null). FE 임시 분기로 site 폴백 동작 중. 부탁 = 운영 DB seed만(코드/스키마 무변경). | 낮음·비차단 |
| Q-2 | SSAFY §22-1 scan 요약 4값. FE mock-first 완성, 실 API 경로 회신 의존. 선택지 A(detail에 포함)·B(별도 endpoint), backend 편의 우선. | 비차단 |
| Q-3 | F-014 수동 보정 `delta>0` 거절 동작 — FE는 inline 차단·"New Inbound" 안내 적용. 의도 질문(별도 +정정 경로 계획 여부). | 낮음·문구 정합용 |
| Q-4 | ADR-030 "프론트=name+code" 정합용 section_code 응답 부탁. FE 는 `S-${id}` 파생 폴백으로 화면 정상(DDL 기본값과 동일). backend 커스텀 운영 계획 시에만 필수. | 낮음·무차단 |
| Q-5 | socket 양측 코드 배선 검증 완료. 운영 환경 1줄 `inventory_events.insertOne(...)` emit 발화 확인만 부탁(별도 seed 요구 아님). | 낮음·비차단 |
| Q-6 | SSAFY §8 section 등록 mock-first 풀구현(03-2 모달, OPS/SUPER 게이트). 실 endpoint·계약 + "현재 장비좌표 자동 저장" 가능성 협의. payload 출발 제안 = `{zone_id, section_name, section_no, section_code?, x/y/z_mm?, camera_id?}`. | 중·필수 아님 |
| Q-7 | scan 트리거 계약은 이미 확정·FE mock-first 완성. 단순 *배포 시점* 가벼운 핑. | 낮음·결정 요청 아님 |
| Q-8 | #1 audit 발견: `_MANUAL_TRIGGER_ROLES = {operation_admin, site_admin}` ↔ 현 4역할(super/ops/field/ai) 불일치 → ship 시점 전원 403. FE 인가 영역 아님. Q-7 동반 처리 부탁. | 낮음·ship-time |
| Q-9 | Company Management Post-MVP 메모. 지금 부탁 0 — multi-tenant 사업 요구 시점에 ②(편집) 정식 논의 후보. multi-warehouse 응답 형태(`warehouses[]`+`operator.scope[]`)면 FE 표시 자동 정합. | 최하·완전 무관 |
| Q-10 | events SKU 칸이 `sku_id` 만 와서 같은 화면 FEFO(`sku_name`) 와 좌우 비대칭. `display_name` denormalize 또는 FEFO 와 동일 필드명/유무로 일관 부탁(둘 중 하나). 필수 아님 — 미관 정합 목적. | 낮음·비차단 |
| Q-11 | 08 AI Monitoring 보류 건. AI측 입장·인프라 흔적까지 같이 정리해 방안 A(Pushgateway 재사용)·B(POST→DB→API) 제안. 결정·구현은 팀/서버담당자·AI측. FE 코드 0. | 낮음·제안 |

**흡수 완료.** 원본 `requests/backend_followup_request.md` 는 본 문서로 단일화 → BK 삭제. 본 agreement = FE↔BE 양측 합의·맥락 단일 진실.
