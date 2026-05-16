# API 명세 기반 연결 계획서

> **문서 목적**: [docs/06_api_spec.md](../../../docs/06_api_spec.md)의 백엔드 엔드포인트를 프론트엔드 4계층 (`mocks → api → store → components`) 중 **`api/*.js`와 페이지에 짝지어 매핑**하고, 각 매핑에서 필요한 **데이터 가공(정규화/합성/분리/상태 계산)을 결정**하는 워킹 문서.
>
> **위치**: 4계층 아키텍처 ([architecture_plan.md](architecture_plan.md))의 Layer 2 = `api/*.js`가 메워야 할 갭을 사전 식별하는 작업물. Phase 7(실 API 전환) 진입 전에 본 문서의 모든 행이 결정 상태가 되어야 한다.
>
> **연관 문서**:
> - [docs/06_api_spec.md](../../../docs/06_api_spec.md) — 백엔드 contract (snake_case)
> - [page_data_requirements.md](../specs/page_data_requirements.md) — 프론트 페이지별 데이터 요구사항 (camelCase) + API 후보
> - [metric_definitions.md](../specs/metric_definitions.md) — 상태 분류 / Capacity / Standard Qty 단일 기준
> - [architecture_plan.md](architecture_plan.md) §3.2 — 도메인 ↔ Store/API/Mock 매핑
> - [bk_agent_working.md §21](../bk_agent_working.md) — 본 분석의 출발점 (Track 2 작업 로그)

---

## 0. 사용법

본 문서는 **각 백엔드 엔드포인트를 한 행으로 두고 결정 상태를 채워가는 워킹 테이블**이다.

### 0.1 매핑 행의 컬럼 의미

| 컬럼 | 의미 |
|---|---|
| **Backend** | `06_api_spec.md`의 endpoint (메서드 + 경로) |
| **사용 페이지** | 해당 응답을 소비하는 v2 페이지 번호 (00–11) |
| **프론트 api 함수** | `api/*.js` 내 함수명 (예: `inventoryApi.fetchSkuList`) |
| **가공** | 응답을 store에 넘기기 전 `api/*.js`에서 어떤 변환을 하는지. 패턴은 §3 카탈로그 참조 |
| **상태** | `🟢 합의` / `🟡 프론트 결정 가능` / `🔴 백엔드 합의 필요` / `⚪ 미정` |

### 0.2 가공 코드 (§3 카탈로그와 짝)

| 코드 | 의미 |
|---|---|
| `N1` | snake_case → camelCase 일괄 변환 |
| `N2` | `expiry → validity` 명명 매핑 (필드명 또는 도메인) |
| `N3` | `safety_stock → safetyStockQty`, `capacity → standardQty` 별칭 |
| `D1` | 응답에서 raw 수치만 받고 **`stockStatus`를 프론트에서 계산** (`metric_definitions.md` §5) |
| `D2` | 응답 `severity / status` 단순값을 v2 워크플로우 (`priority`, `status`)로 어댑팅 |
| `C1` | 여러 백엔드 호출을 Promise.all로 묶어 **단일 store 객체로 합성** |
| `S1` | outer envelope과 items[]를 **분리해서 다른 store/페이지에 라우팅** |
| `M1` | **응답 받은 시각 자체 기록** (`Date.now()`). envelope meta 거부 대응 (모든 응답 자동 적용) |
| `–` | 가공 불필요 (있는 그대로 store에 전달) |

---

## 1. 매핑 테이블 (백엔드 도메인 순)

### 1.1 Auth (`/auth/*`)

| Backend | 사용 페이지 | 프론트 api 함수 | 가공 | 상태 |
|---|---|---|---|---|
| `POST /auth/login` | 00-1 | `authApi.login` | `N1` | 🟢 |
| `POST /auth/logout` | 공통 | `authApi.logout` | `–` | 🟢 |
| `PATCH /auth/password` | 09 | `authApi.changePassword` | `N1` | 🟢 |
| **(부재) `POST /auth/password-reset-requests`** | 00-2 | `authApi.requestPasswordReset` | – | 🔴 백엔드에 추가 요청 |

### 1.2 Inventory (`/inventory/*`, `/dashboard/*`)

