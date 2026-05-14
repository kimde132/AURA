# Page Data Requirements (v2)

이 문서는 AURA v2 페이지 구현에 필요한 데이터 그룹과 필드를 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. 이전 V0/V1 산출물은 [`version_history.md`](version_history.md) 참고 (보존본은 git history).

- 이 문서는 **프론트 UI/UX 시선의 내부 카탈로그** 입니다. 페이지별 필요 필드 + API 후보 + JSON 예시를 함께 둡니다.
- 백엔드 전달용 정식 명세는 본 문서가 안정화된 후 별도 분리하거나 백엔드 요청 시점에 추출합니다. 이전 분리 문서였던 `data_specification.md`의 내용은 본 문서로 통합되었습니다.
- 화면 영역 / UI 블록 / 화면 이동 파라미터는 `page_layout_outline.md`에서 관리합니다.
- 권한별 메뉴와 접근 범위는 `role_based_ia.md`를 우선합니다.
- Capacity / Standard Qty / Safety Stock / 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다.

## 1. 공통 데이터

| 그룹 | 필드 | 설명 |
|---|---|---|
| User | `userId`, `name`, `email`, `roleCode`, `roleName` | 로그인 사용자 |
| Access Scope | `companyId`, `regionId`, `warehouseIds`, `zoneIds`, `sectionIds` | 사용자가 접근 가능한 범위 |
| Current Scope | `selectedCompanyId`, `selectedRegionId`, `selectedWarehouseId`, `selectedZoneId`, `selectedSectionId` | 화면에서 선택된 조회 범위 |
| Permission | `canInviteUser`, `canAssignPermission`, `canManageCompany`, `canRequestRefill`, `canHandleAlert` | UI 액션 권한 |
| 기간 | `preset` (today / 1w / 1m / custom), `from`, `to`, `comparisonRange` | 기간 선택과 비교 기간 |
| Header Status | `lastUpdate` (Socket.io push 기준 최신 수신 시각. MVP mock에서는 frontend 자체 박음) | "Updated 14:23" 표시용. backend 응답 필드 미요청. 새로고침 버튼 없음 |
| 상태값 공통 | 재고: `normal`, `watch`, `warning`, `critical`, `out_of_stock`, `overstock` (MVP 6단계) / Alert 처리: `pending`, `in_process`, `completed`, `cancelled` / Alert 우선순위: `low`, `medium`, `high`, `critical` / 행동: `picking`, `placing`, `abnormal` / 장비: `online`, `offline`, `degraded`, `error` | 공통 상태. 재고 `critical`은 수량 상태이고 `priority=critical`은 업무 긴급도. 임계값과 의미는 `metric_definitions.md` §5 단일 기준 |
| 이미지/파일 | `imageUrl`, `thumbnailUrl`, `downloadUrl`, `snapshotUrl` | 원본 이미지, 썸네일, 다운로드 |
| 이벤트 공통 | `eventId`, `eventType`, `occurredAt`, `beforeQty`, `afterQty`, `qtyDelta`, `snapshotUrl` | 이벤트 / Alert 공통 |

## 2. v2 페이지별 API 후보 요약

Mock / 백엔드 합의 시점에 참고할 엔드포인트 후보 테이블. 실제 엔드포인트명은 백엔드 설계에 따라 조정 가능.

| v2 페이지 | 데이터 목적 | 주요 API 후보 |
|---|---|---|
| 00 Auth | 로그인, 관리자 비밀번호 재설정 요청 | `POST /auth/login`, `POST /auth/password-reset-requests` |
| 01 Dashboard | 운영 상태 요약, drill-down 진입 | frontend `dashboardApi.fetchSummary()` 합성 (`/dashboard/inbound`, `/dashboard/outbound`, `/dashboard/validity`, `/dashboard/capacity`, `/dashboard/top-items`, `/dashboard/validity-list`) |
| 02 Inventory SKU | SKU 목록 / 상세 / 보충 요청 / 신규 입고 진입점 | `GET /inventory/stock`, `GET /inventory/batches`, `GET /inventory/events`, `POST /refill-requests` (Post-MVP 후보: `POST /inventory/inbound`) |
| 03 Zone / Section | Zone / Section 공간 상태 | `GET /inventory/zones`, `GET /inventory/zones/{zoneId}`, `GET /inventory/sections/{sectionId}` |
| 04 Validity Tracking | Lot/Batch 기반 유통기한 / FEFO | `GET /validity/items`, `GET /validity/items/{validityItemId}` |
| 05 Alert List | 조치 필요 알림 조회 / 처리 | `GET /alerts`, `PATCH /alerts/{alertId}` |
| 06 Alert Settings | 재고 / 유통기한 / 장비 / 이상 행동 기준 | `GET /alert-settings`, `PUT /alert-settings` |
| 07 Operational Stats | 운영 판단 후보 / 요청 / 통계 | `GET /operational-stats`, `GET /refill-requests`, `POST /reports` |
| 08 AI Monitoring Console | 카메라 / 장비 / 분석 서버 / 로그 | `GET /monitoring/devices`, `GET /monitoring/scan-progress`, `GET /monitoring/system-logs` |
| 09 Account Profile | 내 정보 / 비밀번호 변경 | `GET /account/me`, `PATCH /account/me`, `POST /account/password` |
| 10 User Management | 사용자 초대 / 권한 부여 | `GET /users`, `POST /users/invitations`, `PATCH /users/{userId}/permissions` |
| 11 Company Management | 고객사 / 창고 / Zone 구조 관리 | `GET /companies`, `POST /companies`, `PATCH /companies/{companyId}/scopes`, `POST /companies/{companyId}/operators` |

## 3. 00 Auth

| 그룹 | 필드 | 설명 |
|---|---|---|
| Login Request | `loginId 또는 email`, `password` | 로그인 입력 (회원가입 없음) |
| Login Response | `accessToken`, `refreshToken`, `user`, `accessScope`, `permissions` | 로그인 성공 결과 |
| Login UI State | `email`, `password`, `isPasswordVisible`, `isSubmitEnabled`, `isLoading`, `errorMessage` | 이메일 + 비밀번호 모두 입력 시에만 Sign in 활성화. 비밀번호 보기 토글 포함. 로그인 실패 시 공통 에러 메시지 |
| Reset Request | `email`, `requestedAt` | 관리자에게 비밀번호 재설정 요청 |
| Reset Status | `requestId`, `status`, `message` | 요청 접수 여부 (실제 임시 비밀번호 발급은 관리자 처리) |
| Reset Modal UI State | `email`, `isSubmitEnabled`, `isLoading`, `errorMessage`, `submitted` | 00-2 모달 상태. request state에서는 이메일 입력 후 제출, submitted state에서는 접수 완료와 Back to login 표시 |

## 4. 01 Dashboard

