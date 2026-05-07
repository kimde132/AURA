# Frontend 아키텍처 계획서 (계층 분리 + Mock-First)

> **버전 표기에 대해**: 본 문서는 현시점 진행 중인 두 번째 아키텍처 반복(내부적으로 "v2"라 부르는) 기준으로 작성되었습니다. 다만 폴더/파일 경로에는 버전 prefix를 사용하지 않고 그대로 `src/`, `docs/`를 사용합니다. 이전 프로토타입은 `src-v1/`로 동결되어 있고, 그 스냅샷은 `docs/V1/implementation_snapshot.md`에 남아 있습니다.
>
> **문서 목적**: 백엔드 API가 준비되기 전에 UI를 먼저 만들 수 있도록, **Mock 데이터로 동작하다가 API 한 줄 교체로 실서비스에 연결**되는 4계층 구조를 설계한다.
>
> **핵심 원칙**: UI 컴포넌트와 Store는 API의 존재 여부를 모른다. 오직 `api/*.js`만이 데이터 출처(Mock vs 실 API)를 알고 있다.

---

## 1. 확정된 기술 스택

[명세서](../../../docs/requirements_spec_v5_20260421.md)와 추가 회의 결과 반영.

| 분류 | 선택 | 근거 |
|---|---|---|
| 프론트엔드 언어 | **Vanilla JS (ESM)** | 명세서 §2 기술 스택 + 페이먼트 인앱 명세서 정합성 |
| CSS 프레임워크 | **Bootstrap 5** | 페이먼트 인앱 명세서 정합성 |
| 차트 라이브러리 (MVP) | **Chart.js 단일 채택** | 멘토 권장 + MVP 차트 요구사항 100% 커버 + 번들 70KB. 자세한 근거는 [chart_strategy.md](chart_strategy.md) §4 |
| 차트 라이브러리 (Post-MVP) | 미선정 (D3.js vs ECharts) | Heatmap, Zoomable Icicle 같은 비표준 시각화가 실제 필요해질 때 한 페이지에 한해 추가 |
| 빌드 도구 | Vite 6 | 기존 V1 인프라 유지 |
| HTTP | 순수 `fetch` 래퍼 (`core/http.js`) | 외부 의존 없음, 0kb 추가 |
| 실시간 통신 | Socket.io 클라이언트 | 명세서: MongoDB Change Stream → Socket.io Push |
| 상태관리 | 자체 Pub/Sub 팩토리 (`core/createStore.js`) | V1의 검증된 패턴 발전형. Vanilla JS 정합성 |
| 라우팅 | **v2 신설 해시 라우터 (V1 패턴 참고, 시그니처 재설계)** | 동적 import 기반 lazy load + RBAC 가드 (`requiresRoles`) + scope 가드 plug-in 자리(`requiresScope`). V1과 구조가 달라 그대로 이식 X — `core/router.js` v2용 신규 작성 |
| RBAC 가드 | `routes.js`에 `requiresRoles` 박고 router에서 검사. `requiresScope`는 plug-in 자리만(MVP 미검사 → Post-MVP 활성화) | 4 role 기반 IA(`role_based_ia.md`)를 Phase 1부터 살림. 라우터 엔진 안 건드리고 Post-MVP에서 scope 검사 핸들러만 채워 넣음 |
| 인증/scope mock | `authStore`에 `user.role`, `accessScope` mock 박고, URL 쿼리(`?role=ops_manager`)로 dev 시점 role 토글 | Phase 1에 백엔드 미완 상태에서 4 role 화면 노출 검증 가능. Phase 7 백엔드 합류 시 mock 한 줄만 교체 |
| i18n | 자체 사전 (V1 이식). **MVP는 영어만** 채움, 한국어는 추후 회의 결정 (모듈 자체는 유지) | 외부 의존 없음 + 보일러플레이트 비용 < 후행 마이그레이션 비용 |
| 테마 | **DHL 단일 테마**. Bootstrap 변수 오버라이드 안 함. default 등 변형은 Post-MVP 검토 | 일정 우선 |

### 1.1 차트 라이브러리 결정 근거 (Chart.js 채택, ECharts 미채택)

| 비교 항목 | Chart.js | ECharts |
|---|---|---|
| 번들 크기 | ~70KB | ~500KB+ (custom build로 ~150KB) |
| MVP 차트 요구사항 (KPI bar, line trend, top N, FPS 시계열) | ✅ 충분 | ✅ 충분 (오버킬) |
| Heatmap / Sunburst 등 비표준 차트 | ❌ 미지원 | ✅ |
| 멘토 권장 | ✅ "Chart.js만 써도 충분, 바닐라 JS와 궁합 좋음" | – |
| 학습 곡선 | 낮음 (1시간) | 중간~높음 |

MVP 차트 요구사항을 [chart_strategy.md §2](chart_strategy.md)에서 11 와이어프레임 기준 매핑한 결과, **모든 MVP 차트가 Chart.js 표준 9종으로 커버**된다. Heatmap이나 Zoomable Icicle 같은 비표준 시각화는 모두 Post-MVP 후보 영역.

**명세서(ECharts 명시) deviation 사유**: 명세서 표기는 가이드성 (멘토님도 강제 아님 명시). MVP 일정(이번 주 마감) + 실제 차트 요구사항 분석 결과 Chart.js로 충분하다는 객관적 판단. Post-MVP 단계에서 비표준 시각화가 실제 필요해지면 그 한 페이지에 한해 D3 또는 ECharts 추가 가능.

### 1.2 신호등 + Blinking 패턴 (멘토 핵심 아이디어 반영)

멘토님이 회의에서 추천한 **"계층 구조에서 숨은 위험을 노출하는 UX"** (상위 메뉴는 정상색이지만 하위에 critical이 있으면 빨간 점이 깜빡)는 D3.js 도입 없이 다음 패턴으로 구현한다:

- **데이터 계산**: `scopeStatusStore` (derived store) — `alertsStore` + `zoneStore` + `inventoryStore` 데이터를 합쳐 계층(고객사 > 지점 > 창고 > Zone > Section)별 상태(`status`, `hasNestedAlert`, `alertCount`)를 자동 계산
- **시각화**: Bootstrap badge + CSS `@keyframes blink` 애니메이션 (10줄 미만의 CSS, `prefers-reduced-motion` 대응 포함)
- **위치**: 사이드바의 ScopeSelector / 워크하우스 메뉴 옆

**이 패턴의 가치**: 멘토님이 칭찬할 "숨은 위험 찾기" UX를 D3.js 없이 구현하면서, **데이터 계산 로직은 정식 store 계층(`scopeStatusStore`)에 들어가므로**, Post-MVP에서 D3.js 트리 시각화로 업그레이드할 때 **store 코드를 그대로 재사용**할 수 있다. 즉 MVP에 데이터 인프라를 깔아두고 Post-MVP에 시각적 강화만 추가하는 구조.

상세 데이터 모델 / CSS / 사이드바 통합 코드 / 멘토 발표 멘트는 [chart_strategy.md §6~§9](chart_strategy.md) 참조.

### 1.3 명명 일관성 (validity 통일)

`expiry`와 `validity`가 혼재했었으나 **모든 계층에서 `validity`로 통일**한다 (와이어프레임 파일명 `07_validity_tracking.png` 기준). Phase 0 진입 시 일괄 적용:
- `components/validity/` (이미 적용됨)
- `mocks/validityMock.js`
- `api/validityApi.js`
- `store/validityStore.js`
- `constants/alertTypes.js` 의 `validity` (이미 적용됨)

단, **함수명에서 동작을 표현하는 영단어**(`fetchExpiringList`, `confirmOcr` 등)는 의미가 더 명확한 표현이므로 그대로 유지한다. 폴더/파일/타입 명명만 `validity`로 정리.

---

## 2. 4계층 의존성 다이어그램