> **2026-05-07 갱신**: backend 합의 결과 ([backend_dashboard_agreements.md](backend_dashboard_agreements.md)) 반영:
> - `/dashboard/watchlist` 폐기 → `/dashboard/capacity` 단일 호출에 흡수 (Capacity 카드 + Stock Watchlist 카드 모두 채움). Stock Watchlist row는 `/alerts` 전체 복제가 아니라 `top_attention_list`의 재고 기준 미달 상태(`stockStatus=out_of_stock|critical|warning`)를 긴급도순 제한 노출. `watch`는 첫 화면 제외
> - `/dashboard/top-items`는 단일 호출에 inbound + outbound 통합 (백엔드 응답 변경 요청)
> - Zone Summary는 `/dashboard/capacity`에 흡수하지 않고 글로벌 endpoint `/scope/zones`로 분리
> - Dashboard 첫 화면 본문은 Inbound/Outbound Top 5, Validity Top List, Stock Watchlist 3개 카드로 고정. `Recent Alerts` 별도 카드는 제외
> - **Scan Summary 영역 제거** — `lastFullScanAt`은 정책 데이터로 운영자 UI 미표시. 데이터 신선도는 MVP frontend `Date.now()` / Phase 6 socket push 이벤트 timestamp로 처리. backend envelope `meta` 필드 미요청

| Backend | 사용 페이지 | 프론트 api 함수 | 가공 | 상태 |
|---|---|---|---|---|
| `GET /dashboard/inbound` | 01 | `dashboardApi.fetchSummary` (합성) | `N1`, `C1` | 🟢 백엔드 구현 완료 |
| `GET /dashboard/outbound` | 01 | `dashboardApi.fetchSummary` (합성) | `N1`, `C1` | 🟢 |
| `GET /dashboard/validity` | 01 | `dashboardApi.fetchSummary` (합성) | `N1`, `N2`, `C1` | 🟢 |
| `GET /dashboard/capacity` | 01 | `dashboardApi.fetchSummary` (합성, Stock Watchlist 카드도 본 호출에 통합) | `N1`, `N3`, `D1`, `C1` | 🟢 |
| `GET /dashboard/top-items` | 01 | `dashboardApi.fetchSummary` (합성, 단일 호출 inbound+outbound) | `N1`, `C1` | 🟢 |
| `GET /dashboard/validity-list` | 01 | `dashboardApi.fetchSummary` (합성) | `N1`, `N2`, `D1`, `C1` | 🟢 |
| ~~`GET /dashboard/watchlist`~~ | ~~01~~ | ~~폐기~~ | ~~–~~ | ✅ 폐기 완료 (404) |
| **`GET /scope/zones`** | 모든 페이지 (TopBar ScopeSelector) | `zoneApi.fetchScopeZones` | `N1` | 🟢 백엔드 신규 endpoint 배포 완료 |
| `GET /inventory/stock` | 02-1 | `inventoryApi.fetchSkuList` | `N1`, `N3`, `D1` | 🟡 |
| `GET /inventory/batches` | 02-2, 04 | `inventoryApi.fetchBatches` | `N1`, `N2` | 🟢 |
| `GET /inventory/events` | 02-2, 03-3 | `inventoryApi.fetchEvents` | `N1` | 🟢 |
| `POST /inventory/manual` | 02-2 (MVP) | `inventoryApi.adjustStock` | `N1` | 🟢 |
| `POST /inventory/inbound` | 신규 입고 등록 (Post-MVP 후보, MVP는 02-1 SKU List 버튼 위치만) | `inventoryApi.registerInbound` | `P2` | 프론트 입력 흐름 미확정 |
| **(부재) `POST /refill-requests`** | 02-3 | `inventoryApi.requestRefill` | – | 🔴 백엔드에 추가 요청 |
| **(부재) `GET /refill-requests`** | 07 Field Requests | `operationalStatsApi.fetchFieldRequests` | – | 🔴 백엔드에 추가 요청 |

#### Dashboard 합성 결정 (갱신 — 2026-05-07)

`dashboardApi.fetchSummary`는 내부적으로 6개 endpoint를 `Promise.all`로 묶어 단일 객체로 반환한다. backend feedback 반영으로 호출 수가 7 → 6으로 줄어듦 (watchlist 폐기, top-items 통합). Dashboard `Stock Watchlist`는 `/dashboard/capacity.top_attention_list`에서 `out_of_stock → critical → warning` 순으로 기준 미달 재고 상태를 제한 노출하고, `View All`은 05 Alert List에 `alertType=stock_shortage` + stockStatus 필터/정렬을 적용해 진입한다. `watch`는 SKU List / Alert List 상세 필터에서 확인한다.

Dashboard 표시 기준에서 `/dashboard/capacity.scope_summary.below_baseline_count`는 `dashboardBelowStandardCount`로 해석한다. 화면의 `below standard`는 `warning + critical + out_of_stock`이며 `watch`를 제외한다. backend가 동일 필드에 watch 포함 값을 내려주는 경우 frontend는 Capacity KPI와 Stock Watchlist summary에 직접 표시하지 말고 status 기준으로 정규화하거나, backend contract를 `dashboard_below_standard_count` 수준으로 분리 요청한다.