> **2026-05-07 정합성 갱신**: backend 합의 결과 반영 ([backend_dashboard_agreements.md](architecture/backend_dashboard_agreements.md)).
> - **Scan Summary 영역 제거** — `lastFullScanAt`은 정책 데이터라 운영자 UI에 표시 가치 적음. `updatedAt`/`dataAsOf`는 Phase 6 socket push 이벤트 timestamp가 자동 처리하므로 backend 응답 필드 미요청. MVP 단계에서는 frontend `Date.now()`로 자체 표시
> - Zone Summary는 별도 endpoint `/scope/zones`에서 글로벌 제공 (모든 페이지 ScopeSelector 공통)
> - 갱신 모델: **Socket.io push 기준 최신 수신 시각 표시**. MVP mock 단계에서는 페이지 mount 시각을 frontend `Date.now()`로 자체 기록. Dashboard 우측 상단 새로고침 버튼은 두지 않음
> - Stock Watchlist 카드는 단순화 — `urgent_count` (critical + out_of_stock) + below count + top_attention_list. Dashboard row 후보는 `stockStatus in {out_of_stock, critical, warning}`이며 긴급도순으로 최대 5개 정도만 노출. `watch`는 관찰 단계로 첫 화면 Stock Watchlist에는 표시하지 않고 SKU List / Alert List 상세 필터에서 확인. above_baseline_count / total_excess_qty 등 overstock 카운트는 본 카드에서 제거 (overstock SKU는 Capacity 카드 / SKU List 필터에서 확인, [metric_definitions §6](metric_definitions.md))
> - 명명 통일: `inboundTopItems` → `topInboundSkuList`, `increasedCount` → `deltaCount`, `withinDays` → `baseDays`
> - **2026-05-08 레이아웃 재확정**: Dashboard 첫 화면 본문은 Inbound/Outbound Top 5, Validity Top List, Stock Watchlist 3개 카드로 고정. `Recent Alerts` 별도 카드는 제외하고 05 Alert List에서 처리

| 그룹 | 필드 | 설명 |
|---|---|---|
| Period | `periodType`, `startDate`, `endDate`, `compareStartDate`, `compareEndDate`, `comparisonType` (`prev_period | none`) | 기간 및 비교 기간 |
| Inbound 카드 | `caseCount`, `unitCount`, `deltaRate` (비율 0~1+) | 선택 기간 입고 |
| Outbound 카드 | `caseCount`, `unitCount`, `deltaRate` | 선택 기간 출고 |
| Validity 카드 | `riskItemCount`, `baseDays`, `deltaCount`, status별 sub-카운트 (validity status enum 결정 후 확정) | 임박/위험 |
| Capacity 카드 | `standardCoverage` (비율 0~1+), `belowBaselineCount` | Standard Qty 대비 충족. 첫 화면 KPI는 `76% vs standard`, `8 SKUs below standard`까지만 표시 |
| Stock Watchlist 카드 | `urgentCount` (critical + out_of_stock), `belowStandardCount` (critical + out_of_stock + warning), `topAttentionList[]` | 즉시 조치 필요 SKU 요약. Dashboard row는 `out_of_stock → critical → warning` 긴급도순으로 제한 노출. `watch`는 첫 화면 제외. 클릭 시 05 Alert List(`alertType=stock_shortage` + stockStatus 필터/정렬)로 이동. UI 카드명은 `Stock Watchlist`이지만 API는 `/dashboard/capacity` 단일 호출에 통합 |
| Top 5 영역 | `topInboundSkuList[]`, `topOutboundSkuList[]` | 입고/출고 상위 SKU |
| Validity Top List | `validityTopList[]` | 유통기한 임박 batch row |

> Capacity / 상태 판정은 [metric_definitions.md](metric_definitions.md) 단일 기준을 따릅니다.
>
> **Scan Summary 영역 제거** — `lastFullScanAt` (정기 스캔 시각)은 정책 데이터로 운영자 UI에 표시 안 함. 데이터 신선도는 Socket.io push 기준 최신 수신 시각으로 표시 (MVP mock은 frontend `Date.now()`).
>
> **Zone Summary**는 글로벌 endpoint `/scope/zones`로 분리되어 모든 페이지의 ScopeSelector가 사용. Dashboard 전용 데이터 그룹 아님.

### Dashboard API 합성 기준

`01 Dashboard`에는 실제 backend 단일 endpoint `GET /dashboard/summary`가 없습니다. frontend의 `dashboardApi.fetchSummary()`가 아래 호출을 `Promise.all`로 합성해 `dashboardStore`에 넣습니다.

| 호출 | 채우는 UI |
|---|---|
| `GET /dashboard/inbound` | Inbound 카드 |
| `GET /dashboard/outbound` | Outbound 카드 |
| `GET /dashboard/validity` | Validity 카드 |
| `GET /dashboard/capacity` | Capacity 카드 + Stock Watchlist 카드 |
| `GET /dashboard/top-items` | Inbound Top 5 + Outbound Top 5 |
| `GET /dashboard/validity-list` | Validity Top List |

`GET /dashboard/watchlist`는 사용하지 않습니다. Stock Watchlist는 `/dashboard/capacity`의 `alertSummary`와 `topAttentionList`로 구성합니다. 이는 `/alerts` 목록 전체를 Dashboard에 복제하는 구조가 아니라, 재고 상태가 긴급한 SKU를 Dashboard 진입점에서 요약하는 구조입니다.

### 예시 응답 (`/dashboard/capacity` — Capacity 카드 + Stock Watchlist 카드 통합 호출)

```json
{
  "success": true,
  "data": {
    "scopeSummary": {
      "standardCoverage": 0.764,
      "belowBaselineCount": 8
    },
    "alertSummary": {
      "urgentCount": 3
    },
    "topAttentionList": [
      {
        "skuId": "SKU-002",
        "displayName": "Tylenol 500mg",
        "stockStatus": "critical",
        "currentQty": 50,
        "standardQty": 500,
        "sectionId": "sec_A3",
        "sectionName": "Sec-3",
        "zoneId": "zone_A",
        "zoneName": "A Zone"
      }
    ]
  }
}
```

Dashboard Capacity KPI는 `scopeSummary.standardCoverage`와 Dashboard 기준 `belowStandardCount`만 사용합니다. 표시 줄 구성은 `Capacity` 라벨, 큰 숫자 `76%` + 인라인 `vs standard`, 작은 보조 문장 `8 SKUs below standard`입니다. Dashboard의 `below standard`는 `stockStatus in {out_of_stock, critical, warning}`이며 `watch`는 포함하지 않습니다. Stock Watchlist row의 부족량 문구는 `standardQty - currentQty`로 프론트에서 산출해 `450 short`처럼 표시합니다. backend가 `shortageQty`를 추가 제공하더라도 Capacity KPI 기본 문구에는 노출하지 않습니다.

> **API display compatibility (2026-05-08)**: backend wire field가 `scopeSummary.belowBaselineCount` / `scope_summary.below_baseline_count`여도 Dashboard에서는 이를 `dashboardBelowStandardCount` 의미로만 사용합니다. 즉 화면의 `8 SKUs below standard`는 `warning + critical + out_of_stock`이며 `watch`를 포함하지 않습니다. 만약 backend의 `below_baseline_count`가 watch까지 포함한 광의의 below-baseline 값이면, frontend는 Dashboard Capacity KPI / Stock Watchlist summary에 이 값을 직접 쓰지 말고 status별 count 또는 `topAttentionList` 후보에서 `dashboardBelowStandardCount`로 정규화해야 합니다.

