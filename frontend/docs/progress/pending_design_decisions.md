# Pending Design Decisions

## 1. 문서 목적

이 문서는 IA / wireframe / layout / 데이터 명세를 정리하면서 아직 확정되지 않은 항목을 모은 **작업용 TODO 로드맵**입니다.

- §2 **미결정 항목**: 앞으로 결정해야 할 작업. 위에서 아래로 하나씩 합의해 나가는 체크리스트.
- §3 **확정된 결정 사항 (이력)**: 이미 결정되어 관련 명세 문서로 반영된 항목. §2와 같은 번호 체계.
- §4 **문서 반영 위치 표**: 어떤 결정이 어느 명세 문서에 들어갔는지 한눈에 보기 위한 인덱스.

관련 문서:

- `role_based_ia.md`: 권한, 메뉴, 접근 범위
- `page_feature_outline.md`: 페이지 역할, 주요 기능, drill-down 흐름
- `page_layout_outline.md`: 페이지별 1차 레이아웃과 UI 블록
- `metric_definitions.md`: Capacity, Standard Qty, 상태 기준, 알림 기준
- `page_data_requirements.md`: 페이지별 데이터 그룹과 Mock/API 기준
- `page_data_requirements_checklist.md`: 요구사항 F-ID 반영 위치 추적

> 2026-05-06: `wireframe_data_specification.md`는 `page_layout_outline.md`로, `data_specification.md`는 `page_data_requirements.md`로 통합됨. `implementation_status.md`는 코드 구현 진입 시점에 단계적으로 신규 작성. 본 문서의 이전 항목들이 통합 전 파일명을 참조할 수 있으니 새 위치로 매핑하여 읽으면 됨.

---

## 2. 미결정 항목 (TODO 로드맵)

### 2.1 추가 필요 페이지 — 와이어프레임 / 역할별 차이

> 00 Auth 와이어프레임은 §3.1 완료. 남은 작업은 신규 페이지 와이어프레임 산출과 역할별 분기 결정.

실제 와이어프레임 (Stitch / Figma) 생성:

- [ ] 09 Account Profile 와이어프레임 (좌측 하단 사용자 영역 진입)
- [ ] 10-1 User List, 10-2 Invite User, 10-3 User Detail, 10-4 Permission Assignment 와이어프레임
- [ ] 11-1 Company List, 11-2 Scope Management, 11-3 Operator Assignment 와이어프레임 (Post-MVP 이연이지만 향후 참고)

역할별 화면 분기:

- [ ] Account Profile을 모든 역할이 동일하게 쓸지, 역할별로 일부 정보 표시 차이를 둘지
- [ ] Dashboard 01-1 Field Manager / 01-2 Ops Manager를 별도 화면으로 분기할지, 같은 화면 + Scope만 차이로 처리할지 (현재 카탈로그상 분기되어 있음, 실 와이어프레임 시 결정)
- [ ] 슈퍼 어드민의 `View as Operator` 도입 시점과 진입점 (Post-MVP 후보)

### 2.2 Heading / 현재 위치 표시

- [ ] 좌측 navbar의 active 상태만으로 현재 위치를 충분히 알 수 있는지 확인
- [ ] 화면 제목과 메뉴 active 표시가 중복되는 페이지 정리

권장 방향:

- 메뉴 위치는 좌측 navbar active 상태로 표시합니다.
- 상단 노란색 영역에는 서비스/페이지 Heading을 반복하지 않고, `DHL > Singapore > Warehouse 1 > Zone A` 같은 Scope 선택 정보와 우측 유틸리티만 둡니다.
- 본문에는 `Zone Status Overview`, `SKU List`, `Alert List`처럼 해당 화면의 업무 목적을 나타내는 굵은 검은색 페이지명을 둡니다.
- 화면 제목은 메뉴명을 그대로 반복하기보다 사용자가 현재 수행하는 작업을 구체적으로 설명합니다.

### 2.3 메뉴 표기명 잔여

- [ ] `Operational Stats`의 한국어/영어 표기 확정 (현재 영어 유지 후보)

### 2.9 Capacity / Standard Qty — 잔여

> Capacity 의미·라벨·Dashboard 카드 표시값 등 7개 항목은 §3.9 / §3.19에 통합됨.

- [ ] **`inventory_snapshots` 기반 "이전 scan 대비 SKU별 변화량" Dashboard 표시 위치** — SSAFY 연동 PDF Section 22 권장 표시값(전체 변화량, SKU별 증가/감소량) 참고. Capacity 카드 / Stock Watchlist / Inbound·Outbound 카드 / 별도 영역 중 어디에 둘지 결정

### 2.20 AI Monitoring Console = Grafana 위임 후속 작업

> AI / 시스템 모니터링 담당자 콘솔 (08)은 frontend가 직접 패널을 설계하지 않고 **Grafana로 위임**하기로 결정 (§3.20). 본 항목은 위임 결정에 따른 후속 작업.

- [ ] frontend 08 페이지 형태 결정 — **외부 링크**(별도 탭 새 창)로 둘지, **iframe 임베딩**으로 둘지, **권한 게이트만 거는 redirect**로 둘지
- [ ] AI / 시스템 모니터링 담당자 외 다른 역할의 접근 차단 방식 — Grafana 자체 인증 / SSO / frontend 라우터 가드 중 어디서 처리할지
- [ ] Grafana 데이터 소스 매핑 — Cloud FastAPI / MongoDB / 분석 서버 telemetry 중 무엇을 어떻게 노출할지 (백엔드 협업 항목, frontend는 진입점만 책임)

### 2.21 카테고리 enum 인라인 정의 정리 (로그 형식)

> `status` enum은 metric §5에서 단일 기준으로 정의되었지만, **그 외 카테고리 enum 필드들은 enum 값 목록이 명시되지 않은 채로 화면 곳곳에 등장**합니다. `eventType`/`alertType`처럼 **각 enum이 처음 등장하는 곳에 인라인 정의를 두는 패턴을 일관되게 적용**해야 합니다.
>
> 본 항목은 한 번에 정리하지 않고, **로그 형식으로 각 enum을 시점에 맞게 하나씩 정의**해 갑니다 (`status` 처리 흐름과 분리). 결정된 항목은 `[x]`로 표시하고 `metric_definitions.md` 또는 해당 페이지 섹션에 인라인 enum을 기록합니다.

대상 enum 목록 (현재 추적):

- [x] `status` (재고) — metric §5 단일 정의 (✅ 완료)
- [x] `alertType` — data_req §8 line 311에 인라인 정의 (`stock_shortage / validity_risk / device_issue / abnormal_access`) (✅ 기존 반영)
- [x] `alertStatus` (`pending / in_process / completed / cancelled`) — pending §3.8 매핑 표 + data_req §1 (✅ 기존 반영)
- [x] `priority` (`low / medium / high / critical`) — pending §3.8 (✅ 기존 반영)
- [x] `eventType` — data_req §6 line 223에 인라인 정의 (`inbound / outbound / count_change / picking / placing / abnormal`) (✅ 기존 반영)
- [x] `read_success` / `sku_identified` — metric §9 + pending §3.10 (✅ 2026-05-06 결정)
- [ ] **`reason` / `reasonCode` (Stock Watchlist)** — 1차 정의 (`below_standard / repeated_shortage / near_critical`) data_req §4에 인라인 추가됨. 추후 overstock 도입 시점에 별도 reason 필요 여부 재검토
- [ ] **`issueType` (Cross-Zone Stock Watchlist)** — 후보 미정. data_req §6 Cross-Zone Watchlist에 인라인 정의 필요
- [ ] **`signal` / `reasonCode` (Operational Stats Decision Candidate)** — 후보: `repeated_shortage / persistent_overstock / fefo_violation` 등. data_req §10에 인라인 정의 필요
- [ ] **`violationType` (FEFO)** — 후보: `picked_later_expiry / expired_picked` 등. data_req §7에 인라인 정의 필요
- [ ] **`detectedAction`** — 후보: `picking / placing / abnormal` (이미 §1 행동 enum과 겹침. 통합 여부 결정)
- [ ] **`anomalyType`** (abnormal_access Alert 상세) — 후보 미정
- [ ] **`scanStatus`** (Scan Result) — 후보 미정. AI Monitoring Console (Grafana) 영역
- [ ] **`source`** (Section Events) — 후보: `analyzer / manual / external_api` 등
- [ ] **`mode`** (분석 서버 응답) — 이미 SSAFY PDF에서 `overview / retry`로 확정. 인라인 명시 필요

원칙:

- 새 enum이 등장할 때마다 본 §2.21 항목에 추가하고 후보값 명시
- 정의되면 `[x]`로 표시하고 인라인 정의 위치를 함께 기록
- metric에 들어갈지 (도메인 공통) data_req에 들어갈지 (페이지 specific)는 enum의 사용 범위에 따라 결정. metric 후보: 여러 페이지에서 공통 사용. data_req 후보: 특정 페이지·필드에서만 사용

### 2.22 Post-MVP Alert List Watchlist 통합 + Overstock 후속

> 2026-05-07 결정: MVP Dashboard의 UI 카드명은 `Stock Watchlist`로 유지하되, 별도 `/dashboard/watchlist` API는 폐기하고 `/dashboard/capacity` 응답에 통합합니다. `watch` enum은 MVP 6단계로 재도입하되, Alert List 안에서 별도 Watchlist 그룹핑을 둘지는 Post-MVP 시점에 다시 결정합니다.

- [ ] **Alert List(05)에 Watchlist 형태 통합** — 현재 MVP는 list+filter 형식. Post-MVP에서 `alertType` 필터 외에 "Watchlist 카테고리" 또는 "그룹핑" 도입 검토. Dashboard Stock Watchlist 진입과 자연스럽게 연결되는 UX 설계
- [ ] **watch 항목의 Watchlist 그룹핑 검토** — MVP에서는 `watch`를 상태값으로만 사용. Post-MVP에서 Alert List에 "관찰 대상" 그룹 또는 Watchlist 카테고리로 묶을지 검토
- [ ] **Overstock Alert 흐름 + 운영 액션 정의** — 알림은 그 자체로 의미가 아니라 "알림 → 운영 액션" 흐름이 필요. overstock 상황에서 운영자가 취할 수 있는 행동(반품 / 폐기 / 다른 매장 이송 / 가격 조정 등)은 외부 시스템 연동 또는 별도 워크플로우 필요. Alert List에 `overstock` alertType 추가는 이 흐름 정의 후 진행. Post-MVP에서는 `overstockReviewStatus`, `overstockReasonCode`, `operatorComment`, `reviewedBy`, `reviewedAt` 같은 코멘트 / 검토 필드로 원인을 축적하는 방식도 함께 검토
- [ ] **임계값 운영 설정 UI** — SKU별 / 카테고리별 capacityRate 임계값(±2% ~ ±15%) 조정 UI를 06 Alert Settings 확장으로 도입. Pharma WMS 표준은 ±5%지만 SKU 특성에 따라 조정 필요
- [ ] **Stock Watchlist 카드 강화** — MVP는 단순 카운트 + Alert List 진입. Post-MVP에서 Top N SKU 리스트, 클릭 시 SKU Detail 직접 진입, 추세 정보 등 추가 검토

### 2.23 Validity 시간 단위 표현 (Post-MVP)

> 2026-05-07 결정: MVP는 **day 단위만** (`days_remaining: 5`, `expiry_date: "2026-06-01"`). 식품 / 의약 batch 도메인 본격화 시점에 시간 단위 도입 검토.

- [ ] **시간 단위 도입 시점 결정** — 식품 / 의약품에서 유통기한이 시(時) 단위까지 의미 있는 batch 도입 시점 (예: 냉장 의약품 `2026-06-01T18:00:00`까지 유효). MVP는 day 단위 정밀도로 충분하다고 판단
- [ ] **시간 단위 도입 시 영향 범위 정리** — `expiry_date` 필드 ISO8601 시간 표현, `days_remaining` → `time_remaining` 또는 `hours_remaining` 별도 필드 필요 여부, 04 Validity Tracking row의 D-day 표기 → "D-3 / 18h" 같은 hybrid 표현 검토
- [ ] **status enum 영향** — §2.22 / metric_definitions §7 (validity status) 결정과 연동. 시간 단위 도입 시 `urgent` 임계값을 시간 기반으로 조정 가능 (예: ≤24h)

### 2.26 ScopeSelector 정식 구현 — scopeStore + 계층 의존성 (Phase 3+)

> 2026-05-08 결정: Phase 2.C에서는 TopBar Scope breadcrumb 시각 + 각 레벨 독립 드롭다운 + "All XXX" 옵션 추가까지만. 정식 scopeStore + 계층 의존성은 Phase 3 (Dashboard end-to-end) 진입 시 도입.
> 2026-05-08 Track 1 추가 결정: TopBar Scope는 전역 필터입니다. Dashboard, SKU List, Validity, Alert List, Zone 화면은 모두 동일한 selected scope를 적용합니다. Zone 화면은 선택된 Zone 값에 따라 라우팅됩니다. `Zone = All Zones`이면 03-1 Zone Overview를 표시하고, 특정 Zone이 선택되어 있으면 03-2 Zone Detail을 바로 표시합니다.

**Phase 2.C 현재 구현**:
- 모든 레벨 (customer / region / warehouse / zone)에서 옵션 2개 이상이면 chevron + 드롭다운 활성
- 드롭다운 첫 줄에 "All XXX" 옵션 자동 추가 (선택 시 `currentSelection[level] = null`)
- `currentSelection` 상태는 TopBar 모듈 local state (페이지 컴포넌트와 공유 X)

**Phase 3+ 정식 구현 항목**:

- [ ] **`store/scopeStore.js` 신설** — `selectedCustomer / selectedRegion / selectedWarehouse / selectedZone` 상태 전역 관리. `subscribe`로 페이지 컴포넌트가 자동 리렌더 (Dashboard / SKU List 등이 선택된 scope 기반으로 데이터 fetch)
- [ ] **계층 의존성** — warehouse 변경 시 zone 옵션 동적 갱신. `mocks/scopeMock.js`의 `WAREHOUSE_ZONES` 매핑 활용 → 실제 backend `/scope/zones` 응답에서 동일 의존성 반환 (warehouse_id별 zones 배열)
- [ ] **region → warehouse 의존성** — region 선택 시 그 region 안의 warehouse만 옵션에 노출. 현재 mock은 region 1개라 영향 없으나 정식 구현 시 region별 warehouse 매핑 mock 필요
- [ ] **"All XXX" 선택 시 sub-레벨 동작** — 예: warehouse "All warehouses" 선택 시 zone 드롭다운 비활성 (또는 "All zones" 강제), 데이터 쿼리는 warehouse_id 파라미터 없이
- [ ] **scope 변경 → URL 반영** — `?customer=C-1&warehouse=W-1` 같은 쿼리로 공유 가능한 URL. 새로고침 후에도 같은 scope 유지
- [ ] **localStorage 마지막 scope 저장** — 사용자 재로그인 시 마지막 작업 scope 복원
- [ ] **TopBar 모듈 local state → scopeStore 마이그레이션** — `currentSelection` 변수 제거, `scopeStore.subscribe`로 교체
- [ ] **Zone route guard** — TopBar selected zone이 `All Zones`이면 03-1 Zone Overview, 특정 Zone이면 03-2 Zone Detail로 이동. Section 선택 시 03-3 Section Detail

→ Phase 3 Dashboard mock 구현 시 scopeStore가 첫 시점 사용처. 그때 정식 도입.

### 2.25 V1 잔재 정리 (capture.cjs / test_theme.cjs / src-v1) — Post-MVP 클린업

> 2026-05-07 결정: Phase 0 의존성 정리 시점에 V1 도구의 의존성(`puppeteer`, `express`, `dotenv`, `@types/express`)은 제거했지만, **파일 자체는 보존**. src-v1/ 폴더도 동결 상태 유지.

**현재 상태**:

| 파일 | 상태 | 영향 |
|---|---|---|
| `frontend/capture.cjs` | 보존 (실행 안 함) | V1 11페이지 자동 스크린샷 도구. v2 22 라우트 + RBAC 가드와 호환 안 됨 → 실행 시 깨짐 |
| `frontend/test_theme.cjs` | 보존 | V1 시점 테마 토글 테스트. 동일 이유로 실행 시 깨짐 |
| `frontend/src-v1/` | 보존 | V1 동결 코드. router.js / i18n.js / V1 컴포넌트 구조 참고용 |
| `frontend/docs/V1/` | 보존 | V1 와이어프레임 11장 + 보존 문서 |

**고민 항목 (Post-MVP 클린업 시 결정)**:

- [ ] **`capture.cjs` / `test_theme.cjs` 파일 제거 또는 v2로 갱신 결정** — v2 22 라우트 + `?role=` 쿼리 + RBAC 가드 반영해서 살릴지, 아예 제거할지. 캡처 도구 필요 시점(데모/제출)에 결정
- [ ] **`src-v1/` 폐기 시점** — Phase 4~5 단계에서 22 페이지 컴포넌트 모두 v2로 작성 완료된 후 src-v1 통째 제거 검토. 단 i18n 사전 / 라우터 패턴 등 참고 필요한 동안은 보존
- [ ] **`V1/screens_v1/` 11장 PNG 이미지** — V0 디자인 자료. v2 와이어프레임 / 디자인 작업 시 색상/레이아웃 참고 후 폐기 검토 (또는 보존본으로 V1 README에 정리)
- [ ] **`V1/page_*_v1.md` 5종** — V1 시점 명세 보존본. v2 docs 안정화 후 README에서 V1 참조 링크 제거 검토

**정리 기준**: **Phase 4 종료 시점에 일괄 점검** ([architecture_plan §8](architecture/architecture_plan.md) 로드맵 Phase 4 행 끝에 체크리스트 박힘). Phase 4가 끝나면 v2 22 페이지가 모두 자체 컴포넌트로 mock 동작 → src-v1 / V1 도구는 참고할 이유 사라짐.

**Phase 4 종료 시 체크리스트 (트리거 작업)**:

- [ ] `frontend/src-v1/` 통째 폐기 검토 — i18n 사전 / 라우터 패턴이 v2에서 모두 재구현됐는지 확인 후 삭제
- [ ] `frontend/capture.cjs` / `frontend/test_theme.cjs` 폐기 — V1 라우트 기반이라 v2 환경에서 동작 안 함. 의존성은 이미 Phase 0에 제거됨
- [ ] `frontend/docs/V1/screens_v1/*.png` (11장) 정리 — 디자인 참고 끝났으면 폐기 또는 별도 보존 위치로 이동
- [ ] `frontend/docs/V1/page_*_v1.md` (5종) 정리 — README v2 참조에서 제거
- [ ] `frontend/docs/V1/` 폴더 자체 폐기 검토