```js
// api/dashboardApi.js (계획, 2026-05-07 갱신)
export async function fetchSummary({ scope, period }) {
  const [inbound, outbound, validity, capacity, topItems, validityList] =
    await Promise.all([
      http.get('/dashboard/inbound', { ...scope, ...period }),
      http.get('/dashboard/outbound', { ...scope, ...period }),
      http.get('/dashboard/validity', { ...scope }),
      http.get('/dashboard/capacity', { ...scope }),       // Capacity 카드 + Stock Watchlist 카드 통합 응답
      http.get('/dashboard/top-items', { ...scope, ...period, limit: 5 }),  // inbound + outbound 단일 응답
      http.get('/dashboard/validity-list', { ...scope, limit: 5 }),
    ]);
  return normalizeDashboardSummary({ inbound, outbound, validity, capacity, topItems, validityList });
}
```

→ Zone Summary는 본 합성에 포함하지 않음. `zoneApi.fetchScopeZones()`가 페이지 mount 시 별도 호출 (TopBar ScopeSelector가 사용, `zoneStore` 캐시).

### 1.3 Expiry / Validity (`/expiry/*`)

> 명명: 도메인은 v2에서 `validity`로 통일됐으나, 백엔드 endpoint는 `/expiry/*`. **api 함수명은 `validity*`로 두고 endpoint 경로만 `/expiry/*`를 호출**한다 (실 endpoint 변경은 백엔드 합의 항목 A4).

| Backend | 사용 페이지 | 프론트 api 함수 | 가공 | 상태 |
|---|---|---|---|---|
| `GET /expiry/batches` | 04 | `validityApi.fetchValidityList` | `N1`, `N2`, `D1` | 🟡 |
| `GET /expiry/risk-items` | 04, 01 (validityTopList) | `validityApi.fetchRiskItems` | `N1`, `N2`, `D1` | 🟡 |
| `GET /expiry/fefo/compliance` | 07 | `validityApi.fetchFefoCompliance` | `N1` | 🟢 |
| `GET /expiry/fefo/violations` | 07, 04 | `validityApi.fetchFefoViolations` | `N1` | 🟢 |
| `GET /expiry/fefo/by-zone` | 07 | `validityApi.fetchFefoByZone` | `N1` | 🟢 |

### 1.4 Analytics (`/analytics/*`) → 07 Operational Stats

| Backend | 사용 페이지 | 프론트 api 함수 | 가공 | 상태 |
|---|---|---|---|---|
| `GET /analytics/consumption` | 07 | `operationalStatsApi.fetchConsumption` | `N1` | 🟢 |
| `GET /analytics/outbound-frequency` | 07 (Outbound Top) | `operationalStatsApi.fetchOutboundFrequency` | `N1` | 🟢 |
| `GET /analytics/zone-access` | 07, 03-1 (선택) | `operationalStatsApi.fetchZoneAccess` | `N1` | 🟢 |
| `GET /analytics/stats` | 07 KPI 합산 | `operationalStatsApi.fetchStats` | `N1`, `N2` | 🟢 |
| `GET /analytics/events` | 07 이벤트 로그 | `operationalStatsApi.fetchEvents` | `N1` | 🟢 |
| `GET /analytics/kpi` | 07 (운영자) / 08 (Grafana 위임) | `operationalStatsApi.fetchKpi` | `N1` | 🟢 |
| **(부재) `POST /reports`** | 07 AI 보고서 생성 | `operationalStatsApi.generateReport` | – | 🔴 백엔드에 추가 요청 |

### 1.5 Alerts (`/alerts/*`)

> **백엔드 합의 1순위**: 워크플로우 status / priority / alertType 4종 (`metric_definitions.md` §6, `page_data_requirements.md §8`).

| Backend | 사용 페이지 | 프론트 api 함수 | 가공 | 상태 |
|---|---|---|---|---|
| `GET /alerts` | 05 | `alertsApi.fetchAlertList` | `N1`, `D2` | 🔴 합의 후 D2 폐기 가능 |
| `PATCH /alerts/{alert_id}` | 05 처리 | `alertsApi.updateAlertStatus` | `N1`, `D2` | 🔴 워크플로우 합의 필요 |
| `GET /alerts/settings` | 06 | `alertSettingsApi.fetchSettings` | `N1` | 🟢 |
| `PATCH /alerts/settings/{alert_type}` | 06 | `alertSettingsApi.updateSetting` | `N1` | 🟢 |

### 1.6 Monitoring (`/monitoring/*`)

> **08 AI Monitoring Console은 Grafana 위임 결정 (2026-05-06, `pending §3.20`)**. 프론트는 진입점만. 본 그룹 endpoint들은 **Grafana data source로 직접 사용**되며 프론트 `monitoringApi.js`는 **만들지 않거나 진입점 URL 빌더 정도만** 가짐.