> envelope에 `meta` 필드 없음 — backend 추가 작업 X. Frontend는 Socket.io push 기준 최신 수신 시각으로 "Updated 14:23"을 표시합니다. MVP mock 단계에서는 응답 받은 시각을 `Date.now()`로 자체 기록합니다.

```text
topAttentionList 정렬 (MVP):
  1) stockStatus 위험도 (out_of_stock > critical > warning)
  2) capacityRate 작은순 (= shortageQty 큰 순) — 위험도 동일 시 더 부족한 SKU 우선
  3) row limit 적용 (권장 5개)
※ `watch`는 Dashboard 첫 화면 Stock Watchlist에서는 제외하고 SKU List / Alert List 상세 필터에서 확인합니다.
※ overstock SKU는 본 리스트에 포함하지 않음 (MVP 정책 — alert에 들어가야 확인)
※ F-002 stock_low 처리는 frontend 자체 derive (`current_qty <= 2`) — backend 별도 필드 미요청 (metric_definitions.md §11)
※ 카드 클릭 시 05 Alert List로 이동하며 `alertType=stock_shortage`와 stockStatus 필터/정렬을 자동 적용합니다. 백엔드가 `stockStatus` 필터를 제공하지 않으면 frontend-side filter로 대체합니다.
※ Alert List의 효과적 분류 / Watchlist 통합은 Post-MVP (`pending §2.x`).
```

## 5. 02 Inventory - SKU

### 02-1 SKU List

| 그룹 | 필드 | 설명 |
|---|---|---|
| 조회 조건 | `scope`, `warehouseIds`, `zoneIds`, `searchQuery`, `statusFilter`, `sortKey`, `sortOrder`, `page`, `pageSize` | 권한별 조회, 검색, 정렬, 페이지네이션 (기본 pageSize 10). SKU List toolbar의 MVP 필터는 `searchQuery`, `statusFilter`만 노출. Zone/Section은 TopBar Scope와 Location 컬럼에서 확인하고, SKU List 내부 Zone 필터는 두지 않음. **기본 정렬은 `capacityRate` 작은순(asc)** — 위험도 높은 SKU 우선. MVP sortKey 후보는 `capacityRate`, `skuId`, `currentQty` |
| Pagination | `totalCount`, `page`, `pageSize` | 페이지 처리 |
| SKU Row | `skuId`, `displayName`, `currentQty`, `capacityRate`, `locationLabel`, `status` | 목록 row. Qty는 `247`처럼 현재 수량 숫자만 표시하고, Status는 badge만 표시. 부족량/최근 변경 판단은 목록에 직접 노출하지 않고 Capacity Rate와 Detail에서 보조 |
| 위치 요약 | `skuId`, `zoneId`, `zoneName`, `sectionId`, `sectionName` | 표시용 위치 |
| Selection | `selectedSkuIds[]`, `disabledReason` | 보충 요청 활성화 기준. 다중 SKU 선택 가능, 서로 다른 Zone / Section의 SKU도 하나의 Request Refill 요청으로 전송 가능. **`status = overstock`인 SKU는 선택 불가 / Request Refill 비활성화** (`metric_definitions.md` §6). `disabledReason`은 내부 규칙/테스트용이며 화면에는 별도 문구나 tooltip을 노출하지 않음 |
| Inbound Entry | `scope` | MVP에서는 SKU List 상단 `신규 입고` 버튼 위치만 제공. 실제 입력 필드/저장 방식은 Post-MVP |

#### row 예시

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "capacityRate": 0.79,
  "locationLabel": "A Zone / Sec-1",
  "status": "warning"
}
```

### 02-2 SKU Detail

> 2026-05-09 Track 1 확정: SKU Detail은 위험도 중심 헤더, 7/30일 Stock Trend, 의미 있는 Recent Stock Events, Top 3 Validity Summary를 사용합니다. `lastUpdatedAt`은 단일 판단값으로 강조하지 않고, 화면 표시용 `lastScanLabel`/`lastScanAt` 또는 수신 시각 기반 indicator로 취급합니다.

#### 02-2 확정 표시/가공 규칙

| 항목 | 필드 / 파생값 | 규칙 |
|---|---|---|
| Hero emphasis | `stockStatus`, `capacityRate`, `currentQty`, `standardQty` | Status badge와 Capacity Rate를 1차 강조. Current/Standard는 `118 / 150`처럼 묶어서 보조 표시 |
| Location | `warehouseName`, `zoneName`, `sectionName`, `locationLabel` | 별도 KPI 카드가 아니라 hero header metadata chip/block으로 표시 |
| Last Scan indicator | `lastScanAt`, `lastEventAt`, `receivedAt`, `lastScanLabel` | DB `updatedAt` 단일값을 그대로 강조하지 않음. API fetch/socket.io push 수신 시각 또는 마지막 scan/event 시각 기반 표시값 |
| Stock Trend | `period=7d|30d`, `qtySeries[]`, `standardQty` | Chart.js line chart. Current Qty line + Standard Qty dotted threshold line. MVP는 7일/30일 toggle만 제공 |
| Recent Stock Events | `eventId`, `eventType`, `occurredAt`, `qtyDelta`, `resultQty`, `snapshotUrl`, `motionResult`, `detectedAction`, `confidence` | 최근 5~10건. inbound/outbound/manual_correction/refill_request 중심. 수량 변동 없는 정기 scan은 timeline에서 제외하고 Last Scan indicator로 처리 |
| Event Detail | `snapshotUrl`, `beforeQty`, `afterQty`, `motionLabel`, `motionDescription`, `actorLabel` | event row click 시 근거 사진 1장 + 간단한 motion 설명 + 재고 변화 요약을 보는 상세 modal/panel. 정밀 motion 분석 원시값은 MVP 화면 범위에서 제외 |
| Validity Summary | `nearestExpiryDate`, `validityItems[0..2]`, `skuId` | 임박한 Lot/Batch Top 3만 표시. View All 클릭 시 04 Validity Tracking으로 `skuId` 필터 적용 이동 |
| Detail Refill | `skuId`, `stockStatus`, `standardQty`, `currentQty` | 단일 SKU도 02-3 공통 modal 사용. `overstock`이면 Request Refill disabled |

| 그룹 | 필드 | 설명 |
|---|---|---|
| SKU 기본 | `skuId`, `displayName`, `category`, `supplier`, `uom` | 상품 메타 |
| 현재 상태 | `currentQty`, `standardQty` (내부 `baselineQty`), `shortageQty`, `stockStatus`, `actionLabel`, `lastUpdatedAt` | Standard Qty 대비 |
| 위치 | `warehouseId`, `zoneId`, `zoneName`, `sectionId`, `sectionName`, `locationLabel` | SKU 배치 위치 |
| Stock Trend | `period`, `qtySeries[]` (`date`, `qty`, `inboundQty`, `outboundQty`) | SKU List에서 제거한 최근 변화 판단을 상세에서 확인. 기간별 수량 변화 |
| Recent Stock Events | `eventId`, `eventType`, `occurredAt`, `qtyDelta`, `resultQty`, `snapshotUrl`, `changedBy` | 최근 입고/출고/스캔/수동 보정 이벤트를 타입별로 구분 |
| Validity Summary | `nearestExpiryDate`, `lotCount`, `d30Qty`, `d7Qty`, `validityItems[]` | Lot/Batch 기반 유통기한 요약 |
| 관련 Alert | `alertId`, `alertType`, `severity`, `status` | SKU 관련 조치 필요 알림 |
| 신규 입고 진입점 (F-014) | `scope` | MVP는 SKU List 상단 버튼 위치만. 실제 입력 필드와 저장 방식은 Post-MVP |

#### 예시

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "standardQty": 150,
  "shortageQty": 32,
  "stockStatus": "warning",
  "actionLabel": "needs_review",
  "locationLabel": "A Zone / Sec-1",
  "lastUpdatedAt": "14:20",
  "qtySeries": [
    { "date": "2026-04-24", "qty": 160 },
    { "date": "2026-04-30", "qty": 118 }
  ],
  "recentEvents": [
    { "eventId": "evt-001", "eventType": "pick", "occurredAt": "14:20", "qtyDelta": -12, "resultQty": 118 }
  ]
}
```