→ Phase 4 진입 시 architecture_plan §8 로드맵에 명시된 체크리스트 다시 확인.

### 2.24 F-002 stock_low 처리 — 의약품 도메인 사전 경고 의미

> 2026-05-07 결정 이력: 백엔드 협의로 응답 필드 `is_stock_low` boolean은 제거 ([backend_dashboard_agreements.md §3.2](architecture/backend_dashboard_agreements.md)). 그러나 socket.io alert_type에는 `stock_low`가 살아있음 ([socket_io_guide.md](architecture/socket_io_guide.md) "재고 1~2개 이하"). 즉 **응답 필드는 빠지고 alert로만 처리**되는 형태.

**기능명세 출처**: [03_기능_명세.md F-002 line 63, F-013 line 250-252](../../docs/03_기능_명세.md):
> "잔여 수량이 1~2개 이하인 SKU는 유통기한과 무관하게 `stock_low` 경고 뱃지를 별도 표시한다"
> "잔여 수량 2개: stock_low warning / 잔여 수량 1개: stock_low critical"

**의약품 도메인에서 의미 있는 시나리오**:

| 시나리오 | 일반 retail | 의약품 도메인 |
|---|---|---|
| `standard_qty=1, current_qty=1` (capacityRate=1.0) | 정상 (100% 충족) → 6단계로는 `normal` 분류 | "다음 1번 처방 / 출고 시 0" — 사전 경고 필요 |
| `standard_qty=2, current_qty=1` (capacityRate=0.5) | warning | "다음 1번이면 0이 됨" — 처방 우선순위 영향 가능 |
| `standard_qty=20, current_qty=1` (capacityRate=0.05) | critical (자동) | 동일 |

→ 의약품 도메인은 **환자에게 약 못 줌 = 의료 사고**. 절대량 1~2개 임계는 capacityRate 비율과 별개로 의미 있는 사전 경고.

**고민 항목 (추후 결정 필요)**:

- [ ] **경고 뱃지 명명** — 6단계 stockStatus의 `critical`과 단어 충돌. 가능 옵션:
  - `Stock Low` (기능명세 그대로) — 6단계와 별개 축으로 명시
  - `Reserve Low` (예비 부족) — 단어 충돌 zero
  - `Low Quantity` 또는 `Critical Reserve` — 의약품 도메인 정합
- [ ] **표시 위치** — SKU List row 보조 뱃지 / SKU Detail 헤더 / Dashboard Stock Watchlist row 중 어디에?
- [ ] **alert로 받는 vs frontend derive** — socket alert(`stock_low`)가 들어왔을 때 즉시 alert 표시 vs 응답 데이터로 frontend가 직접 derive — 둘 다 동작하면 중복? 충돌 회피 정책 필요
- [ ] **임계값 의약품별 운영 조정 가능성** — 1~2개 fixed가 아니라 SKU별 안전 마진 조정 (예: 처방 빈도가 높은 SKU는 5개 이하)
- [ ] **Post-MVP 정식 도입 검토** — MVP에는 응답 필드만 폐기, alert는 유지. 정식 UI 뱃지 도입은 의약품 PoC 협의 후 결정

→ 의약품 도메인 정합 측면에서 **F-002는 의미 있음**. 단 metric_definitions의 6단계 stockStatus와 별개 축으로 명확히 분리해야 사용자 혼란 방지.

### 2.11 이미지 / Snapshot 저장 방식

장비 FastAPI의 `shot-image`는 JPEG 바이너리를 반환합니다. 분석 서버로 전달하는 이미지와, 프론트에서 Alert / Event 근거로 보여줄 snapshot을 내부 서버에 어떻게 저장할지 결정해야 합니다.

- [ ] 원본 JPEG 저장 위치와 저장 주체
- [ ] 저장 후 프론트가 접근할 `originalImageUrl` 제공 방식
- [ ] Alert / Zone Event / Expiry OCR에 연결할 snapshot URL 정책
- [ ] before/after 이미지가 필요한지
- [ ] snapshot 보관 기간

### 2.12 Zone Layout 데이터 소스

v2 Zone 화면은 Zone 안의 Section을 최소 단위로 두고 2D Layout을 보여줍니다. 실제 좌표 데이터가 API로 제공될지, 프론트 Mock/config로 관리할지 결정해야 합니다.

- [ ] Zone별 Section 개수와 배치 순서
- [ ] `x`, `y`, `width`, `height`를 API로 받을지
- [ ] 1차 구현에서는 고정 레이아웃 config를 사용할지
- [ ] Section 단위로 표시할 SKU ID, SKU 이름, 현재 수량, 상태 필드
- [ ] Section Detail의 "Quantity visualization only" 표현 방식 확정
- [ ] **Post-MVP: CCTV/고정 카메라 사진 기반 Zone / Section 영역 할당 UI** — 창고 사진 또는 CCTV snapshot 위에 polygon/rectangle 영역을 그려 Zone과 Section을 매핑하는 설정 도구. Super Admin 또는 운영 관리자 설정 화면 후보. 저장 데이터 후보: `imageId`, `warehouseId`, `zoneId`, `sectionId`, `shapeType`, `points[]`, `x/y/width/height`, `version`, `createdBy`, `updatedAt`. MVP의 2D Section layout은 고정 config/API 좌표로 시작하고, 사진 기반 영역 보정/재할당은 Post-MVP에서 도입 검토.

### 2.13 재고 이벤트와 Alert 승격 기준

> 현재 방향: picking / placing / count change는 Section Detail 이벤트 이력으로, abnormal access / abnormal motion / stock shortage / validity risk / device issue는 Alerts로 표시.

- [ ] picking/placing 같은 일반 이벤트가 Alert로 승격되는 예외 조건
- [ ] 재고 이벤트의 정확도와 신뢰도 표시 여부
- [ ] Inventory Detail 또는 Section Detail에서 이벤트 타임라인을 어디까지 보여줄지

### 2.14 Alert 상세 정책 — 잔여

> 상태 전환 / `cancelled` 사용 기준은 §3.14로 통합.

- [ ] 현장 재고 관리자와 재고 운영 관리자의 Alert 처리 권한을 동일하게 둘지
- [ ] Alert 상세에서 snapshot을 필수로 보여줄지
- [ ] 처리 메모, 담당자, 처리 시간 필드가 필요한지

### 2.15 Refill / Request MVP 범위 — 잔여

> Request Refill 정책 / 발주 필드 후보는 §3.15·§3.20으로 통합. MVP 발주 API 연동 없음 (Post-MVP).

- [ ] 운영 관리자의 Field Requests를 1차 구현에서 실제 데이터로 둘지, 화면 placeholder로 둘지
- [ ] 선택박스 기반 다중 요청과 단일 SKU 요청을 모두 지원할지

### 2.16 v2 문서 동기화 잔여

- [ ] `page_data_requirements.md` 필드명 백엔드 합의 후 최종 고정
- [ ] wireframe overview 산출물 (`AURA_wireframe_flow.pdf`, `aura_wireframe_overview_updated.docx`) v2 기준 재생성 필요 여부 결정
- [ ] §4 반영 위치 표의 통합 전 파일명(`wireframe_data_specification.md`, `data_specification.md`) 행 단위 갱신은 일괄로 미루고, 신규 항목 추가 시점부터 새 파일명으로 기록

### 2.18 F-014 입고 등록 — Post-MVP 입력 UI 잔여

> MVP 범위(SKU List 상단 `신규 입고` 버튼만, 별도 02-4 페이지 X)는 §3.18 확정. 본 항목은 Post-MVP 입력 UI 설계 잔여만 유지.

- [ ] Post-MVP 입력 방식 결정: 바코드만 입력할지, batchId + expiryDate + qty를 입력할지, CSV/일괄 입력을 둘지
- [ ] Post-MVP 신규 배치 생성 또는 동일 유통기한 배치 합산 처리 흐름
- [ ] 저장 후 F-019 이벤트 로그와 F-009 재고 현황 즉시 갱신 방식
- [ ] 수동 입력값 검증 방식: 즉시 재촬영은 하지 않고 H-003 정기 순찰(Post-MVP)과 연결
- [ ] Post-MVP 바코드 스캐너 / 모바일 연동 (03번 명세 F-014 Post-MVP 아이디어)
- [ ] 후면 입고 vs 수동 보정 시각적 구분 (`eventType: inbound_manual` vs `manual_correction`)

### 2.29 11 Company Management — Post-MVP 이연 결정 (2026-05-11)

11 Company Management 페이지(11-1 Company List / 11-2 Scope Mgmt / 11-3 Operator Assignment)를 **Post-MVP로 이연**.

**결정 사유**:

| 관점 | 평가 |
|---|---|
| Backend 도메인 상태 | ❌ `/companies/*` endpoint 전무. DDL / 모델 / repo / service / endpoint 모두 신설 필요 |
| MVP 운영 환경 | site-001 단일 운영. company 개념 자체가 운영 가치 ↓ |
| 데모 가치 | "Multi-tenant 시연" 불가 (DHL 어필 포인트 ↓), 다만 Track 1 일정 압박 ↑↑ |
| 모델 복잡도 | company / region / warehouse / zone / section 4-level 트리 + Section 좌표 등록 도입 → 큰 작업 |

**MVP 포함 장점**: 데모 시 Multi-tenant 시연 / 슈퍼 어드민 메뉴 풍부 / DHL 인계 어필
**MVP 포함 단점**: backend 도메인 신설 + frontend 3 sub-page 신설 + v1 단일 site에서 실 사용 X
**Post-MVP 이연 장점**: MVP 일정 압박 ↓ / v1 안정화 후 multi-tenant 확장 시점에 자연스럽게 진입
**Post-MVP 이연 단점**: 슈퍼 어드민 메뉴 단순화 (User Mgmt만) / Multi-tenant 시연 불가

**영향 범위 (반영 완료)**:
- `page_layout_outline §4` 카탈로그 11 행 → 🔵 Post-MVP
- `page_layout_outline §16` 11 섹션 → Post-MVP 라벨 + 보존 (향후 설계 참고용)
- `page_layout_outline §3` 슈퍼 어드민 사이드바 → Company Management 제거
- `api_connection_plan §7` 매트릭스 → 11 행 🔵
- `backend_user_management_agreements.md` (통합 합의서)에선 11 제외하고 10 User Management만 다룸

**Post-MVP 진입 트리거**:
- multi-tenant 필요 (예: DHL이 여러 회사 동시 운영)
- Site 추가 등록 흐름 필요
- 운영자가 admin tool로 zone/section 직접 등록하는 흐름 필요 (현재는 backend seed 데이터)

### 2.38 10 User Management — Password Reset 큐 처리 흐름 (2026-05-14)

**트리거**: 10-3 User Detail 또는 별도 큐 화면 구현 진입 시 본 항목 결정 필요.

Backend (2026-05-14)가 §3.4 흐름 A를 frontend 원안(자동 마킹)과 다르게 **명시 마킹 + 별도 큐 endpoint**로 신설:
- `GET  /admin/users/password-reset-requests?status=pending&page&limit` — 큐 list
- `PATCH /admin/users/password-reset-requests/{request_id}` — status='completed' 마킹 + `completed_at` / `completed_by` 기록 + 409 already_completed 가드

이 변경에 따라 frontend 측 두 가지 결정 필요:

#### 2.38.1 큐 노출 위치

| 옵션 | 장점 | 단점 |
|---|---|---|
| **A**: 별도 큐 화면 신설 (예: `/users/reset-requests`) | 큐 list 전용 화면 — pending count chip, 정렬 / 필터 자유. 다중 reset request 가시성 ↑ | 화면 1개 추가 (layout outline §15에 미정의) / sidebar 메뉴 한 줄 추가 |
| **B**: 10-3 User Detail 우측 패널에 "Pending Reset Request" 배지 + 액션 통합 | 동선 단축 — 사용자 단위로 처리 직관적 / 화면 신설 X | 큐 전체 가시성 ↓ — 사용자가 큐 list 화면 없이 검색 / 직접 진입으로만 처리. 다중 reset 한꺼번에 보기 불편 |
| **C**: 둘 다 — 별도 큐 화면 + User Detail 배지 | 큐 list로 진입 / detail에서 즉시 처리 모두 가능 | UI 일관성 부담 / 동일 데이터 두 군데 노출 (stale 위험) |

#### 2.38.2 자동 chain 마킹 vs 운영자 수동 마킹

운영자가 `POST /admin/users/{user_id}/reset-password` 호출 후 큐 항목(`request_id`)을 어떻게 마킹할지:

| 옵션 | 장점 | 단점 |
|---|---|---|
| **A**: Frontend가 reset-password 직후 자동으로 `PATCH .../password-reset-requests/{request_id}` chain 호출 | 운영자 추가 클릭 0 / UX 자연스러움 | 두 호출 분리라 두 번째 실패 시 reconcile 정책 필요 (재시도 / 사용자 알림) |
| **B**: 운영자가 임시 비번 전달 완료 후 별도 "Mark as Completed" 액션 클릭 | 운영자 의도 명확 (실제 전달 완료 후 마킹) / 재시도 케이스에서 안전 | 운영자 클릭 2회 / 마킹 깜빡 위험 (큐가 'pending'에 쌓임) |
| **C**: A를 기본 + B를 안전망 (자동 chain 실패 시 운영자가 수동 마킹 가능하도록 큐에 액션 노출) | UX + 안전망 양립 | 구현 부담 약간 ↑ |

#### 영향 범위

- 10-1 User List 또는 10-3 User Detail UI
- 별도 큐 화면 신설 시 `routes.js` / `menu.js` 추가
- `api/usersApi.js`에 `fetchPasswordResetRequests` / `completePasswordResetRequest` 추가
- 큐 list가 user list와 분리되므로 store 분리 검토 (`usersStore` vs `resetRequestsStore`)

#### 관련 문서

- [backend_user_management_agreements.md §5.2 / §5.3](architecture/api_feedback/agreements/backend_user_management_agreements.md) — Backend 적용 패턴 + 정책 차이 비교

### 2.28 Password Reset Request 정책 — 임시 비밀번호 발급 / 전달 흐름 (Post-MVP)

00-2 Password Reset Request Modal에서 사용자가 이메일 입력 → 운영자에게 전달 → 임시 비밀번호 발급 흐름. 다음 정책 미정 상태로 **Post-MVP 후순위**:

| 결정 항목 | 옵션 | 비고 |
|---|---|---|
| 임시 비밀번호 발급 방식 | (1) 시스템 자동 생성 + 이메일 발송 / (2) 운영자 수동 생성 + 운영자가 직접 전달 | 보안 / 운영 부담 trade-off |
| 발급된 임시 비밀번호 유효 기간 | 1시간 / 24시간 / 만료 없음 | 보안 정책 |
| 임시 비밀번호로 로그인 후 강제 변경 여부 | (1) 강제 / (2) 권장만 / (3) 무관 | layout §5: MVP는 강제 안 함 명시 |
| 운영자에게 알림 방식 | 알림 시스템 / 관리자 페이지 큐 / 이메일 | backend 알림 시스템 활용 검토 |
| `POST /auth/password-reset-requests` endpoint | backend 신설 / frontend mock으로 우회 | MVP 단계 frontend mock 권장 |

영향 범위:
- 00-2 Password Reset Request Modal 동작 (실 호출 vs mock submit)
- Phase 7 실 인증 연결 시점에 위 정책 모두 결정 필요

관련 합의서: [`api_feedback/agreements/backend_account_agreements.md §3.2`](architecture/api_feedback/agreements/backend_account_agreements.md)

### 2.27 Frontend 폴더 구조 — Phase 진입 시점별 추가 검토

현재 4-layer (`mocks/` / `api/` / `store/` / `components/`) + `core/` + `constants/`로 운영 중. Phase 진입할 때마다 다음 폴더 추가 필요성을 점검:

| 폴더 후보 | 용도 | 도입 trigger |
|---|---|---|
| `src/utils/` | 일반 유틸 (`formatDate`, `formatNumber`, `escapeHtml`, derive helper) | 컴포넌트 2개 이상에서 동일 helper 중복 발견 시 |
| `src/utils/statusDisplay.js` (신설 예정) | enum value → label / 색 / 아이콘 매핑 (`stockStatus`, `severity`, `validityStatus`) | **Phase 4 진입 시 신설** (다음 페이지 작업 전에 미리) |
| `src/types/` (jsdoc 전용) | `@typedef` 모음 — 도메인 타입 (`SkuRow`, `Alert` 등) | TS 없이 IDE 검증 강화 원할 때. Phase 4-5 진입 시 검토 |
| `src/services/` | 도메인 워크플로우 합성 (e.g., refill 요청 → alert 생성 + 알림 fan-out) | 단순 Phase엔 불필요. Phase 6 socket fan-out 또는 Phase 7 multi-store 합성 시 도입 |

**현재 단계 결정**:
- 🟢 Phase 4 진입 직전 `src/utils/statusDisplay.js` 신설 (enum 매핑 helper)
- 🟡 Phase 5 진입 시 `src/types/` 도입 검토 (도메인 typedef 정리)
- 🔵 Phase 6+ `src/services/` 도입 검토

**enum value 자체 정의 정책**: backend가 string으로 보내주는 enum (`stock_status`, `severity` 등)은 `constants/`에 또 박지 않음 — value → 표현 매핑(label / 색 / 아이콘)만 `utils/statusDisplay.js`에 모음. 99_api §9 정합 (backend 코드값, frontend i18n).

각 Phase 진입 시 [api_connection_plan §7](architecture/api_connection_plan.md) 페이지 매트릭스와 함께 본 §2.27 재검토.

### 2.19 차트 라이브러리 합의 (02 명세 ↔ frontend 결정 갈등)

`docs/02_시스템_아키텍처.md` §4와 frontend 결정이 일치하지 않습니다.

| 출처 | 차트 라이브러리 | 근거 |
|---|---|---|
| `docs/02_시스템_아키텍처.md` §4 | **D3.js** | "고객사 요구사항" |
| `frontend/docs/architecture/architecture_plan.md` §15, `frontend/docs/architecture/chart_strategy.md` §4 | **Chart.js 단일 (MVP)** | 멘토 권장, 70KB로 충분, MVP 일정 압박, D3.js는 Post-MVP에서 heatmap/Sunburst 같은 비표준 시각화 필요 시 재검토 |

- [ ] **02 명세를 Chart.js로 갱신**할지 (멘토 권장 + MVP 일정 우선 채택), 아니면 **02 명세 D3.js를 따라 frontend가 D3.js 도입**할지 — 양측 합의
- [ ] F-017 Zone별 접근 빈도 히트맵을 Chart.js의 matrix 차트 플러그인으로 구현 가능한지 검증
- [ ] Post-MVP에서 D3.js 또는 ECharts 재검토 시점 (`architecture/chart_strategy.md` §4와 동기화)
- [ ] 02 명세 검토자(고객사/멘토)에게 `architecture/chart_strategy.md` §6 "Blinking 뱃지 + scopeStatusStore" 패턴이 D3.js 트리 시각화의 MVP 대안임을 공유