| Backend | 프론트 사용 | 비고 |
|---|---|---|
| `GET /monitoring/scan-logs` | 안 씀 (Grafana) | 패널 구성은 SRE 협업 |
| `GET /monitoring/ocr-accuracy` | 안 씀 (Grafana) | |
| `GET /monitoring/motion-logs` | 안 씀 (Grafana) | |
| `GET /monitoring/metrics` | 안 씀 (Grafana) | |
| `GET /monitoring/device-status` | 안 씀 (Grafana). 단 03-3 Section Detail의 `장비 상태 요약` 카드는 별도 합의 필요 | 🔴 03-3에서 device 상태 일부 노출 시 신규 endpoint 또는 본 endpoint 재사용 결정 |
| `GET /monitoring/system-logs` | 안 씀 (Grafana) | |

### 1.7 Admin (`/admin/*`) → 10 User Management + 부분 11

| Backend | 사용 페이지 | 프론트 api 함수 | 가공 | 상태 |
|---|---|---|---|---|
| `GET /admin/users` | 10-1 | `userApi.fetchUserList` | `N1` | 🟡 경로명 합의 |
| `POST /admin/users` | 10-2 (직접 생성) | `userApi.createUser` | `N1` | 🟡 초대 흐름은 별도 (아래 부재 endpoint) |
| `PATCH /admin/users/{user_id}` | 10-3 | `userApi.updateUser` | `N1` | 🟡 |
| `GET /admin/users/{user_id}/permissions` | 10-4 | `userApi.fetchPermissions` | `N1` | 🟡 |
| `POST /admin/users/{user_id}/permissions` | 10-4 | `userApi.assignPermissions` | `N1` | 🟡 |
| `DELETE /admin/users/{user_id}/permissions/{zone_id}` | 10-4 | `userApi.removePermission` | `N1` | 🟡 |
| `GET /admin/skus` | (관리자 화면, MVP 범위 외) | `userApi.fetchSkuMaster` | `N1` | ⚪ |
| `POST /admin/skus` | (관리자 화면, MVP 범위 외) | `userApi.createSku` | `N1` | ⚪ |
| `GET /admin/capacity-settings` | 06 (Stock Threshold), 11 (회사별) | `alertSettingsApi.fetchCapacitySettings` | `N1`, `N3` | 🟡 |
| `PATCH /admin/capacity-settings` | 06 | `alertSettingsApi.updateCapacitySetting` | `N1`, `N3` | 🟡 |
| **(부재) `POST /users/invitations`** | 10-2 초대 흐름 | `userApi.inviteUser` | – | 🔴 백엔드에 추가 요청 |
| **(부재) `GET /companies`** | 11-1 | `companyApi.fetchCompanyList` | – | 🔴 백엔드 도메인 자체 부재 |
| **(부재) `POST /companies`** | 11-1 | `companyApi.createCompany` | – | 🔴 |
| **(부재) `PATCH /companies/{id}/scopes`** | 11-2 | `companyApi.updateScopes` | – | 🔴 |
| **(부재) `POST /companies/{id}/operators`** | 11-3 | `companyApi.assignOperator` | – | 🔴 |

### 1.8 Internal (`/internal/*`)

| Backend | 프론트 사용 | 비고 |
|---|---|---|
| `POST /internal/scan/result` | 안 씀 | Device Control API → Backend 전용 (`docs/07_device_control_api.md`) |
| `POST /internal/scan/item-update` | 안 씀 | 동일. outer envelope은 08 Grafana 전용 (`page_data_requirements.md §11`) |

---

## 2. 갭 분류 요약

### 2.1 🟢 즉시 연결 가능 (가공 N1만 필요한 단순 endpoint)

`/auth/login`, `/auth/logout`, `/auth/password`, `/inventory/batches`, `/inventory/events`, `/inventory/manual`, `/inventory/inbound`, `/expiry/fefo/*`, `/analytics/*`, `/alerts/settings/*`. → 프론트 단독으로 mock 작성 가능, Phase 7에서 endpoint만 교체.

### 2.2 🟡 프론트 단독 결정 가능 (백엔드 변경 불필요)

- **A5 Dashboard 합성**: 백엔드 6 endpoint 그대로 받아 `dashboardApi.fetchSummary`에서 Promise.all + 단일 객체 반환. `page_data_requirements.md §4`의 `GET /dashboard/summary` 후보 표기 폐기. 2026-05-08 레이아웃 재확정으로 `Recent Alerts` 별도 카드는 Dashboard 합성에서 제외.
- **A6 재고 상태 분류**: `/inventory/stock`, `/dashboard/capacity`, `/expiry/risk-items` 응답에서 raw 수치만 사용하고 `stockStatus`는 `api/*.js` 정규화에서 `metric_definitions.md §5` 기준으로 파생.
- `/admin/*` 경로 유지 vs `/users/*`로 이동 — 백엔드 합의 시 변경 가능하지만 프론트 `userApi.*` 함수명은 그대로 둘 수 있어 우선순위 낮음.