#### 02-2 추가 데이터 규칙: per-SKU/per-Batch freshness

| 항목 | 필드 / 파생값 | 규칙 |
|---|---|---|
| Page refresh time | `receivedAt`, `lastFetchedAt`, `socketReceivedAt` | 화면 전체가 언제 최신 응답/push를 받았는지 표시하는 보조 시각 |
| SKU freshness | `skuLastEventAt`, `skuLastScanAt` | SKU Detail의 `Last Scan` / `Last Event` 우선 표시값. SKU별로 서로 다를 수 있음 |
| Batch freshness | `batchUpdatedAt`, `batchLastEventAt` | Validity Summary 또는 batch detail에서만 사용. SKU 전체 freshness와 혼동하지 않음 |
| Recent inline limit | `recentEventsLimit=5` | SKU Detail 본문에는 최근 5건만 기본 노출 |
| Full event history | `eventType`, `dateFrom`, `dateTo`, `page`, `pageSize` | `View All Events` drawer/modal에서 오래된 로그까지 조회 |

> API 비교 메모: `skuLastEventAt`, `skuLastScanAt`, `batchUpdatedAt`, `batchLastEventAt`은 백엔드가 제공하면 우선 사용합니다. 다만 MVP 필수 신규 필드로 확정하지는 않습니다. 현재 문서상 근거는 MongoDB `inventory.last_scanned_at`, `inventory.last_updated_at`, `inventory_events.created_at`, `scan_items.updated_at`, MySQL `image_assets.reference_id/s3_url/created_at`입니다. Batch 개별 최신 시각은 `batches[]` 안에 `registered_at`은 있으나 `batchUpdatedAt`은 명확하지 않으므로 API 비교 시 요청 여부를 별도 판단합니다.

### 02-3 Refill Request Modal

> 2026-05-09 Track 1 확정: Request Refill modal은 스마트 제안 + 명시적 확인 방식입니다. SKU List 다중 선택과 SKU Detail 단일 SKU 진입을 같은 modal이 처리합니다.

#### 02-3 확정 표시/가공 규칙

| 항목 | 필드 / 파생값 | 규칙 |
|---|---|---|
| Entry sources | `selectedSkuIds[]`, `skuId` | SKU List 다중 선택과 SKU Detail 단일 진입을 같은 modal이 처리 |
| Selected SKU row | `skuId`, `displayName`, `locationLabel`, `currentQty`, `standardQty`, `stockStatus` | 여러 SKU일 가능성이 높으므로 리스트업 형태로 표시 |
| Suggested qty | `suggestedQty = max(standardQty - currentQty, 0)` | 요청 수량 기본값. 사용자 수정 가능 |
| Submit result | `requestId`, `status` | 성공 시 toast가 아니라 확인형 overlay/dialog 표시. OK를 눌러 닫음 |
| Disabled policy | `stockStatus === overstock` | overstock SKU는 요청 대상에서 제외. SKU Detail 버튼도 disabled |

| 그룹 | 필드 | 설명 |
|---|---|---|
| Refill Request | `requestId`, `skuIds[]`, `requestedQty`, `reason`, `requestedBy`, `requestedAt`, `status` | 현장 → 운영 관리자 보충 요청 |

### 02-4 Inbound Registration (Post-MVP 후보, MVP 미구현)

| 그룹 | 필드 | 설명 |
|---|---|---|
| Inbound Registration Request | `skuId`, `expiryDate`, `inboundQty`, `warehouseId`, `zoneId`, `sectionId`, `slotId`, `locationMemo`, `registeredBy`, `reason` | Post-MVP 후보. 바코드만 입력할지, batchId + expiration date + qty를 받을지, 일괄 입력을 둘지 별도 결정 |
| Inbound Registration Response | `inboundEventId`, `batchId`, `mergedBatchId`, `resultQty`, `eventType`, `occurredAt` | 신규 배치 생성 또는 동일 유통기한 배치 합산 결과. F-019 이벤트 로그와 연결 |
| Validation | `skuRequired`, `expiryDateRequired`, `qtyMin`, `locationRequired`, `duplicateBatchPolicy` | 필수값 / 수량 / 동일 유통기한 배치 합산 정책 |

> MVP에서는 02-1 SKU List 상단에 "신규 입고" 버튼 위치만 둡니다. 02-2 SKU Detail에서 SKU별로 하나씩 입력하는 방식은 우선 채택하지 않습니다. 실제 입력 필드, 바코드/배치/유통기한 방식, 일괄 입력 UI, 저장 후 이벤트 로그/재고 갱신 방식은 Post-MVP에서 결정합니다.

## 6. 03 Inventory - Zone / Section

Zone / Section은 공간 기반 재고 상태와 현장 이벤트 이력을 담당합니다. Section이 화면 시각화 최소 단위 (Slot은 백엔드 데이터 모델 전용).

### 03-1 Zone Overview - All Zones

> 2026-05-10 Track 1 decision: Zone Overview lower list is `Recent Zone Events`, not a duplicate stock watchlist. Zone cards carry current risk summary; the lower list carries recent zone/section activity.

| 그룹 | 필드 | 설명 |
|---|---|---|
| Zone Card | `zoneId`, `zoneName`, `sectionCount`, `status`, `belowStandardSkuCount`, `lowStockSectionCount` | 통합 보기 |
| Cross-Zone Watchlist | `zoneId`, `sectionId`, `skuId`, `displayName`, `issueType`, `currentQty`, `shortageQty`, `status` | 확인 필요 항목 |

#### Zone row 예시

```json
{
  "zoneId": "zone-a",
  "zoneName": "Zone A",
  "sectionCount": 8,
  "status": "warning",
  "belowStandardSkuCount": 3
}
```

Zone status는 포함 SKU 중 가장 높은 위험 상태를 대표 상태로 사용합니다 (`out_of_stock > critical > warning > watch > normal`, `pending §2.8`). 별도 enum을 두지 않고 `metric_definitions.md` §5의 stockStatus를 그대로 따릅니다.

### 03-2 Zone Detail - Selected Zone