```
┌─────────────────────────────────────────────────────────┐
│  [Layer 4] components/ — UI                              │
│  · DOM 렌더링, 사용자 입력 처리                          │
│  · store만 import. api/mocks 직접 참조 금지              │
└──────────────────────┬──────────────────────────────────┘
                       │ subscribe / dispatch
                       ▼
┌─────────────────────────────────────────────────────────┐
│  [Layer 3] store/ — 상태 관리                            │
│  · 도메인별 Store, 액션(action) 정의                     │
│  · api만 import. mocks 직접 참조 금지                    │
└──────────────────────┬──────────────────────────────────┘
                       │ await fetchXxx()
                       ▼
┌─────────────────────────────────────────────────────────┐
│  [Layer 2] api/ — 데이터 게이트웨이 ★유일한 교체 지점★  │
│  · 비동기 함수 (fetchXxx, createXxx ...)                 │
│  · 실 API 호출 코드는 주석으로 보존                      │
│  · 현재는 mocks/ 의 데이터를 Promise로 감싸 반환         │
└──────────────────────┬──────────────────────────────────┘
                       │ import (현재만)
                       ▼
┌─────────────────────────────────────────────────────────┐
│  [Layer 1] mocks/ — 가짜 데이터                          │
│  · 순수 JS 상수/팩토리 함수                              │
│  · API 응답 스키마와 동일한 형태                         │
└─────────────────────────────────────────────────────────┘
```

### 2.1 절대 규칙

| Layer | import 허용 | import 금지 |
|---|---|---|
| `components/` | `store/`, `core/`, `utils/` | `api/`, `mocks/` |
| `store/` | `api/`, `core/` | `mocks/`, `components/` |
| `api/` | `mocks/` (임시), `core/http` | `store/`, `components/` |
| `mocks/` | (없음) | 모든 상위 계층 |

### 2.2 API 교체 시점에 일어나는 일

```
Before (Mock):                    After (실 API):
─────────────────                ───────────────────
api/inventoryApi.js              api/inventoryApi.js
  └ return mockData              └ return await http.get('/api/v1/inventory')

components/InventoryList.js      components/InventoryList.js
  └ 변경 없음 ✅                 └ 변경 없음 ✅

store/inventoryStore.js          store/inventoryStore.js
  └ 변경 없음 ✅                 └ 변경 없음 ✅

mocks/inventoryMock.js           mocks/inventoryMock.js
  └ 보존 (테스트/오프라인 데모용) └ 보존 ✅
```

---

## 3. 페이지 ↔ 컴포넌트 ↔ 데이터 도메인 매핑

> 도메인 분할 기준은 **v2 페이지 카탈로그 00–11** ([README §v2 페이지 번호 체계](../README.md), [role_based_ia.md](../role_based_ia.md))를 따른다. V1의 11장 와이어프레임 매핑은 본 문서에서 더 이상 기준점이 아니며 [V1/](../V1/) 보존본에서만 참조한다.
>
> - **컴포넌트 폴더**는 페이지 단위로 1:1에 가깝게 분할 (단, 같은 도메인의 list/detail/section drill-down은 한 폴더에 묶음)
> - **Store/API/Mock**은 데이터 도메인 단위로 분할 (페이지 간 데이터 공유 시 중복 방지)

### 3.1 v2 페이지 카탈로그 ↔ 컴포넌트 폴더

| v2 # | 페이지 | 컴포넌트 폴더 | 페이지 컴포넌트 | 노출 role |
|---|---|---|---|---|
| 00-1 | Login | `auth/` | `LoginPage.js` | (인증 전) |
| 00-2 | Password Reset Request | `auth/` | `PasswordResetPage.js` | (인증 전) |
| 01 | Dashboard | `dashboard/` | `DashboardPage.js` | field_manager, ops_manager |
| 02-1 | SKU List | `inventory/` | `SkuListPage.js` | field_manager, ops_manager |
| 02-2 | SKU Detail | `inventory/` | `SkuDetailPage.js` | field_manager, ops_manager |
| 02-3 | Refill Request Modal | `inventory/` | `RefillRequestModal.js` | field_manager, ops_manager |
| 03-1 | Zone Overview | `zone/` | `ZoneOverviewPage.js` | field_manager, ops_manager |
| 03-2 | Zone Detail | `zone/` | `ZoneDetailPage.js` | field_manager, ops_manager |
| 03-3 | Section Detail | `zone/` | `SectionDetailPage.js` | field_manager, ops_manager |
| 04 | Validity Tracking | `validity/` | `ValidityListPage.js` | field_manager, ops_manager |
| 05 | Alert List | `alerts/` | `AlertListPage.js` | field_manager, ops_manager |
| 06 | Alert Settings | `alertSettings/` | `AlertSettingsPage.js` | field_manager, ops_manager |
| 07 | Operational Stats | `operationalStats/` | `OperationalStatsPage.js` | ops_manager |
| 08 | AI Monitoring Console (Grafana 진입점) | `aiMonitoring/` | `AiMonitoringEntry.js` | ai_monitor |
| 09 | Account Profile | `account/` | `AccountProfilePage.js` | 4 role 공통 (`*`) |
| 10-1 | User List | `users/` | `UserListPage.js` | ops_manager, super_admin |
| 10-2 | Invite User | `users/` | `InviteUserPage.js` | ops_manager, super_admin |
| 10-3 | User Detail | `users/` | `UserDetailPage.js` | ops_manager, super_admin |
| 10-4 | Permission Assignment | `users/` | `PermissionAssignmentPage.js` | ops_manager, super_admin |
| 11-1 | Company List | `companies/` | `CompanyListPage.js` | super_admin |
| 11-2 | Company Scope Management | `companies/` | `CompanyScopePage.js` | super_admin |
| 11-3 | Operator Assignment | `companies/` | `OperatorAssignmentPage.js` | super_admin |

> **08 AI Monitoring Console**은 2026-05-06 결정으로 [Grafana 대시보드 위임](../pending_design_decisions.md). `AiMonitoringEntry.js`는 외부 링크 / `<iframe>` / redirect 중 진입 형태만 책임지는 ~30줄 껍데기. 5 패널 컴포넌트 (ModelMetrics, HardwareTelemetry, ScanProgress, SystemLogs, FailureReview)는 **frontend에서 생성하지 않는다**.

### 3.2 데이터 도메인 ↔ Store/API/Mock

> 사용 페이지는 v2 페이지 번호 체계 기준. 주요 API 함수는 [api_connection_plan.md §1](api_connection_plan.md)의 매핑과 1:1 일치.