### 2.3 🔴 백엔드 합의 필요 (Track 2 §21 후속 액션 A1~A4)

| 안건 | 영향 endpoint / 기능 | 우선순위 |
|---|---|---|
| **A1 Alert 워크플로우** | `/alerts`, `PATCH /alerts/{id}`. status (`pending/in_process/completed/cancelled`), priority 4단계, alertType 4종 (`stock_shortage/validity_risk/device_issue/abnormal_access`) | 1 |
| **A2 Company Management 도메인 신설** | `/companies`, `/companies/{id}/scopes`, `/companies/{id}/operators` | 2 |
| **A3 신규 endpoint** | `POST /refill-requests`, `GET /refill-requests`, `POST /reports`, `POST /auth/password-reset-requests`, `POST /users/invitations` | 3 |
| **A4 명명 정렬** | `expiry → validity` (도메인 경로), `safety_stock → safetyStockQty` (응답 필드), capacity 의미 통일 (`metric_definitions.md` 단일 기준) | 4 (선택) |
| **A7 03-3 장비 상태 카드** | `GET /monitoring/device-status` 재사용 vs 재고 화면용 신규 경량 endpoint | 5 |

### 2.4 ⚪ 보류 / Post-MVP

- `/admin/skus` SKU 마스터 관리 화면 — MVP 페이지 카탈로그 외
- `/inventory/inbound` 바코드 스캐너 / 모바일 연동 확장 — Post-MVP
- `/internal/*` — 프론트 미사용

---

## 3. 데이터 가공 패턴 카탈로그

> `api/*.js`에서 응답을 store에 넘기기 전 적용하는 정규화 함수의 표준 카탈로그. 모든 도메인이 동일한 함수를 재사용한다.

### 3.1 N1 — snake_case → camelCase 일괄 변환

`core/normalize.js` (신규 후보)에 단일 재귀 함수. 모든 `api/*.js`가 응답을 받자마자 통과시킨다. 예외 필드(`expiry_date` 등 의미 보존 필요한 케이스)는 화이트리스트로 보호.

```js
// core/normalize.js (계획)
export function toCamel(input) { /* deep snake → camel */ }
```

### 3.2 N2 — `expiry → validity` 도메인 매핑

- 응답 필드 `expiry_date` → `expiryDate` (필드명은 보존, 도메인명만 validity)
- 응답 도메인 명사 `expiry_warning_count` → `validityWarningCount` 같은 케이스만 매핑
- `api/validityApi.js`가 `/expiry/*` endpoint를 호출하지만 외부에 노출하는 함수명/필드명은 `validity*` 사용

### 3.3 N3 — 재고 별칭

- `safety_stock → safetyStockQty`
- `capacity → standardQty` (또는 `baselineQty` 내부 사용 시 분기) — `metric_definitions.md` §3 단일 기준
- `current_qty → currentQty`, `total_qty → totalQty` (N1로 자동 처리되지만 의미 보존 검증 대상)

### 3.4 D1 — `stockStatus` 프론트 계산

백엔드 응답의 `status`(예: `normal/excess/shortage` 3단계)는 무시하고, raw 수치 `currentQty`, `standardQty`로부터 `metric_definitions.md` §5 기준 6단계 (`normal / watch / warning / critical / out_of_stock / overstock`)를 계산.

```js
// api/inventoryApi.js (계획)
function deriveStockStatus({ currentQty, baselineQty }) {
  if (currentQty === 0) return 'out_of_stock';
  const rate = currentQty / baselineQty;
  if (rate < 0.2) return 'critical';
  if (rate < 0.95) return 'warning';
  if (rate <= 1.05) return 'normal';
  return 'overstock';
}
```

→ 임계값 변경 시 백엔드 배포 없이 프론트만 갱신.

### 3.5 D2 — Alert 워크플로우 어댑팅 (백엔드 합의 전 임시)

백엔드 합의(A1) 전까지 `api/alertsApi.js`가 백엔드 `severity / status` (`info/warning/critical`, `unread/read/dismissed`)를 v2 워크플로우 (`priority / status` 4단계 + 4종)로 매핑. 합의 완료 시 매핑 폐기 (D2 행 제거).

| 백엔드 | v2 (임시 매핑) |
|---|---|
| `severity=critical` | `priority=critical` |
| `severity=warning` | `priority=high` 또는 `medium` (alertType별 휴리스틱) |
| `severity=info` | `priority=low` |
| `status=unread` | `status=pending` |
| `status=read` | `status=in_process` |
| `status=dismissed` | `status=cancelled` |

→ `completed` 상태는 백엔드 합의 전까지 표현 불가. UI에서 처리완료 액션은 disable.