| 그룹 | 필드 | 설명 |
|---|---|---|
| Zone 기본 | `zoneId`, `zoneName`, `warehouseId`, `status`, `lastUpdatedAt` | Zone 헤더 |
| Section Card | `sectionId`, `sectionName`, `x`, `y`, `width`, `height`, `currentQty`, `mainSkuId`, `status` | 2D Layout 최소 단위 |
| Layout 표시 | `sectionId`, `skuIds[]`, `skuCount`, `status`, `riskLevel` | Section 박스 최소 정보 |
| Selected Section 패널 | `sectionId`, `mainSkuId`, `mainSkuName`, `currentQty`, `standardQty`, `skuCount` | 우측 요약 |
| Recent Section Events | `eventId`, `sectionId`, `eventType`, `skuId`, `qtyDelta`, `occurredAt`, `snapshotUrl` | 하단 이벤트 |

#### Section 예시

```json
{
  "sectionId": "sec-1",
  "sectionName": "Sec-1",
  "x": 0, "y": 0, "width": 1, "height": 1,
  "status": "warning",
  "mainSkuId": "SKU-001",
  "mainSkuName": "Aspirin 500mg",
  "currentQty": 118,
  "standardQty": 150
}
```

### 03-3 Section Detail

> 2026-05-10 Track 1 decision: `Last Full Scan` is not required in MVP. `Last Updated` or latest event time is enough. `Request Refill` remains available through Section SKU List checkbox selection and the shared 02-3 modal.

| 그룹 | 필드 | 설명 |
|---|---|---|
| Section 기본 | `sectionId`, `sectionName`, `zoneId`, `zoneName`, `warehouseId`, `status`, `lastUpdatedAt` | Section 헤더 |
| 수량 상태 | `currentQty`, `standardQty`, `shortageQty`, `mainSkuId`, `mainSkuName` | 요약 카드 |
| Quantity Visualization | `unitCount`, `unitDisplayMode` | 실제 좌표가 아닌 수량 시각화 (`Quantity visualization only`) |
| Section SKU List | `skuId`, `displayName`, `currentQty`, `status` | Section 안 SKU 목록 |
| Section Events | `eventId`, `eventType`, `skuId`, `qtyDelta`, `beforeQty`, `afterQty`, `occurredAt`, `snapshotUrl`, `source` | 이벤트 (inbound / outbound / count_change / picking / placing / abnormal) |
| 행동 이벤트 | `eventId`, `sectionId`, `detectedAction`, `confidence`, `snapshotUrl` | picking / placing / abnormal |
| Snapshot | `eventId`, `snapshotUrl`, `beforeImg`, `afterImg` | 이벤트 근거 이미지 |
| Related Alerts | `alertId`, `alertType`, `description`, `priority`, `status` | 연결된 알림 |
| 장비 상태 요약 | `cameraStatus`, `streamStatus`, `lastHeartbeat` | 현장 조치 필요 장비 요약 |

Shelf, shelfCode, Bin 필드는 사용하지 않습니다. Section 내부 하위 좌표(Slot 좌표)는 화면에 노출하지 않습니다 — Slot은 백엔드 데이터 모델 전용.

## 7. 04 Validity Tracking

| 그룹 | 필드 | 설명 |
|---|---|---|
| 필터 | `searchQuery`, `baseDays`, `statusFilter`, `zoneId`, `sectionId` | 조회 조건 |
| Validity Row | `validityItemId`, `skuId`, `lotId`, `batchId`, `displayName`, `expiryDate`, `dDay`, `qty`, `locationLabel`, `status` | `SKU + Lot/Batch + expiryDate` row |
| Batch / Lot 재고 | `skuId`, `lotId`, `batchId`, `receivedAt`, `expiryDate`, `currentQty`, `zoneId`, `sectionId` | 같은 SKU 안의 다른 유통기한 묶음 |
| FEFO Signal | `skuId`, `expectedLotId`, `expectedExpiryDate`, `pickedLotId`, `pickedExpiryDate`, `violationType`, `violationAt` | 선기한 선출 |
| 촬영 원본 이미지 | `imageId`, `originalImageUrl`, `thumbnailUrl` | 장비 `shot-image` |
| 분석 서버 응답 outer (08 Grafana에서만 노출) | `scan_id`, `mode`, `section_id`, `frame_id`, `next_action`, `next_action_mm`, `reason`, `target_item_id`, `retry_target_ids`, `detected_item_count`, `read_success_count`, `read_fail_count` | 이미지 업로드 후 반환 |
| 분석 서버 응답 items[] (Cloud FastAPI 가공 후 04 row에 반영) | `item_id`, `sku`, `barcode`, `expiry_date`, `read_success`, `read_method`, `quantity`, `reason` | item 단위 판독 결과. SKU 매핑은 SSAFY 측 `products` 테이블에서 처리 |
| 검토 대기 큐 (`read_success=true & sku_identified=false`) | `scanId`, `itemId`, `barcode`, `ocrText`, `expiryDate` | 신규 상품 / 마스터 매칭 실패 후보 (F-014 입고 등록 또는 관리자 보조 흐름과 연결) |
| 수동 보정 | `expiryId`, `newExpiryDate`, `reason`, `updatedBy`, `updatedAt` | 유통기한 수동 수정 |

### 분석 서버 응답 예시 (2026-05-06 SSAFY 연동 PDF 기준)

기업측 확정 응답 (overview):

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

핵심 결정:

- 분석 서버는 `sku`를 확정하지 않습니다 — barcode + ocr_text + expiry_date raw만 반환. SKU는 SSAFY가 `products` 마스터로 매핑.
- 매핑 우선순위: barcode → ocr_text → 매칭 실패 시 `UNKNOWN`.
- `read_success` (판독 성공)와 `sku_identified` (마스터 매칭 성공)는 분리 관리. 두 boolean 조합으로 정상 SKU / 검토 대기 큐 / UNKNOWN 분류 (`pending §3.10` 참고).
- `items[]`는 Cloud FastAPI에서 Batch 단위로 가공 후 04 Validity Tracking row에 반영. 04 화면은 outer envelope을 직접 노출하지 않음 — outer는 08 Grafana에서만 노출.
- `read_method`는 목록 기본 컬럼으로 노출하지 않고 row 상세/보조 정보로 둡니다. 즉 사용자는 기본 목록에서 SKU, Batch/Lot, Expiry Date, D-day, Qty, 위치, 상태를 먼저 보고, "barcode로 읽었는지 OCR로 읽었는지"는 상세에서만 확인합니다.
- `UNKNOWN`은 `sku_identified=false` 항목입니다. 1차 운영 목록에는 섞지 않고 검토 대기 큐 또는 Grafana/관리자 보조 화면에서 처리합니다. SKU로 확정된 뒤에만 SKU List / Validity Tracking 기본 목록에 들어옵니다.

#### 04 추가 데이터 정책 확정

