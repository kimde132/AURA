# 06. 인수인계 가이드

> 작성일: 2026-05-20
> 대상: 본 프로젝트를 새로 인수받는 개발자 (BE 중심, 다른 컴포넌트 연동 이해 포함)

## 1. 5분 오리엔테이션

**AURA** — AI 카메라 + 플로터 로봇으로 병원/약국 창고 의약품을 자동 스캔해 재고를 실시간 관리하는 시스템.

### 컴포넌트 4개

| | 위치 | 역할 | 주요 통신 |
|---|---|---|---|
| **BE** (클라우드) | `backend/` | FastAPI · MySQL · MongoDB · Socket.io · S3 | 외부 진입점, JWT 인증, 데이터 마스터 |
| **DCA** (온프레미스) | `onpremise/embedded/device_control_api/` | 플로터 제어 + AI 서버 ↔ BE 중계 | MQTT(플로터) · HTTP(BE/AI) |
| **AI** (온프레미스) | `onpremise/ai/` | 카메라 분석 · SSS forward · 자동 트리거 | HTTP(SSS/DCA/BE) |
| **FE** | `frontend/` | 대시보드 · 운영자 인터페이스 (Vite + JS) | HTTP(BE) + Socket.io |

추가로 외부 시스템 **SSS**(Section Scan Server, enterprise) — paymentinapp.iptime.org:9000. ADR-039.

### 핵심 결정 5개 (모르고 코드 읽으면 헷갈리는 것들)

1. **BaseModel `SuccessResponse[T]` Generic 응답** — `models/common.py`. 거의 모든 endpoint가 `{success, data, message}`로 wrap. events·DCA-internal-sections는 예외 (외부 호환).
2. **interface(ABC) 분리** — `services/interfaces/` + `repositories/interfaces/`. 헥사고날 → 3계층 변환 (ADR-001/002). DI는 router에서 수동.
3. **section 식별자 3종** — `section_id`(int PK), `section_code`("S-N" 자연 키, ADR-030), `section_no`(plotter-specific, plotter_sections). BE/AI는 section_code가 진실, DCA는 section_no+plotter_id로 plotter goto.
4. **재고 절대값 reconcile** (ADR-041) — 스캔 결과 = 절대값. delta는 BE가 계산. depth/delta 입력 방식은 폐기.
5. **batch = (section_id, sku_id, expiry_date)** (ADR-044) — 같은 SKU라도 expiry_date 다르면 별도 batch. FEFO는 expiry_date asc.

---

## 2. 코드 디렉토리 인덱스

```
backend/
├── app/
│   ├── main.py                  # FastAPI + Socket.io ASGI 진입점
│   ├── api/v1/                  # 라우터 (도메인 12개, 77 endpoint)
│   ├── services/                # 비즈니스 로직
│   │   └── interfaces/          # 13개 ABC
│   ├── repositories/            # DB 접근
│   │   └── interfaces/          # 9개 ABC
│   ├── models/                  # Pydantic 모델 (도메인별 12 + common)
│   └── core/
│       ├── config.py            # pydantic-settings
│       ├── database.py          # MongoDB/MySQL/Redis 연결
│       ├── deps.py              # FastAPI 의존성 (auth, get_language 등)
│       ├── security.py          # JWT, bcrypt
│       ├── socketio.py          # AsyncServer
│       ├── changestream.py      # MongoDB Change Stream
│       ├── scheduler.py         # APScheduler
│       └── alert_jobs.py        # 유통기한·재고 알림 잡
└── tests/                       # (있다면)

onpremise/embedded/device_control_api/    # DCA
├── app/
│   ├── main.py
│   ├── api/v1/                  # /scan-queue, /event/access, /plotter/* 등
│   ├── services/
│   │   ├── motion_service.py    # 스캔 루프 핵심 (SSS forward + scan_state push)
│   │   ├── queue_service.py     # 인원 대기 큐 + asyncio person_count
│   │   ├── plotter_service.py   # Jetson 위임
│   │   └── backend_client.py    # BE 호출 (이미지 업로드 fire-and-forget)
│   ├── repositories/
│   │   └── section_repo_http.py # BE /internal/sections/* 호출 (ADR-047)
│   ├── models/                  # SectionCreate/Response, AnalysisItem 등
│   ├── real/                    # 실제 구현 (MQTT, SSS HTTP)
│   ├── mock/                    # Mock 구현 (런타임 전환 ADR-046)
│   └── core/                    # config, deps

onpremise/ai/                              # AI
├── api/
│   ├── device_control.py        # BE/DCA 호출 (settings-sync, scan-queue forward)
│   └── settings_sync.py         # calibration.json mtime 감시 daemon
├── pipeline/                    # 분석 파이프라인 (수정 자유, 단 ML 로직은 보존)
├── detectors/                   # ML 모델 detector (수정 보수적)
├── config/                      # calibration_loader 등
└── evaluation/                  # 테스트

frontend/                                  # FE (Vite + JS)
├── src/
│   ├── api/                     # http 호출 (mock-first)
│   ├── components/              # 페이지·모달
│   ├── store/                   # state (authStore, scanStore 등)
│   ├── core/                    # http, normalize(toCamel), socket
│   └── mocks/                   # mock 데이터
```