### 3.6 C1 — 다중 endpoint 합성

`dashboardApi.fetchSummary`처럼 `Promise.all`로 묶어 단일 객체 반환. 부분 실패 정책: **카드별 독립 표시**가 가능하도록 각 결과를 try/catch로 감싸 `{ data, error }` 모양 유지.

### 3.7 S1 — outer / items 분리 라우팅

분석 서버 응답(outer envelope + items[])을 받았을 때 outer는 08 Grafana로, items[]는 04 Validity Tracking row로 분리. 프론트에서는 04 화면이 직접 outer를 보지 않도록 `validityApi`가 items[]만 추출해 `validityStore`에 전달.

### 3.8 M1 — 응답 받은 시각 자체 기록 (envelope meta 대체)

**배경**: backend가 envelope meta (`last_full_scan_at`, `updated_at`) 거부 합의 ([backend_dashboard_agreements.md §1](backend_dashboard_agreements.md)). "API 호출 시각은 backend가 줄 수 있는 값(DB 갱신 시각)과 다름. 프론트가 자체 기록하는 게 정확함".

**대응**: 모든 API 함수가 응답을 받자마자 `Date.now()` 박아서 store에 함께 전달. UI 헤더는 store의 `lastUpdate` 시각을 표시.

**구현 패턴**:

```js
// core/http.js (계획)
async function request(path, options) {
  const res = await fetch(path, options);
  const json = await res.json();
  return {
    ...json,                    // { success, data, message }
    receivedAt: Date.now(),     // ← 자체 기록 (envelope meta 대체)
  };
}

// store/dashboardStore.js
async function loadList() {
  const result = await fetchSummary(params);
  store.setState({
    ...result.data,
    lastUpdate: result.receivedAt,  // ← UI 표시용
  });
}

// components/common/TopBar.js
<span>Updated ${formatRelative(state.lastUpdate)}</span>  // "14:23 (방금)" 등
```

**적용 범위**: 모든 페이지 (Dashboard / SKU List / Zone / Validity / Alerts ...). `core/http.js`에서 한 번만 박으면 모든 store가 자동으로 받음.

**Phase 6 (socket 활성) 고려사항**: socket push 이벤트가 들어오면 push 이벤트의 frontend 수신 시각으로 `lastUpdate` 갱신. backend가 push event payload에 timestamp 포함하면 그걸로 대체 가능 (Phase 6 진입 시 별도 결정).

분석 서버 응답(outer envelope + items[])을 받았을 때 outer는 08 Grafana로, items[]는 04 Validity Tracking row로 분리. 프론트에서는 04 화면이 직접 outer를 보지 않도록 `validityApi`가 items[]만 추출해 `validityStore`에 전달.

---

## 4. 파일 단위 작업 체크리스트

Phase 7 (실 API 전환) 진입 시 본 문서의 매핑대로 다음 파일들을 동시 작성 / 갱신.

| 파일 | 책임 |
|---|---|
| `core/http.js` | base URL, 공통 envelope unwrap (`{ success, data, message }`), JWT 헤더 |
| `core/normalize.js` | N1 (snake → camel), 화이트리스트 예외 필드 |
| `api/authApi.js` | §1.1 |
| `api/dashboardApi.js` | §1.2 Dashboard 합성 (C1) |
| `api/inventoryApi.js` | §1.2 재고 + 상태 파생 (D1) |
| `api/validityApi.js` | §1.3 (N2 적용) |
| `api/operationalStatsApi.js` | §1.4 + §1.7 capacity-settings |
| `api/alertsApi.js` | §1.5 (D2 적용 / A1 합의 후 폐기) |
| `api/alertSettingsApi.js` | §1.5 alerts/settings + §1.7 capacity-settings 분리 검토 |
| `api/userApi.js` | §1.7 `/admin/users/*` 매핑 |
| `api/companyApi.js` | §1.7 신설 (A2 합의 시점에 작성) |

---

## 5. 결정 로그