- `GET /expiry/batches`의 `status`를 우선 사용합니다. 프론트는 기본적으로 `normal | warning | critical | expired`를 자체 계산하지 않습니다.
- `status`가 응답에 없을 때만 임시 fallback으로 D-30 warning / D-7 critical / D-0 expired 기준을 사용할 수 있습니다.
- 기본 조회 정렬은 `sort=expiry_asc`입니다. Dashboard 진입은 전체 scope, SKU Detail 진입은 `sku_id` 필터를 함께 전달합니다.
- Batch row identity는 `validityItemId` 또는 `skuId + batchId + expiryDate`입니다.
- 목록 표시 필드는 `expiryDate`, `daysRemaining`, `displayName`, `skuId`, `batchId`, `qty`, `locationLabel`, `status`를 우선합니다.
- FEFO는 04에서 요약/신호로 사용합니다. 필요 필드는 `isPriority`, `fefoStatus`, `fefoViolationCount`, `expectedExpiryDate`, `actualExpiryDate`, `violationAt` 후보입니다. 백엔드가 `/expiry/fefo/compliance`, `/expiry/fefo/violations`, `/expiry/fefo/by-zone`로 제공하는 값을 우선 사용합니다.
- 상세 모달 전용 보조 필드는 `readMethod`, `snapshotUrl`, `ocrText`, `capturedAt`, `scanId`입니다. 목록 컬럼에는 직접 노출하지 않습니다.
- MVP에서는 유통기한/Batch 수정 필드를 사용하지 않습니다. 수동 보정은 Post-MVP 후보입니다.

## 8. 05 Alert List

| 그룹 | 필드 | 설명 |
|---|---|---|
| Alert Summary | `pendingCount`, `inProcessCount`, `completedCount`, `criticalCount` | 상단 chips |
| Alert Row | `alertId`, `alertType`, `description`, `locationLabel`, `status`, `priority`, `createdAt`, `updatedAt` | 테이블 row |
| Alert Detail | `alertId`, `type`, `sourceEventId`, `skuId`, `sectionId`, `deviceId`, `snapshotUrl`, `actionNote` | 상세 |
| 위치 정보 | `customerId`, `branchId`, `warehouseId`, `zoneId`, `sectionId` | Alert 발생 위치 |
| 재고 부족 | `skuId`, `currentQty`, `standardQty`, `shortageQty` | stock_shortage Alert |
| 유통기한 임박 | `skuId`, `lotId`, `batchId`, `expiryDate`, `dDay`, `currentQty` | validity_risk Alert |
| 장비 이상 | `deviceId`, `deviceType`, `deviceStatus`, `lastHeartbeat` | device_issue Alert |
| 이상 행동 | `eventId`, `detectedAction`, `anomalyType`, `confidence` | abnormal_access Alert |
| 재고 전후 변화 | `relatedSkuId`, `beforeQty`, `afterQty`, `qtyDelta` | Alert 연결 재고 변화 |
| Alert Evidence | `eventId`, `snapshotUrl`, `relatedSkuId`, `relatedZoneId`, `relatedSectionId` | 근거 데이터 |
| Alert Action | `status`, `handledBy`, `handledAt`, `statusBefore`, `statusAfter`, `comment` | 처리 이력 |

```text
alertType: stock_shortage / validity_risk / device_issue / abnormal_access
status:    pending / in_process / completed / cancelled
priority:  low / medium / high / critical
```

#### Alert row 예시

```json
{
  "alertId": "alert-001",
  "alertType": "stock_shortage",
  "description": "Aspirin 500mg is 32 units below target",
  "locationLabel": "A Zone / Sec-1",
  "status": "pending",
  "priority": "high",
  "createdAt": "10:42 AM",
  "skuId": "SKU-001",
  "zoneId": "zone-a",
  "sectionId": "sec-1"
}
```

## 9. 06 Alert Settings

| 그룹 | 필드 | 설명 |
|---|---|---|
| 설정 Scope | `customerId`, `branchId`, `warehouseId`, `zoneId`, `sectionId`, `skuId` | 기준 적용 범위 |
| Stock Threshold (UI 표시) | `skuId`, `productName`, `currentQty`, `standardQty`, `safetyStockQty`, `alertWhen` | SKU별 기준 수량 + 안전 재고 |
| Stock Threshold (내부) | `skuId`, `baselineQty`, `criticalQty`, `defaultSafeQty` | 내부 계산 필드 (UI 노출 자제) |
| Stock Standard Rule | `skuId`, `standardQty`, `watchRatio`, `warningRatio`, `criticalRatio`, `enabled` | 임계비 |
| 공간 보조 표시 | `sectionId`, `sectionFilledPercent` | Zone Detail 보조값 (부족 Alert 기본 기준 아님) |
| Validity Rule | `enabled`, `warningDays`, `criticalDays` | 유통기한 알림 기준 |
| Device Rule | `enabled`, `heartbeatTimeoutSec`, `streamTimeoutSec`, `collectionDelayMin` | 장비 알림 기준 |
| Abnormal Access Rule | `enabled`, `detectionRule`, `abnormalConfidenceThreshold`, `requiresAction` | 이상 행동 알림 기준 |
| Audit | `updatedBy`, `updatedAt` | 변경 이력 |

UI에는 `Standard Qty`, `Capacity Standard`, `Safety Stock`, `Below standard`, `Low capacity`, `Refill needed` 같은 조치 중심 용어를 우선합니다. `baseline`은 내부 계산용으로만 사용.

## 10. 07 Operational Stats

| 그룹 | 필드 | 설명 |
|---|---|---|
| Scope/Period | `scope`, `period`, `comparisonRange` | 조회 조건 |
| KPI 카드 | `inboundTop`, `outboundTop`, `shortageCandidates (skuCount, totalShortageQty)`, `fieldRequests (pendingCount, urgentCount)` | 상단 요약 |
| Inbound/Outbound Trend | `date`, `inboundUnits`, `outboundUnits`, `periodBuckets` | 입출고 흐름 |
| Shortage Top 3 | `skuId`, `displayName`, `shortageQty`, `repeatedCount`, `severity`, `shortageReason`, `rank` | 부족 상위 |
| Validity Risk Top 3 | `skuId`, `lotId`, `batchId`, `displayName`, `expiryDate`, `dDay`, `currentQty`, `rank` | 유통기한 위험 상위 |
| 반복 부족 SKU | `skuId`, `shortageCount`, `averageShortageQty`, `latestShortageAt` | 반복 부족 |
| 재고 소진 지표 | `skuId`, `depletionRate`, `averageDailyOutbound`, `expectedDepletionDays`, `periodBuckets` | 소진 속도 |
| 유통기한 위험 Zone | `zoneId`, `expiringCount`, `criticalCount`, `warningCount` | Zone별 위험 |
| 현장 조치 현황 | `assigneeId`, `pendingCount`, `resolvedCount`, `averageResolutionTime` | 담당자/Zone별 처리 현황 |
| Field Request | `requestId`, `title`, `requestedBy`, `skuId`, `requestedQty`, `status`, `priority`, `createdAt` | 현장 요청 목록 |
| Operational Decision Candidate | `skuId`, `signal`, `evidence`, `suggestedAction`, `status`, `ruleId`, `reasonCode` | rule-based 후보 |
| 보충/발주 후보 | `skuId`, `suggestedReplenishQty`, `reasonCode`, `suggestedAction` | 보충 검토 후보 |
| 발주 품목 (placeholder) | `skuId`, `displayName`, `requestedQty`, `orderStatus`, `apiIntegrationStatus` | MVP API 미연동 |
| 보고서 생성 | `reportId`, `scope`, `period`, `requestedBy`, `generatedAt`, `summary`, `downloadUrl`, `status` | AI 보고서 후보 |