영향 범위 (현재 Chart.js로 가능 가정):

- F-005 FEFO 준수율 도넛 / F-018 종합 운영 통계 (꺾은선·Bar·도넛) / F-036 OCR 분포 히스토그램 / F-037 Detection 정확도 — Chart.js로 가능
- F-017 히트맵 — Chart.js matrix 플러그인 검증 필요. 안 되면 D3.js 또는 ECharts 도입 결정

### 2.33 02-1 SKU List Status 필터 — 6단계 vs 그룹화 (현재 6단계 유지, 결정 보류)

**현재 구현 (2026-05-11)**: 6단계 stockStatus enum을 그대로 dropdown으로 노출 (`All / Out of stock / Critical / Warning / Watch / Normal / Above standard`). layout_outline §02-1과 metric_definitions §5 정합.

**옵션**:

- **(A) 6단계 그대로** (현재) — backend enum 1:1, 정밀 표현
- **(B) 의미 그룹화** — 예시: `All / Needs attention(out_of_stock+critical+warning) / Watch / Normal / Overstock` → 5개
- **(C) 다중 선택 chip** — chip toggle로 자유 조합, "All" 처리 정책 필요

**결정 분기점**:

1. 운영자 실 사용 패턴 (`watch` / `normal` 단독 필터 사용 빈도)
2. Dashboard Watchlist와의 역할 분리/중복
3. SKU Detail 페이지의 정밀 상태 표시 충분성

**참고**: Zone Detail은 이미 `Critical / Warning / Normal` 3색상 시각 언어 사용 — SKU List 그룹화 시 일관성 ↑

**관련 항목**:
- `metric_definitions.md` §5 — 6단계 임계값 정의
- `backend_inventory_agreements.md §3.2` — ADR-018

### 2.34 super_admin 권한 정의 — IA 정의 (SaaS 시스템 관리자) 유지 (2026-05-12)

**결정**: super_admin = "시스템 관리자(회사/사용자/권한 관리만)". 운영 데이터(dashboard / inventory / alerts) 접근 X = SaaS 표준 정합. 명명 변경 보류 — backend / IA / docs 영향 범위 큼.

**현재 demo 한정 예외 (revert 대상)**: `DASHBOARD_ROLES_DEMO` (commit `620b3ce`) — super_admin이 `/dashboard` 접근 임시 허용. backend field_manager 시드 미비 시점 임시 조치. 10·11 페이지 신설 + field/ops 계정 흐름 정착되면 revert.

**revert 범위**:
- `frontend/src/constants/routes.js` — `DASHBOARD_ROLES_DEMO` 제거, `/dashboard.requiresRoles: FIELD_OPS` 복귀
- `frontend/src/constants/menu.js` — `ROLE.SUPER_ADMIN` 항목에서 dashboard 행 제거

**후속 정책 분기 (Post-MVP 트리거)**:

- (a) 명명 변경 → `super_admin` → `system_admin` (운영자 혼란 시)
- (b) `dev_admin` role 추가 → dev/QA 편의용 (4 role mock 부족 시)
- (c) super_admin에 dashboard 영구 접근 허용 → IA 변경 (운영 피드백 시)

### 2.36 10 Edit User Modal — 수정 가능 필드 확장 검토 (2026-05-12)

**현재**: backend `UpdateUserRequest`는 `email`, `is_active`만 허용. `is_active`는 Disable User 버튼이 별도 담당이므로 본 modal에서 의미 있는 수정 필드는 email 1개. `username` / `role` 수정 불가.

**확장 후보**:

| 후보 | DB 컬럼 | 우선순위 |
|---|---|---|
| `display_name` (실명) | ✅ `users.display_name` 있음 | 🟡 가성비 ↑ |
| `phone` / `department` | ❌ 없음 | 🟢 Post-MVP |

**중복 영역**: `backend_account_agreements §3.4`에 display_name 컬럼 추가 요청 — 회신 미확인(❓). 본 modal의 display_name 수정 가능 여부는 §3.4 회신에 종속.

**현재 결정**: email만으로 진행. 확장은 §3.4 회신 후 (a) 일괄 합의 / (b) 단독 요청 / (c) 보류 분기.

**현재 frontend 정합 처리**:
- `EditUserModal.js` — email input + username/role read-only
- `UserListPage` detail panel — `displayName ?? username` fallback 고려

**관련 항목**:
- LoginPage wireframe ↔ backend 불일치: wireframe은 Email 라벨이지만 backend `/auth/login`은 username 필드 (실제 로그인 키)
- username 영구 식별자 정책 (backend `UpdateUserRequest`에 username 필드 없음)
- `backend_account_agreements §3.4` display_name 컬럼 추가

### 2.37 TopBar Scope Breadcrumb — 페이지별 depth 정책 (2026-05-12)

**배경**: 기존 가정 "TopBar scope breadcrumb은 모든 페이지 동일 depth"는 페이지별 backend API scope 단위 차이 (10 User Management = `site_id` 기반) 때문에 깨짐. 페이지별 `routes.js scopeLevels` 메타로 분기.

**현재 적용**:

| 페이지 | `scopeLevels` | 사유 |
|---|---|---|
| 10 User Management | `['customer']` | `/admin/users`는 `site_id` 기반 |
| 11 Company Management | `['customer']` | 회사 자체 관리 |
| 그 외 (Dashboard / SKU / Zone / Validity / Alerts) | (메타 없음 → 모두 허용) | zone 단위 API |

**후속 검토**:

| 페이지 | 분기 |
|---|---|
| 07 Operational Stats | `/analytics/*` warehouse vs zone depth 결정 |
| 09 Account Profile | `/auth/me`는 scope 무의미 — `scopeLevels: []` (hide) vs 그대로 표시? |

**현재 영향**: fetch 영향 X (TopBar는 디스플레이만). Phase 3+ scopeStore 승격 시 페이지별 store query 트리거 흐름 설계.

**구현 위치**:
- `frontend/src/constants/routes.js` — `scopeLevels: ['customer']` 메타
- `frontend/src/components/common/Layout/TopBar.js` — `getAllowedScopeLevels()` + hashchange listener

### 2.39 02-2 SKU Detail Stock Trend chart — backend 구현 확인 완료, 진입 가능 (2026-05-15)

**배경**: Phase 5 (Chart.js 도입) 진입 시점에 SKU Detail의 `renderTrendPlaceholder`를 정식 Chart.js line chart로 교체 예정. 데이터는 [backend_inventory_agreements.md §3.5](architecture/api_feedback/agreements/backend_inventory_agreements.md) `GET /inventory/stock/{sku_id}/trend` endpoint에 의존.

**2026-05-15 Agreement Audit 결과**:
- ✅ backend가 endpoint를 정확히 구현해놓음: `backend/app/api/v1/inventory.py:56` (`GET /stock/{sku_id}/trend?period=7d|30d`)
- agreements 표에서 ⏳로 남아있던 건 단순 update 누락 — `inventory.py:56`에 `period` query까지 합의 schema 그대로 구현됨
- frontend 5.4 진입 시 **mock-only 아니라 실 API와 즉시 정합 가능**

**진입 조건 충족** — Phase 5.4 작업 가능 상태. mock 합성 + 실 API 양쪽 동작.

**5.4 작업 분량**: 30~40분. Phase 5 Session A의 ChartCanvas 패턴 (5.2 Dashboard Top Movement) 재사용.

**참고**: 응답 schema (`items: [{date, qty, inbound_qty, outbound_qty}]`)는 [backend_inventory_agreements.md §3.5](architecture/api_feedback/agreements/backend_inventory_agreements.md#L297) 참조. backend `models/inventory.py`에 별도 trend response model은 안 보이지만 service 단에서 dict 응답 가능.

### 2.40 07 Operational Stats KPI Trend — 기간 필터 대응 재검토 (2026-05-15)

**배경**: Phase 5.5에서 KPI Trend placeholder를 Chart.js line chart로 교체 완료. 다만 페이지 상단의 Period selector (Today / 7d / 30d / Month) 와 차트 X축이 항상 7일 고정으로 그려져 부정합.

**현재 동작**:
- Period 변경 시 backend `analyticsStore.fetchSummary` 다시 호출 → `kpi.days[]` 응답에 맞춰 차트 갱신은 됨
- 단, period=30d 선택 시에도 차트는 backend가 반환한 7일치만 그림 (또는 30일치를 7개 점으로 압축 — backend 응답 schema 확인 필요)

**검토 필요 항목**:
1. backend `/analytics/summary` 응답이 period 별로 다른 길이의 `kpi.days[]`를 반환하는가? (7d → 7개 / 30d → 30개 / month → ~30개)
2. Chart.js X축이 30개 점 표시 시 라벨 가독성 (auto-skip 정책)
3. Today (1일) 선택 시 trend chart 자체가 의미 있는가? (1점 line chart는 시각 가치 0)
4. 기간별 데이터 granularity 차이 (1d/7d = hourly? daily? / 30d/month = daily)

**결정 트리거**: Phase 5 Session B 또는 Operational Stats 후속 개선 turn 진입 시.

### 2.41 02-4 New Inbound Modal — 실 API 연결 검증 시 참고 (2026-05-16)

**배경**: New Inbound Modal은 mock + 실 API 양방향 연결이 완료된 상태로 commit됨. 다만 commit 메시지에는 1줄 제목만 두었고, mock/실 API 동시 지원 패턴과 400 분기 처리는 비자명한 결정이므로 실 API 검증 turn 진입 시 참고 필요.

**검증 시 확인 항목**:

1. **mode 토글 검증**:
   - `VITE_USE_MOCK=true` (기본): `mockRegisterInbound` 가 `SKU_MASTER`의 `(sku_id, section_id)` 매칭으로 성공/실패 분기. 성공 시 `current_qty += qty` mutate, SKU List refetch 시 즉시 반영.
   - `VITE_USE_MOCK=false`: `http.post('/inventory/inbound', payload)` 직접 호출. `payload = { sku_id, section_id, expiry_date, qty }`로 backend `InboundCreateRequest` schema와 1:1.

2. **400 분기 메시지 처리** (가장 비자명):
   - Backend (`inventory_service.py:548-550`) 가 `(site_id, section_id, sku_id)` batch 문서 없을 때 한국어 메시지로 400 반환: `"섹션 정보가 등록되어 있지 않습니다. 먼저 섹션·SKU 매핑이 필요합니다."`
   - Modal은 이 메시지 시그니처(`includes('섹션 정보가 등록되어 있지 않습니다')`)를 감지해 i18n `newInbound.error.noBatchDoc` 로 치환.
   - 실 API 검증 시 backend가 메시지 텍스트를 임의로 변경하면 분기 깨짐 → 메시지 변경 감지되면 위 시그니처를 함께 업데이트하거나 backend가 별도 error code 필드를 추가하는 방향으로 협의 필요.

3. **section_id 타입**:
   - Backend는 `int` 기대. Mock SKU_MASTER는 현재 `'sec-A1'` 형태 string.
   - `parseSectionId(v)` 헬퍼가 `Number(v)` 시도 후 실패 시 raw 그대로 전달.
   - 실 API DB seed 시 section_id가 numeric으로 들어오면 자동 변환 통과. 그러나 mock 데이터 호환 위해 string도 허용 — 실 API 검증 시 backend 응답의 `section_id` 타입을 확인하고 mock 데이터도 numeric으로 정렬할지 결정 필요 (Post-MVP backlog 후보).

4. **DB seed 의존성**: 현재 DB가 비어 있으면 (`(site_id, section_id, sku_id)` 매핑 자체가 부재) 모든 입고 시도가 400. 실 API 검증 전 backend seed 또는 Swagger 수동 시드 (`POST /admin/skus` → `PATCH /admin/capacity-settings`로 section-sku 매핑 생성)가 선행되어야 함.

**관련 파일**:
- API 분기: [frontend/src/api/inventoryApi.js](../src/api/inventoryApi.js) `registerInbound`, `USE_MOCK`
- Mock 거절: [frontend/src/mocks/inventoryMock.js](../src/mocks/inventoryMock.js) `mockRegisterInbound`
- 메시지 시그니처 분기: [frontend/src/components/inventory/NewInboundModal.js](../src/components/inventory/NewInboundModal.js) `doSubmit`
- Layout 정합: [docs/page_layout_outline.md §02-4](../specs/page_layout_outline.md)

**결정 트리거**: DB seed 완료 후 `VITE_USE_MOCK=false` 검증 turn 진입 시.

### 2.42 03-3 Section Detail Recent Events snapshot 미리보기 — ✅ 회신 도착·시나리오 A 확정 (2026-05-16 등록, 2026-05-17 해소)

> ✅ **RESOLVED (2026-05-17)** — backend 회신 도착. **시나리오 A 확정·구현·배포(2026-05-16)**. 합의 단일 진실 = [agreements/backend_snapshot_agreements.md](../architecture/api_feedback/agreements/backend_snapshot_agreements.md) §2 (request+response 합본). pending 추적 종료, frontend 구현은 work_plan 그룹 B-1.

**합의 결과**: `GET /inventory/events/{event_id}/snapshots` (JWT, presigned URL 1h). `detected_by` 항상(스캔 `"system"`/수동 user) · `scan_id` 스캔 이벤트만(수동 null). 수동 이벤트는 `snapshots:[]` 안전 응답. **`scan_id==null` → eye 버튼 disabled (필수)**.

**frontend 구현 (work_plan B-1)**: ① `zoneApi.fetchEventSnapshots(eventId)` ② zoneMock `scan_id`·`detected_by`·snapshot ③ SectionDetailPage Recent Events eye 버튼(scan_id null disabled) ④ snapshot 미리보기 모달 신규(lazy fetch) ⑤ (선택) detected_by 자동/수동 구분. 상세 = agreement §2.3.

### 2.43 section 표시 라벨 정책 — ADR-030 후속 (2026-05-16 등록)

**배경**: backend가 ADR-030에서 4개 식별자 신설 (`section_id` INT / `section_no` INT / `section_name` "Section A1" / `section_code` "S-1"). 현재 frontend는 `sectionName`만 사용 중.

**충돌 우려 (BK 의견)**: AI / 임베디드 / SSS 팀이 자기들 통신에서 "S-1"로 부르다가 "웹에서는 왜 Section A1로 보이지?" 라고 다른 표기로 보일 가능성.

**검토 필요 항목**:
- 본 화면 (03-3 헤더, breadcrumb 등): section_name vs section_code
- 외부 communication context (alert 메시지, 로그): backend 응답 그대로 vs 통일
- 짧은 코드(S-1)와 긴 이름(Section A1) 둘 다 표시할 위치 있는지

**결정 트리거**: AI 또는 임베디드 팀에서 "표기 불일치 확인" 요청이 들어올 때. 또는 다국어 표기와 함께 통일 정책 검토 시.

### 2.44 SSAFY §8 Section 드래그 설정 UI — Post-MVP 이연 (2026-05-16 등록)

**배경**: SSAFY 연동 §8.1에 명시된 section 등록 권장 흐름 (카메라 이미지 위에서 영역 드래그 → x/y/z 좌표 + image_roi 저장).

**현재 상태**:
- backend Section CRUD API + DDL 구현 완료
- 다만 `sections.image_roi_x1/y1/x2/y2` 컬럼은 **Deprecated** (`06_pending_tasks ❌`) — 이미지 좌표 기반 영역 드래그는 backend가 폐기. 좌표는 `x_mm/y_mm/z_mm/camera_id` 4개만 저장

**검토 필요**:
- backend가 image_roi 컬럼 폐기한 정확한 이유 확인
- 드래그 UI 대신 어떤 형태로 section 등록 가능한지 (직접 좌표 입력? 또는 관리자 admin seed?)
- MVP에서는 admin이 직접 SQL/Swagger로 채우는 가정. UI는 Post-MVP

**결정 트리거**: Section 등록을 운영자가 직접 해야 하는 운영 요구 발생 시.

### 2.45 SSAFY §6 Scan 수동 트리거 (2026-05-16 등록)

**배경**: SSAFY 연동 §6 / §21.2에 사용자가 scan할 section을 직접 선택 → 시작하는 흐름 명시.

**현재 상태**:
- ADR-029: **스캔 루프 주체 = 기업 분석 서버**. 자동 흐름이고 사용자가 트리거 안 함
- 인원 캐시 0 시점에 큐가 자동 실행
- 즉 ADR-029의 자동 흐름과 SSAFY §21.2의 수동 흐름이 충돌

**검토 필요**:
- 운영자가 "지금 이 section 재스캔" 수동 트리거가 필요한 케이스가 진짜 있는가?
- 있다면 03-3 Section Detail 상단에 `Rescan Now` 버튼 추가 후보
- backend `/scan-queue` 엔드포인트가 사용자 의도 입력을 받는지 확인 필요

**결정 트리거**: 운영 흐름 분석 / 사용자 인터뷰 후 결정.

### 2.47 SSAFY §17 Retry / 실패 항목 운영자 표시 (2026-05-16 등록)

**배경**: SSAFY §17 FRONT/BACK 재촬영, §23 우선순위 5번. `read_success=false` 또는 retry_count 누적 항목을 운영자가 확인.

**현재 상태**:
- backend `scan_logs` 컬렉션에 confidence < 80% 또는 sku_identified=false 항목 적재
- 08 AI Monitoring Console (Grafana)에서 일부 확인 가능 (`pending §3.20` Grafana 위임)
- 운영자(non-AI-monitoring) 권한 사용자가 retry 큐를 봐야 하는지 미정

**검토 필요**:
- 운영자 권한에서 retry 큐 / 실패 항목을 봐야 하는 운영 요구가 있는가?
- 있다면 03-3 Section Detail에 "Failed Reads" 패널 추가 또는 별도 페이지
- Grafana 위임으로 충분하다면 MVP 제외

**결정 트리거**: 운영자 인터뷰 또는 Grafana 위임 검증 후 결정.

### 2.48 `GET /inventory/events?section_id=` 실 API 동작 불일치 — Frontend section_id type 정합 (2026-05-16 등록)

> ✅ **RESOLVED (2026-05-17, bk_agent_working.md §70.1.D)** — A) `zoneApi.js` `toIntOrRaw` helper + B) mock 6파일 INT 일괄 변환 + URL/dataset Number 안전망 5곳 모두 적용, commit `7dab5ae`. 본 항목은 §3 이력 흡수 대상 (work_plan §8 마감 후 흡수 타이밍에 §3 으로 이동). 그때까지 §2 에 추적용으로 잔존.