| 일자 | 결정 | 영향 |
|---|---|---|
| 2026-05-06 | 본 문서 신설 ([bk_agent_working.md §21](../bk_agent_working.md) 분석을 워킹 테이블로 승격) | Track 2 Phase 7 진입 전 본 문서가 `api/*.js` 작성 청사진 |
| 2026-05-06 | A5 Dashboard 합성을 프론트 책임으로 확정. `page_data_requirements.md §4`의 단일 `GET /dashboard/summary` 후보는 폐기 예정 | `dashboardApi.fetchSummary` Promise.all 합성 |
| 2026-05-06 | A6 재고 상태 분류는 프론트가 `metric_definitions.md` §5 기준으로 계산. 백엔드 응답 `status` 무시 | `inventoryApi`, `validityApi`에 `deriveStockStatus` 적용 |
| 2026-05-06 | 08 AI Monitoring Console Grafana 위임 → `monitoringApi.js` 미작성 (진입점 URL만) | 프론트 4계층에서 monitoring 도메인 제외 |
| 2026-05-07 | Dashboard 01 backend feedback 작성 (구 `backend_feedback_01_dashboard.md` — 2026-05-07 단일 합의서로 압축됨). 주요 결정: (1) `/dashboard/watchlist` 폐기 → `/dashboard/capacity` 흡수, (2) `/dashboard/top-items` 단일 응답 통합 (호출 7→6회), (3) Zone Summary 글로벌 endpoint `/scope/zones` 분리, (4) Scan Summary는 응답 envelope `meta`에서 글로벌 제공, (5) Capacity Alert 카드 단순화 (overstock 카운트 제거, urgent_count만), (6) Validity status 단어 충돌은 백엔드와 함께 결정 | 모든 영역 |
| 2026-05-07 | **Backend 회신 완료** + 두 feedback 문서를 단일 합의서 [backend_dashboard_agreements.md](backend_dashboard_agreements.md)로 압축. 19 합의 / 2 폐기 (envelope meta + is_stock_low — frontend 자체 처리). Swagger 배포 완료. Dashboard 행 상태 🔴 → 🟢 일괄 변경 | Dashboard 01 |

---

## 6. 다음 작업 후보

1. **A5 결정에 맞춰 `page_data_requirements.md §4` 표기 갱신** (단일 `GET /dashboard/summary` 후보 → 6 endpoint 분리 합성 후보).
2. **A1~A4 백엔드 회의 안건 문서로 분리** — 본 문서의 §2.3을 그대로 가져가 회의록/PR 코멘트 양식으로 변환.
3. **`core/normalize.js` 시그니처 확정** + 화이트리스트 후보 (보존할 snake_case 필드: `s3://...` URL 키 등) 정리.
4. **`api/alertsApi.js` D2 임시 어댑터 합의** — A1 합의 전까지 D2를 쓸지, 아니면 alerts 도메인은 mock 단계에 머물지 결정.
5. 본 문서의 🟡 행을 모두 🟢으로 옮기는 작업 (프론트 단독 결정 항목).

---

## 7. 페이지별 API 합의 / 대조 현황 (2026-05-12 갱신)

각 페이지의 `page_layout_outline.md §4 카탈로그` 상태와 backend API 대조 진척을 한눈에 추적.

| # | 페이지 | Layout 상태 | API 합의 / 대조 | 다음 액션 |
|---|---|---|---|---|
| 00-1 | Login | ✅ 구현 완료 | ✅ account §3.1 (`/auth/me` B안) | — |
| 00-2 | Password Reset Modal | ✅ 확정 | ✅ [`backend_user_management_agreements.md §3.2·§5.1`](api_feedback/agreements/backend_user_management_agreements.md) — `POST /auth/password-reset-requests` 적용 완료 (MVP 진입) | — |
| 00-3 | First Login Setup | 🔵 Post-MVP | — | — |
| 01 | Dashboard | ✅ 구현 완료 | ✅ [`backend_dashboard_agreements.md`](backend_dashboard_agreements.md) | — |
| 02-1 | SKU List | ✅ 구현 완료 | ✅ ADR-018 (inventory §3.1·§3.2) | — |
| 02-2 | SKU Detail | ✅ 구현 완료 | ✅ inventory §3.3 (ADR-018) + alerts §3.1·§3.2.A~C (ADR-019) / 🟢 trend §3.5 후순위 / ❌ alerts §3.2.D reject (title/message 자유 텍스트 유지) | trend / refill / events 영역 Phase 4 후반 |
| 02-3 | Refill Request Modal | 🟡 정책 확정 / Stitch 작성 대상 | 🟢 inventory §3.4 후순위 | Modal 작업 시점 |
| 03-1 | Zone Overview | ✅ 확정 | ⏳ [`backend_zone_request.md §3.1`](api_feedback/requests/backend_zone_request.md) | backend 회신 대기 |
| 03-2 | Zone Detail | ✅ 확정 | ⏳ [`backend_zone_request.md §3.2`](api_feedback/requests/backend_zone_request.md) | backend 회신 대기 (Section 좌표는 §3.5 Post-MVP) |
| 03-3 | Section Detail | ✅ 확정 | ⏳ [`backend_zone_request.md §3.3·§3.4`](api_feedback/requests/backend_zone_request.md) | backend 회신 대기 |
| 04 | Validity Tracking | 🟠 재설계 필요 | ❌ 대조 안 됨 | layout 확정 후 `backend_validity_request.md` 신설 |
| 05 | Alert List | 🟠 재설계 필요 | ✅ ADR-019 (status 4단계 / severity / target denormalize / pending·in_process·critical count) / 🟡 §3.3 추가 query는 Phase 5 진입 시 | layout 재설계 + Phase 5 진입 시 |
| 06 | Alert Settings | 🟠 재설계 필요 | 🟡 alerts §3.5 Phase 5 진입 시 확정 | 위와 동일 |
| 07 | Operational Stats | 🟠 재설계 필요 | ❌ 대조 안 됨 | Post-MVP 후보 검토 |
| 08 | AI Monitoring Console | 🟢 Grafana 위임 | — | frontend 진입점만 |
| 09 | Account Profile | 🟦 신규 설계 필요 | ✅ `/auth/me` (account §3.1) / ❓ `display_name` (account §3.4) 미확인 | layout 설계 + `display_name` 재확인 |
| 10 | User Management | 🟦 신규 설계 필요 | ✅ [`backend_user_management_agreements.md`](api_feedback/agreements/backend_user_management_agreements.md) (통합 합의서) — backend 4 신설 완료. Frontend 측 워크플로우 결정만 [pending §2.38](../progress/pending_design_decisions.md)로 분리 | UI 구현 진입 (pending §2.38 결정 후) |
| 11 | Company Management | 🔵 **Post-MVP 이연** (pending §2.29) | — | multi-tenant 확장 시점에 진입 |