#### 예시

```json
{
  "shortageCandidates": { "skuCount": 8, "totalShortageQty": 124 },
  "fieldRequests": { "pendingCount": 3, "urgentCount": 1 },
  "decisionCandidates": [
    {
      "skuId": "SKU-001",
      "displayName": "Aspirin 500mg",
      "signal": "repeated_shortage",
      "evidence": "3 shortages in 7 days",
      "suggestedAction": "review_refill",
      "status": "pending"
    }
  ]
}
```

## 11. 08 AI Monitoring Console — Grafana 위임

> 2026-05-06: AI / 시스템 모니터링 담당자 콘솔 (08)은 **Grafana로 위임**하기로 결정 (`pending §3.20`). frontend는 직접 패널을 설계하지 않고 진입점만 책임집니다 (외부 링크 / iframe / redirect 중 결정은 `pending §2.20`).

아래 필드는 Grafana 대시보드 데이터 소스 매핑용 참고로만 보존합니다 (백엔드/SRE 협업 항목).

| 그룹 | 필드 | 설명 |
|---|---|---|
| Camera Status | `cameraId`, `cameraName`, `zoneId`, `sectionId`, `streamStatus`, `lastHeartbeat`, `fps`, `latencyMs` | OAK-D / 카메라 상태 |
| Plotter Status | `plotterId`, `xMm`, `yMm`, `zMm`, `positionType`, `currentSectionId`, `scanStatus`, `lastMoveAt` | 플로터 위치 / 상태 |
| Scan Result outer | `scanId`, `mode`, `sectionId`, `frameId`, `nextAction`, `nextActionMm`, `reason`, `targetItemId`, `retryTargetIds`, `detectedItemCount`, `readSuccessCount`, `readFailCount` | 분석 서버 응답 outer envelope |
| Scan Result items[] | `itemId`, `sku`, `barcode`, `expiryDate`, `readSuccess`, `readMethod`, `quantity`, `reason` | item 단위 판독 결과 |
| Analysis Server | `serverStatus`, `queueSize`, `avgInferenceMs`, `errorRate` | 분석 서버 상태 |
| AI 성능 | `modelVersion`, `detectionAccuracy`, `falsePositive`, `falseNegative` | 모델 성능 지표 |
| Performance | `measuredAt`, `fps`, `latencyMs` | 처리 성능 |
| Device Telemetry | `deviceId`, `cpuUsage`, `cpuTemp`, `gpuUsage`, `memoryUsage`, `errorCode` | 장비 상태 |
| Connection | `mqttStatus`, `mqttTimeout`, `disconnectCount` | 네트워크 |
| 실패 데이터 | `rawImageUrl`, `errorLog` | 분석 실패 확인 |
| Detection / Motion Event | `eventId`, `eventType`, `occurredAt`, `cameraId`, `zoneId`, `sectionId`, `detectedAction`, `snapshotUrl`, `actionRequired` | 행동 이벤트 |
| System Log | `logId`, `timestamp`, `category`, `eventName`, `message`, `severity`, `deviceId`, `cameraId`, `modelVersion`, `requestId`, `stackTrace` | 원본 로그 |

재고 운영 데이터(skuId, currentQty, standardQty 등)와 장비 원시 상태 데이터는 분리합니다. 분석 서버 outer envelope(`scan_id`, `target_item_id`, `retry_target_ids` 등)은 04 Validity Tracking 화면에 노출되지 않으며, Grafana(08)에서만 노출됩니다.

## 12. 09 Account Profile

> 2026-05-10 Track 1 decision: keep Account Profile data minimal. Use existing auth/user fields where possible and do not request new presentation-only columns.

| 그룹 | 필드 | 설명 |
|---|---|---|
| Profile | `userId`, `name`, `email`, `roleName`, `accessScopeLabel` | 내 정보 |
| Password Change | `currentPassword`, `newPassword` | 비밀번호 변경 |
| Preferences (Post-MVP) | `language`, `theme` | 선택 설정 |

## 13. 10 User Management

> 2026-05-11 decision: 10 User Management is user-centric. It owns account creation, role assignment, active/inactive state, and zone access assignment. Current backend supports this direction with admin user APIs and `zone_permissions`. Use `Add User` / `Create User` wording for MVP because there is no separate email invitation API yet.

재고 운영 관리자(본인 Scope 이하)와 슈퍼 어드민(전체 Scope)이 접근.

| 그룹 | 필드 | 설명 |
|---|---|---|
| User Row | `userId`, `name`, `email`, `roleCode`, `roleName`, `status`, `accessScopeLabel`, `lastLoginAt` | 사용자 목록 |
| Invitation | `email`, `roleCode`, `scope`, `invitedBy`, `expiresAt` | 사용자 초대 |
| Permission Assignment | `targetUserId`, `roleCode`, `companyId`, `regionId`, `warehouseIds`, `zoneIds` | 권한 부여 |
| 권한 변경 이력 | `actionId`, `actorId`, `targetUserId`, `actionType`, `beforeRole`, `afterRole`, `changedAt` | 감사 로그 |

현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

## 14. 11 Company Management

> 2026-05-11 decision: 11 Company Management is scope/facility-centric, not the primary user assignment page. It manages company/site, warehouse, zone, and section structure. MVP/Post-MVP status: current backend has facility tables but no Company/Scope CRUD APIs, so active create/edit/delete controls are Post-MVP unless Track2 adds APIs. 10 User Management remains the source of truth for user-to-zone permission editing.

슈퍼 어드민 전용.

| 그룹 | 필드 | 설명 |
|---|---|---|
| Company | `companyId`, `companyName`, `status` | 고객사 |
| Region | `regionId`, `regionName`, `companyId` | 지역 / 지점 |
| Warehouse | `warehouseId`, `warehouseName`, `regionId` | 창고 |
| Zone | `zoneId`, `zoneName`, `warehouseId` | Zone |
| Section | `sectionId`, `sectionName`, `zoneId`, `x`, `y`, `width`, `height`, `status` | Section 구조 (좌표 포함) |
| Operator Assignment | `userId`, `companyId`, `regionIds`, `warehouseIds`, `zoneIds` | 운영 관리자 배정 |

## 15. 백엔드 확인 / 결정 필요 항목