**배경**: BK 가 실 API 모드 검증 중 `/inventory/events?section_id=...` 호출이 동작 안 함을 발견. 처음 [backend_zone_request.md §3.4](../architecture/api_feedback/agreements/backend_zone_request.md) 에 요청해 ✅ 적용 완료로 표기됐고, BK 가 다시 details로 강조해서 재요청했지만 여전히 ✅ 완료 표기. backend 코드 검증해보니 실제로는 **backend 4-layer 모두 정상 반영**되어 있었고, **frontend 측 type mismatch** 가 진짜 원인이었음.

**Backend 코드 검증 결과 (정상)**:
- API: [inventory.py:140](../../../backend/app/api/v1/inventory.py#L140) — `section_id: int | None = None` 받음
- Service: [inventory_service.py:229](../../../backend/app/services/inventory_service.py#L229) — section_id 전달
- Repository: [inventory_repo.py:107, 131](../../../backend/app/repositories/inventory_repo.py) — find / count 둘 다 받음
- Filter builder: [inventory_repo.py:542-543](../../../backend/app/repositories/inventory_repo.py#L542) — `if section_id: f["section_id"] = section_id` 진짜 filter 적용

**Frontend 측 진짜 원인**:

ADR-028로 backend section_id를 INT로 통일했지만 frontend mock 데이터는 모두 `'sec-A1'`, `'sec-A2'` 같은 string 형태 그대로. 실 API 모드에서 string을 backend로 보내면:
- FastAPI 자동 변환 실패 → 422 Unprocessable Entity
- 또는 filter 무시 → 전체 zone events 반환 (의도와 다름)

**현재 frontend → backend 로 section_id 보내는 호출 위치 (grep 결과)**:

| # | 위치 | 헬퍼 적용 | 상태 |
|---|---|---|---|
| 1 | [zoneApi.js:68](../../src/api/zoneApi.js#L68) `http.get('/inventory/events', { section_id: sectionId, limit: 5 })` | ❌ 미적용 | **확정 type mismatch — 즉시 차단 원인** |
| 2 | [NewInboundModal.js:304](../../src/components/inventory/NewInboundModal.js#L304) `section_id: parseSectionId(_state.sectionId)` | ✓ 부분 적용 | mock 모드 string fallback / 실 API 모드 여전히 NaN→raw 가능 |

**잠재적 케이스 (현재 호출 없지만 enable 시 동일 문제)**:
- validityApi: `/expiry/batches?section_id=`
- alertsApi: `/alerts?section_id=`
- inventoryApi: `/inventory/stock?section_id=`, `/inventory/batches?section_id=`

**Mock 데이터 자체 문제**:
- [inventoryMock.js](../../src/mocks/inventoryMock.js) — section_id = `'sec-A1'` 등 (12 SKU)
- [alertsMock.js](../../src/mocks/alertsMock.js) — section_id = `'sec-A1'` 등 (10 alerts)
- [dashboardMock.js](../../src/mocks/dashboardMock.js) — 동일

**검증 방법**:

```
A. Swagger 직접 테스트
   GET /inventory/events?section_id=1
   → 응답 비어 있는지 / 정상인지 확인 (backend 자체 동작 검증)

B. 네트워크 탭에서 frontend 실제 query 확인
   - ?section_id=sec-A1  → string으로 보내고 있음 (type mismatch)
   - ?section_id=1       → 정상
   - section_id 자체 없음 → 다른 원인
```

**해결 방안 3개**:

| 옵션 | 작업량 | 효과 | 상태 |
|---|---|---|---|
| **A. zoneApi.js:68 에 toIntOrRaw 헬퍼 적용** | 1줄 | 즉시 차단 해소 — Section Detail Recent Events | **✅ 적용 완료 (2026-05-16)** |
| **B. Mock 데이터 일괄 INT 변환 + URL params 변환 안전망** | 30~60분 | 실 API 모드 검증 일관성 + 잠재 케이스 모두 해소 | **✅ 적용 완료 (2026-05-16)** |
| **C. Backend type 완화 (`int | str`)** | backend 작업 | 가장 깔끔하지만 backend 의존. ADR-028 결정 뒤집기 | ❌ 권장 안 함 |

**A 적용 결과** ([zoneApi.js:34-40](../../src/api/zoneApi.js)):
- 모듈 상단에 `toIntOrRaw(v)` 헬퍼 추가 — Number 변환 시도 후 NaN이면 raw fallback
- `fetchZoneSectionDetail` 의 `/inventory/events?section_id=` 호출에 헬퍼 적용
- mock 모드: `'sec-A1'` → NaN → raw string fallback (mock 동작 그대로)
- 실 API 모드 + Mock 데이터 INT 변환 후 (B 완료): `1` → `Number(1)` → INT 정상 전달

**B 작업 결과** (2026-05-16 적용 완료):

매핑 규칙:
```
sec-A1 → 1     sec-A2 → 2     sec-A3 → 3     sec-A4 → 4
sec-B1 → 5     sec-B2 → 6     sec-B3 → 7
sec-C1 → 8     sec-C2 → 9     sec-C3 → 10
```

변경 파일 (6개):
- `mocks/inventoryMock.js` — SKU_MASTER 12 SKU section_id 변환
- `mocks/alertsMock.js` — ALERT_MASTER 10 alerts section_id 변환
- `mocks/dashboardMock.js` — top items / watchlist section_id 변환
- `mocks/zoneMock.js` — SECTION_MASTER 10 sections + SECTION_SKUS/EVENTS/ALERTS key 변환
- `mocks/validityMock.js` — 12 batches section_id 변환
- `constants/sectionLayout.js` — section 좌표 config 10개 변환

URL params / dataset → INT 안전망 (defense in depth):
- `mocks/zoneMock.js` `mockZoneSectionDetail` 진입 시 `sectionId = Number(sectionId)`
- `mocks/inventoryMock.js` `mockInventoryStock` filter 시 `Number(params.section_id)`
- `api/zoneApi.js` `fetchZoneSectionDetail` 진입 시 `toIntOrRaw(sectionId)`
- `components/zone/SectionDetailPage.js` URL `params.id` → Number 변환
- `components/zone/ZoneDetailPage.js` `tile.dataset.sectionId` → Number 변환

검증:
- ✅ Build 통과 (2.28s, 0 errors)
- ⏳ dev 서버 시각 검증 (BK 가 다음 turn 시점에 dev 서버에서 페이지 진입 확인)
- ⏳ 실 API 모드 검증 (배포 site 또는 로컬 `VITE_USE_MOCK=false`)

**Jenkins / 배포 영향**:
- Jenkinsfile `--build-arg VITE_USE_MOCK=false` 로 master 빌드 → 배포 site `k14s302.p.ssafy.io` 는 항상 실 API 모드
- 즉 master 머지 후 배포된 site에서 §2.48 type mismatch + 다른 backend 차단 이슈 그대로 노출
- 로컬 `npm run dev` 는 mock 모드로 동작 — BK 가 작업 중 보는 화면과 배포 site 동작 다름 (이 점 인지 필요)

**결정 트리거**: A 적용으로 단기 차단 해소. B 는 실 API 모드 검증 진입 시 (`VITE_USE_MOCK=false` 로 로컬 테스트 또는 배포 site 검증).

### 2.49 Multi-warehouse 도입 — Post-MVP backend 협의 (2026-05-17 등록)

#### 1) 배경

TopBar 의 `customer / region / warehouse / zone` 4-tier breadcrumb 중 zone 만 실 filter 가능. warehouse 는 시각만이고 페이지 데이터 변화 0. BK 가 dev 검증 중 발견 (2026-05-17).

frontend mock 데이터든 backend 실 API 든 multi-warehouse 미지원이라 mock 한계가 아닌 backend 운영 가정의 한계.

#### 2) 근본 원인 — Backend `1 site = 1 warehouse` 가정

| 출처 | 명시 |
|---|---|
| `backend/app/services/auth_service.py:113-114` | `"warehouse_ids": [site_id] if site_id else None` / `"warehouse_names": [site_name] if site_name else None` |
| `backend/app/services/inventory_service.py:153` | `"warehouse_id": site_id  # 1 site = 1 warehouse 가정` |
| `backend/app/models/inventory.py:146,152` | `warehouse_id : site_id 와 동일 (현 단계에서 1 site = 1 warehouse 가정)` / `warehouse_id: str \| None = None` |
| inventory query endpoint들 (`/inventory/stock`, `/inventory/events`, `/inventory/batches`, `/alerts`) | `warehouse_id` 파라미터 없음 — JWT 의 `site_id` 자동 추출 |
| `backend/app/services/auth_service.py:82` | 계층 주석: `customers → regions → sites(warehouses) → zones` (sites = warehouses 동일시) |

→ Backend 가 4-tier 계층을 인지하지만 운영상 `site = warehouse` 1:1 매핑. zone_id 는 site 내부에서 글로벌 유일.

#### 3) Frontend 현재 대응 (A1 적용 — 2026-05-17 완료)

| 변경 | Before | After |
|---|---|---|
| `authStore.MOCK_SCOPE_BY_ROLE.OPS_MANAGER.warehouseIds` | `['W-1', 'W-2']` | `['W-1']` 단일 |
| `scopeMock.WAREHOUSE_ZONES` | `{ 'W-1': ['zone-A','zone-B'], 'W-2': ['zone-C'] }` | `{ 'W-1': ['zone-A','zone-B','zone-C'] }` |
| TopBar 시각 | "Warehouse 1" / "Warehouse 2" 토글 가능 (시각만, 효과 0) | "Warehouse 1" 1개 + chevron 비활성 (정직) |

→ Backend `1 site = 1 warehouse` 가정과 frontend 시각 일관. 발표 시 자연스러움.

#### 4) Post-MVP 도입 시 협의 필요 항목 (Backend + Frontend 양쪽)

##### 4-1) Backend DB schema 변경

```sql
-- 신규 warehouses 테이블 (또는 sites 분리)
CREATE TABLE warehouses (
  warehouse_id   VARCHAR(20)  PRIMARY KEY,   -- 예: 'wh-001'
  site_id        VARCHAR(36)  NOT NULL,       -- 소속 site
  warehouse_name VARCHAR(100) NOT NULL,       -- 표시용
  ...
  FOREIGN KEY (site_id) REFERENCES sites(site_id)
);

-- zones 테이블에 warehouse_id 컬럼 추가
ALTER TABLE zones ADD COLUMN warehouse_id VARCHAR(20);
ALTER TABLE zones ADD FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id);

-- 또는 (대안): sites 테이블에 type='warehouse' 컬럼만 추가하고 sites 그대로 다중 레코드 운영
```

##### 4-2) Backend API endpoint 확장

| Endpoint | 변경 |
|---|---|
| `GET /inventory/stock` | `warehouse_id` query 추가 |
| `GET /inventory/events` | `warehouse_id` query 추가 |
| `GET /inventory/batches` | `warehouse_id` query 추가 |
| `GET /alerts` | `warehouse_id` query 추가 |
| `GET /expiry/batches` | `warehouse_id` query 추가 |
| `GET /scope/zones` | 응답에 `warehouse_id` / `warehouse_name` 필드 추가 |
| `GET /auth/me` | `warehouse_ids` 실제 N개 반환 (현재 = `[site_id]` 1개) |

##### 4-3) Backend Repository 측 filter

`_build_event_filter` / `find_inventory_stock` 등에 `if warehouse_id: filter["warehouse_id"] = warehouse_id` 추가. 또는 zone_id → warehouse_id 자동 derive (zone_id 가 어느 warehouse 소속인지 sections.warehouse_id 조회).

##### 4-4) zone_id 글로벌 유일성 정책 결정

현재 zone_id 는 site 내부에서 글로벌 유일 (`zone-A` = site-001 안의 그 zone). Multi-warehouse 도입 시 두 갈래:

- **A. zone_id 시스템 전체 글로벌 유일 강제** — 예: `wh001-zone-A` / `wh002-zone-A` 처럼 prefix. 마이그레이션 부담 큼
- **B. `warehouse_id + zone_id` 복합키** — zone_id 는 warehouse 내부 유일. 모든 query 에 두 키 필요

추천: 운영 단순성 위해 A. 다만 마이그레이션 정책은 backend 결정.

##### 4-5) ADR 갱신

- ADR-031: site_id / zone_id 식별자 정책에 warehouse_id 추가
- ADR-032: 식별자 명명 규칙 (warehouse 형식: `wh-001` 권장)
- 신규 ADR (예: ADR-037): Multi-warehouse 도입 결정 + 마이그레이션 정책

##### 4-6) Frontend 작업

```
- Mock 데이터 확장:
  - WAREHOUSE_ZONES 2개 이상으로 확장
  - SKU_MASTER 에 warehouse_id 추가 (각 SKU 가 어느 warehouse 소속인지)
  - alertsMock / dashboardMock 도 동일
- authStore.MOCK_SCOPE_BY_ROLE 의 warehouseIds 다시 ['W-1', 'W-2'] 형태로 확장
- scopeStore 에 warehouseId 추가:
  - 현재 { zoneId } → { warehouseId, zoneId }
  - setWarehouse(warehouseId) action 추가
  - warehouse 변경 시 자동 zone reset 로직은 이미 TopBar 측에 있음
- TopBar URL ↔ scopeStore 양방향에 warehouse 도 포함
- 각 페이지 buildQuery 에 warehouse_id 추가:
  if (scopeWarehouse) q.warehouse_id = scopeWarehouse;
```

#### 5) 추정 작업량

| 측면 | 시간 |
|---|---|
| Backend DB schema 변경 + 마이그레이션 스크립트 | 0.5~1일 |
| Backend API 5~6 endpoint warehouse_id 받기 + repo filter | 0.5일 |
| Backend 단위 테스트 + Swagger 검증 | 0.5일 |
| ADR 갱신 + 합의 | 0.5일 |
| Frontend mock 확장 + scopeStore 확장 | 0.5일 |
| Frontend 페이지 buildQuery 갱신 + TopBar URL ↔ store warehouse 동기화 | 0.5일 |
| 통합 E2E 검증 (mock + 실 API 모드) | 0.5일 |
| **총** | **3~4일** (backend + frontend + ADR + 검증) |

#### 6) 결정 트리거

다음 중 하나 발생 시 협의 시작:
- SaaS 확장 결정 (다중 창고 운영 비즈니스 요구)
- 발표 후 다음 마일스톤 사이클 진입 시
- BK 가 "warehouse 도 동작해야 함" 명시적 요구 시 (현재는 A1 으로 발표 가능)

#### 7) Backend 협의 자료

본 §2.49 본문을 backend 담당자에게 그대로 공유 가능. 또는 별도 협의서 (`architecture/api_feedback/requests/backend_multi_warehouse_request.md`) 작성 후 전달.

협의 채널 + 시점 미정. **본 마일스톤 (~2026-05-19) 범위 밖**.

### 2.50 F-011 재고 변화량 — 02-1 SKU List 행별 컬럼 보류 (2026-05-17 등록)

**배경**: F-011 "재고 변화 시각화 (전후 수량)" 을 02-1 SKU List 에 **행별 변화량 컬럼**("3 → 2")으로 넣으려 검토하다, 출처·권위 추적 결과 보류로 결정.

**출처 5중 추적 결과** (checklist line 176 은 출처를 `page_layout §7-8` 로 표기):

| 출처 후보 | 결과 |
|---|---|
| 고객 SSAFY §22-2 (SKU별 재고) | ❌ 행별 변화량 없음 (`SKU\|Barcode\|유통기한\|수량` 4컬럼) |
| 고객 SSAFY §22-1 (section 요약) | ✅ 단 **section 통째 "이전 scan 대비 전체 변화량 -3개"** — SKU 행별 아님 |
| page_layout §7-8 (checklist 명시 출처) | ❌ 02-1 영역에 변화량 컬럼 명세 없음 (checklist 표기와 불일치) |
| 팀 기능명세 F-011 원문 | ⚠️ `docs/03_기능_명세.md` repo 부재로 직접 확인 불가 |
| 백엔드 주장 / `backend_api_audit_findings` | ❌ 무관 |

→ "02-1 SKU List 행별 변화량 컬럼" 은 checklist 작성 단계(구 Track1)의 **근거 약한 매핑 추정**. 고객이 실제 요구한 형태(§22-1 = section 요약)와 어긋남.

**"직전" 정의**: 직전 scan 시점 (정기/매일 고정 아님 — 1시간 전 scan 작동했으면 1시간 전과 비교). SSAFY §21-2 상 scan 은 "사용자가 section 선택 → 시작"이라 주기 미보장. scan 트리거 모호성은 **[pending §2.45 Scan 수동 트리거]** 와 연결 (ADR-029 자동 흐름 ↔ SSAFY §21.2 수동 흐름 충돌).

**계산 주체**: frontend 직접 delta 누적 ❌ (`backend_inventory_agreements` line 325 가 누적오차/누락이벤트 위험 경고). backend snapshot 비교 → 응답 제공이 정석. 단 `/inventory/stock` 응답에 SKU별 `prev_qty`/`change` 필드는 **미합의·미구현** (요청 이력도 없음).

**고객 요구는 03-3 Section Detail 로 충족** (별도 항목, F-011 02-1 행별과 무관):
- ① 이벤트별 변화량(±N): 03-3 Recent Events "Change" 컬럼 — ✅ **이미 반영** (checklist §6.6 "현재 그대로 유지")
- ② scan 요약 전체 변화량(-3개): 03-3 상단 KPI 4개 (`scan_sessions.delta_qty`) — 🟡 부분 반영, 백엔드 데이터 이미 존재 (checklist §6.5)

**결정**: **02-1 SKU List 행별 변화량 컬럼 = 보류.** 고객 변화량 요구는 03-3 으로 정리되므로, 행별의 추가 운영 타당성이 확인되기 전까지 02-1 진입 안 함.

**mock 영향**: `inventoryMock.js` SKU_MASTER 12건에 검토 중 임의 추가된 `prev_qty` 필드 존재. 행별 보류이므로 불필요하나 현재 화면 미사용(렌더 안 함)이라 무해. 제거 여부는 재진입 시점에 결정.

**재진입 트리거**: (a) 02-1 행별 변화량의 운영 타당성이 별도로 확인되거나 (b) backend `/inventory/stock` 응답에 SKU별 변화 필드가 합의되면 재검토.

**2026-05-17 갱신**: checklist line 174(F-009)/176(F-011)/188(F-015) 를 `backend_inventory_agreements §3.2` 합의 기준으로 교정 완료 — 단일 진실은 checklist 로 이관됨. 본 §2.50 은 결정 맥락 추적 포인터로만 유지 (pending 난립 방지, BK 2026-05-17 지침). 부족수량 standard↔safety 기준 논의는 checklist 교정 후 별도 진행 (보류).

### 2.51 audit findings 후속 추적 — 미반영/검증대기 3건 (2026-05-17 등록)

**배경**: `backend_api_audit_findings.md` §2.1~§2.8 의 백엔드 반영 여부를 백엔드 코드로 전수 확인 (2026-05-17). 8건 중 6건 ✅ 반영 (§2.1/§2.3/§2.4/§2.6/§2.7 + §2.5 코드레벨), 문서는 agreements 로 이동 예정. 본 항목은 **이동 후에도 추적이 필요한 미반영/검증대기 3건**.

| # | 상태 | 후속 |
|---|---|---|
| **§2.2** alerts status 콤마 묶음 | 백엔드 **미반영** (답장 없음). `alerts.py:26` 여전히 단일 `Literal`. | frontend 2회 호출 우회로 **종결 처리** (기능 영향 0). 백엔드 답장/여유 시 재확인 후보 — 지금은 우회 영구 가정 |
| **§2.5** password_reset 500 | 백엔드 **코드/DDL ✅** (`admin.py:153/165` + `01_ddl.sql:370`). 단 **prod DB 런타임 반영 미검증** | 검증 주체: ① 1차 = 백엔드 (prod MySQL `SHOW TABLES LIKE 'password_reset_requests'` / `DESC users`) ② 2차 = frontend BK 가 실 API 모드(`VITE_USE_MOCK=false`)로 password reset 호출 → 500 재현 안 되는지. 검증 전까지 실 API 모드 graceful 유지 |
| **§2.8** socket.io emit | 백엔드↔frontend **합동 검증 1회 남음** | BK 가 나중에 검증 (backend 컨테이너 `db.inventory_events.insertOne(...)` → frontend console emit 수신 확인). 통과 시 socket 파이프라인 활성화 종결 |

**문서 처리**: 반영 6건은 audit findings 에 "반영 상태" 표시 후 `agreements/` 로 이동 (파일 이동은 BK 수행). 미해결 3건(위 표)은 본 §2.51 로 추적 잔존.

**재진입 트리거**: §2.2 백엔드 답장 / §2.5 검증 완료 / §2.8 합동 검증 완료 시 각각 종결 처리.

### 2.52 F-014 수동 재고 보정 — frontend 진입 결정 (2026-05-17 등록)

**배경**: F-014 "수동 재고 보정" 은 팀 기능명세 **MVP** 기능 (checklist line 92/179). AI 오인식 / baseline 차이 발생 시 운영자가 SKU 수량을 직접 수정. 고객 SSAFY *문서* 엔 "재고 수동 보정" 명시 없음(문서의 "보정"은 전부 장비/카메라 calibration) — 단 **고객 구두**로 "3·6개월 전수조사" 운영 전제 (권위 ① 구두, checklist line 81 "전수조사로 baseline 확보 가정" 반영). 전수조사로 baseline 잡고 이후 차이를 보정하는 흐름이라 **운영상 필수**. backend 구현 완료, **frontend UI 미진입** (입고 F-014 입고는 2026-05-16 완료, 보정만 남음).

**backend 구현 방향** (코드 확인 — 읽기만):
- `POST /inventory/manual` ([inventory.py:203](../../../backend/app/api/v1/inventory.py#L203)) — `status 201 Created`
- body `ManualAdjustRequest` ([models/inventory.py:220](../../../backend/app/models/inventory.py#L220)): `{ sku_id, adjusted_qty(보정 후 절대 수량), reason }`. `adjusted_by` 는 JWT 토큰(`user["sub"]`)에서 자동.
- service `inventory_service.py:491 manual_adjust(...)` — 응답 `ManualAdjustResponse`(`adjusted_by` 등). 이력은 `manual_correction` 이벤트로 F-019 기록.
- → frontend 가 만들 것: **버튼 + 모달** (현재 수량 표시 + 새 수량 입력 + 사유 입력 → `POST /inventory/manual`). NewInboundModal 의 mock+실API 양방향·400 분기 패턴 재사용 가능 → 비교적 빠름 (BK 추정과 일치).

**진입 위치**: layout §02-2 명세 = "02-2 SKU Detail 수동 보정 입력" (checklist line 179). work_plan_mvp_remaining.md 그룹 A Day1 "02-2 SKU Detail F-014 수동 보정 UI" 와 동일 항목.

**결정**: **수동 보정 frontend 진입 = 진행 방향 확정** (BK 2026-05-17 지시). 구체 시점은 work_plan 그룹 A 진행 순서에 따름. 진입 시 결정 필요: ① 버튼 위치(02-2 SKU Detail 본문 vs Validity Summary 옆 vs 02-1 행 액션) ② 모달 필드(새 수량 절대값 입력 vs 증감 입력 — backend 는 `adjusted_qty` 절대값) ③ 사유 입력 필수/선택 (backend `reason: str` 필수) ④ mock 처리(SKU_MASTER current_qty mutate).

**재진입 트리거**: work_plan 그룹 A 에서 02-2 SKU Detail 작업 진입 시 본 §2.52 의 backend 방향대로 구현.

---

**[2026-05-18 backend 코드 재검증 + 구현 완료 — RESOLVED]**

진입 시 `inventory_service.py:491 manual_adjust` + `models/inventory.py:220` 직접 확인. 위 "backend 구현 방향" 기술 중 **정정 4건**:

| 항목 | §2.52 최초 기술(부정확) | backend 실제(검증) |
|---|---|---|
| body | `{sku_id, adjusted_qty, reason}` | **`section_id` 필수 추가** → `{sku_id, section_id, adjusted_qty, reason}` (`ManualAdjustRequest`) |
| 증감 | 절대값(증감 무관) | **감소 전용.** `delta>0` 이면 거절("수량 증가는 /inventory/inbound로"). 증가는 inbound 경로 |
| batch | 명시 없음 | 감소분을 **batch FEFO(`sorted(expiry_date)` 임박순) 자동 차감**. 사용자는 batch 미선택 |
| 이벤트 | `manual_correction` | 실제 `event_type:"picking"` + `detected_by=user`(JWT) + `reason`. F-019는 detected_by/reason 으로 수동 구분 ([§2.54](#) 정합) |

**결정 확정 4건**(BK 2026-05-18): ① 위치 = **P2**(SKU Detail 헤더 Refill 옆 `[✎ 재고 보정]` 보조 버튼, 헤더 숫자/% 불변) ② 입력 = **절대값·감소 전용**(현재 초과 시 inline 차단 + New Inbound 유도) ③ 사유 = **필수** ④ mock = **current_qty 보정 절대값으로 감소 mutate**(sibling inbound mock 동일 정책, events는 mockInventoryEvents synthetic 재생성). 증가 정정 UX 의도는 `backend_followup_queue.md Q-3` 로 질문 등록(5-A, 동작 무관).

**구현 산출물**: `AdjustStockModal.js`(신규) · `inventoryApi.adjustStock` · `mockAdjustStock` · `SkuDetailPage` 헤더 버튼/배선 · i18n `skuDetail.adjust.*`(ko/en). build✓ (2026-05-18). 실 API = `POST /inventory/manual` 그대로 정합(mock 토글만 교체).

### 2.53 부족 수량 동적 기준 표시 — 재검토 아이디어 (현행 유지, 2026-05-17 등록)

> ⚠️ **결론: 현행 유지 (A안). 본 항목은 "이런 아이디어가 있었다" 재검토용 기록일 뿐, MVP 변경 없음.**

**배경**: §2.50 부족수량 논의 중 BK 가 제안한 대안 아이디어. 02-2 SKU Detail 에서 부족수량을 **고정 기준(항상 Standard)** 이 아니라 **재고 수준에 따라 비교 기준을 동적 전환**해 한 줄로 보여주는 방식.

```
재고 80% → "적정(Standard)보다 20% 부족"      (standard 기준 = 보충 계획 모드)
재고 30% → "안전재고까지 10개 남음 ⚠"          (safety 기준 = 위험 경보 모드)
          └ 임계값에서 기준이 자동 전환
```

**현행 결정 (A안 유지)**: 02-2 SKU Detail 은 현재 구현대로 — `Below Standard N / target M` 고정 표시 + Capacity% KPI (`SkuDetailPage.js:246-271`). safety 미달은 화면 숫자 X, `stock_status` critical 뱃지 + F-013 alert(`alert_jobs.py` 20%↓ critical 전이) 가 담당.

**X안 보류 사유**:
- safety 를 MVP 제외(BK 결정)했는데 X안은 safety 를 화면에 재도입 → MVP 범위 충돌
- 기준이 동적이라 사용자가 매번 "이 숫자가 standard 냐 safety 냐" 확인 필요 (인지 부담)
- 전환 임계값(언제 standard→safety 로 바꾸나)을 새로 정해야 함
- 조건 분기 + 동적 라벨 구현 복잡 (현행은 0)

**재검토 가치 (Post-MVP)**: F-021 소비 패턴 예측(Post-MVP)과 묶으면 "재고 수준 + 예측 + 상황별 안내"로 스마트해질 여지. 그때 재검토.

**재진입 트리거**: Post-MVP 단계 또는 F-021 시계열 예측 진입 시.

### 2.54 backend event_type / snapshot 구현 — master pull 후 재확인 (2026-05-17 등록)

> 📌 **추적 메모 — 지금 실행 안 함.** BK 가 나중에 master pull 한 뒤 본 항목 대조용.

**배경**: 03-3 snapshot 구현 진입 시 backend `event_type` 을 코드 조사(`internal_service.py` / `inventory_service.py`). 현 조사 기준 = **`picking` / `replenishment` 2종** + 자동/수동은 `detected_by`("system"/user)·`scan_id`(스캔만)로 구분 (`count_change`/`manual` event_type 은 backend 에 없음 — mock 임의 명칭이었음). **단 backend 가 master 에 머지 2회 한 것을 아직 pull 안 한 상태**라 머지 2회로 바뀌었을 가능성 남음.

**master pull 후 재확인 항목**:
- inventory_events `event_type` 최신값 = `picking`/`replenishment` 2종 유지?
- `GET /inventory/events/{event_id}/snapshots` 응답 schema(`presigned_url`/`file_size_kb`/`captured_at`) 변동 없나?
- `detected_by`("system"/user) · `scan_id`(스캔만 값, 수동 null) 노출 그대로인가?

**현 진행 정책**: 재확인 전이라도 frontend snapshot 구현은 **현 조사 기준으로 진행**. master pull 후 차이 발견 시 zoneMock/zoneApi **5~10줄 패치로 흡수** (mock-first 패턴, Phase 3 schema mismatch 흡수 방식과 동일).

**재진입 트리거**: BK 가 master pull(backend 머지 2회 흡수) 후 본 항목 대조.

### 2.55 실 배포 TopBar scope 단일 표시 — backend customer/region seed·응답 필요 (2026-05-17 등록)

> 📌 **frontend 버그 아님. backend 데이터 사안.** backend 요청용 추적.

**현상**: 실 배포(`k14s302.p.ssafy.io`, `VITE_USE_MOCK=false`) 로그인 시 TopBar breadcrumb 이 `DHL > Singapore > site-001` **단일**로 뜸. mock(dev)은 `DHL > Singapore > Warehouse 1 > Zone A` 4단계.

**원인** (코드 확인):
- `backend/app/services/auth_service.py:113` `"customer_ids": [customer_id] if customer_id else None` / `:115` region_ids — **user 에 `customer_id`/`region_id` 값이 있어야 응답에 담김. 없으면 `null`**.
- 실 배포 DB user/site 에 customer_id·region_id 가 **seed 안 된 것으로 추정** → `/auth/me` 가 `customer_ids: null` 반환.
- `frontend/src/components/common/Layout/TopBar.js:93` `accessScope.customerIds == null` → `Site {siteId}` 단일 라벨 (audit §2.4 임시 분기).

**책임 / 액션**:
- **frontend 정상.** backend 가 customer/region 채워 응답하면 `TopBar.js:108-111 tryPush` 가 자동으로 4단계 그림 — **frontend 코드 수정 불요.** mock 4단계는 `MOCK_SCOPE_BY_ROLE` dev 전용 임의값(실 모드에 섞으면 안 됨).
- **backend 담당자 작업**: ① 실 DB user/site 에 `customer_id`·`region_id` seed ② `/auth/me` access_scope 에 `customer_ids`/`region_ids` 채워 응답.
- **frontend(BK) 할 일**: 본 항목으로 backend 에 요청·추적. 코드 변경 없음.

**연결**: `agreements/backend_api_audit_findings.md §2.4`(/auth/me scope) — "backend 정상 응답 시 TopBar 임시 분기 제거" 와 동일 라인. §2.54(master pull 후 backend 재확인)와 함께 실 배포 데이터 검증 묶음.

**우선순위**: 데모/시연 시 상단 breadcrumb 에 노출되나 **frontend 차단은 아님**(site 단일이라도 화면 동작). backend seed 사안.

**재진입 트리거**: backend 가 customer/region seed + `/auth/me` 응답 확인 후 → frontend TopBar audit §2.4 임시 분기 제거(1줄).

### 2.56 07 Operational Stats 페이지 과밀 → 분할 (Post-MVP, 2026-05-18 등록)

> 📌 **기록만. 지금 실행 안 함 (마감 리스크).** BK 2026-05-18 관찰.

**현상**: 07 Operational Stats 한 페이지에 Operational Signals + KPI Trend + SKU Consumption + Zone Activity + Recent Operational Events 를 모두 담아 정보 과밀. 스크롤 길고 한 화면 응집도 낮음.

**아이디어 (Post-MVP)**: 탭 또는 하위 페이지로 분할 후보 — (a) KPI/Trend (b) Consumption/Frequency (c) Zone Activity/Heatmap (d) Operational Events. 분할 기준·네비게이션(탭 vs 라우트)·scope depth 메타(`routes.js`)는 진입 시 결정.

**왜 지금 안 함**: 페이지 분할 = 라우팅·레이아웃·scope meta 동시 손대는 큰 리팩터. 마감(2026-05-21) 대비 위험 대비 효용 낮음. 현 단일 페이지도 동작은 정상.

**재진입 트리거**: Post-MVP 또는 발표 후 정리 sprint. F-017(Zone Activity 시각화)은 본 분할과 무관하게 현 페이지에서 선처리.

### 2.57 F-017 Zone 히트맵 고도화 후보 — 트리맵 / 2D 시간매트릭스 (Post-MVP, 2026-05-18 등록)

> 📌 **기록만. MVP는 A+(비율폭 색타일)로 선처리.** "시간 남으면 고려" — BK 2026-05-18. BK 선호 강함(라이브러리 트리맵 하고 싶어함).

**MVP 확정(별건)**: 07 Op Stats Zone Activity = **A+ (비율폭 색타일 히트맵)** — 타일 폭 ∝ accessCount, 색강도 ∝ accessCount. 표 유지. 1D, backend 추가 불필요, 알고리즘/의존성 0. (이번 작업으로 구현)

**고도화 후보 (Post-MVP, 둘 다 기록)**:
1. **B 트리맵 (라이브러리 기반)** — 면적 비례 squarified treemap. BK가 가장 원하는 형태(캡처: salesperson treemap). 비용: squarified 알고리즘 ~80줄 직접 or D3/treemap 라이브러리 의존성(현 바닐라 JS 코드베이스에 차트 라이브러리 전례 0). zone N 작을 땐 면적매력 ↓. 마감 리스크로 보류.
2. **2D 시간 매트릭스 히트맵** — 축 = 시간버킷(시간대/요일/날짜) × Zone, 칸 색 = 접근수. "어느 zone이 *언제* 붐비나" 패턴. **backend 의존**: 현 `/analytics/zone-access`는 zone별 총계 1D만 반환 → backend 가 zone×시간버킷 집계 endpoint/응답을 줘야 가능. = backend 신규 요청 선행 필요.

**왜 지금 안 함**: 1=구현 무게·의존성·마감 리스크 / 2=backend 데이터 갭(없는 차원). A+가 MVP "히트맵" 요구를 1D 네모+색으로 충족하므로 마감 우선.

**재진입 트리거**: 발표 후 여유 시 — (1) 트리맵 라이브러리 도입 검토 / (2) backend 시간버킷 집계 합의되면 2D 매트릭스. F-017 MVP 자체는 A+로 종결 처리.

---

## 3. 확정된 결정 사항 (이력)

이미 결정되어 관련 명세 문서로 반영된 항목입니다. §2와 같은 번호 체계로 매칭됩니다 (해당 주제에 확정 사항이 없으면 번호 건너뜀).

### 3.1 추가 필요 페이지

> v2 페이지 카탈로그(00–11)와 번호 체계 해석은 `README.md`를 단일 기준으로 봅니다. 이 문서에서는 카탈로그 자체를 다시 적지 않습니다.

문서 카탈로그 등재:

- [x] 00 Auth (Login / Password Reset Request / First Login Setup) 페이지 카탈로그 등재
- [x] 09 Account Profile 페이지 카탈로그 등재
- [x] 10 User Management (List / Invite / Detail / Permission Assignment) 페이지 카탈로그 등재
- [x] 11 Company Management (List / Scope Management / Operator Assignment) 페이지 카탈로그 등재
- [x] 카탈로그가 `page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `role_based_ia.md`, `README.md` 모두에 동일 골격으로 반영됨 (통합 후 5개 문서. 통합 전에는 `wireframe_data_specification.md` / `data_specification.md` 포함 7개)

인증 / 권한 흐름:

- [x] 공개 회원가입 없음. Super Admin 또는 재고 운영 관리자가 초대/생성
- [x] 로그인 ID는 이메일 기준
- [x] 로그인 화면은 중앙 카드형 패널로 구성. AURA 서비스명, `Login to system`, 이메일 입력, 비밀번호 입력, 비밀번호 보기 토글, DHL yellow Sign In 버튼, `Request password reset` 링크를 배치
- [x] 로그인 버튼 활성화 기준 — 이메일과 비밀번호가 모두 입력되기 전까지 disabled. 자동 로그인 / remember me는 MVP 제외
- [x] 로그인 실패 에러 — 어떤 값이 틀렸는지 구분하지 않는 공통 메시지(`이메일 또는 비밀번호가 올바르지 않습니다.`)
- [x] MVP 최초 로그인: 운영자가 임시 비밀번호 전달. 최초 로그인 강제 변경은 하지 않고, 사용자가 필요 시 09 Account Profile에서 변경
- [x] MVP 비밀번호 찾기: `Request password reset` 클릭 → 이메일 입력 모달 → 요청 접수 완료 모달. 실제 임시 비밀번호 발급 / 전달은 관리자 처리
- [x] MVP에서 초대 수락 후 별도 비밀번호 설정 페이지(`00-3 First Login Setup`)는 사용하지 않음 (Post-MVP)
- [x] Post-MVP: 이메일 기반 비밀번호 재설정 링크
- [x] 내 정보 / Account Profile 항목: 이름, 이메일, 역할, 접근 Scope, 비밀번호 변경, (Post-MVP) language/theme
- [x] 계정 초대/권한 부여: Super Admin + 재고 운영 관리자
- [x] 재고 운영 관리자: 본인 Scope 이하만 권한 부여 가능
- [x] Super Admin: 현장/운영 관리자 모두 권한 부여 가능
- [x] Super Admin의 운영 화면 직접 사용은 후순위, `View as Operator` 형태 검토

### 3.2 Heading / 현재 위치

- [x] 노란색 상단 영역의 Heading은 제거
- [x] breadcrumb는 데이터 Scope 표시와 선택용으로만 사용 (예: `DHL > Singapore > Warehouse 1 > Zone A`)
- [x] 화면 제목은 노란색 상단 영역 아래 본문 첫 영역에서 굵은 검은색 텍스트로 표시

### 3.3 메뉴 표기명

- [x] 최종 메뉴명 목록 확정 — `Dashboard / Inventory(SKU List, Zone Detail) / Validity Tracking / Operational Stats / Alerts(Alert List, Alert Settings) / AI Monitoring Console / Account Profile / User Management / Company Management` (bk_agent_working.md §4)
- [x] 좌측 메뉴명과 상단 화면 제목의 관계 확정 — 메뉴명은 사이드바 active로, 본문 첫 영역에 굵은 페이지 제목 표시
- [x] `Inventory > SKU List`, `Inventory > Zone Detail` 구조로 확정
- [x] `Expiry Tracking` 대신 `Validity Tracking`으로 최종 명칭 확정
- [x] 메뉴명은 `Alerts`로 통일하고, 하위 화면은 `Alert List`, `Alert Settings`로 구분
- [x] V1의 `AI / System Performance` + `System Logs` + `Hardware Telemetry` + `Motion / Detection Monitoring` + `Failure Review`는 v2의 단일 페이지 `AI Monitoring Console`(5 패널 통합)로 합침

### 3.4 SKU / Batch / Slot 데이터 구조

도메인 정의 (`docs/01_요구사항_명세.md` §1, `docs/03_기능_명세.md` F-001):

```
물리 계층:  Zone > Section > Slot          (Slot = 배치 관리 최소 물리 단위)
논리 계층:  SKU > Batch                    (Batch = 같은 SKU 내 유통기한이 다른 입고 단위)
교차:      1 Slot = 1 SKU + N Batches     (예: slot A-3 / SKU-001 / B001 06-01 x5, B002 07-15 x8)
```

핵심 규칙:

- SKU ID는 상품 식별자. 같은 상품명/규격이면 입고일이 달라도 같은 SKU ID
- Batch ID는 동일 SKU 내 유통기한이 다른 입고 묶음
- 유통기한은 SKU 단독 속성이 아니라 Batch에 귀속
- `[SKU ID + Batch ID]`가 결정되면 유통기한이 하나로 확정
- FEFO는 SKU ID로 출고 대상을 찾고, 해당 SKU의 Batch 목록 중 임박한 유통기한부터 출고
- Slot은 Section 내 개별 칸. 한 슬롯에 같은 SKU의 여러 Batch가 유통기한 순서로 적재됨. 한 Batch가 여러 슬롯에 분산될 수도 있음

UI / 데이터 결정:

- [x] SKU Detail에서 단일 `expiryDate`를 확정값처럼 표시하지 않음
- [x] SKU별 유통기한은 Lot/Batch 단위 목록 또는 Validity Tracking drill-down에서 확인
- [x] SKU Detail에 `nearestExpiry`, `D-30 수량`, `D-7 수량`, Batch별 유통기한 목록 표시
- [x] Validity Tracking row 단위 = `SKU + Batch + expiryDate`
- [x] FEFO 위반 데이터: `expectedLotId`, `pickedLotId`, `expectedExpiryDate`, `pickedExpiryDate`, `violationAt`, `violationType` (data_specification.md §8)

Slot 가시성 정정 (2026-05-04):

> Slot은 Section 관찰을 위한 OCR/재고 파악 최소 단위로 **백엔드 데이터 모델에만 존재하며 프론트 화면에는 직접 노출하지 않는다**. Batch는 백엔드 FEFO 계산용이지만 SKU Detail Validity Summary, Validity Tracking row, FEFO 위반 알림 등에 일부 노출된다. 화면 시각화의 최소 공간 단위는 Section 그대로 유지.

- [x] Slot은 백엔드/데이터 모델 전용으로 확정 — 프론트 화면 시각화 단위 변경 없음
- [x] 화면 시각화 최소 단위는 Section, Section 내부는 `Quantity visualization only` 유지
- [x] Batch는 화면 일부 노출 위치 확정 (SKU Detail Validity Summary, Validity Tracking row, FEFO 위반 알림)

SSAFY 연동 PDF 기반 정정 (2026-05-06):

- [x] 백엔드 데이터 모델에 `slotId` 필드 추가 — `scan_items` 테이블의 `item_id 또는 slot_id`로 통일 (외부 공유는 `item_id` 우선, 내부는 `slot_id` 가능). PDF Section 10-5
- [x] 한 Batch가 여러 슬롯에 분산된 경우 화면 표시 — Batch row 단일(`SKU + Batch + expiryDate`)로 두고 slotId 정보는 백엔드 응답 안에만 유지
- [x] Lot/Batch 번호 생성 — 분석 서버는 Batch 번호를 별도로 내려주지 않음. SSAFY가 SKU + expiry_date로 자동 생성. 입고 시점 입력 흐름은 F-014 MVP 입고 등록에서 결정 (§2.18)
- [x] OCR / 분석 서버가 SKU ID, Batch 번호, 유통기한 텍스트를 직접 내려주는지 — **분석 서버는 barcode + ocr_text + expiry_date raw만 반환**. SKU는 SSAFY가 `products` 마스터로 매핑. Batch 번호는 미반환

### 3.5 SKU List 페이지네이션

- [x] 한 페이지당 기본 row 수는 10개로 시작 (Post-MVP: page size selector 재검토)
- [x] `Showing {start} to {end} of {totalCount} results` 표시 방식 (page_layout_outline.md §1)
- [x] backend API 요청 파라미터 후보 정의 (`page`, `pageSize`, `totalCount`, `sortKey`, `searchQuery`, `statusFilter`)
- [x] MVP 보조 정렬 옵션: `capacityRate`, `skuId`, `currentQty`. `zone` / `productName`은 Post-MVP

### 3.6 List 필터링 / 정렬 / 검색 기준

- [x] SKU List 필터: MVP toolbar = `searchQuery` + `stockStatus` dropdown. Zone/Section은 TopBar Scope·Location 컬럼으로 확인. SKU List 내부 Zone 필터 / `section` / `category`는 MVP 제외
- [x] Validity List 필터: D-7, D-30, expired, zone, SKU. Section은 row 상세에서 확인
- [x] Alert List 필터: **type(4종 카테고리)**, **status**, **severity**, search (title/message). `priority` 컬럼은 ADR-019에서 제거되어 `severity` 단일 사용. location은 list에서 제거하고 detail modal로 이동 (2026-05-13 결정)
- [x] 정렬 기준: SKU List 기본 = `capacityRate asc` (out_of_stock → critical → warning → watch → normal). **Alert List 기본 = `created_at desc`**, 보조 sort_by 옵션 = `severity`, `status` (ADR-019 정합, 2026-05-13 결정)
- [x] Alert List Type 컬럼: 4종 상위 카테고리만 노출 (`Stock Shortage` / `Validity Risk` / `Device Issue` / `Abnormal Access`). raw backend `alert_type` enum 매핑 단일 진실 = `frontend/src/components/alerts/alertConstants.js` (`ALERT_TYPE_CATEGORY`). raw enum은 detail modal 안에서만 노출
- [x] Alert List 컬럼 5개: `Type` / `Description (title bold + message 1줄 line-clamp)` / `Status` / `Severity` / `Created (상대 시간)`. Location · Slot · Batch · 수량 등 target dict 전체는 detail modal로 이동 (2026-05-13 결정)
- [x] Alert List row interaction: row click → AlertDetailModal open. inline 액션 / dropdown / checkbox 없음 (§3.7 정합). status 전이는 modal footer 버튼으로만 수행
- [x] Alert List Cancelled row 표기: 취소선 + opacity 0.55 dim (Completed는 평범 표기)
- [x] Alert List Summary chip 카운트: `pending_count / in_process_count / critical_count` 모두 **site-wide** 기준 (filter/pagination과 무관). mock도 동일 정책으로 갱신 (`alertsMock.js`)
- [x] SKU List 컬럼 1차: `checkbox`, `SKU ID`, `Product Name`, `Qty`, `Capacity Rate`, `Location`, `Status`. `Last Updated`·row `Actions`는 Detail에서 확인
- [x] SKU List row interaction: 전체 row click 미사용 (오클릭 회피). `SKU ID` / `Product Name`만 상세 링크, checkbox는 선택 전용
- [x] SKU List 최근 변화 판단: 목록에서 `Last Updated` 제거. SKU Detail의 `Stock Trend` + `Recent Stock Events`로 확인
- [x] 검색 자동완성 범위: SKU ID, product name, display name, location. MVP는 일반 API 검색
- [x] Elastic Search: MVP 제외, Post-MVP 검색 품질 고도화 후보

### 3.7 선택박스 / Bulk Action

- [x] `02-3_refill_request_modal`은 Figma / Stitch 화면 캡처 단위로 유지. IA / 라우팅 독립 페이지 X. 02-1 또는 02-2에서 `Request Refill` 클릭 시 뜨는 modal state. 선택 SKU + 요청 수량 / 사유 / 요청자 / 시각 + 제출/취소 액션 포함
- [x] Inventory SKU List checkbox: multi-SKU Request Refill 용도. 서로 다른 zone/section의 SKU도 묶음 허용. `overstock` SKU는 disabled (별도 tooltip/문구 없음). 제출 성공은 toast 아닌 확인형 overlay/dialog
- [x] Validity List / Alert List checkbox 제거 — MVP에 bulk action 없음. row click으로 개별 상세 진입
- [x] 원칙: 선택박스는 bulk action과 연결될 때만 유지. 단순 상세보기는 row click / detail button 사용

### 3.8 Status 값 통일

- [x] SKU 재고 상태값 확정 — `normal`, `watch`, `warning`, `critical`, `out_of_stock`, `overstock` (MVP 6단계)
- [x] 화면 표시 문구 — Normal / Watch / Low capacity / Refill needed / Above standard. `Urgent refill` 제거 — `critical` + `out_of_stock` 모두 `Refill needed` + `priority=critical` + 색상으로 표현
- [x] Zone/Section 상태값 = 포함 SKU 중 최고 위험 상태 (`out_of_stock` > `critical` > `warning` > `watch` > `normal`). Overstock은 별도 축으로 카운트
- [x] Alert status (`pending / in_process / completed / cancelled`)와 Stock status는 별도 필드
- [x] Overstock 도입 (2026-05-06) — Pharma WMS 표준 ±5% (`capacityRate > 1.05`). MVP 처리 = 시각 + 액션 차단 (Orange 배지 + Refill disabled). 별도 Alert / 임계값 운영 UI는 Post-MVP
- [x] `watch` 재도입 (2026-05-07) — `0.7 <= capacityRate < 0.95`. 즉시 보충보다 관찰 / 추이 확인. Dashboard Stock Watchlist에는 미노출 (out_of_stock + critical + warning만)
- [x] Dashboard Stock Watchlist 유지, API는 `/dashboard/capacity` 통합 (`/dashboard/watchlist` 폐기). 카드 클릭 → 05 Alert List(stock_shortage 필터)
- [x] Alert List 보관 정책 — `Refill needed` 문구는 미처리 항목 표시이며, 처리 시 화면에서 사라지되 Alert List 이력에는 `completed`/`cancelled`로 보관
- [x] 색상 통일 — `normal` green, `watch` muted orange/yellow, `warning` orange, `critical/out_of_stock` red, `overstock` orange
- [x] 필터값 ↔ 화면 문구 매핑 표 (아래)

| 구분 | 내부값 | 화면 문구 | 의미 |
|---|---|---|---|
| 재고 상태 | `out_of_stock` | Refill needed | 현재 수량 0 |
| 재고 상태 | `critical` | Refill needed | 기준 대비 20% 미만 |
| 재고 상태 | `warning` | Low capacity | 기준 대비 20%~70% |
| 재고 상태 | `watch` | Watch | 70%~95% (관찰) |
| 재고 상태 | `normal` | Normal | 95%~105% |
| 재고 상태 | `overstock` | Above standard | 105% 초과. MVP는 Refill 비활성화 |
| Alert 처리 상태 | `pending`/`in_process`/`completed`/`cancelled` | Pending / In process / Completed / Cancelled | 알림 처리 흐름 |
| Alert 우선순위 | `low`/`medium`/`high`/`critical` | Low / Medium / High / Critical | 업무 처리 긴급도 |

### 3.9 Capacity / Standard Qty

- [x] `critical` 상태와 `Refill needed` 조치 문구의 관계 권장안 반영
  - 재고 `critical`은 기준 수량의 20% 미만이라는 수량 상태
  - Alert `priority=critical`은 업무 처리 긴급도
  - `Refill needed`는 사용자에게 보여주는 조치 문구
  - `out_of_stock`도 별도 `Urgent refill` 문구를 쓰지 않고 `Refill needed` + `priority=critical`로 표현
  - `warning`은 기준 수량의 20% 이상 70% 미만, `watch`는 70% 이상 95% 미만
  - 화면 기준 수량 라벨은 `Target Qty` 대신 `Standard Qty` 또는 `Capacity Standard` 우선

### 3.10 OCR / 분석 서버 — 확정 응답 schema (2026-05-06 SSAFY 연동 PDF 기준)

> 2026-05-06: 기업측이 공유한 "SSAFY 연동용 최종 정리 문서" PDF로 schema가 최종 확정. 기존 `slot_results[]` + `slot_depth[]` 가정은 폐기되고 `items[]` 단일 배열로 통합됨.

**기업측 확정 응답 (overview):**

```json
{
  "scan_id": 101,
  "mode": "overview",
  "section_id": "A-1",
  "frame_id": 0,
  "next_action": "SECTION_FINISH",
  "next_action_mm": 0,
  "reason": "section_completed",
  "target_item_id": null,
  "retry_target_ids": [],
  "detected_item_count": 36,
  "read_success_count": 34,
  "read_fail_count": 2,
  "items": [
    {
      "item_id": 1,
      "sku": "SKU-A",
      "barcode": "8801234567890",
      "expiry_date": "2026-08-30",
      "read_success": true,
      "read_method": "barcode",
      "quantity": 1
    },
    {
      "item_id": 2,
      "sku": null,
      "barcode": null,
      "expiry_date": null,
      "read_success": false,
      "read_method": null,
      "quantity": 1,
      "reason": "read_failed"
    }
  ]
}
```

**retry 응답:**

```json
{
  "scan_id": 101,
  "mode": "retry",
  "section_id": "A-1",
  "target_item_id": 2,
  "next_action": "MOVE_BACK",
  "next_action_mm": 30,
  "reason": "retry_completed_return_to_overview",
  "read_success": true,
  "item": {
    "item_id": 2,
    "sku": "SKU-B",
    "barcode": "8809876543210",
    "expiry_date": "2026-09-10",
    "read_success": true,
    "read_method": "ocr",
    "quantity": 1
  }
}
```

확정 결정:

- [x] 응답 schema = `items[]` 단일 배열로 통합 — `slot_results[]` + `slot_depth[]` 분리 가정 폐기
- [x] item 단위 필드 = `item_id`, `sku`, `barcode`, `expiry_date`, `read_success`, `read_method`, `quantity`, `reason`
- [x] `target_slot_id` → **`target_item_id`** 표기 통일 (외부 공유용. 분석 서버 내부 `slot_id`는 허용)
- [x] **SKU 매핑 책임 분리** — 분석 서버는 barcode + ocr_text + expiry_date raw만 반환 (sku는 null 가능). SSAFY 측 백엔드가 `products` 마스터 테이블로 매핑하여 SKU 확정. 매핑 우선순위: barcode → ocr_text → UNKNOWN
- [x] **수량 산출 방식** — item 단위 `quantity` (기본 1) 직접 반환. 기존 `slot_depth` 기반 부피 delta 계산은 폐기
- [x] **`read_success` + `sku_identified` 분리 관리** (confidence 임계값 80% pendingReview 큐 대체):
  - `read_success`: 분석 서버가 barcode/OCR 판독에 성공했는지 (이미지 → 텍스트/숫자 추출)
  - `sku_identified`: SSAFY가 products 마스터 매칭에 성공했는지
  - 4가지 조합:
    - `read_success=true & sku_identified=true` → 정상 SKU (재고 집계 대상)
    - `read_success=true & sku_identified=false` → **검토 대기 큐** (신규 상품 후보, F-014 입고 등록 / 관리자 보조 흐름과 연결)
    - `read_success=false & sku_identified=false` → UNKNOWN (retry 대상, 계속 실패 시 보류)
    - `read_success=false & sku_identified=true` → 불가능 조합
- [x] **`next_action` 9종 확정** — RETRY, MOVE_FRONT, MOVE_BACK, MOVE_LEFT, MOVE_RIGHT, MOVE_UP, MOVE_DOWN, NEXT_AREA, SECTION_FINISH
- [x] **`next_action_mm` 단위/좌표계** — `/move`는 상대 이동(direction + distance_mm), `/set-position`은 절대 좌표(HOME/SECTION/CUSTOM). `next_action_mm`은 `/move` 상대 이동 거리
- [x] **장비 제어 API 4개 (SSAFY 측 구현)** — `/move`, `/set-position`, `/get-position`, `/shot-image` (JPEG 바이너리 반환, JSON/base64 아님)
- [x] **분석 서버 호출 API 2개 (기업측 제공)** — `/analyze/overview`, `/analyze/retry` (SSAFY는 호출만, 직접 구현 X)
- [x] `target_item_id`와 프론트 Section/Slot 시각화 연결 — Slot은 화면에 노출하지 않음(§3.4). retry 대상 ID는 백엔드/Grafana 영역에서만 사용
- [x] crop image, requiresReview — 분석 서버 응답에 명시 없음. frontend에서 우선 사용 안 함 (§2.10 보류 항목)
- [x] slot_depth — 백엔드 내부 처리(Jetson → Cloud FastAPI 직접 전송 가능성). frontend 노출 없음

### 3.14 Alert 상세 정책 (확정분)

- [x] 상태 전환 규칙: `pending` → `in_process` → `completed`. 잘못 생성 / 처리 불필요 시 `cancelled`
- [x] `cancelled` 사용 기준: 오탐 / 중복 / 이미 다른 요청으로 처리 중 / 운영자 조치 불필요 판정

### 3.15 Refill / Request MVP 범위 (확정분)

- [x] `Request Refill` = MVP 현장 요청 큐/Field Request 후보. `Generate Restock Ticket` / Operational Stats `발주하기`는 Post-MVP placeholder
- [x] Post-MVP 발주 API 연동 시 요청 필드 후보: `orderRequestId`, `skuId`, `requestedQty`, `reason`, `requestedBy`, `requestedAt`, `approvalStatus`, `externalOrderId`, `apiStatus`

### 3.17.1 Pending 문서 자체 정합성 (2026-05-07 audit, 2026-05-13 cleanup 완료)

- [x] stockStatus enum 6단계: metric §5 ↔ data_req §1 ↔ pending §3.8 매핑 표 — 일치
- [x] Dashboard Stock Watchlist 카드: page_layout / data_req / page_feature / api_connection_plan — 일치 (`/dashboard/capacity` 통합)
- [x] SKU List 정렬 (`capacityRate` asc): pending §3.5·§3.6 ↔ page_layout 02-1 ↔ data_req §5 ↔ metric §7 — 일치
- [x] 분석 서버 응답 schema (`items[]`): data_req §7 ↔ pending §3.10 ↔ checklist §5.4 ↔ page_layout 04 — 일치
- [x] cosmetic 잔재 정리 (2026-05-13) — §2.4·§2.5·§2.6·§2.7·§2.8·§2.10·§2.17 100% [x] 섹션 §3으로 이동 및 축약. §2.1·§2.9·§2.14·§2.15·§2.18 mixed 섹션에서 [x] 항목 §3으로 분리.

### 3.20 AI Monitoring Console = Grafana 위임

- [x] **AI Monitoring Console (08)은 Grafana로 위임** — frontend가 직접 5 패널을 설계하지 않음. Camera Status / Scan Progress / Plotter Position / Performance & Telemetry / Detection·Motion Events / System Logs는 모두 Grafana 대시보드에서 노출
- [x] frontend 직접 구현 범위 축소 — 분석 서버 원본 응답(`scan_id`, `target_item_id`, `items[]`) 노출 패널, OCR 분포 히스토그램, Detection KPI 카드 등은 모두 Grafana
- [x] 영향 받는 다른 화면은 영향 없음 — 04 Validity Tracking row 상세는 Cloud FastAPI가 가공한 Batch 단위 결과만 노출 (기존 정책 유지)

진입 형태와 권한 게이트는 §2.20에서 추적.

### 3.16 v2 문서 동기화

- [x] 화면 표시 용어에서 `baseline` 검수 — 화면 노출 위치는 `Standard Qty`, `Capacity Standard`, `Below standard`, `Low capacity`, `Capacity`, `Refill needed`로 정리. 내부 계산은 `baselineQty` 유지 (`metric_definitions.md`)
- [x] 구버전 메뉴명 정리 — `Motion Analysis`, `AI / System Performance`, `System Logs`, `Hardware Telemetry`, `Motion / Detection Monitoring`, `Failure Review`는 v2에서 모두 `08 AI Monitoring Console`(5 패널)로 흡수. 운영자 행동 이벤트는 Alerts / Section Detail로 분리
- [x] 요구사항 체크리스트의 구버전 명칭 매핑 검토 — `page_data_requirements_checklist.md` §6에 `Comprehensive Stats → Operational Stats`, `KPI Stats → Operational Stats / AI Monitoring Console`, `Area Detail → Zone Detail` 매핑 정리됨
- [x] 화면 명세 정리 — `wireframe_data_specification.md`의 내용을 `page_layout_outline.md`로 통합 (2026-05-06)
- [x] 데이터 명세 정리 — `data_specification.md`의 내용을 `page_data_requirements.md`로 통합 (JSON 예시 + API 후보 + 백엔드 확인 항목 흡수, 2026-05-06)
- [x] `implementation_status.md` 삭제 — 코드 구현 진입 시점에 신규 문서 작성 (README 갱신본 §코드 구현 현황 추적 참고)
- [x] `role_based_ia.md`의 메뉴 트리 / IA를 v2 카탈로그(00–11)와 동기화 (Account Profile 추가, AI Monitoring Console 단일 페이지)

### 3.17 문서 상호보완성 — 해결분 (2026-05-03 audit)

명세 문서 (5개): `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md` (←wireframe_data_specification.md 흡수), `page_data_requirements.md` (←data_specification.md 흡수), `metric_definitions.md`
보조 문서: `README.md`, `pending_design_decisions.md`, `page_data_requirements_checklist.md`

- [x] `role_based_ia.md`가 V1식 메뉴 트리(`AI / System Performance` + `System Logs` 분리, Account Profile 부재)를 유지하던 문제 → v2 카탈로그(00–11) 기준 메뉴 트리로 갱신, 4 role 모두 Account Profile을 좌측 하단 진입점으로 명시
- [x] `implementation_status.md`의 페이지 목록이 V1식 명칭(`AI / System Performance`, `System Logs`, `Account / Permission`)이던 문제 → v2 페이지 번호(00–11) 기준으로 12개 행 재구성 (현재는 문서 자체가 삭제됨)
- [x] `pending_design_decisions.md` §2.1에 v2 페이지 번호 체계 코드 블록이 README와 중복 게재되던 문제 → README 단일 기준으로 references만 유지
- [x] §4 반영 표에 누락되어 있던 `page_feature_outline.md` / 통합 전 `data_specification.md` 위치를 모든 행에 추가, Auth/Account/User Mgmt/Company Mgmt 등 신규 카탈로그 등재 행 추가
- [x] **2026-05-06 문서 통합**: `wireframe_data_specification.md` → `page_layout_outline.md`, `data_specification.md` → `page_data_requirements.md`. `implementation_status.md` 삭제. v2 root 문서 14 → 11개

문서 역할 재확인 (README §문서 역할 표 기준):

- [x] `role_based_ia.md` ↔ canonical 권한/메뉴 트리 (다른 문서는 이 문서를 참조해야 하며 자체 정의 금지)
- [x] `metric_definitions.md` ↔ canonical Capacity / Standard Qty / 상태 / 알림 기준 (다른 문서는 reference만)
- [x] `page_feature_outline.md` ↔ 페이지 역할 / 기능 / drill-down (UI 블록 / 데이터 필드 깊이 X)
- [x] `page_layout_outline.md` ↔ 화면 영역 / UI 블록 + Stitch/Figma 작업 기준 화면 목적 + 화면 이동 파라미터 (이전 wireframe_data_specification.md 통합)
- [x] `page_data_requirements.md` ↔ 프론트 UI/UX 시선의 내부 카탈로그 + JSON 예시 + API 후보 (이전 data_specification.md 통합. 백엔드 전달용은 안정화 후 별도 분리 예정)
- [x] `page_data_requirements_checklist.md` ↔ 요구사항명세서 F-ID 흡수 위치 추적 (기능 명세 기반으로 어떻게 그려낼지 점검)
- [x] `pending_design_decisions.md` ↔ 미확정 항목 / TODO 추적 (catalog 자체 게재 X, 결정만)
- [x] v2 페이지 카탈로그를 README 단일 canonical로 정리 (2026-05-06 통합 후, 다른 문서는 reference만 둠)

### 3.18 F-014 입고 등록 — MVP 범위

> 2026-05-08 `docs/03_기능_명세.md` 최신 본문 반영. 플로터 카메라는 선반 정면만 촬영 가능하여 후면 입고를 자동 인식할 수 없으므로, MVP에서 입고 담당자가 직접 입력하는 방식으로 처리한다.

- [x] **MVP 범위: 버튼 위치만**. 실제 입고 입력 폼/필드/저장 흐름은 Post-MVP에서 결정
- [x] **MVP 진입 위치**: 02-1 SKU List 상단 액션 영역에 "신규 입고" 버튼 배치
- [x] **v2 카탈로그 12개 유지** — 별도 페이지(02-4 Inbound Registration) 추가는 Post-MVP 후보. MVP는 버튼만 배치
- [x] F-014 수동 보정도 MVP 범위로 유지 (02-2 SKU Detail 수동 보정 입력 + F-019 감사 이력)
- [x] 수동 입력 직후 즉시 플로터 재촬영은 하지 않음. 정합성 검증은 H-003 정기 순찰(Post-MVP)과 연결

참고: `docs/03_기능_명세.md`에는 F-014 직접 입력 취지가 남아 있으나, Track 1 프론트 레이아웃에서는 MVP에 실제 입력 폼을 확정하지 않습니다. 현재 결정은 **SKU List 상단 버튼 위치만 MVP에 반영**하고, 입력 필드/저장 방식/API 연동은 Post-MVP 또는 별도 백엔드 확인 요청으로 관리하는 것입니다.

### 3.19 재고 용어 / 상태 / 검색 기준 1차 정리 (2026-05-06)

- [x] 화면 기준 수량 라벨은 `Target Qty` 대신 `Standard Qty` 또는 `Capacity Standard`로 잡음. `Target Qty`는 목표 판매량/주문량처럼 오해될 수 있어 1차 화면에서는 사용하지 않음
- [x] `Capacity`는 물리적 적재율이 아니라 `baselineQty`/`Standard Qty` 대비 현재 재고 상태로 정의
- [x] 상태 임계값 1차 기준:
  - `watch`: `0.7 <= capacityRate < 0.95`
  - `warning`: `0.2 <= capacityRate < 0.7`
  - `critical`: `0 < capacityRate < 0.2`
  - `out_of_stock`: `currentQty = 0`
  - `normal`: `0.95 <= capacityRate <= 1.05`
  - `overstock`: `capacityRate > 1.05`
- [x] 재고 `critical`과 Alert `priority=critical`을 분리. 전자는 수량 상태, 후자는 업무 처리 긴급도
- [x] `Generate Restock Ticket` / Operational Stats의 `발주하기`는 Post-MVP 기능. MVP에서는 placeholder로 두고 실제 외부 발주 API는 호출하지 않음
- [x] SKU List 기본 필터에서 `section`은 제외. 기본 필터는 `stockStatus`, zone, category, 검색어 중심. Section은 Zone / Section drill-down과 위치 상세에서 사용
- [x] Elasticsearch는 MVP 제외, Post-MVP 검색 품질 고도화 후보. 요구사항명세서의 로그/키워드 검색 요구는 MVP에서 MongoDB 텍스트 인덱스 또는 일반 API 검색으로 시작
- [x] Validity Tracking row 기준은 `SKU + Batch/Lot + Expiry Date`
- [x] `read_method`는 목록 기본 컬럼이 아니라 row 상세/보조 정보. `UNKNOWN`은 SKU가 확정되지 않은 검토 대기/보류 항목으로 기본 운영 목록에 섞지 않음
- [x] 반영 문서: `metric_definitions.md`, `page_data_requirements.md`, `page_data_requirements_checklist.md`, `재고 관리 용어.md`

---

### 3.22 SKU Detail / Request Refill 정책 확정 (2026-05-09)

- [x] SKU Detail header는 Option B로 확정. `Status Badge`와 `Capacity Rate`를 가장 크게 강조하고, `Current Qty / Standard Qty`는 묶어서 표시한다.
- [x] `Location`은 동일 크기 KPI 카드가 아니라 hero header 안의 chip/metadata block으로 배치한다.
- [x] `Last Updated`는 DB 단일 `updatedAt`을 그대로 강조하지 않는다. API fetch/socket.io push 수신 시각 및 최근 scan/event 시각 기반 `Last Scan` indicator로 표시한다.
- [x] `Stock Trend`는 Chart.js line chart로 구현한다. MVP는 7일/30일 toggle만 제공하고, `Standard Qty` 기준선을 dotted threshold line으로 표시한다. MVP 구현은 annotation plugin보다 두 번째 dataset 방식 우선.
- [x] `Recent Stock Events`는 모든 로그 테이블이 아니라 최근 5~10건의 유의미한 inbound/outbound/manual correction/refill request row/list로 구성한다. 수량 변동 없는 정기 scan은 제외하고 Last Scan indicator로 처리한다.
- [x] SKU Detail 본문에는 Recent Stock Events 최근 5건만 기본 노출한다. 오래된 로그는 `View All Events` drawer/modal에서 기간 필터, event type 필터, pagination으로 조회한다.
- [x] 화면 전체 updated 시각과 SKU/Batch별 최신 이벤트 시각을 분리한다. 화면 전체 시각은 API/socket 수신 시각이고, SKU Detail의 Last Scan/Last Event는 해당 SKU 또는 Batch에 연결된 마지막 event/scan 시각이다.
- [x] 백엔드가 `skuLastEventAt`, `skuLastScanAt`, `batchUpdatedAt`, `batchLastEventAt`을 제공하면 우선 사용하되, MVP 필수 신규 필드로 확정하지는 않는다. 현재 문서상 `inventory.last_scanned_at`, `inventory.last_updated_at`, `inventory_events.created_at`, `scan_items.updated_at`은 확인되며, batch 개별 updated 시각은 명확하지 않아 API 비교 시 요청 여부를 판단한다.
- [x] Event row click 시 상세 modal/panel로 진입한다. 단, MVP에서는 정밀 motion 분석 검증 화면으로 키우지 않고 근거 사진 1장 + 간단한 motion label/description + before/after qty 요약만 제공한다. confidence / detected action 원시값 / 상세 motion log는 Post-MVP 또는 AI Monitoring/운영 로그 영역 후보로 둔다.
- [x] `Validity Summary`는 nearest expiry + 임박 Lot/Batch Top 3만 표시한다. `View All in Validity Tracking` 클릭 시 04 Validity Tracking으로 이동하며 `skuId` 필터를 자동 적용한다.
- [x] Validity Summary의 목적은 재고 판단 화면에서 만료 위험을 빠르게 경고하는 것이다. 전체 Lot/Batch 유통기한과 수량 분석은 04 Validity Tracking이 담당한다.
- [x] SKU Detail의 `Request Refill`은 02-3 공통 modal을 사용한다. `stockStatus === overstock`이면 disabled. disabled click feedback/toast는 Post-MVP 후보.
- [x] `02-3 Request Refill`은 스마트 제안 + 명시적 확인 방식으로 확정. `Suggested Request Qty = max(Standard Qty - Current Qty, 0)`를 기본값으로 제안하고 수정 가능하게 한다.
- [x] SKU List 다중 선택과 SKU Detail 단일 SKU 진입을 같은 modal이 처리한다.
- [x] Request Refill 제출 성공은 toast가 아니라 확인형 overlay/dialog로 표시하고 OK를 눌러 닫는다.

### 3.21 Validity Tracking 정책 확정 (2026-05-10)

- [x] 04 Validity Tracking row 기준은 `SKU + Batch/Lot + Expiry Date`.
- [x] 같은 SKU가 여러 Batch/Lot 또는 expiry date를 가지면 같은 SKU ID / Product Name이 여러 row에 반복될 수 있다. 이는 도메인 특성으로 허용한다.
- [x] 중복처럼 보이는 문제는 grouping이 아니라 셀 구성으로 완화한다. `Product Name + SKU ID`를 한 셀에 2줄로 묶고, `Batch/Lot`, `Expiry Date`, `D-day`를 row identity로 명확히 노출한다.
- [x] Dashboard에서 04로 진입하면 현재 TopBar scope의 전체 Batch/Lot을 보여주고 기본 정렬은 `expiryDate asc` / `daysRemaining asc`.
- [x] SKU Detail에서 04로 진입하면 `skuId` 필터를 자동 적용하고, 해당 SKU의 Batch/Lot만 `expiryDate asc`로 보여준다.
- [x] `status`는 백엔드 응답값을 우선 사용한다. `/expiry/batches` 응답의 `status`(`normal | warning | critical | expired`)를 신뢰하고, 응답 누락 시에만 D-30 warning / D-7 critical / D-0 expired fallback을 검토한다.
- [x] 컬럼 순서는 만료 리스크 판단 우선. 권장: `Expiry / D-day`, `Product`, `Batch/Lot`, `Qty`, `Location`, `Status`.
- [x] Validity row 상세는 MVP에서 view-only modal. 유통기한/Batch 수정 기능은 MVP에 포함하지 않고 Post-MVP 후보로 둔다.
- [x] OCR/snapshot/read method는 목록 컬럼이 아니라 상세 모달에서만 표시한다.
- [x] FEFO는 04와 03에서 역할을 분리한다. 04는 Batch 만료 위험과 FEFO 우선 출고 대상/위반 신호를 보여주고, 03 Section Detail은 위치/행동 이벤트/snapshot 기반으로 실제 원인을 확인하는 화면으로 둔다.

### 3.46 SSAFY §2-3 UNKNOWN 수량 표시 (2026-05-18 확정)

- [x] 후보 A(03-3 SKU 표 `UNKNOWN` row) / B(재촬영 권장 banner) / C(Dashboard `total_unknown_qty` 카드) 모두 비채택 → **인라인 마커 채택**
- [x] 채택안: 03-3 §6.5 Last Scan 패널 `Unidentified` 값 좌측 인라인 `▲ recheck needed` (`unknownQuantity>0`일 때만, 회색끼 작은 글씨, 우측정렬 컬럼 유지)
- [x] 근거: Last Scan 패널이 이미 `Unidentified` 노출 → 고객 SSAFY §2-3 "역산되게 표기만" 요구 충족. A=숫자 중복+비-SKU 행 오염 / B=고객 미요청 행동지침 over-interpret / C=다른 페이지(범위 밖)
- [x] 파생 표시만·동작 무변경·build✓ (2026-05-18). 재스캔 큐 약속 없음 (pending §2.45/ADR-029 미해결·Post-MVP)
- 반영 위치: checklist §6.3 / 용어표 line 32 / §6 갭표 / SectionDetailPage Last Scan 패널

## 4. 문서 반영 위치 (요약 표)

| 항목 | 반영된 기준 | 반영 위치 |
|---|---|---|
| 사용자별 접근 구조 (4-role) | 현장 재고 관리자, 재고 운영 관리자, AI/시스템 모니터링 담당자, 슈퍼 어드민으로 분리 | `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md`, `wireframe_data_specification.md` |
| v2 페이지 카탈로그 (00–11) | `00_auth`부터 `11_company_management`까지 전체 권한 화면 목록 반영 | `README.md`, `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md`, `implementation_status.md` |
| 00 Auth 페이지 카탈로그 등재 | Login / Password Reset Request / First Login Setup 정의, 관리자 재설정 요청 흐름 | `page_feature_outline.md` §4, `page_layout_outline.md` §4, `wireframe_data_specification.md` §5, `data_specification.md` §4 |
| 01 Dashboard | Today / 1W / 1M / Custom 기간, Updated 시각(frontend 수신 시각), Inbound / Outbound / Validity / Capacity KPI와 본문 3개 카드(Inbound/Outbound Top 5, Validity Top List, Stock Watchlist) 반영. `Recent Alerts` 별도 카드는 제외. `/dashboard/watchlist` 폐기, `/dashboard/capacity` 통합 | `page_feature_outline.md` §5, `page_layout_outline.md` §6, `page_data_requirements.md` §4, `api_connection_plan.md` §1.2, `metric_definitions.md` |
| 02 Inventory SKU (List / Detail / Refill Modal) | SKU 리스트, row 클릭 후 SKU 상세, trend chart, Validity Summary, 최근 이벤트, 보충 요청 모달 | `page_feature_outline.md` §6, `page_layout_outline.md` §6, `page_data_requirements.md` §4, `wireframe_data_specification.md` §7, `data_specification.md` §6 |
| 03 Zone 접근 구조 (Overview / Zone Detail / Section Detail) | All Zones overview, selected Zone detail (2D Layout), selected Section detail 3단계 분리 | `page_feature_outline.md` §7, `page_layout_outline.md` §7, `wireframe_data_specification.md` §8, `data_specification.md` §7 |
| Section 최소 단위 | Shelf / Bin / shelfCode 제거, Section이 최소 공간 단위 | `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md` |
| Section Detail 표시 기준 | 내부 위치 좌표가 아닌 `Quantity visualization only` 수량 시각화 | `page_layout_outline.md`, `wireframe_data_specification.md`, `page_data_requirements.md`, `data_specification.md` |
| 04 Validity Tracking | `SKU + Lot/Batch + expiryDate` 기준 row, FEFO Signal, 분석 서버 응답 (scan_id 등), OCR 후보 보류 처리 | `page_feature_outline.md` §8, `page_layout_outline.md` §8, `wireframe_data_specification.md` §9, `data_specification.md` §8 |
| 05 Alert List / 06 Alert Settings | Alert type 4종 (`stock_shortage`, `validity_risk`, `device_issue`, `abnormal_access`), status / priority 정의, Stock Thresholds + Alert Rules 두 영역 구조 | `page_feature_outline.md` §9–10, `page_layout_outline.md` §9–10, `wireframe_data_specification.md` §10–11, `data_specification.md` §9–10 |
| 07 Operational Stats | 재고 운영 관리자 전용 KPI / Trend / Shortage Top 3 / Field Requests / Decision Candidates / Report 화면 | `page_feature_outline.md` §11, `page_layout_outline.md` §11, `wireframe_data_specification.md` §12, `data_specification.md` §11 |
| 08 AI Monitoring Console (단일 페이지 5 패널) | V1의 AI/System Performance + Hardware Telemetry + Motion/Detection Monitoring + System Logs + Failure Review를 단일 페이지에 통합 | `page_feature_outline.md` §12, `page_layout_outline.md` §12, `wireframe_data_specification.md` §13, `data_specification.md` §12, `role_based_ia.md` §3 |
| 09 Account Profile 페이지 카탈로그 등재 | name / email / role / accessScope (읽기 전용) + 비밀번호 변경 + (Post-MVP) language/theme | `page_feature_outline.md` §13, `page_layout_outline.md` §13, `wireframe_data_specification.md` §14, `data_specification.md` §13 |
| 10 User Management 페이지 카탈로그 등재 | User List / Invite / User Detail / Permission Assignment 4 sub-page, 본인 Scope 이하 권한 부여 규칙 | `page_feature_outline.md` §14, `page_layout_outline.md` §14, `wireframe_data_specification.md` §15, `data_specification.md` §14, `role_based_ia.md` §3.권한부여규칙 |
| 11 Company Management 페이지 카탈로그 등재 | Company List / Scope Management (Region/Warehouse/Zone/Section) / Operator Assignment 3 sub-page (슈퍼 어드민 전용) | `page_feature_outline.md` §15, `page_layout_outline.md` §15, `wireframe_data_specification.md` §16, `data_specification.md` §15 |
| Capacity 개념 | 물리적 최대 적재량이 아니라 Standard Qty 대비 현재 재고 상태로 정의. UI에는 `Standard Qty / Capacity Standard / Below standard / Low capacity / Capacity / Refill needed` 사용, 내부에는 `baselineQty` | `metric_definitions.md` §1–7 |
| SKU + Lot/Batch + expiryDate 데이터 모델 | SKU 단일 만료일 표시 금지, Lot/Batch 단위 row, FEFO 정렬 기준, SKU Detail Validity Summary 요약 표시 | `page_feature_outline.md` §8, `page_data_requirements.md` §6, `data_specification.md` §8 |
| 메뉴 표기명 / 명칭 통일 | `Inventory > SKU List`, `Inventory > Zone Detail`, `Validity Tracking`(not Expiry), `Alerts > Alert List / Alert Settings`, `AI Monitoring Console` 단일 | `role_based_ia.md`, 모든 v2 root docs |
| 인증 / 비밀번호 재설정 MVP 흐름 | 공개 회원가입 없음, 이메일 ID, 관리자 재설정 요청 (이메일 링크는 Post-MVP), 임시 비밀번호 → 09 Account Profile 변경 | `page_feature_outline.md` §4, `page_layout_outline.md` §4, `bk_agent_working.md` §5 |
| 권한 부여 규칙 (Super Admin / Ops / Field) | Super Admin 전체, Ops 본인 Scope 이하, Field 권한 없음. 현장 재고 관리자는 창고 2개 이상 배정 금지 | `role_based_ia.md` §2.권한부여규칙, `page_feature_outline.md` §14 |
| List 페이지 공통 패턴 | 기본 pageSize 10, `Showing 1 to 10 of {totalCount} results` 표기, 본문 첫 영역에 굵은 페이지 제목 | `page_layout_outline.md` §1, `data_specification.md` |
| 화면 ↔ 데이터 분리 (재고 / AI 모니터링) | 운영 화면 데이터(skuId, currentQty, standardQty 등)와 장비 원시 상태 데이터(cameraId, fps, plotter 좌표 등)를 별도 영역으로 정리 | `metric_definitions.md` §8, `page_data_requirements.md` §15, `wireframe_data_specification.md` §18 |
| V1 / v2 문서 분리 | V1 폴더 5개 보존본(11장 와이어프레임 기준)과 v2 root 문서를 명확히 분리, 모든 V1 파일은 `*_v1.md`로 통일 | `bk_agent_working.md` §13, `frontend/docs/V1/` |

## Track2/Post-MVP note - 10 vs 11 responsibility boundary

- [x] 10 User Management is user-centric: account creation, role, active/inactive state, and zone access assignment.
- [x] 11 Company Management is scope/facility-centric: company/site, warehouse, zone, and section structure management.
- [x] 11 is not just a "company assignment" page. Operator assignment shown there should be a scope-centric overview/shortcut only; the MVP source of truth for permission editing remains 10 User Management.
- [ ] 11 active create/edit/delete requires backend Company/Scope CRUD APIs. Current layout may reserve Post-MVP controls only:
  - `Add Company/Site`
  - `Add Warehouse`
  - `Add Zone`
  - `Add Section`
  - `Upload/Edit Layout Image`
  - `Section Area Mapping`

## Track2 API request note - Alert section filter

Clarification:
- Section Detail inline area should show only a small related-alert preview, e.g. max 3 rows.
- Full paginated alert fetching should happen only after the user opens `View all alerts` / 05 Alert List with the section filter applied.
- Server-side pagination should fetch page 1, page 2, etc. only on user pagination, not prefetch all pages.
- Without backend section filter support, frontend must over-fetch by zone and client-side filter. This is inefficient and can be inaccurate because matching alerts may exist outside the fetched page.
- Track2 request target: support `section_id` query on `/alerts` or include normalized `target.section_id` / `location.section_id` filtering.

- [ ] **Alert List section filter** — Section Detail `Related Alerts > View all alerts` requires `GET /alerts?section_id=...` or a normalized location filter. Without backend support, frontend must over-fetch by zone and client-side filter, which is inefficient and can be inaccurate with pagination.
# Track1 note - Operational Stats MVP thin layout

- [x] Operational Stats MVP uses the existing hand-drawn wireframe direction, but only with analytics-backed panels.
- [x] Active `Export Report` / `Generate Report` is removed from MVP. Report export/generation is Post-MVP because `POST /reports` is not available.
- [x] Top data controls are limited to Period selector + simple Filter button.
- [x] Keep `Request List` and `Create Refill Request` as visible admin action entry buttons in MVP; actual request queue/submission APIs remain Post-MVP or enterprise integration.
- [x] `SKU Consumption` is historical consumption/velocity based on `/analytics/consumption`, not time-series prediction or AI demand forecasting in MVP.
- [x] MVP panels: KPI cards, Outbound Frequency Top 10, KPI Trend, SKU Consumption, Zone Activity, Recent Operational Events.
- [ ] Post-MVP/API-needed: Field Request list content, refill/order request flow, decision candidates, report generation, inbound top aggregation.

# Track1 note - User Management create account scope

- [x] Account creation, role assignment, and access-scope assignment belong to 10 User Management in MVP.
- [x] 11 Company Management remains facility/scope master data management, not the primary permission-assignment flow.
- [x] Create Account should be a full-size modal/right drawer opened from 10-1 User List, not just a tiny modal, because initial role/scope assignment is required for real testing.
- [x] 10-1 User List table should not show Email as a primary column; email belongs in the selected-user detail panel.
- [x] 10-1 User List table should also omit Last Login / Created At / Updated At / Access Scope; these belong in the selected-user detail panel.
- [x] User Detail should be a fixed right-side selected-user panel on desktop, not a modal opened for every row click.
- [x] User status in MVP means backend `is_active` only. It is not attendance, workday presence, or online/offline state.
- [x] Edit User / Edit Zone Access / Disable are separate focused modal/drawer/confirmation flows launched from the right detail panel.
- [x] Remove Reset Password from 10 User Management MVP. `PATCH /auth/password` is self password change, not admin reset.
- [x] Create Account success dialog shows returned `temporary_password` once and includes a Copy button.
- [x] Field Manager and Ops Manager scope assignment uses hierarchical Company > Warehouse > Zone picker with All options, not a zone-only picker.
- [x] Row kebab (`...`) actions are removed from desktop User Management MVP because the fixed right detail panel already owns Edit / Permission / Disable actions. Kebab is only a mobile/collapsed-panel fallback.
- [x] Password flow distinction:
  1. `PATCH /auth/password` = logged-in user's own password change; requires current password and belongs to Account/Profile.
  2. `Request password reset` on Login = unauthenticated reset request flow; use existing auth endpoint if confirmed, otherwise Track2 should confirm/add `POST /auth/password-reset-requests`.
  3. Admin reset/reissue temporary password is separate from self password change; do not fake it with `PATCH /auth/password`.
- [x] Password reset API feedback is tracked as `frontend/docs/architecture/api_feedback/agreements/backend_user_management_agreements.md §5` (통합 합의서로 이동, 2026-05-14).
- [x] User Management MVP does not show password reset requested time. If reset requests are shown later, show only a simple pending indicator/action.
- [x] User Management TopBar scope is company-level only, e.g. `DHL`. Do not show `DHL > Singapore > Warehouse 1 > Zone A` on this page because user administration is company/account scoped.
- [x] Scope picker is company-oriented in UI (`Company > Warehouse > Zone`), but current MVP has a fixed company/site context. Frontend expands warehouse/all selections into final `zone_ids[]` for backend `zone_permissions`.
- [x] Do not show inline `Add Zone` inside the detail panel; zone chips are read-only and zone changes happen through Edit Zone Access.
- [x] No hard Delete User in MVP. Use Disable/Enable through `is_active` so account history is preserved.
- [ ] Track2 check: current `PATCH /admin/users/{user_id}` supports only `email` and `is_active`; role/display name/employee ID edits require backend expansion if needed.
- [x] MVP API policy: load `GET /admin/users/{user_id}/permissions` only for the selected user detail panel, not for every table row.
- [ ] Track2 check: if Access Scope must later appear in every User List row, request `access_scope_label` or `zone_permissions_summary` in `GET /admin/users`; otherwise frontend should only load permissions for the selected user detail panel.
- [x] User Management sub-pages: 10-1 User List, 10-2 Create Account, 10-3 User Detail, 10-4 Edit Permissions.
- [ ] Generate/review `10-1 User List` with the `Create Account` modal open in Stitch so account creation can be visually validated before implementation.
- [ ] 11 Company Management can be brought back from Post-MVP only for company/site/warehouse/zone/section CRUD or scope master data APIs.

# Wireframe acceptance note - 02 Inventory SKU Detail / Request Refill

- [x] `02-2_sku_detail.png` can be accepted as the SKU Detail wireframe baseline. The layout includes the required header, summary metrics, stock trend, SKU information, validity summary, request refill action, and recent stock events.
- [x] `02-2_sku_detail.png` uses a line chart for Stock Trend, which matches the implementation direction. The visual may keep the current wireframe styling, but implementation should use the documented `Standard Qty` threshold line.
- [ ] Implementation copy normalization for 02-2: use `Back to SKU List`, `Standard Threshold (150)`, and `Standard: 150 units` / lowercase unit formatting, even if the saved wireframe image still contains uppercase labels.
- [ ] 02-2 wireframe may still contain `Target` wording, but actual implementation should normalize it to `Standard`. Use `Standard Qty`, `Standard Threshold`, and `Standard: 150 units`; do not introduce a separate `Target Qty` concept.
- [x] `02-3_refill_request_modal.png` can be accepted as the Request Refill modal baseline. It supports SKU List multi-select and SKU Detail single-SKU entry with editable suggested quantities, reason/note input, cancel, and submit actions.
- [ ] 02-3 implementation copy should also use the `Standard Qty` concept. The suggested request quantity is calculated as `max(Standard Qty - Current Qty, 0)`. Avoid `Target Qty` wording in the modal description, table, and helper text.
- [ ] 02-3 visual refinement: the modal overlay background in the Stitch output is too dim/blurred. Implementation should use a restrained inactive-page overlay, not a heavy gray wash. Recommended baseline: black overlay around 35-45% opacity, subtle blur at most 2-4px, with the underlying page still recognizable.
- [x] Request Refill submission success remains a confirmation dialog/overlay, not a toast-only result.

# Wireframe acceptance note - 02-1 SKU List

- [x] `02-1_sku_list.png` is accepted as the SKU-level aggregated inventory list baseline.
- [x] SKU List rows are SKU-level summaries, not Batch/Lot rows. Batch/Lot and expiry information belong to SKU Detail Validity Summary and 04 Validity Tracking.
- [x] Columns: checkbox, SKU ID, Product Name, Current Qty, Capacity Rate, Location, Status.
- [x] `Capacity Rate` remains visible because it is a stock sufficiency metric: `currentQty / Standard Qty`.
- [x] In SKU List, the Status pill is the primary severity indicator. The Capacity Rate bar is a secondary visual aid for percentage length only.
- [x] Capacity Rate bars should be quiet and low-saturation. Prefer neutral/gray bars or very muted fills so they do not compete with Status pill colors.
- [x] `Request Refill` is disabled until at least one refill-eligible SKU row is selected.
- [x] `02-3_refill_request_modal.png` is one shared modal state. It handles both SKU List multi-select and SKU Detail single-SKU entry by changing the row count, not by introducing a separate modal design.

# Wireframe acceptance note - 03 Zone / Section

- [x] `03-1_zone_overview.png` is accepted as the Zone Overview baseline for `All Zones` scope.
- [x] Zone Overview uses four zone status cards plus `Cross-Zone Attention List`.
- [x] Zone Overview wording should use `standard`, not `baseline`.
- [x] Zone Overview does not include Batch/Lot, expiry, OCR, FEFO, or section slot/coordinate visualization.
- [x] `03-3_section_detail.png` is accepted as the Section Detail baseline.
- [x] Section Detail uses a compact integrated section summary header instead of a separate 4-card KPI grid.
- [x] Section Detail header shows section identity, section status, scope metadata, `Current Qty`, `Standard Gap`, and Request Refill.
- [x] `Current Qty` in Section Detail is the sum of current quantities for SKUs in the section.
- [x] `Standard Gap` is the section-level shortage against summed standard quantity.
- [x] Section Detail keeps `Section SKUs`, `Recent Section Events`, `Section Information`, and `Related Alerts`.
- [x] `Recent Section Events` shows only recent rows on the page. `View all events` opens a filtered history drawer/modal or equivalent event-history surface.
- [x] `Related Alerts > View all alerts` routes to 05 Alert List with the section filter applied.
- [x] Section Detail does not use `Main SKU`; the SKU list itself is the source for which SKUs are in the section.
- [ ] Zone Detail 반응형 동작: 데스크톱에서는 선택된 Section 요약을 우측 고정 패널로 유지한다. 다만 좁은 화면/모바일에서 이 패널을 우측 drawer, bottom sheet, modal 중 무엇으로 접을지, 또는 Section grid 아래 inline 영역으로 내릴지는 미결정이다. 03-2 구현 구조와 반응형 polish에 영향을 주므로 구현 전에 결정 필요.
- [ ] Section Detail 실데이터 연결: 03-3 화면 자체는 진입 가능하지만 `Recent Section Events`와 `Related Alerts`는 관련 API/store 연결 전까지 placeholder/빈 상태로 남을 수 있다. 정적 최근 이벤트는 `GET /inventory/events?section_id=...` 연결로 먼저 표시 가능하고, Phase 6 socket fan-out은 이후 실시간 갱신을 담당한다. 구현 시 "페이지 미구현"이 아니라 "관련 이벤트/알림 피드 대기" 상태로 구분해서 처리한다.
- [ ] Track2 check: confirm backend supports section-filtered alerts and section-filtered inventory events without frontend over-fetching.

# Wireframe modal planning note

- [x] Main page wireframes are prioritized first; secondary modal screens can be refined after the large layouts are accepted.
- [ ] Next modal candidates: 04 validity detail modal, 05 alert detail modal, 07 purchase-order integration unavailable modal, 10 user detail/edit permission flows.
- [ ] Prefer modal only for focused short tasks or view-only detail. Use a drawer/right panel when the content needs scanning, comparison, or longer history.
- [ ] New Inbound emergency modal: 기존에는 F-014 신규 입고를 Post-MVP 버튼 위치만 유지로 두었지만, 비상 상황 대비 입력 모달은 MVP 범위에 포함한다. 독립 페이지는 만들지 않고 02-1 SKU List 상단 `New Inbound` 버튼에서 focused modal을 연다. 현재 백엔드 `POST /inventory/inbound`는 `{ sku_id, section_id, expiry_date, qty }`만 받으므로 모달도 SKU, Zone/Section, Expiry Date, Inbound Qty 중심의 짧은 입력으로 제한한다. supplier/memo/barcode/batch code/approval은 백엔드 schema 확장 전까지 넣지 않는다.
