# UI ↔ API 필드 매핑 (Frontend 시점)

이 문서는 **Frontend 컴포넌트 작성 시점에** UI 표시 요소가 어느 API 응답 필드로부터 오는지를 단일 표로 정리합니다.

## 다른 문서와의 관계

| 문서 | 책임 | 갱신 정책 |
|---|---|---|
| `architecture/backend_*_agreements.md` | Frontend ↔ Backend 협상/합의 **기록** | 합의 시점 박제. 사후 수정 X |
| `../../docs/99_api_design_decisions.md` | Backend 시점 결정 기록 | Backend 팀 관리 |
| **본 문서** | Frontend 컴포넌트가 받은 응답을 화면 픽셀에 박는 매핑 | 라이브 (필드/레이아웃 변경 시 본 문서 먼저 수정 → 컴포넌트 따라옴) |
| `../page_layout_outline.md` | UI 블록 위치 / 화면 구조 | 디자인 단계 |
| `../page_data_requirements.md` | 페이지별 필요 데이터 카탈로그 | 기획 단계 |

페이지 추가 시 본 문서에 §section 추가. 필드명/표시 형식이 바뀌면 본 문서가 진실 소스.

---

## 공통 규약

- **응답 envelope**: `{ success, data, message }` (snake_case)
- **변환**: `core/http.js`에서 `toCamel(data)` 통과 → 컴포넌트는 camelCase로 받음
- **수신 시각**: `receivedAt: Date.now()` 자체 기록 (M1 패턴, [api_connection_plan §3.8](api_connection_plan.md))
- **비율**: 0~1 (1.0 = 100%, 음수 가능)
- **stockStatus 6단계**: `out_of_stock` / `critical` / `warning` / `watch` / `normal` / `overstock` ([metric_definitions §5](../specs/metric_definitions.md))
- **validity status 4단계**: `expired` / `critical` / `warning` / `normal` ([backend_dashboard_agreements §1](backend_dashboard_agreements.md))
- **금액/수량 포맷**: 컴포넌트 layer에서 `toLocaleString()` 적용 (예: `1856` → `1,856`)

---

## 01 Dashboard

- 출처 합의: [backend_dashboard_agreements.md](backend_dashboard_agreements.md)
- 레이아웃: [page_layout_outline.md §6](../specs/page_layout_outline.md)
- Mock: [src/mocks/dashboardMock.js](../../src/mocks/dashboardMock.js)
- API 어댑터: [src/api/dashboardApi.js](../../src/api/dashboardApi.js)
- Store: [src/store/dashboardStore.js](../../src/store/dashboardStore.js)

### 데이터 흐름

```text
컴포넌트 mount
  → dashboardStore.fetchSummary()
    → fetchDashboardSummary() — Promise.all 6 endpoints
        • GET /dashboard/inbound
        • GET /dashboard/outbound
        • GET /dashboard/validity
        • GET /dashboard/capacity
        • GET /dashboard/top-items
        • GET /dashboard/validity-list
    → 각 응답 toCamel + receivedAt 기록
  → state.data = { inbound, outbound, validity, capacity, topItems, validityList }
  → state.receivedAt = Date.now()
```

### Updated 시각 표시 (Dashboard 헤더 우측)

| UI 표시 | 출처 |
|---|---|
| `Updated 14:23` | `state.receivedAt` — frontend가 fetch 응답 받은 시각 (M1 패턴) |

**의미**: "이 화면이 보여주는 데이터는 적힌 시각의 backend 응답 기준". 즉 `프론트가 마지막으로 fetch한 시점`. 백엔드의 실제 데이터 변경 시각과는 다름 (응답에 변경 시각 필드 미포함, [agreements §3.1](backend_dashboard_agreements.md)).

> **⚠️ Phase 6 진입 시 변경 필수**: socket.io 활성화 후 push 이벤트 수신 시각으로 `lastUpdate` 갱신해야 함. 단순 fetch 시각 → 실시간 push 수신 시각으로 의미 전환. 자세한 가이드는 [api_connection_plan.md §3.8 (M1)](api_connection_plan.md). socket 도입 시 `notificationStore`가 Date.now() 갱신 책임.

### Period 셀렉터 → API query 매핑

Dashboard 헤더 우측의 Period 토글(Today / 1 Week / 1 Month / Custom). 변경 시 `dashboardStore.fetchSummary(query)` 재호출 → 6 endpoint 새로 부름.