| 항목 | 현재 상태 | 결정 / 확인 방향 |
|---|---|---|
| SKU List pagination 기본값 | `pageSize=10` 후보 | 백엔드와 확정 |
| 검색 자동완성 / Elasticsearch | 1차 확정 | MVP는 일반 API 검색 + MongoDB 텍스트 인덱스 후보, Post-MVP에서 Elasticsearch 검토 (`docs/02_시스템_아키텍처.md` §5 ADR) |
| `standardQty` 설정 주체 / 변경 이력 | 운영 관리자 후보 | Alert Settings에서 운영 관리자 수정 시 audit 필요. 내부 저장 필드는 `baselineQty` 유지 |
| `critical` ↔ `Refill needed` 관계 | 1차 확정 | 재고 `critical`은 기준 수량 20% 미만, `Refill needed`는 화면 조치 문구, `priority=critical`은 Alert 처리 긴급도 |
| Validity OCR 결과 (분석 서버 응답 schema) | 2026-05-06 SSAFY 연동 PDF로 확정 (`items[]` 단일 배열) | `read_method`는 row 상세/보조 표시. `UNKNOWN`은 기본 운영 목록에서 제외하고 검토 대기 큐/Grafana에서 처리 |
| Zone/Section 2D 좌표 | 미정 | 백엔드 제공 vs 프론트 config 관리 (`pending §2.12`) |
| Section 내부 위치 (Slot) | Slot은 백엔드 모델 전용 | `Quantity visualization only` 화면 표기. 백엔드 데이터 모델에 `slotId` 필드 추가 |
| Motion Event 반환 형식 | 후보 정리됨 | 모션 인식 팀 확정 |
| 발주 API 연동 | MVP placeholder | Post-MVP 외부 발주 API 연동 시점 확정 |
| 임시 비밀번호 발급 흐름 | 관리자 수동 처리 (MVP) | 이메일 자동 발송은 Post-MVP |
| 재고 변화 실시간 푸시 | MongoDB Change Stream + Socket.io 명시 | architecture_plan §16 Phase 6 진입 시 활성화 |
| F-014 입고 등록 | MVP 버튼 위치만 | 02-1 SKU List 상단 액션에 `신규 입고` 버튼만 배치. 실제 입력 폼, 저장 API(`POST /inventory/inbound` 후보), barcode/batch/expiry/qty 필드는 Post-MVP에서 별도 설계 (`pending §2.18`, `pending §3.18`) |

## 16. Post-MVP / 보류 후보 데이터

| 그룹 | 필드 | 설명 |
|---|---|---|
| 발주 요청 | `orderRequestId`, `skuId`, `requestedQty`, `reason`, `requestedBy`, `requestedAt` | 현장 요청 또는 시스템 후보 |
| 발주 승인 | `approvedBy`, `approvalStatus`, `approvedAt`, `rejectedReason` | 운영 관리자 승인 |
| 외부 발주 API | `externalOrderId`, `apiStatus`, `requestedPayload`, `responsePayload` | Post-MVP |
| 보고서 다운로드 | `reportId`, `generatedAt`, `downloadUrl`, `status` | 생성 / 다운로드 |
| 예측 데이터 | `skuId`, `predictedDepletionDate`, `recommendedRefillQty`, `modelVersion` | 예측 모델 도입 시 |
| OCR 확장 | `cropImageUrl`, `correctionStatus` | crop image / requiresReview는 분석 서버 응답에 미명시 (`pending §2.10`). confidence는 도입 보류 — `read_success` + `sku_identified`로 대체 (`pending §3.10`) |
| 이메일 기반 비밀번호 재설정 | `resetToken`, `expiresAt`, `email` | Post-MVP |
| F-014 입고 확장 | `barcodeScanPayload`, `mobileScanId`, `inboundApprovalStatus` | Post-MVP 바코드 스캐너 / 모바일 연동 및 승인 흐름 후보 |

## 17. AI Monitoring / OAK-D / Plotter 데이터 분리 의미

재고 화면과 AI 모니터링 콘솔은 데이터 목적이 다릅니다.

| 구분 | 필요 데이터 | 사용 화면 |
|---|---|---|
| 재고 운영 데이터 | `skuId`, `currentQty`, `standardQty`, `zoneId`, `sectionId`, `alertStatus`, `snapshotUrl` | Dashboard, Inventory, Zone, Validity, Alerts |
| 장비 원시 상태 | `cameraId`, `streamStatus`, `lastHeartbeatAt`, `fps`, `latencyMs`, `cpuUsage` | AI Monitoring Console |
| Plotter 상태 | `xMm`, `yMm`, `zMm`, `currentSectionId`, `nextAction`, `nextActionMm`, `reason` | AI Monitoring Console |
| 스캔 상태 (item 단위) | `scanId`, `mode`, `sectionId`, `frameId`, `targetItemId`, `retryTargetIds`, `detectedItemCount`, `readSuccessCount`, `readFailCount`, `items[]` | AI Monitoring Console (Grafana) |

이 분리를 명확히 해두면 백엔드에서 "운영 화면 API"와 "장비/모니터링 API"의 책임을 나누기 쉽습니다.

## 18. 2026-05-13 Operational Stats MVP data decision

This decision supersedes the older shortage/request-heavy Operational Stats model for MVP.

Current MVP data sources:

| UI area | Backend source | MVP use |
|---|---|---|
| Scope | Global TopBar scope | Reuse the app-wide scope selector. Do not duplicate scope inside this page. |
| Period | frontend date range state | Today / 7 Days / 30 Days / Month. |
| Local dropdown | supported query fields only | MVP starts with a simple zone dropdown such as `All Zones` / zone options. It is not a full filter drawer. |
| Total Picking Events | `GET /analytics/stats` | Available value. In the latest layout, picking is primarily surfaced through Top Picked SKUs rather than a separate KPI card. |
| Total Replenishment Events | `GET /analytics/stats` | Available value. In the latest layout, replenishment can remain in Recent Operational Events unless a dedicated card is added later. |
| FEFO Compliance | `GET /analytics/stats`, `GET /analytics/kpi` | Keep FEFO. Backend should align compliance rate and violation count to the selected period. |
| Inventory Accuracy | `GET /analytics/kpi` | Snapshot/latest KPI for the selected range. |
| Operational Signals | mixed analytics sources | Top card combining Top Picked SKUs and FEFO Watch. |
| Top Picked SKUs | `GET /analytics/outbound-frequency` | Current aggregation is picking-event based; label it as picked SKUs, not shipment/outbound orders. |
| FEFO Watch | `GET /analytics/stats`, `GET /analytics/kpi` | Show compliance rate, violation count, and latest issue if available. Do not use expiry countdown rows here. |
| KPI Trend | `GET /analytics/kpi` | Inventory accuracy and FEFO compliance trend. |
| SKU Consumption | `GET /analytics/consumption` | Historical consumption; do not label as velocity/forecast unless backend provides a rule. |
| Zone Activity | `GET /analytics/zone-access` | Show access count, confirmed count or derived confirmation rate, and avg dwell time. No status label in MVP. |
| Recent Operational Events | `GET /analytics/events` | Bottom event table. |
| Refill Requests | `GET /inventory/refill-requests` | Field refill request list entry. |
| Create Purchase Order | no backend call in MVP | Placeholder modal only: external purchase-order API is not connected yet. |

MVP exclusions:

- OCR accuracy / OCR quality cards are excluded from Operational Stats. OCR evidence remains in Validity detail or AI Monitoring/Grafana contexts.
- KPI change-rate badges are excluded unless backend provides a previous-period calculation aligned with Dashboard.
- Zone `OPTIMAL` / `CONGESTED` status is excluded unless backend provides `status`, `status_reason`, and thresholds.
- Active purchase-order submission is excluded. The MVP button only opens the integration-not-ready modal.
