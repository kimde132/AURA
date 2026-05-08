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
- **stockStatus 6단계**: `out_of_stock` / `critical` / `warning` / `watch` / `normal` / `overstock` ([metric_definitions §5](../metric_definitions.md))
- **validity status 4단계**: `expired` / `critical` / `warning` / `normal` ([backend_dashboard_agreements §1](backend_dashboard_agreements.md))
- **금액/수량 포맷**: 컴포넌트 layer에서 `toLocaleString()` 적용 (예: `1856` → `1,856`)

---

## 01 Dashboard

- 출처 합의: [backend_dashboard_agreements.md](backend_dashboard_agreements.md)
- 레이아웃: [page_layout_outline.md §6](../page_layout_outline.md)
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

### TopBar 헤더

| UI 표시 | 출처 |
|---|---|
| `Updated 14:23` | `state.receivedAt` — Date.now() 자체 기록 (M1) |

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

| UI 표시 (row) | 응답 필드 |
|---|---|
| rank | `topItems.inbound[i].rank` |
| SKU 이름 | `topItems.inbound[i].displayName` |
| 수량 | `topItems.inbound[i].quantity` (case 단위) |

(Outbound도 동일 구조, `topItems.outbound[]` 배열)

**Click → 02-1 SKU List**, params: `{ scope, period, movementType: 'inbound' | 'outbound' }`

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

## 추가 예정 페이지 § (placeholder)

페이지 컴포넌트 작업 진입 시점에 §section 추가:

- §02 SKU List / Detail / Refill Request
- §03 Zone Overview / Zone Detail / Section Detail
- §04 Validity Tracking
- §05 Alert List
- §06 Alert Settings
- §07 Operational Stats
- §09 Account Profile
- §10 User Management
- §11 Company Management

00 Auth, 08 AI Monitoring (Grafana 위임)은 본 문서 대상 아님.