---

## 3. 도메인별 진입점

각 도메인은 다음 layer 구조. 새 endpoint 추가 시도 동일 패턴.

```
router (api/v1/{domain}.py)
  └─ service (services/{domain}_service.py)
       └─ repository (repositories/{domain}_repo.py)
            └─ database (mysql / mongo)
```

| 도메인 | router | service | 주요 모델 |
|---|---|---|---|
| **inventory** (12) | `api/v1/inventory.py` | `services/inventory_service.py` | `StockItem`, `SectionDetailResponse`, `Batch`, `InventoryEvent` |
| **admin** (18) | `api/v1/admin.py` | `services/admin_service.py` | `AdminUserItem`, `SkuItem`, `SectionAdminItem` |
| **internal** (12) | `api/v1/internal.py` | `services/internal_service.py` | `ScanResultRequest/Response`, `InternalSectionResponse` |
| **dashboard** (6) | `api/v1/dashboard.py` | `services/dashboard_service.py` | `FlowKpiResponse`, `CapacityKpiResponse` |
| **analytics** (6) | `api/v1/analytics.py` | `services/analytics_service.py` | `ConsumptionResponse`, `KpiResponse` |
| **monitoring** (6) | `api/v1/monitoring.py` | `services/monitoring_service.py` | `ScanLogItem`, `MetricsResponse` |
| **auth** (5) | `api/v1/auth.py` | `services/auth_service.py` | `LoginResponse`, `MeResponse`, `AccessScope` |
| **expiry** (5) | `api/v1/expiry.py` | `services/expiry_service.py` | `ExpiryBatchItem`, `FefoViolation` |
| **alerts** (4) | `api/v1/alerts.py` | `services/alerts_service.py` | `AlertItem`, `AlertSetting` |
| **scans** (1) | `api/v1/scans.py` | — (router 직접 DCA 호출) | `ManualScanRequest/Response` |
| **events** (1) | `api/v1/events.py` | `services/events_service.py` | `ZoneAccessEventRequest/Response` |
| **scope** (1) | `api/v1/scope.py` | `services/scope_service.py` | `ZoneScopeItem` |

신규 endpoint 추가 cheat sheet:
1. `models/{domain}.py` — Request/Response BaseModel 추가
2. `repositories/{domain}_repo.py` — SQL/Mongo 쿼리 추가, interface에도 abstract
3. `services/{domain}_service.py` — dict → BaseModel 변환, interface 갱신
4. `api/v1/{domain}.py` — router에 `response_model=SuccessResponse[Xxx]` 명시

---

## 4. 흐름별 read order

### A. 자동 스캔 E2E (가장 복잡)

```
1. 카메라가 ZONE_ENTER 감지
2. AI: onpremise/ai/api/device_control.py:send_scan_queue
   → DCA POST /scan-queue
3. DCA: onpremise/embedded/device_control_api/app/api/v1/scan_queue.py:post_scan_queue
   → queue_service.enqueue_or_execute → _run_scan
4. DCA: motion_service.execute_analyze_overview
   → SSS POST /analyze/overview (real/analysis_server_real.py)
   → BE 이미지 fire-and-forget (services/backend_client.py)
5. SSS 응답의 next_action 분기 (MOVE_*, SECTION_FINISH 등)
6. SECTION_FINISH 시 motion_service._send_scan_result
   → BE POST /internal/scan/result
7. BE: api/v1/internal.py:post_scan_result
   → services/internal_service.py:process_scan_result
   → (절대값 reconcile, picking/replenishment 이벤트, FEFO 위반 감지)
8. 단계마다 DCA motion_service.send_scan_state
   → BE POST /internal/scan/state
   → BE Socket.io emit "scan_state"
   → FE store/scanStore.js (wireSocket)
```