`buildPeriodQuery(period)` 변환 규칙 ([DashboardPage.js](../../src/components/dashboard/DashboardPage.js)):

| 활성 버튼 | `start_date` (ISO) | `end_date` (ISO) | `compare_to` |
|---|---|---|---|
| **Today** | 오늘 00:00 | 오늘 23:59 | `prev_day` |
| **1 Week** | 6일 전 00:00 | 오늘 23:59 (총 7일) | `prev_period` |
| **1 Month** | 29일 전 00:00 | 오늘 23:59 (총 30일) | `prev_period` |
| **Custom** | 9일 전 00:00 | 오늘 23:59 (1차 placeholder, 후속 작업에서 date range picker) | `prev_period` |

Backend 수신 endpoint별 query param ([backend/app/api/v1/dashboard.py](../../../backend/app/api/v1/dashboard.py)):

| Endpoint | `start_date` / `end_date` | `compare_to` | `zone_id` |
|---|---|---|---|
| `/inbound`, `/outbound` | ✅ | ✅ | ✅ |
| `/validity` | ❌ (전체 stock 기준) | ✅ | ✅ |
| `/capacity` | ❌ (현재 시점 snapshot) | ❌ | ✅ |
| `/top-items` | ✅ | ❌ | ✅ |
| `/validity-list` | ❌ | ❌ | ✅ |

> Frontend는 6 endpoint 모두 동일 query 객체 통과. backend가 받는 param만 추출 사용 — 무해한 추가 query라 schema 충돌 없음.

> Mock 모드도 period 반영함 (2026-05-08 보강): `start_date` ~ `end_date` 일자 차이를 multiplier로 사용해 inbound / outbound / top-items의 누적 수량을 일자 비례로 변동 (validity / capacity / validity-list는 snapshot이라 변동 없음).

### 4 KPI 카드 (상단)

> 2026-05-08 실 backend 응답 검증 완료. 아래 필드명은 실제 응답(snake) → toCamel 통과 후 frontend가 받는 이름.

| 카드 | 표시 요소 | 응답 필드 | endpoint |
|---|---|---|---|
| **Inbound** | `124 cases` (큰 숫자) | `inbound.cases` | `/dashboard/inbound` |
| | `1,856 units` | `inbound.units` | |
| | `+12%` (음수 가능) | `inbound.changeRate` (0~1 비율) | |
| **Outbound** | `89 cases` | `outbound.cases` | `/dashboard/outbound` |
| | `1,234 units` | `outbound.units` | |
| | `-5%` | `outbound.changeRate` | |
| **Validity** | `14 risk items` | `validity.totalRiskCount` | `/dashboard/validity` |
| | `within 30 days` | `validity.baseDays` | |
| | `+3 vs prev` | `validity.deltaCount` | |
| | sub-카운트 (선택 표시) | `validity.criticalCount` / `validity.warningCount` | |
| **Capacity** | `76%` (큰 숫자) | `capacity.scopeSummary.standardCoverage × 100` | `/dashboard/capacity` |
| | `vs standard` (인라인) | 정적 라벨 | |
| | `8 SKUs below standard` (보조) | `capacity.scopeSummary.belowBaselineCount` | |

> Sparkline은 [agreements §1](backend_dashboard_agreements.md)에서 제거됨. 막대/차트 없음. Capacity의 `76%`는 큰 숫자 + 보조 progress bar(순수 CSS, `width: 76%`) 옵션.

### 본문 카드 1: Inbound / Outbound Top 5

> 헤더의 Inbound/Outbound 토글로 활성 데이터 전환. 활성 탭 내 max quantity 대비 비율로 막대 길이 산출.

| UI 표시 (row) | 응답 필드 |
|---|---|
| rank | `topItems.inbound[i].rank` (또는 array index) |
| SKU 이름 | `topItems.inbound[i].displayName` |
| 수량 | `topItems.inbound[i].quantity` (case 단위) |
| skuId | `topItems.inbound[i].skuId` (click navigation에 사용) |

(Outbound도 동일 구조, `topItems.outbound[]` 배열)