### 7.1 갭 우선순위 (2026-05-12 갱신)

| 우선순위 | 페이지 | 현재 상태 |
|---|---|---|
| ✅ **구현 완료** | 01 Dashboard / 00-1 Login / 02-1 SKU List / 02-2 SKU Detail | Phase 3 / Phase 7 / Phase 4.1 / Phase 4.2 |
| ⏳ **회신 대기 (신규 포함)** | 03 Zone / 10 User Mgmt (`users` + `user_permissions`) / 00-2 Password Reset (`password_reset`) | 신규 요청서 2건 (`user_permissions`, `password_reset`) 회신 후 진입 |
| ❌ **Reject 대응 완료** | 02-2 관련 알림 | alerts §3.2.D: backend `title`/`message` 자유 텍스트 그대로 표시 |
| 🟢 **Phase 4 후반 / Phase 5** | 02-3 Refill / 02-2 trend·events / 05 Alert List query / 06 Alert Settings | inventory §3.4·§3.5·§3.6 + alerts §3.3·§3.5 |
| 🟡 **layout 재설계 후 진입** | 04 Validity | layout 재설계 → `backend_validity_request.md` 신설 |
| 🔵 **Post-MVP** | 07 Op Stats / 11 Company / 09 display_name 등 | pending §2.29 등 |

### 7.2 도메인별 문서 묶음 계획

> 회신 정착본은 `api_feedback/agreements/`, 회신 대기 요청서는 `api_feedback/requests/`에 분리 보관 (2026-05-13 정리).

| 문서 파일 | 커버 페이지 | 상태 |
|---|---|---|
| [`agreements/backend_dashboard_agreements.md`](api_feedback/agreements/backend_dashboard_agreements.md) | 01 Dashboard | ✅ 합의 완료 |
| [`agreements/backend_inventory_agreements.md`](api_feedback/agreements/backend_inventory_agreements.md) | 02 SKU 도메인 | ✅ ADR-018 (§3.1·§3.2·§3.3) / 🟢 §3.4·§3.5·§3.6 후순위 |
| [`agreements/backend_alerts_agreements.md`](api_feedback/agreements/backend_alerts_agreements.md) | 05 Alert + 06 Alert Settings + 02-2 관련 알림 | ✅ ADR-019 (§3.1·§3.2.A~C·§3.4·§3.6) / ❌ §3.2.D reject / 🟡 §3.3·§3.5 Phase 5 |
| [`agreements/backend_account_agreements.md`](api_feedback/agreements/backend_account_agreements.md) | 00 Auth + 09 Account Profile | ✅ §3.1 확정 / 🔵 §3.2 Post-MVP / ❓ §3.4 미확인 |
| [`requests/backend_zone_request.md`](api_feedback/requests/backend_zone_request.md) | 03 Zone (Overview / Detail / Section Detail) | ⏳ 회신 대기 |
| [`agreements/backend_user_management_agreements.md`](api_feedback/agreements/backend_user_management_agreements.md) (통합) | 10 User Management 전반 + 00-2 Password Reset + 09 Account display_name | ✅ 합의 완료 (4 신설). Frontend 측 워크플로우 결정만 pending §2.38 |
| `backend_validity_request.md` (예정) | 04 Validity Tracking | layout 확정 후 신설 |

> 회신 받은 도메인: Account / Alerts / Inventory / Dashboard. 회신 대기: Zone / User Management (통합 요청서). Validity는 layout 재설계 선행.