### B. 운영자 수동 스캔

```
1. FE: src/api/scanApi.js:triggerScan
   → BE POST /scans
2. BE: api/v1/scans.py:post_manual_scan
   → JWT role 검증 (super_admin/ops_manager/field_manager)
   → scan_id = int(time.time()*1000)
   → scan_sessions 선적재 (accepted)
   → Socket.io emit "scan_state" (accepted)
   → DCA POST /scan-queue (trigger_source="manual")
3. 이후 흐름은 A의 3번부터 동일
```

### C. inventory 조회 (FE → BE)

```
1. FE: src/api/inventoryApi.js
   → BE GET /inventory/* (12 endpoint)
2. BE: api/v1/inventory.py
   → services/inventory_service.py (MongoDB + MySQL 조회·집계)
3. Pydantic BaseModel 응답 → SuccessResponse wrap → FE
4. FE toCamel 변환 → store/components 사용
```

### D. 인증

```
1. FE: store/authStore.js:login
   → BE POST /auth/login (username/password)
   → BE LoginResponse {access_token, ...}
2. localStorage 저장 후 GET /auth/me
   → BE MeResponse {user, access_scope}
3. FE state.accessScope 갱신 (siteId, customerIds, regionIds, ...)
4. 이후 모든 request: Authorization: Bearer <token>
5. BE: core/deps.py:get_current_user에서 JWT 검증
```

### E. AI calibration 변경

```
1. AI: onpremise/ai/api/settings_sync.py daemon이 calibration.json mtime 감시
2. mtime 변경 시 device_control.py:sync_settings 호출
   → BE POST /internal/ai/settings-sync (site_id, camera_id, calibration)
3. BE: api/v1/internal.py:post_ai_settings_sync
   → mongo calibrations 컬렉션 upsert
   → 응답: {timezone, delay_sec, section_mappings: [{section_code, section_id, section_no}]}
4. AI: settings_cache.section_mappings 갱신
5. 이후 send_scan_queue 시 map_section_codes가 mapping 사용
   (mapping 없으면 정규식 fallback + 경고 로그 — F1-2 정합)
```

---

## 5. 자주 묻는 질문·함정

### Q1. `SuccessResponse[T]`인데 왜 T를 명시 안 한 endpoint가 있나요?
**A**: 응답 페이로드가 없는 mutation(`data=None`)은 `SuccessResponse` 그대로. 명시할 모델이 없음. logout, password change 등 8건.

### Q2. `events` 도메인은 왜 `SuccessResponse` 래핑이 없나요?
**A**: 외부 디바이스(카메라)가 직접 호출. 응답 시그니처 변경 시 디바이스 깨짐. 의도적 예외.

### Q3. `internal/sections/*`는 왜 dict 직반환인가요?
**A**: DCA가 `SectionResponse` Pydantic으로 받음. 응답 본문 형태가 dict이어야 호환. `response_model=InternalSectionResponse`로 schema만 명시.

### Q4. section_no가 응답에 null이면?
**A**: ✗ — `/internal/sections/*`는 INNER JOIN plotter_sections이라 null 불가. 만약 admin이 zone-only section 만들었다면 internal API에 노출 안 됨. `/admin/sections`로 관리.

### Q5. AI가 section_code를 어떻게 section_id로 변환하나요?
**A**: BE settings-sync 응답의 `section_mappings`로 변환. mapping 없으면 정규식 "S-N → N" fallback + 경고. ADR-030 정합.

### Q6. FE가 mock 모드에서 실제 BE를 안 부르는 이유?
**A**: `import.meta.env.VITE_USE_MOCK !== 'false'` 또는 `SCAN_API_BACKEND_READY=false` 분기. 일부 endpoint는 BE ship 후에도 mock 고정 (스캔 트리거 — FE 측 활성화 대기).

### Q7. 데이터베이스가 두 개인데(MySQL + MongoDB) 어디에 뭐가 있나요?
**A**: 
- **MySQL** — 마스터·트랜잭션 정합 필요 데이터: customers/regions/sites/zones/sections, plotters/plotter_sections, skus, users, capacity/alert_settings, refill_requests, password_reset_requests, image_assets, monthly_consumption, kpi_snapshots, camera_roi_mappings, purchase_orders 등 20개 테이블
- **MongoDB** — 풍부 저장 + 실시간 + 스캔 raw: batches, inventory_events, scan_sessions, scan_items, scan_logs, alerts, motion_logs, detection_metrics, calibrations 등 9개 컬렉션