| 도메인 | 사용 페이지 | 주요 API 함수 (계획) | 실시간 push | 노출 role |
|---|---|---|---|---|
| **app** (cross-cutting) | 모든 페이지 | – (currentUser, accessScope, theme, lang) | – | – |
| **auth** | 00-1, 00-2 | `login`, `logout`, `getMe`, `requestPasswordReset` | – | (인증 전) |
| **dashboard** | 01 | `fetchSummary` (백엔드 7 endpoint를 Promise.all 합성, [api_connection_plan §1.2](api_connection_plan.md#L46-L80)) | – | field_manager, ops_manager |
| **inventory** | 02-1, 02-2, 02-3, 01(Capacity Alert 카드) | `fetchSkuList`, `fetchSkuDetail`, `fetchSkuTrend`, `fetchSkuHistory`, `requestRefill`, `fetchBatches` | qty 변동 | field_manager, ops_manager |
| **zone** | 03-1, 03-2, 03-3 | `fetchZoneList`, `fetchZoneDetail`, `fetchSectionDetail`, `fetchSectionEvents` | section qty / event | field_manager, ops_manager |
| **validity** | 04, 01(Validity 카드) | `fetchValidityList`, `fetchRiskItems`, `fetchFefoCompliance`, `fetchFefoViolations` | OCR 결과 | field_manager, ops_manager |
| **alerts** | 05, 01(recentAlerts) | `fetchAlertList`, `fetchAlertDetail`, `updateAlertStatus` | 신규 alert ✓ | field_manager, ops_manager |
| **alertSettings** | 06 | `fetchSettings`, `updateSetting`, `fetchCapacitySettings`, `updateCapacitySetting` | – | field_manager, ops_manager |
| **operationalStats** | 07 | `fetchConsumption`, `fetchOutboundFrequency`, `fetchZoneAccess`, `fetchStats`, `fetchEvents`, `fetchKpi`, `fetchFieldRequests`, `generateReport` | – | ops_manager |
| **aiMonitoring** | 08 (Grafana 진입점) | `fetchEntryUrl` 1개만 (외부 URL 빌더). 5 패널 데이터는 frontend에서 호출 X | – (Grafana) | ai_monitor |
| **account** | 09 | `fetchMe`, `updateMe`, `changePassword` | – | 4 role 공통 (`*`) |
| **users** | 10-1 ~ 10-4 | `fetchUserList`, `inviteUser`, `createUser`, `updateUser`, `fetchPermissions`, `assignPermissions`, `removePermission` | – | ops_manager, super_admin |
| **companies** | 11-1 ~ 11-3 | `fetchCompanyList`, `createCompany`, `updateScopes`, `assignOperator` | – | super_admin |
| **notification** | (cross-cutting Socket.io router) | – | 모든 push 라우팅 | – |
| **scopeStatus** (derived) | Sidebar Blinking 뱃지 | – (alerts/zone/inventory store에서 derive, [chart_strategy §6](chart_strategy.md)) | – | field_manager, ops_manager (운영자만 의미) |

> ⚠️ **이전 계획 대비 변경점 (2026-05-06)**:
> - `account` 단일 도메인을 `account / users / companies` **3개로 분리** ([role_based_ia.md §4](../role_based_ia.md) IA 분리 반영, [api_connection_plan.md §1.7](api_connection_plan.md) 정합)
> - `aiMonitoring`을 5 패널 통합에서 **Grafana 진입점 1개**로 축소 ([pending_design_decisions §3.20](../pending_design_decisions.md))
> - 모든 도메인에 **노출 role 컬럼 추가** — 라우트 가드(`requiresRoles`)와 1:1 매핑

---

## 4. 제안 폴더 구조

```
frontend/src/
├── main.js                       # 진입점 (DOMContentLoaded → appStore 초기화 → router.init)
├── index.css                     # Bootstrap import + 테마 변수
├── core/                         # 프레임워크 비종속 인프라
│   ├── router.js                 # ★v2 신설★ 해시 라우터 + RBAC 가드 (V1 패턴 참고, 시그니처 재설계)
│   ├── i18n.js                   # ★V1 이식★ ko/en 사전 (영어만 채움, MVP 한국어 deferred)
│   ├── http.js                   # ★신규★ fetch 래퍼 (baseURL / Authorization / 공통 envelope unwrap)
│   ├── socket.js                 # ★신규★ Socket.io 클라이언트 래퍼 (MVP는 stub)
│   ├── createStore.js            # ★신규★ Pub/Sub 스토어 팩토리
│   └── normalize.js              # ★신규★ snake_case → camelCase 정규화 ([api_connection_plan §3.1](api_connection_plan.md))
├── mocks/                        # ★신규 계층★ 백엔드 미완 동안 가짜 데이터 (api/*.js만 import)
│   ├── authMock.js               # 로그인 mock + 4 role 사용자 샘플
│   ├── dashboardMock.js
│   ├── inventoryMock.js
│   ├── zoneMock.js
│   ├── validityMock.js
│   ├── alertsMock.js
│   ├── alertSettingsMock.js
│   ├── operationalStatsMock.js
│   ├── accountMock.js
│   ├── userMock.js               # User Management mock (10-x)
│   └── companyMock.js            # Company Management mock (11-x)
├── api/                          # ★신규 계층★ 데이터 게이트웨이 (실 API 전환 시 단일 교체 지점)
│   ├── authApi.js
│   ├── dashboardApi.js
│   ├── inventoryApi.js
│   ├── zoneApi.js
│   ├── validityApi.js
│   ├── alertsApi.js
│   ├── alertSettingsApi.js
│   ├── operationalStatsApi.js
│   ├── accountApi.js
│   ├── userApi.js                # 10 User Management
│   └── companyApi.js             # 11 Company Management
│   # ※ aiMonitoringApi.js는 만들지 않음 (08은 Grafana 위임)
├── store/                        # 도메인별 분리
│   ├── appStore.js               # theme, lang (cross-cutting)
│   ├── authStore.js              # ★신규★ user / accessScope / token. URL 쿼리 ?role= 헬퍼 포함
│   ├── dashboardStore.js
│   ├── inventoryStore.js
│   ├── zoneStore.js
│   ├── validityStore.js
│   ├── alertsStore.js
│   ├── alertSettingsStore.js
│   ├── operationalStatsStore.js
│   ├── accountStore.js
│   ├── userStore.js              # 10 User Management
│   ├── companyStore.js           # 11 Company Management
│   ├── notificationStore.js      # 실시간 알림 (Socket.io 구독, 다른 store에 fan-out)
│   └── scopeStatusStore.js       # ★derived★ alerts/zone/inventory 합산 (Blinking 뱃지용)
├── components/
│   ├── common/
│   │   ├── Layout.js             # 공통 셸 (Sidebar + TopBar + view-root)
│   │   ├── Sidebar.js            # role별 메뉴 트리 (role_based_ia §3 기준)
│   │   ├── TopBar.js
│   │   ├── ScopeSelector.js      # customer / region / warehouse / zone
│   │   ├── NotificationBell.js
│   │   ├── DataTable.js
│   │   ├── EmptyState.js
│   │   ├── LoadingSpinner.js
│   │   ├── Modal.js              # Bootstrap Modal 래퍼
│   │   ├── ChartCanvas.js        # Chart.js 인스턴스 lifecycle 래퍼
│   │   ├── ForbiddenPage.js      # ★신규★ 403 화면 (RBAC 가드 reject 시)
│   │   └── NotFoundPage.js       # ★신규★ 404 화면
│   ├── auth/                     # 00 Auth
│   │   ├── LoginPage.js
│   │   └── PasswordResetPage.js
│   ├── dashboard/                # 01 Dashboard
│   │   ├── DashboardPage.js
│   │   ├── KpiCardInbound.js
│   │   ├── KpiCardOutbound.js
│   │   ├── KpiCardValidity.js
│   │   ├── KpiCardCapacity.js
│   │   └── CapacityAlertCard.js  # (Stock Watchlist 대체, metric_definitions §6)
│   ├── inventory/                # 02 Inventory - SKU
│   │   ├── SkuListPage.js
│   │   ├── InventoryFilterBar.js
│   │   ├── SkuRow.js
│   │   ├── SkuDetailPage.js
│   │   ├── SkuTrendChart.js
│   │   └── RefillRequestModal.js
│   ├── zone/                     # 03 Inventory - Zone / Section
│   │   ├── ZoneOverviewPage.js
│   │   ├── ZoneDetailPage.js
│   │   ├── ZoneLayout2D.js
│   │   ├── SectionCard.js
│   │   └── SectionDetailPage.js
│   ├── validity/                 # 04 Validity Tracking
│   │   ├── ValidityListPage.js
│   │   ├── ValidityRow.js
│   │   └── ManualValidityEditForm.js
│   ├── alerts/                   # 05 Alert List
│   │   ├── AlertListPage.js
│   │   ├── AlertRow.js
│   │   └── AlertDetailModal.js
│   ├── alertSettings/            # 06 Alert Settings
│   │   ├── AlertSettingsPage.js
│   │   ├── StockThresholdForm.js     # (Standard Qty 기준)
│   │   ├── ValidityThresholdForm.js
│   │   ├── DeviceThresholdForm.js
│   │   └── AbnormalThresholdForm.js
│   ├── operationalStats/         # 07 Operational Stats
│   │   ├── OperationalStatsPage.js
│   │   ├── TopSkuList.js         # in/out/shortage/validity 4종 재사용
│   │   ├── DepletionChart.js
│   │   ├── FieldRequestList.js
│   │   ├── DecisionCandidateList.js
│   │   └── ReportGenerator.js
│   ├── aiMonitoring/             # 08 AI Monitoring Console — Grafana 진입점만
│   │   └── AiMonitoringEntry.js  # 외부 링크 / iframe / redirect 중 1택. 본격 패널은 미생성
│   ├── account/                  # 09 Account Profile (4 role 공통)
│   │   └── AccountProfilePage.js
│   ├── users/                    # 10 User Management (ops + super)
│   │   ├── UserListPage.js
│   │   ├── InviteUserPage.js
│   │   ├── UserDetailPage.js
│   │   └── PermissionAssignmentPage.js
│   └── companies/                # 11 Company Management (super 전용)
│       ├── CompanyListPage.js
│       ├── CompanyScopePage.js
│       └── OperatorAssignmentPage.js
├── utils/
│   ├── format.js                 # 날짜/숫자/통화 포맷터
│   ├── validators.js
│   ├── classNames.js             # Bootstrap 클래스 조합 헬퍼
│   └── stockStatus.js            # ★신규★ deriveStockStatus(currentQty, baselineQty) — metric_definitions §5
└── constants/
    ├── routes.js                 # ★Phase 1 핵심★ v2 페이지 → 컴포넌트 매핑 + RBAC. §5.7 참조
    ├── roles.js                  # 4 role 코드: field_manager / ops_manager / super_admin / ai_monitor
    ├── alertTypes.js             # stock_shortage / validity_risk / device_issue / abnormal_access
    ├── alertStatusEnums.js       # pending / in_process / completed / cancelled
    └── stockStatusEnums.js       # 6단계: out_of_stock / critical / warning / watch / normal / overstock
```

---

## 5. 핵심 인프라 코드 스케치

### 5.1 `core/http.js` — fetch 래퍼

```js
// API 한 곳에서만 baseURL, 헤더, 에러 처리를 관리한다.
// 실 API 전환 시 import.meta.env.VITE_API_BASE_URL 만 채우면 동작한다.
const BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function request(path, { method = 'GET', body, headers = {} } = {}) {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(localStorage.getItem('auth_token')
        ? { Authorization: `Bearer ${localStorage.getItem('auth_token')}` }
        : {}),
      ...headers,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new HttpError(res.status, await res.text());
  return res.json();
}

export const http = {
  get: (p) => request(p),
  post: (p, b) => request(p, { method: 'POST', body: b }),
  put: (p, b) => request(p, { method: 'PUT', body: b }),
  del: (p) => request(p, { method: 'DELETE' }),
};

class HttpError extends Error {
  constructor(status, msg) { super(msg); this.status = status; }
}
```

### 5.2 `core/createStore.js` — Pub/Sub 팩토리

```js
// V1의 단일 Store를 도메인별로 인스턴스화 가능하도록 팩토리화.
export function createStore(initialState) {
  let state = initialState;
  const listeners = new Set();
  return {
    getState: () => state,
    setState: (patch) => {
      state = { ...state, ...patch };
      listeners.forEach((l) => l(state));
    },
    subscribe: (l) => { listeners.add(l); return () => listeners.delete(l); },
  };
}
```

### 5.3 `core/socket.js` — 실시간 push (스텁)

```js
// 현재는 stub. 실제 Socket.io 연결 시 주석 해제만 하면 된다.
export const socket = {
  on: (_event, _handler) => {/* TODO: io().on(event, handler) */},
  off: (_event, _handler) => {},
  emit: (_event, _payload) => {},
};
```

### 5.4 `components/common/ChartCanvas.js` — Chart.js lifecycle 래퍼

```js
// Chart.js 인스턴스의 생성/업데이트/destroy를 컴포넌트 lifecycle에 묶는다.
// 페이지 이탈 시 destroy() 하지 않으면 메모리 누수가 발생한다.
import { Chart, registerables } from 'chart.js';
Chart.register(...registerables);

export function mountChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return null;
  const instance = new Chart(canvas, config);
  return {
    update: (newData) => {
      instance.data = newData;
      instance.update();
    },
    setOptions: (newConfig) => {
      Object.assign(instance.config, newConfig);
      instance.update();
    },
    destroy: () => instance.destroy(),
  };
}
```

> Chart.js는 ECharts와 달리 자체적으로 ResizeObserver를 부착하므로 `window.resize` 핸들러를 따로 달 필요가 없다.

### 5.5 `core/router.js` — 해시 라우터 + RBAC 가드

```js
// V1 router의 hashchange 패턴은 차용하되, routes 정의 / 가드 / 마운트 시그니처는 v2용 신설.
// - 동적 import로 라우트별 코드 분할 (정적 import 금지: 16+ 라우트의 초기 번들 비대 방지)
// - requiresRoles로 RBAC, requiresScope는 plug-in 자리 (MVP 미검사 → Post-MVP 활성화)

import { routes } from '../constants/routes.js';
import { authStore } from '../store/authStore.js';

const ROOT_ID = 'view-root';
let currentDestroy = null;          // 직전 페이지의 unmount 핸들러

function parseHash() {
  const raw = window.location.hash.replace(/^#\/?/, '') || 'login';
  const [pathRaw, queryString] = raw.split('?');
  const path = '/' + pathRaw.replace(/^\/+/, '');
  const params = Object.fromEntries(new URLSearchParams(queryString));
  return { path, params };
}

function canAccess(route, user) {
  if (route.requiresAuth === false) return { ok: true };
  if (!user) return { ok: false, redirect: '/login' };

  const allowed = route.requiresRoles ?? [];
  if (!allowed.includes('*') && !allowed.includes(user.role)) {
    return { ok: false, redirect: '/403' };
  }

  // requiresScope: MVP는 검사 안 함. 자리만 둠.
  // Post-MVP에서 핸들러를 채우면 라우터 엔진은 그대로 두고 검사 로직만 추가됨.
  // if (route.requiresScope && !checkScope(route.requiresScope, user.accessScope)) {
  //   return { ok: false, redirect: '/403' };
  // }

  return { ok: true };
}

async function handleRoute() {
  const { path, params } = parseHash();
  const route = routes[path] ?? routes['/404'];
  const user = authStore.getState().user;

  const access = canAccess(route, user);
  if (!access.ok) {
    window.location.hash = '#' + access.redirect;
    return;
  }

  // 직전 페이지 unmount
  currentDestroy?.();
  currentDestroy = null;

  // 동적 import로 페이지 컴포넌트 lazy load
  const mod = await route.component();
  const root = document.getElementById(ROOT_ID);
  const result = mod.default({ params, user });   // { html, mount?, destroy? }
  root.innerHTML = result.html;
  result.mount?.();
  currentDestroy = result.destroy ?? null;
}

export const router = {
  init() {
    window.addEventListener('hashchange', handleRoute);
    window.addEventListener('popstate', handleRoute);
    handleRoute();
  },
  navigate(path) { window.location.hash = '#' + path; },
};
```

> **마운트 시그니처 통일**: 모든 페이지 컴포넌트는 `default({ params, user })` 형태로 export하고, `{ html, mount?, destroy? }`를 반환한다. `mount`에서 store 구독 / DOM 이벤트 바인딩, `destroy`에서 unsubscribe / Chart.js destroy. V1의 `render` 함수 + `init` 부속 함수 혼합 패턴을 단일 시그니처로 정리.

### 5.6 `main.js` — 진입점 부팅 흐름

```js
import 'bootstrap/dist/css/bootstrap.min.css';
import './index.css';

import { router } from './core/router.js';
import { authStore } from './store/authStore.js';

function boot() {
  // 1. URL 쿼리에서 dev 시점 role 토글 (?role=ops_manager 등). MVP에서만 활성.
  authStore.hydrateFromUrl();

  // 2. localStorage에서 토큰 복구 (Phase 7 실 API 전환 시 활용)
  authStore.hydrateFromStorage();

  // 3. 라우터 시작
  router.init();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
```

### 5.7 `constants/routes.js` — v2 페이지 ↔ 컴포넌트 매핑

```js
// v2 페이지 카탈로그 16+개를 라우트 1:1로. role_based_ia.md §3·§4와 동기화.
// requiresScope는 Post-MVP plug-in 자리로 null 유지.

import { ROLE } from './roles.js';

export const routes = {
  // 00 Auth — 인증 전 접근 가능
  '/login':                      { component: () => import('../components/auth/LoginPage.js'),
                                   requiresAuth: false, requiresRoles: null,                          requiresScope: null, layout: 'blank' },
  '/password-reset':             { component: () => import('../components/auth/PasswordResetPage.js'),
                                   requiresAuth: false, requiresRoles: null,                          requiresScope: null, layout: 'blank' },

  // 01 Dashboard
  '/dashboard':                  { component: () => import('../components/dashboard/DashboardPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },

  // 02 Inventory - SKU
  '/inventory/skus':             { component: () => import('../components/inventory/SkuListPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },
  '/inventory/skus/:skuId':      { component: () => import('../components/inventory/SkuDetailPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },

  // 03 Zone / Section
  '/zone':                       { component: () => import('../components/zone/ZoneOverviewPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },
  '/zone/:zoneId':               { component: () => import('../components/zone/ZoneDetailPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },
  '/zone/:zoneId/sections/:sectionId': { component: () => import('../components/zone/SectionDetailPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },

  // 04 Validity / 05 Alerts / 06 Alert Settings
  '/validity':                   { component: () => import('../components/validity/ValidityListPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },
  '/alerts':                     { component: () => import('../components/alerts/AlertListPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },
  '/alerts/settings':            { component: () => import('../components/alertSettings/AlertSettingsPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER], requiresScope: null, layout: 'app' },

  // 07 Operational Stats — ops_manager 전용
  '/operational-stats':          { component: () => import('../components/operationalStats/OperationalStatsPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.OPS_MANAGER],             requiresScope: null, layout: 'app' },

  // 08 AI Monitoring Console — Grafana 진입점 (ai_monitor만)
  '/ai-console':                 { component: () => import('../components/aiMonitoring/AiMonitoringEntry.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.AI_MONITOR],              requiresScope: null, layout: 'app' },

  // 09 Account Profile — 4 role 공통
  '/account':                    { component: () => import('../components/account/AccountProfilePage.js'),
                                   requiresAuth: true,  requiresRoles: ['*'],                          requiresScope: null, layout: 'app' },

  // 10 User Management — ops_manager + super_admin
  '/users':                      { component: () => import('../components/users/UserListPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.OPS_MANAGER, ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app' },
  '/users/invite':               { component: () => import('../components/users/InviteUserPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.OPS_MANAGER, ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app' },
  '/users/:userId':              { component: () => import('../components/users/UserDetailPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.OPS_MANAGER, ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app' },
  '/users/:userId/permissions':  { component: () => import('../components/users/PermissionAssignmentPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.OPS_MANAGER, ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app' },

  // 11 Company Management — super_admin 전용
  '/companies':                  { component: () => import('../components/companies/CompanyListPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.SUPER_ADMIN],             requiresScope: null, layout: 'app' },
  '/companies/:companyId/scopes': { component: () => import('../components/companies/CompanyScopePage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.SUPER_ADMIN],             requiresScope: null, layout: 'app' },
  '/companies/:companyId/operators': { component: () => import('../components/companies/OperatorAssignmentPage.js'),
                                   requiresAuth: true,  requiresRoles: [ROLE.SUPER_ADMIN],             requiresScope: null, layout: 'app' },

  // 시스템
  '/403':                        { component: () => import('../components/common/ForbiddenPage.js'),
                                   requiresAuth: false, requiresRoles: null,                          requiresScope: null, layout: 'blank' },
  '/404':                        { component: () => import('../components/common/NotFoundPage.js'),
                                   requiresAuth: false, requiresRoles: null,                          requiresScope: null, layout: 'blank' },
};
```

```js
// constants/roles.js — 4 role 코드 (백엔드 06_api_spec.md 영문 코드 일치)
export const ROLE = Object.freeze({
  FIELD_MANAGER: 'field_manager',
  OPS_MANAGER:   'ops_manager',
  SUPER_ADMIN:   'super_admin',
  AI_MONITOR:    'ai_monitor',
});
```

> **`/users/:userId` 같은 path 파라미터**: `parseHash`를 정규식 매칭으로 확장하거나, 단순화를 위해 MVP는 hash를 `#/users/detail?userId=xxx` 형태로 두고 routes.js에는 정적 키만 두는 방안이 가벼움. 첫 도메인(02 SKU Detail) 작업 시점에 결정.

### 5.8 `store/authStore.js` — Phase 1 mock + URL 쿼리 role 토글

```js
import { createStore } from '../core/createStore.js';
import { ROLE } from '../constants/roles.js';

const VALID_ROLES = Object.values(ROLE);

const inner = createStore({
  user: null,                        // { id, name, email, role }
  accessScope: null,                 // { customerId, regionId, warehouseIds, zoneIds }
  token: null,
});

// URL 쿼리(?role=ops_manager)로 dev 시점 role 토글. MVP 한정.
function hydrateFromUrl() {
  const params = new URLSearchParams(window.location.search);
  const role = params.get('role');
  if (!role || !VALID_ROLES.includes(role)) return;

  inner.setState({
    user:        { id: 'mock-1', name: `Mock ${role}`, email: `${role}@mock.aura`, role },
    accessScope: MOCK_SCOPE_BY_ROLE[role],
    token:       'mock-token',
  });
}

function hydrateFromStorage() {
  // Phase 7 실 API 전환 시 localStorage에서 token 복구
  // MVP에서는 빈 stub
}

const MOCK_SCOPE_BY_ROLE = {
  [ROLE.FIELD_MANAGER]: { customerId: 'C-1', regionId: 'R-1', warehouseIds: ['W-1'],         zoneIds: ['Z-1', 'Z-2'] },
  [ROLE.OPS_MANAGER]:   { customerId: 'C-1', regionId: 'R-1', warehouseIds: ['W-1', 'W-2'],  zoneIds: null /* all */ },
  [ROLE.SUPER_ADMIN]:   { customerId: null,  regionId: null,  warehouseIds: null,            zoneIds: null },
  [ROLE.AI_MONITOR]:    { customerId: 'C-1', regionId: null,  warehouseIds: null,            zoneIds: null },
};

export const authStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  hydrateFromUrl,
  hydrateFromStorage,
  // 액션은 Phase 7에서 채움 (login, logout, refresh)
};
```

> **사용**: dev 서버에서 `http://localhost:3000/?role=field_manager#/dashboard`로 열면 field_manager 시점 화면. `?role=ops_manager`로 바꾸면 같은 path가 ops_manager 화면으로. 4 role을 한 dev 서버에서 모두 검증 가능.

---

## 6. Inventory 보일러플레이트 (4파일 미리보기)

### 6.1 `src/mocks/inventoryMock.js`

```js
/**
 * Inventory Mock 데이터
 * ─────────────────────────────────────────────────────────────
 * · 역할: 백엔드 API가 없는 동안 화면 개발에 사용하는 가짜 데이터.
 * · 형태: 실 API 응답과 동일한 스키마로 작성한다.
 *         - 필드명 출처: page_data_requirements.md §5 (02-1 SKU List)
 *         - 상태 enum 출처: metric_definitions.md §5 (6단계 MVP)
 *         - Capacity 용어 출처: metric_definitions.md §3 (Standard Qty / baselineQty)
 * · 주의: 이 파일은 api/inventoryApi.js에서만 import.
 *         components/, store/는 절대 직접 참조 금지.
 *
 * stockStatus 6단계 (metric_definitions.md §5):
 *   out_of_stock  currentQty = 0
 *   critical      0 < capacityRate < 0.2
 *   warning       0.2 <= capacityRate < 0.7
 *   watch         0.7 <= capacityRate < 0.95
 *   normal        0.95 <= capacityRate <= 1.05
 *   overstock     capacityRate > 1.05
 *
 * 필드 의미:
 *   currentQty       현재 재고 수량
 *   baselineQty      SKU별 기준 수량 (내부 계산 필드명, UI 표시 X)
 *   standardQty      baselineQty의 화면/API 표시 별칭 (UI 라벨: Standard Qty)
 *   safetyStockQty   안전 재고 수량 (Stock Threshold 보조)
 *   capacityRate     currentQty / baselineQty
 *   shortageQty      max(baselineQty - currentQty, 0)
 *
 * 표시명은 displayName 단일 사용 (영어 long name `name` 필드는 두지 않음).
 */
export const mockInventoryList = [
  {
    skuId: 'SKU-1001',
    displayName: 'Amoxicillin 250mg',
    currentQty: 480,
    standardQty: 500,
    baselineQty: 500,
    safetyStockQty: 50,
    capacityRate: 0.96,
    shortageQty: 20,
    stockStatus: 'normal',
    location: { zoneId: 'Z-1', zoneName: 'Zone A', sectionId: 'A-01', sectionName: 'Sec-1', locationLabel: 'A Zone / Sec-1' },
    lastUpdatedAt: '2026-05-03T10:45:00+09:00',
    relatedAlertCount: 0,
  },
  {
    skuId: 'SKU-1002',
    displayName: 'Tylenol 500mg',
    currentQty: 45,
    standardQty: 500,
    baselineQty: 500,
    safetyStockQty: 100,
    capacityRate: 0.09,
    shortageQty: 455,
    stockStatus: 'critical',
    location: { zoneId: 'Z-1', zoneName: 'Zone A', sectionId: 'A-03', sectionName: 'Sec-3', locationLabel: 'A Zone / Sec-3' },
    lastUpdatedAt: '2026-05-03T14:21:00+09:00',
    relatedAlertCount: 2,
  },
  {
    skuId: 'SKU-1003',
    displayName: 'Epinephrine Auto-Injector 0.3mg',
    currentQty: 200,
    standardQty: 500,
    baselineQty: 500,
    safetyStockQty: 50,
    capacityRate: 0.40,
    shortageQty: 300,
    stockStatus: 'warning',
    location: { zoneId: 'Z-2', zoneName: 'Zone B', sectionId: 'B-02', sectionName: 'Sec-2', locationLabel: 'B Zone / Sec-2' },
    lastUpdatedAt: '2026-05-03T09:30:00+09:00',
    relatedAlertCount: 1,
  },
  {
    skuId: 'SKU-1004',
    displayName: 'Cefixime 100mg',
    currentQty: 400,
    standardQty: 500,
    baselineQty: 500,
    safetyStockQty: 80,
    capacityRate: 0.80,
    shortageQty: 100,
    stockStatus: 'watch',
    location: { zoneId: 'Z-1', zoneName: 'Zone A', sectionId: 'A-04', sectionName: 'Sec-4', locationLabel: 'A Zone / Sec-4' },
    lastUpdatedAt: '2026-05-03T11:10:00+09:00',
    relatedAlertCount: 0,
  },
  {
    skuId: 'SKU-1005',
    displayName: 'Syringe 5ml',
    currentQty: 0,
    standardQty: 500,
    baselineQty: 500,
    safetyStockQty: 50,
    capacityRate: 0.0,
    shortageQty: 500,
    stockStatus: 'out_of_stock',
    location: { zoneId: 'Z-2', zoneName: 'Zone B', sectionId: 'B-05', sectionName: 'Sec-5', locationLabel: 'B Zone / Sec-5' },
    lastUpdatedAt: '2026-05-03T08:00:00+09:00',
    relatedAlertCount: 3,
  },
  {
    skuId: 'SKU-1006',
    displayName: 'Aspirin 500mg',
    currentQty: 600,
    standardQty: 500,
    baselineQty: 500,
    safetyStockQty: 50,
    capacityRate: 1.20,
    shortageQty: 0,
    stockStatus: 'overstock',
    location: { zoneId: 'Z-1', zoneName: 'Zone A', sectionId: 'A-06', sectionName: 'Sec-6', locationLabel: 'A Zone / Sec-6' },
    lastUpdatedAt: '2026-05-03T12:30:00+09:00',
    relatedAlertCount: 0,
  },
];
```

### 6.2 `src/api/inventoryApi.js`

```js
/**
 * Inventory API 게이트웨이
 * ─────────────────────────────────────────────────────────────
 * · 역할: store와 외부 데이터(Mock or 실 API) 사이의 유일한 경계.
 * · 교체 방법: 실 백엔드 배포 시 [REAL] 블록 주석을 풀고 [MOCK] 블록을 주석 처리한다.
 *             함수 시그니처와 반환 스키마는 절대 변경하지 않는다.
 * · 비동기 보장: Mock도 Promise로 감싸 실 API와 호출 형태를 동일하게 맞춘다.
 */

// import { http } from '../core/http.js';                  // [REAL] 사용 시 주석 해제
import { mockInventoryList } from '../mocks/inventoryMock.js'; // [MOCK]

const MOCK_DELAY_MS = 200; // 실제 네트워크 지연 시뮬레이션

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * SKU 재고 목록 조회
 * @param {{ warehouseId?: string, zoneIds?: string[], searchQuery?: string, sortKey?: string }} params
 * @returns {Promise<Array<InventoryItem>>}
 */
export async function fetchInventoryList(params = {}) {
  // ────────────────────────────────────────────────────────────
  // [REAL] 백엔드 API 연동 시 아래 블록만 활성화한다.
  // ────────────────────────────────────────────────────────────
  // const query = new URLSearchParams(
  //   Object.entries(params).filter(([, v]) => v != null && v !== '')
  // ).toString();
  // return http.get(`/api/v1/inventory${query ? `?${query}` : ''}`);

  // ────────────────────────────────────────────────────────────
  // [MOCK] 백엔드 API가 없는 동안 임시로 사용한다.
  // ────────────────────────────────────────────────────────────
  await delay(MOCK_DELAY_MS);
  let data = [...mockInventoryList];
  if (params.searchQuery) {
    const q = params.searchQuery.toLowerCase();
    data = data.filter(
      (item) => item.skuId.toLowerCase().includes(q) || item.displayName.toLowerCase().includes(q),
    );
  }
  if (params.zoneIds?.length) {
    data = data.filter((item) => params.zoneIds.includes(item.location.zoneId));
  }
  return data;
}
```

### 6.3 `src/store/inventoryStore.js`

```js
/**
 * Inventory Store
 * ─────────────────────────────────────────────────────────────
 * · 역할: Inventory 도메인의 상태와 변경 액션을 관리한다.
 * · 의존: api/inventoryApi.js 만 import. mocks 직접 참조 금지.
 * · 사용: 컴포넌트는 inventoryStore.subscribe(render) 로 자동 리렌더한다.
 */
import { createStore } from '../core/createStore.js';
import { fetchInventoryList } from '../api/inventoryApi.js';

const store = createStore({
  list: [],
  isLoading: false,
  error: null,
  filters: { searchQuery: '', zoneIds: [], sortKey: 'skuId' },
  selectedSkuIds: [],
});

/**
 * 액션: 재고 목록을 API에서 가져와 state에 저장한다.
 * 실패 시 error 필드에 메시지를 담는다.
 */
async function loadInventoryList() {
  store.setState({ isLoading: true, error: null });
  try {
    const list = await fetchInventoryList(store.getState().filters);
    store.setState({ list, isLoading: false });
  } catch (err) {
    store.setState({ isLoading: false, error: err.message ?? 'Failed to load inventory' });
  }
}

function setFilter(patch) {
  store.setState({ filters: { ...store.getState().filters, ...patch } });
}

function toggleSelect(skuId) {
  const current = store.getState().selectedSkuIds;
  const next = current.includes(skuId)
    ? current.filter((id) => id !== skuId)
    : [...current, skuId];
  store.setState({ selectedSkuIds: next });
}

export const inventoryStore = {
  subscribe: store.subscribe,
  getState: store.getState,
  // actions
  loadInventoryList,
  setFilter,
  toggleSelect,
};
```

### 6.4 `src/components/inventory/SkuListPage.js`

```js
/**
 * SKU List Page (UI) — 02-1
 * ─────────────────────────────────────────────────────────────
 * · 역할: store 데이터를 렌더링하고, 사용자 입력을 store 액션으로 위임한다.
 * · 금지: 이 파일에서 fetch/axios/mock import 절대 금지.
 *         store.loadList() 만 호출한다.
 * · UI 마크업은 Bootstrap 5 클래스를 사용한다.
 * · 마운트 시그니처: default({ params, user }) → { html, mount, destroy }
 *   라우터가 mount/destroy를 호출. metric_definitions §3 기준 라벨 사용.
 */
import { inventoryStore } from '../../store/inventoryStore.js';
import { t } from '../../core/i18n.js';

const STATUS_BADGE = {
  out_of_stock: 'bg-danger',
  critical:     'bg-danger',
  warning:      'bg-warning text-dark',
  watch:        'bg-warning-subtle text-dark',
  normal:       'bg-success',
  overstock:    'bg-warning text-dark',
};

function renderHtml() {
  const { list, isLoading, error } = inventoryStore.getState();

  if (isLoading && list.length === 0) {
    return `<div class="text-center py-5"><div class="spinner-border" role="status"></div></div>`;
  }
  if (error) {
    return `<div class="alert alert-danger">${error}</div>`;
  }
  if (list.length === 0) {
    return `<div class="alert alert-secondary text-center">${t('inventory.empty')}</div>`;
  }

  return `
    <div class="card shadow-sm">
      <div class="card-header d-flex justify-content-between align-items-center">
        <h5 class="mb-0">${t('inventory.listTitle')}</h5>
        <span class="badge bg-secondary">${list.length}</span>
      </div>
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead class="table-light">
            <tr>
              <th>${t('inventory.col.sku')}</th>
              <th>${t('inventory.col.displayName')}</th>
              <th>${t('inventory.col.location')}</th>
              <th class="text-end">${t('inventory.col.currentQty')}</th>
              <th class="text-end">${t('inventory.col.standardQty')}</th>
              <th class="text-end">${t('inventory.col.safetyStock')}</th>
              <th>${t('inventory.col.status')}</th>
            </tr>
          </thead>
          <tbody>
            ${list.map(renderRow).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function renderRow(item) {
  const badge = STATUS_BADGE[item.stockStatus] ?? 'bg-secondary';
  return `
    <tr>
      <td><code>${item.skuId}</code></td>
      <td>${item.displayName}</td>
      <td><span class="badge bg-light text-dark">${item.location.locationLabel}</span></td>
      <td class="text-end fw-bold">${item.currentQty}</td>
      <td class="text-end text-muted">${item.standardQty}</td>
      <td class="text-end text-muted">${item.safetyStockQty}</td>
      <td><span class="badge ${badge}">${t(`inventory.status.${item.stockStatus}`)}</span></td>
    </tr>
  `;
}

// 라우터가 호출하는 표준 시그니처. user는 RBAC 가드 통과 후 받음.
export default function SkuListPage({ params, user }) {
  let unsubscribe = null;

  return {
    html: renderHtml(),
    mount() {
      inventoryStore.loadList();
      unsubscribe = inventoryStore.subscribe(() => {
        const root = document.getElementById('view-root');
        if (root) root.innerHTML = renderHtml();
      });
    },
    destroy() {
      unsubscribe?.();
    },
  };
}
```

---

## 7. 보일러플레이트가 보장하는 것 (체크리스트)

- [x] **컴포넌트는 mock도, fetch도 모른다** — `inventoryStore`만 import
- [x] **store는 mock을 모른다** — `fetchInventoryList`만 호출
- [x] **api 함수 시그니처가 실 API와 동일** — `fetchInventoryList(params)` → `Promise<Array>`
- [x] **실 API 전환은 `api/*.js`의 주석 토글 1회**로 완료
- [x] **Mock도 비동기** — Promise + delay로 실제 네트워크 지연 시뮬레이션
- [x] **로딩/에러 상태 표준화** — 모든 store가 `isLoading`, `error` 필드 보유
- [x] **메모리 누수 방지** — 페이지 이탈 시 unsubscribe + Chart.js `destroy()`

---

## 8. 단계적 구현 로드맵 (제안)

| Phase | 범위 | 산출물 | 예상 소요 |
|---|---|---|---|
| **0. 의존성 정리** | package.json에서 `tailwindcss`, `@tailwindcss/vite` 제거. `bootstrap`, `@popperjs/core`, `chart.js`, `socket.io-client` 추가. `index.css`에서 Tailwind import 제거 → Bootstrap import | 깨끗한 package.json + Bootstrap 활성 | 10분 |
| **1. 인프라 셸** | (1) `core/createStore.js`, `core/http.js`, `core/socket.js` (stub), `core/i18n.js` (V1 이식, 영어만), `core/normalize.js` (2) **`core/router.js` (v2 신설, RBAC 가드 + 동적 import)** (3) `constants/routes.js` (16+ 페이지 매핑), `constants/roles.js` (4 role 코드) (4) `store/authStore.js` (URL 쿼리 ?role= 토글 헬퍼 포함) (5) `main.js` (부팅 흐름) | dev 서버 기동 → 16+ 라우트가 모두 placeholder 페이지로 응답 + 4 role 가드 동작 (`?role=field_manager` 등으로 토글) | 2~3시간 |
| **2. 공통 레이아웃** | `components/common/Layout.js`, `Sidebar.js` (role별 메뉴 트리, [role_based_ia §3](../role_based_ia.md)), `TopBar.js`, `ScopeSelector.js`, `appStore.js` (theme/lang) | 사이드바·탑바·테마 토글·role별 메뉴 노출 동작 | 2~3시간 |
| **3. Inventory 1도메인 완주** | mock → api → store → page 4파일 + 라우팅 연결 (본 §6 코드 그대로) | 첫 화면 mock 데이터로 동작 (6단계 stockStatus 색상 검증 포함) | 1~2시간 |
| **4. 도메인 확장** | 같은 패턴으로 dashboard, zone, validity, alerts, alertSettings, operationalStats, account, users, companies 순차 추가 | 도메인당 4파일씩 추가. 08 AI Monitoring은 `AiMonitoringEntry.js` 1개만 (Grafana redirect/iframe) | 도메인당 2~4시간 |
| **5. 차트 도입 + Blinking 뱃지** | `components/common/ChartCanvas.js` (Chart.js 래퍼) + `store/scopeStatusStore.js` 활성화 + Sidebar Blinking 뱃지 통합 + Dashboard/OperationalStats 차트 적용 | 시각화 + 신호등 검증 | 4~5시간 |
| **6. 실시간 연동 준비** | `core/socket.js` Socket.io 활성화, notificationStore에서 alerts/qty/scan push 구독 | 실시간 업데이트 검증 | 2시간 |
| **7. 실 API 전환** | 도메인별로 `api/*.js`의 [REAL]/[MOCK] 블록 토글 + `authStore` mock 제거 + `core/normalize.js` 정규화 활성 | 실서버 연동 완료 | 도메인당 5분 |
| **Post-MVP** | `requiresScope` 가드 핸들러 활성화 ([§5.5 router.js](../architecture/architecture_plan.md) 주석 처리된 블록) — 라우터 엔진 안 건드리고 검사 로직만 추가 | 페이지 진입 전 scope 검증 (현재는 백엔드 403 응답으로 처리) | 변동 |

---

## 9. 결정 필요 사항 (사용자 확인 요청)

| # | 항목 | 상태 | 결정값 / 미확정 사항 |
|---|---|---|---|
| 1 | 프론트엔드 언어 | ✅ 확정 | Vanilla JS |
| 2 | CSS 프레임워크 | ✅ 확정 | Bootstrap 5 |
| 3 | 차트 라이브러리 (MVP) | ✅ 확정 | **Chart.js 단일** |
| 4 | HTTP | ✅ 확정 | 순수 fetch 래퍼 |
| 5 | 실시간 통신 | ✅ 확정 | Socket.io 클라이언트 |
| 6 | 도메인 분할 기준 | ✅ 확정 | **v2 페이지 카탈로그 00–11** (16+ 라우트) + 데이터 도메인 hybrid |
| 7 | Blinking 뱃지 패턴 | ✅ 확정 | CSS + `scopeStatusStore` derived state |
| 8 | i18n 진행 방식 | ✅ 확정 | 모듈 유지, 영어만 채움 (한국어 deferred) |
| 9 | 테마 시스템 | ✅ 확정 (보류 결정) | DHL 단일. 변형은 Post-MVP 검토 |
| 10 | 명명 일관성 (expiry/validity) | ✅ 확정 | 모든 계층 `validity`로 통일 |
| 11 | **라우트 URL 형태** | ✅ 확정 (2026-05-06) | `#/inventory/skus` slug 방식. v2 페이지 번호(`02-1`)는 routes.js 메타로만 매핑 |
| 12 | **RBAC 가드 정책** | ✅ 확정 (2026-05-06) | `requiresAuth` + `requiresRoles` Phase 1부터 활성. `requiresScope`는 plug-in 자리만 (Post-MVP 활성화). 백엔드가 진짜 권한 게이트 (403 응답) |
| 13 | **dev 시점 role 토글** | ✅ 확정 (2026-05-06) | URL 쿼리 `?role=ops_manager` 헬퍼 (`authStore.hydrateFromUrl`) — Phase 1에 mock 백엔드 없이 4 role 화면 검증 |
| 14 | **08 AI Monitoring Console** | ✅ 확정 (2026-05-06) | Grafana 대시보드 위임. frontend는 `AiMonitoringEntry.js` 1개만 (외부 링크 / iframe / redirect 중 1택). 5 패널 컴포넌트는 생성 X |
| 15 | **재고 상태 enum (stockStatus)** | ✅ 확정 (2026-05-07) | **6단계 (`out_of_stock / critical / warning / watch / normal / overstock`)**. `watch`는 `0.7 <= capacityRate < 0.95`, `warning`은 `0.2 <= capacityRate < 0.7`. 기준은 metric_definitions.md §5를 단일 소스로 봄 |
| 16 | **2D Zone Layout 구현 방식** | ❓ 미확정 | 순수 SVG vs Konva.js — Phase 4 zone 도메인 진입 시 결정 |
| 17 | **Mock 지연시간** | 🟡 임시 | 200ms 일괄 (제안값). UX 위화감 시 조정 |
| 18 | **Post-MVP 시각화 라이브러리** | ❓ 미확정 | D3.js vs ECharts. 비표준 시각화 실수요 확인 후 결정 |
| 19 | **로드맵 우선순위** | 🟡 제안 | Phase 0~3 순서대로 (사용자 확인 필요) |
| 20 | **path 파라미터 처리** | 🟡 임시 | MVP는 hash query string (`#/users/detail?userId=xxx`) 대신 정적 키(`/users/:userId`)를 쓰되 `parseHash` 정규식 매칭 추가. 첫 :param 라우트(02-2 SKU Detail) 진입 시점에 확정 |

---

## 10. 본 계획서 승인 후 진행 절차

1. 위 §9의 미확정 항목(#7~#11)에 답변
2. 본 문서를 작업 기준선으로 동결 (이후 변경은 §11 변경 이력에 기록)
3. Phase 0 → 1 → 2 → 3 순으로 코드 작성 시작
4. Phase 3에서 본 §6의 4파일 코드를 실제 파일로 생성하여 첫 동작 검증
5. 검증 통과 후 다른 도메인으로 확장

---

## 11. 변경 이력

| 일자 | 변경 내용 | 작성자 |
|---|---|---|
| 2026-05-02 | 초안 작성 (계층 분리 / Mock-First 패턴 / Inventory 보일러플레이트) | Claude (assistant) |
| 2026-05-03 | 기술 스택 확정 (Vanilla JS / Bootstrap / ECharts 단일), 도메인 분할을 11 와이어프레임 페이지 기준으로 재정렬, AI Monitoring Console 통합(`aiPerformance` + `systemLogs` → `aiMonitoring`), `ChartCanvas` 추가, v2 prefix 제거 | Claude (assistant) |
| 2026-05-03 (오후) | **차트 라이브러리 ECharts → Chart.js 변경** (멘토 권장 + 번들 7배 절감 + MVP 차트 요구사항 100% 커버. 자세한 근거는 [chart_strategy.md](chart_strategy.md)), **Blinking 뱃지 패턴 + `scopeStatusStore` 추가** (멘토 핵심 아이디어를 D3.js 없이 구현, Post-MVP 업그레이드 시 store 재사용), **i18n 결정** (모듈 유지 + 영어만 채움, 한국어 deferred), **테마 결정** (DHL 단일, 변형 deferred), **expiry → validity 명명 통일** (모든 계층), `ChartCanvas`를 Chart.js 버전으로 교체, §9 결정 표 정리 | Claude (assistant) |
| 2026-05-07 | **Phase 1 진입 전 v2 정합성 패치** — (1) §1 라우팅 결정에 RBAC + scope plug-in 항목 추가, (2) §3.1을 V1 11장 표 → v2 페이지 카탈로그 16+개로 확장 (auth/account/users/companies 분리, role 컬럼 추가), (3) §3.2 `account` 단일 도메인 → `account / users / companies` 3개로 분할, (4) §4 폴더 트리 갱신 (auth/users/companies/ 신설, aiMonitoring 5패널 → entry 1개로 축소, constants/roles.js stockStatusEnums.js 추가), (5) §5에 §5.5 `core/router.js` (RBAC 가드 + 동적 import + scope plug-in 자리), §5.6 `main.js` 부팅, §5.7 `constants/routes.js` (16+ 라우트 + ROLE 상수), §5.8 `store/authStore.js` (URL 쿼리 ?role= 토글 헬퍼) 코드 스케치 신규 작성, (6) §6.1 mock 스키마를 6단계 stockStatus + 캐노니컬 필드명(`displayName / standardQty / baselineQty / safetyStockQty / capacityRate / shortageQty`)으로 갱신, (7) §6.4 `InventoryListPage` → `SkuListPage`로 이름 변경 + 마운트 시그니처를 `default({ params, user }) → { html, mount, destroy }` 단일로 정리 + 6단계 status 배지, (8) §8 로드맵에 Phase 1 v2 RBAC 범위 + Post-MVP 행 추가, (9) §9 결정 표에 #11~#15·#20 (URL slug, RBAC 정책, dev role 토글, AI 위임, stockStatus 6단계 사용자 확인, path 파라미터) 신규 추가 | Claude (assistant) |