**Row Click → 02-2 SKU Detail**, hash: `#/inventory/sku-detail?id={skuId}` ([routes.js:41](../../src/constants/routes.js#L41))

> Layout outline §6에는 "Inbound/Outbound Top → 02-1 SKU List"로 표기됐지만, 실제로는 **개별 SKU 상세 진입**이 더 직접적인 네비게이션이라 SKU Detail로 결정 (2026-05-08).

### 본문 카드 2: Validity Top List

> 실 backend 응답 검증 (2026-05-08) — row schema 단순화됨. `lot_id` / `batch_id` / `expiry_date` / `validity_item_id`는 **응답에 미포함**. Phase 4 04 Validity Tracking 페이지 row click 시 별도 endpoint로 상세 조회 예정.

| UI 표시 (row) | 응답 필드 |
|---|---|
| SKU 이름 | `validityList.items[i].displayName` |
| D-day | `validityList.items[i].daysRemaining` (음수 = expired) |
| 수량 (선택) | `validityList.items[i].batchQty` |
| 위치 | `validityList.items[i].sectionName` + `.zoneName` |
| 상태 뱃지 | `validityList.items[i].status` (`expired` / `critical` / `warning` / `normal`) |

**Click → 04 Validity Tracking**, params: `{ scope, period, baseDays, skuId }` (lot/batch 정보는 04에서 조회)

### 본문 카드 3: Stock Watchlist

> 데이터는 **`/dashboard/capacity` 단일 호출에 통합**돼 옴 (별도 `/alerts` 호출 X). 의미적으로는 alerts에서 status 필터한 결과지만, backend가 capacity 응답에 미리 박아서 줌. 자세히 [agreements §1 폐기 항목](backend_dashboard_agreements.md) (`/dashboard/watchlist` 폐기 → capacity 흡수).

| UI 표시 | 응답 필드 |
|---|---|
| `3 urgent SKUs` (헤더) | `capacity.alertSummary.urgentCount` (= out_of_stock + critical 합) |
| `8 SKUs below standard` (헤더 보조) | `capacity.scopeSummary.belowBaselineCount` (Capacity KPI와 공유) |
| **각 row** (max 5) | `capacity.topAttentionList[i]` |
| SKU 이름 | `.displayName` |
| 위치 | `.sectionName` + `.zoneName` |
| 현재/기준 수량 | `.currentQty` vs `.standardQty` |
| 부족량 — frontend 산출 | `.standardQty - .currentQty` (`450 short` 표기) |
| capacity rate (선택) | `.capacityRate` (0~1) |
| stockStatus 뱃지 | `.stockStatus` (`out_of_stock` / `critical` / `warning` / `watch`) |

**Click → 05 Alert List**, params:
```
{
  scope,
  alertType: 'stock_shortage',
  stockStatus: 'out_of_stock | critical | warning | watch'  // 위험도 정렬
}
```

### Frontend 자체 처리 (응답에 없는 필드)

| 항목 | 산출 방법 | 사유 |
|---|---|---|
| `receivedAt` | `Date.now()` (`api/dashboardApi.js`) | M1 — envelope `meta` 없음 합의 ([agreements §3.1](backend_dashboard_agreements.md)) |
| `shortageQty` | `standardQty - currentQty` (Watchlist row) | Capacity 카드 기본 문구엔 미사용 |
| F-002 stock_low | `currentQty <= 2` 별도 뱃지 derive | 의약품 도메인 사전 경고 ([agreements §3.2](backend_dashboard_agreements.md)) |
| stockStatus | derive 불필요 — backend enum 직접 제공 | D1 패턴 적용 안 함 (임계값 변경 시 backend 책임) |

---

## 00-1 Login (Phase 7 — 실 API 연동)

- 출처 합의: [backend_account_agreements.md §3.1](api_feedback/agreements/backend_account_agreements.md) (B안 `/auth/me` 신설 확정)
- 레이아웃: [page_layout_outline.md §5](../specs/page_layout_outline.md) + wireframes `00-1_login_default.png` / `00-1_login_error.png`
- 컴포넌트: [src/components/auth/LoginPage.js](../../src/components/auth/LoginPage.js)
- Store: [src/store/authStore.js](../../src/store/authStore.js)

### 데이터 흐름

```text
LoginPage submit (username, password)
  → authStore.login(username, password)
    1) POST /auth/login    → { accessToken, tokenType, expiresIn, isFirstLogin }
       → localStorage.setItem('aura.auth.token', accessToken)
    2) GET /auth/me        → { user: {userId, name, email, role}, accessScope: {siteId, zoneIds} }
       → state.user / state.accessScope 갱신
  → router.navigate('/dashboard')

새로고침 / 새 탭:
  → authStore.hydrateFromStorage()
    → localStorage 토큰 발견 시 GET /auth/me 호출 → state 복원
    → 401이면 토큰 제거 + /login redirect

Mock 모드 (VITE_USE_MOCK):
  → MOCK_ACCOUNTS 매칭 (`field`/`ops`/`admin`/`ai` × 매핑 패스워드) → state 직접 주입
  → 네트워크 호출 없음
```

### API 매핑 가능 여부

| 영역 | endpoint | 상태 |
|---|---|---|
| Login form submit | `POST /auth/login` | ✅ backend 구현됨 (ADR-004) |
| User/scope 조회 | `GET /auth/me` | ✅ ADR 없이 직접 구현 확정 (account §3.1 B안) |
| Mock 진입 | (네트워크 X) | ✅ `authStore.MOCK_ACCOUNTS` |

### UI 표시 ↔ 응답 필드

| UI 표시 | 출처 | 비고 |
|---|---|---|
| Username 입력 | (사용자 입력) | DB `users.username` 매칭 (email 아님 — pending §2.31) |
| Password 입력 | (사용자 입력) | bcrypt 검증 backend |
| 에러 "Email or password is incorrect." | HTTP 401 응답 | wireframe 정합 영문 텍스트 |
| Sidebar user profile entry — 이름 | `authStore.user.name` (← `/auth/me` user.name) | display_name 우선, 없으면 username (backend `get_me` 처리) |
| Sidebar — role 표시 | `authStore.user.role` | `super_admin` → "Super Administrator" 등 |
| TopBar scope breadcrumb (zone) | `authStore.accessScope.zoneIds` | mock에선 `MOCK_SCOPE_BY_ROLE[role].zoneIds` |

### Frontend 자체 처리

| 항목 | 산출 방법 |
|---|---|
| `customerIds`, `regionIds`, `warehouseIds` (TopBar) | mock scope에는 있음 / 실 API `/auth/me` 응답에는 `siteId + zoneIds`만 → mock 시연용. TopBar `pushLevel`이 undefined 안전 처리 |
| 자동 토큰 첨부 | `core/http.js`의 `buildHeaders()`가 모든 요청에 `Authorization: Bearer ${token}` |
| `is_first_login=true` | MVP는 무시 (layout outline §5.184) |

---

## 02-1 SKU List (Phase 4.1)

- 출처 합의: [backend_inventory_agreements.md §3.1·§3.2](api_feedback/agreements/backend_inventory_agreements.md) — ADR-018 확정
- 레이아웃: [page_layout_outline.md §02-1](../specs/page_layout_outline.md)
- Mock: [src/mocks/inventoryMock.js](../../src/mocks/inventoryMock.js)
- API 어댑터: [src/api/inventoryApi.js](../../src/api/inventoryApi.js)
- Store: [src/store/skuListStore.js](../../src/store/skuListStore.js)
- 컴포넌트: [src/components/inventory/SkuListPage.js](../../src/components/inventory/SkuListPage.js)

### 데이터 흐름

```text
mount → skuListStore.fetchList(query)
  → fetchInventoryStock(params) — GET /inventory/stock
  → state.data = { items, totalCount, page, limit }

query 구성 (toolbar / pagination):
  { page, limit: 10, sort_by, order, search?, status? }
```

### API 매핑 가능 여부

| 영역 | endpoint | 상태 |
|---|---|---|
| List 조회 | `GET /inventory/stock` | ✅ ADR-018 (§3.1 search/status/sort + §3.2 명명·필드 확정) |
| 단건 상세 | `GET /inventory/stock/{sku_id}` | ✅ ADR-018 §3.3 |
| Refill submit | `POST /refill-requests` | 🟢 §3.4 후순위 — mock만 사용 |

### UI 표시 ↔ 응답 필드 (row)

| UI 표시 | 응답 필드 | 비고 |
|---|---|---|
| SKU ID (link) | `items[i].skuId` | 클릭 → `#/inventory/sku-detail?id=...` |
| Product Name (link) | `items[i].displayName` | 동일 |
| Current Qty | `items[i].currentQty` | `toLocaleString()` |
| Capacity % | `Math.round(items[i].capacityRate * 100)` | backend가 `capacity_rate` float 제공 |
| Location | `items[i].zoneName + ' / ' + items[i].sectionName` | ADR-018 denormalize ✅ |
| Status badge | `items[i].stockStatus` (6단계 enum) | backend enum 직접 — `.bg-status-{key}` 매핑 |
| Checkbox disabled | `items[i].stockStatus === 'overstock'` | layout outline §02-1 정책 |

### Toolbar 매핑

| UI | 동작 | query 영향 |
|---|---|---|
| Search input (200ms debounce) | `params.search = value` | `?search=...` |
| Status dropdown | All 외 선택 시 `?status=critical` | csv 지원 (mock) |
| Sort by select | `params.sort_by = capacity_rate / sku_id / current_qty` | — |
| ↑/↓ 토글 | `params.order = asc / desc` | — |
| Pagination ›/‹ | `params.page` | limit 10 고정 |

### Frontend 자체 처리

| 항목 | 산출 |
|---|---|
| `stockStatusRank` (위험도 정렬) | `utils/statusDisplay.js` |
| selectedIds (multi-select) | 페이지 변경 / 필터 변경 시 reset |
| Request Refill 버튼 활성화 | `selectedIds.size > 0` |

---

## 02-2 SKU Detail (Phase 4.2)

- 출처 합의: [backend_inventory_agreements.md §3.3](api_feedback/agreements/backend_inventory_agreements.md) ADR-018 + [backend_alerts_agreements.md §3.1·§3.2.A~C](api_feedback/agreements/backend_alerts_agreements.md) ADR-019
- 레이아웃: [page_layout_outline.md §02-2](../specs/page_layout_outline.md)
- Store: [src/store/skuDetailStore.js](../../src/store/skuDetailStore.js) — `Promise.all` 2 endpoint 합성
- 컴포넌트: [src/components/inventory/SkuDetailPage.js](../../src/components/inventory/SkuDetailPage.js)

### 데이터 흐름

```text
mount(skuId) → skuDetailStore.fetchDetail(skuId)
  → Promise.all([
      fetchInventoryStockDetail(skuId),   // GET /inventory/stock/{sku_id}
      fetchAlerts({ sku_id: skuId, limit: 20 }),  // GET /alerts?sku_id=...
    ])
  → state.data = { detail, alerts }
```

### API 매핑 가능 여부

| 영역 | endpoint | 상태 |
|---|---|---|
| 단건 상세 | `GET /inventory/stock/{sku_id}` | ✅ ADR-018 §3.3 |
| 관련 알림 | `GET /alerts?sku_id=...` | ✅ ADR-019 §3.1 (sku_id query) + §3.2.A~C (status·severity·target denormalize) |
| Stock Trend chart | `GET /inventory/stock/{sku_id}/trend` (예정) | 🟢 §3.5 후순위 — placeholder만 |
| Validity Summary (Lot/Batch) | `GET /expiry/batches?sku_id=...` 추정 | placeholder만 |
| Recent Stock Events | `GET /inventory/events?sku_id=...` 추정 | placeholder만 |
| Request Refill | `POST /refill-requests` | 🟢 §3.4 후순위 — mock 사용 (02-3 modal 공유) |

### UI 표시 ↔ 응답 필드

**Hero header**:

| UI | 응답 필드 |
|---|---|
| SKU ID | `detail.skuId` |
| Product Name (h1) | `detail.displayName` |
| Status badge | `detail.stockStatus` 6단계 |
| Capacity % | `Math.round(detail.capacityRate * 100)` |
| Current / Standard Qty | `detail.currentQty` / `detail.standardQty` + `detail.uom` |
| Location chip | `detail.locationLabel` (backend 산출, ADR-018 §4) |

**SKU Information**:

| UI | 응답 필드 |
|---|---|
| Category | `detail.category` |
| Supplier | `detail.supplier` (현재 backend null — ADR-018 거부된 방향) |
| UoM | `detail.uom` |
| Safety Stock | `detail.safetyStock` |
| Last Updated | `detail.lastUpdatedAt` |

**Related Alerts** (ADR-019 schema):

| UI | 응답 필드 |
|---|---|
| Severity badge | `alerts.items[i].severity` (info/warning/critical) |
| Title (자유 텍스트) | `alerts.items[i].title` ❌ §3.2.D reject → backend 그대로 표시 |
| Message (자유 텍스트) | `alerts.items[i].message` |
| Status badge | `alerts.items[i].status` (pending/in_process/completed/cancelled) |
| created_at | `alerts.items[i].createdAt` (datetime format) |
| View all 링크 | `#/alerts?sku_id=...` (sku_id query) |

### Frontend 자체 처리

| 항목 | 산출 |
|---|---|
| `locationLabel` fallback | `detail.locationLabel || (zoneName + ' / ' + sectionName)` (mock 호환) |
| Request Refill disabled | `detail.stockStatus === 'overstock'` |

---

## 02-3 Refill Request Modal (Phase 4.3)

- 출처 합의: [backend_inventory_agreements.md §3.4](api_feedback/agreements/backend_inventory_agreements.md) — 🟢 후순위 (mock 사용)
- 레이아웃: [page_layout_outline.md §02-3](../specs/page_layout_outline.md)
- 컴포넌트: [src/components/inventory/RefillRequestModal.js](../../src/components/inventory/RefillRequestModal.js) (self-contained 공통 모듈)

### 데이터 흐름

```text
SKU List 또는 SKU Detail의 "Request Refill" 클릭
  → openRefillModal(items[]) — 선택된 SKU 정보 전달
  → modal 안 input value DOM 직접 읽기 (state sync 단순화)
  → Submit → createRefillRequest({ items: [{sku_id, requested_qty}], reason? })
    → mock: refill_request_id / submitted_at / items_count 응답
  → 성공 시 confirmation overlay (Account Created 패턴)
```

### API 매핑 가능 여부

| 영역 | endpoint | 상태 |
|---|---|---|
| Refill 제출 | `POST /refill-requests` | 🟢 §3.4 후순위 — mock만. 실 API endpoint 미정 (회신 후 path 확정) |
| Refill 목록 (Field Requests) | `GET /refill-requests` | 🟢 §3.6 후순위 — Phase 5 운영 화면에서 |

### UI 표시 (선택된 SKU)

| UI | 출처 |
|---|---|
| SKU ID / Product Name | 호출자(SkuListPage / SkuDetailPage)가 전달 |
| Location | `items[i].locationLabel` |
| Current / Standard Qty | `items[i].currentQty / standardQty` |
| Suggested Request Qty | `max(standardQty - currentQty, 0)` (frontend 산출) |

### Submit payload (backend schema 미확정)

```js
POST /refill-requests
{
  items: [{ sku_id: '...', requested_qty: 0 }, ...],
  reason: '...' // optional
}
```

응답 schema (mock):
```
{ refill_request_id, submitted_at, items_count, status: 'pending' }
```

---

## 10 User Management (Phase 2 진행 중)

- 출처 합의: [backend_user_management_agreements.md](api_feedback/agreements/backend_user_management_agreements.md) (통합 합의서) — backend 4 신설 완료 (reset-password / password-reset-requests / display_name / 큐 endpoint). Frontend 측 워크플로우 결정 [pending §2.38](../progress/pending_design_decisions.md)
- 레이아웃: [page_layout_outline.md §15](../specs/page_layout_outline.md) + wireframes `10-1_user_list_*.png` / `10-2_add_user_modal_*.png`
- Mock: [src/mocks/usersMock.js](../../src/mocks/usersMock.js) (11명 user + zone_permissions + reset request 1건)
- API 어댑터: [src/api/usersApi.js](../../src/api/usersApi.js)
- Store: [src/store/usersStore.js](../../src/store/usersStore.js)
- 컴포넌트: [src/components/users/UserListPage.js](../../src/components/users/UserListPage.js) + 4 modal

### 데이터 흐름

```text
mount → usersStore.fetchList() → GET /admin/users → state.list.items

row click → usersStore.selectUser(userId)
  → Promise.all([
      GET /admin/users/{id}/permissions     // zone 권한
      GET /admin/users/{id}/reset-password-requests  // pending reset (옵션 C, 신설 예정)
    ])
  → state.selected = { userId, permissions, resetRequests, ... }

작업 modal들:
  • Add User      → POST /admin/users (+ POST /admin/users/{id}/permissions if zone_ids)
  • Edit User     → PATCH /admin/users/{id} { email }
  • Edit Zone Access → POST /admin/users/{id}/permissions (added) + DELETE per zone (removed)
  • Reset Password → POST /admin/users/{id}/reset-password (⏳ 신설 요청)
  • Disable/Enable → PATCH /admin/users/{id} { is_active }
```

### API 매핑 가능 여부

| 영역 | endpoint | 상태 |
|---|---|---|
| List 조회 | `GET /admin/users` | ✅ backend 구현됨 |
| 단건 권한 조회 | `GET /admin/users/{id}/permissions` | ✅ backend 구현됨 |
| Pending reset 조회 | `GET /admin/users/{id}/reset-password-requests` | ⏳ §3.4 옵션 C — backend 담당자 신설 의향, 미구현 |
| Create | `POST /admin/users` | ✅ backend 구현됨 (temp_password 자동 발급) |
| Update | `PATCH /admin/users/{id}` | ✅ backend 구현됨 (email / is_active만 — pending §2.36) |
| Zone grant | `POST /admin/users/{id}/permissions` | ✅ backend 구현됨 |
| Zone revoke | `DELETE /admin/users/{id}/permissions/{zone_id}` | ✅ backend 구현됨 |
| Reset password | `POST /admin/users/{id}/reset-password` | ⏳ §3.1 신설 요청 (🔴 즉시) — backend 미구현 |
| Self-service reset 큐 등록 | `POST /auth/password-reset-requests` | 🔵 §3.2 Post-MVP |

### UI 표시 ↔ 응답 필드

**List row**:

| UI | 응답 필드 |
|---|---|
| Avatar initials | `items[i].username.slice(0,2).toUpperCase()` (frontend 산출) |
| Username (큰 글씨) | `items[i].username` |
| Short ID | `items[i].userId.replace(/^user-/, '')` (frontend 산출) |
| Role 표시 | `items[i].role` → label 매핑 (`field_manager` → "Field Manager") |
| Status badge | `items[i].isActive ? 'Active' : 'Disabled'` |

**Detail panel (Hana Lee 등 선택 후)**:

| UI | 출처 |
|---|---|
| Pending reset strip | `selected.resetRequests.items.some(r => r.status === 'pending')` |
| Account Details (Username/Email/Last Login/Created At) | `list.items[i]` 그대로 |
| Scope Access — Zone chips | `selected.permissions.zonePermissions[].zoneName` |
| Edit User / Edit Zone Access / Disable User 버튼 | 각 modal trigger |

**KPI 4 cards** — frontend 산출 (list 전체 기반):

| KPI | 산출 |
|---|---|
| Active Users | `list.items.filter(u => u.isActive).length` |
| Disabled | `list.items.filter(u => !u.isActive).length` |
| Ops Managers | `list.items.filter(u => u.role === 'ops_manager').length` |
| Field Managers | `list.items.filter(u => u.role === 'field_manager').length` |

### Modal 별 동작

| Modal | 호출 chain | 응답 처리 |
|---|---|---|
| Add User | `POST /admin/users` + (조건부) `POST /admin/users/{id}/permissions` | Account Created — `username`, `temporaryPassword` 표시 + Copy 버튼 |
| Edit User | `PATCH /admin/users/{id}` { email } | 성공 시 close → list + selected refresh |
| Edit Zone Access | added → `POST /admin/users/{id}/permissions` { zone_ids } / removed → `DELETE` per zone | refreshSelected |
| Reset Password | `POST /admin/users/{id}/reset-password` (⏳) — mock 응답 | TempPasswordModal — temp password 표시 + Copy |
| Disable / Enable | `PATCH /admin/users/{id}` { is_active } | 현재 `window.confirm` 임시 (Phase 2 #4에서 정식 modal로) |

### Frontend 자체 처리

| 항목 | 산출 |
|---|---|
| KPI 4 cards | list 전체 filter (전체 카운트 기준) |
| Pending reset strip 표시 | `selected.resetRequests.items.some(r => r.status === 'pending')` |
| Warehouse → zone_ids[] expand | Ops Manager scope picker (backend §4.4) — 단일 warehouse 가정. 체크 시 zone 일괄 토글 |
| Role 분기 — Warehouse UI | field_manager: warehouse label만 / ops_manager: warehouse checkbox / super_admin·ai_monitor: 전체 비활성 |
| Disable confirmation | `window.confirm` (Phase 2 #4에서 modal 교체 예정) |
| temp password Copy | `navigator.clipboard.writeText()` |

---

## 추가 예정 페이지 § (placeholder)

페이지 컴포넌트 작업 진입 시점에 §section 추가:

- §03 Zone Overview / Zone Detail / Section Detail
- §04 Validity Tracking
- §05 Alert List
- §06 Alert Settings
- §07 Operational Stats
- §09 Account Profile
- §11 Company Management — Post-MVP 이연 ([pending §2.29](../progress/pending_design_decisions.md))

08 AI Monitoring (Grafana 위임)은 본 문서 대상 아님.