### Q8. JWT 토큰은 어떻게 무효화하나요?
**A**: AuthService.logout이 jti(JWT ID)를 Redis blacklist에 등록 (TTL = 토큰 만료 시점). 이후 get_current_user가 blacklist 확인.

### Q9. 새 ADR을 추가하려면?
**A**: `docs/adr/adr_NNN_*.md` 신설. 그 후 `docs/project/07_decisions.md` 표에 한 줄 추가. 47번까지 사용됨.

### Q10. 개발 환경 띄우기
**A**: 
```bash
docker compose up -d  # 전체
docker logs -f backend  # BE 로그
# Swagger: https://k14s302.p.ssafy.io/api/v1/docs (운영)
# 로컬: http://localhost:8000/api/v1/docs
```

---

## 6. 핵심 문서 인덱스

| 알고 싶은 것 | 어디서 | 비고 |
|---|---|---|
| 결정 이력 (왜 이렇게 했나) | `docs/adr/adr_NNN_*.md` (47개) | ADR-001~047 |
| 결정 요약 | `docs/project/07_decisions.md` | 표 형태 |
| API endpoint 목록 | `docs/project/04_api_endpoints.md` | 도메인별 |
| DB 스키마 | `docs/project/03_db_schema.md` | 20 테이블 + 9 컬렉션 |
| 인프라 (EC2, Jenkins) | `docs/project/05_infrastructure.md` | 배포 흐름 |
| BE 구조 | `docs/project/02_backend_structure.md` | 디렉토리 + 컨벤션 |
| 외부 API 명세 (SSS, DCA, MQTT) | `docs/api/{sss,dca,mqtt,legacy}/` | 통신 contract |
| 데이터 모델 도식 | `docs/diagrams/erd.md` | MySQL + MongoDB |
| 시스템 아키텍처 도식 | `docs/diagrams/system_architecture.md` | 흐름 도식 |
| 자동 스캔 E2E sequence | `docs/diagrams/scan_e2e_sequence.md` | Mermaid sequence |
| 협의 중인 plan | `docs/plan/*.md` | README 참조 |

---

## 7. 현재 대기 중인 후속 작업 (2026-05-20 기준)

### FE 협의 대기 (audit 발견)
- F3-1: `frontend/src/api/scanApi.js:18` `SCAN_API_BACKEND_READY = true`로 변경 (1줄)
- F4-2: `frontend/src/store/scanStore.js` `wireSocket()` 활성화 호출
- F6-1 잔여: `SectionDetailPage.js:362` `detail.deltaVsPrevScan` → `detail.scanDelta`로 변경 (BE는 이미 `scan_delta` 명명으로 평탄화 완료)

### 활성 plan (`docs/plan/README.md`)
- `erd_followup_cleanup.md` — F1 skus 물리치수 컬럼 제거 + F7 scan_id int 통일
- `dca_magic_numbers_to_env.md` — DCA sleep 상수 .env 외부화 (우선순위 낮음)
- `section_mappings_invalidation_webhook.md` — 모든 통합 안정 후 진행 (보류)
- `integration_flow_audit.md` — 본 audit, FE 협의 항목 외 BE/AI fix 적용 완료

### 사용자 우선순위 (구두 합의 2026-05-20)
1. ~~7 flow 정합 audit~~ ✅
2. 초기 데이터 증강 (다음 작업)
3. docs 추가 정비 — 본 가이드 신설로 1차 종료

---

## 8. 코드 권한 정책 (2026-05-20)

| 컴포넌트 | 권한 | 비고 |
|---|---|---|
| `backend/` | 자유 | 본 팀 |
| `onpremise/ai/` | 자유 (단, ML 모델·detector·pipeline 핵심은 보수적) | AI 팀 MVP 마무리 |
| `onpremise/embedded/` | 자유 | DCA·plotter |
| `frontend/` | **협의** | FE 팀 작업 분담 |

ML 모델·detector·pipeline 핵심 변경 시 AI 팀에 알림. 그 외 식별자 변환·통신 인터페이스 등은 자유.

---

## 9. 마지막 한마디

이 가이드는 codebase가 방대해진 시점에 인수인계 효율을 위해 작성됐다. 코드의 첫 진입점은 항상 `router → service → repository`. 거기서 model을 따라가면 contract가 드러난다. **결정 이유가 궁금하면 ADR을 먼저 찾아라** — 거의 모든 의문에 답이 있다.
