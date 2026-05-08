# Page Data Requirements (v2)

이 문서는 AURA v2 페이지 구현에 필요한 데이터 그룹과 필드를 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. 11장 와이어프레임 기준의 V1 보존본은 `frontend/docs/V1/page_data_requirements_v1.md` / `frontend/docs/V1/data_specification_v1_wireframe.md`에서 확인합니다.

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
| 02 Inventory SKU | SKU 목록 / 상세 / 보충 요청 / 입고 등록 | `GET /inventory/stock`, `GET /inventory/batches`, `GET /inventory/events`, `POST /refill-requests`, `POST /inventory/inbound` |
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
| 조회 조건 | `scope`, `warehouseIds`, `zoneIds`, `searchQuery`, `statusFilter`, `sortKey`, `sortOrder`, `page`, `pageSize` | 권한별 조회, 검색, 정렬, 페이지네이션 (기본 pageSize 10). SKU List 기본 필터는 `stockStatus`, `zoneIds`, `category`, `searchQuery` 중심이며 `sectionId`는 상세 위치/Zone drill-down에서 사용. **기본 정렬은 `capacityRate` 작은순(asc)** — 위험도 높은 SKU 우선. 95%에 가까운 warning 항목은 자연스럽게 뒤로 밀려 운영 부담 분산 |
| Pagination | `totalCount`, `page`, `pageSize` | 페이지 처리 |
| SKU Row | `skuId`, `displayName`, `currentQty`, `locationLabel`, `status` | 목록 row |
| 위치 요약 | `skuId`, `zoneId`, `zoneName`, `sectionId`, `sectionName` | 표시용 위치 |
| Selection | `selectedSkuIds[]`, `disabledReason` | 보충 요청 활성화 기준. 다중 SKU 선택 가능, 서로 다른 Zone / Section의 SKU도 하나의 Request Refill 요청으로 전송 가능. **`status = overstock`인 SKU는 선택 불가 / Request Refill 비활성화** (`metric_definitions.md` §6). disabled 안내는 필요 시 tooltip 수준으로만 표시 |

#### row 예시

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "locationLabel": "A Zone / Sec-1",
  "status": "warning"
}
```

### 02-2 SKU Detail

| 그룹 | 필드 | 설명 |
|---|---|---|
| SKU 기본 | `skuId`, `displayName`, `category`, `supplier`, `uom` | 상품 메타 |
| 현재 상태 | `currentQty`, `standardQty` (내부 `baselineQty`), `shortageQty`, `stockStatus`, `actionLabel`, `lastUpdatedAt` | Standard Qty 대비 |
| 위치 | `warehouseId`, `zoneId`, `zoneName`, `sectionId`, `sectionName`, `locationLabel` | SKU 배치 위치 |
| Stock Trend | `period`, `qtySeries[]` (`date`, `qty`, `inboundQty`, `outboundQty`) | 수량 변화 |
| Recent Stock Events | `eventId`, `eventType`, `occurredAt`, `qtyDelta`, `resultQty`, `snapshotUrl`, `changedBy` | 최근 이벤트 |
| Validity Summary | `nearestExpiryDate`, `lotCount`, `d30Qty`, `d7Qty`, `validityItems[]` | Lot/Batch 기반 유통기한 요약 |
| 관련 Alert | `alertId`, `alertType`, `severity`, `status` | SKU 관련 조치 필요 알림 |
| 신규 입고 등록 (F-014) | `skuId`, `expiryDate`, `inboundQty`, `zoneId`, `sectionId`, `slotId 또는 locationMemo`, `registeredBy`, `registeredAt` | MVP 직접 입력. 신규 배치 생성 또는 동일 유통기한 배치 수량 합산 |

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

### 02-3 Refill Request Modal

| 그룹 | 필드 | 설명 |
|---|---|---|
| Refill Request | `requestId`, `skuIds[]`, `requestedQty`, `reason`, `requestedBy`, `requestedAt`, `status` | 현장 → 운영 관리자 보충 요청 |

### 02-4 Inbound Registration Modal (화면 번호는 별도 카탈로그로 추가하지 않음)

| 그룹 | 필드 | 설명 |
|---|---|---|
| Inbound Registration Request | `skuId`, `expiryDate`, `inboundQty`, `warehouseId`, `zoneId`, `sectionId`, `slotId`, `locationMemo`, `registeredBy`, `reason` | F-014 MVP 직접 입력. `slotId` 직접 입력 여부는 백엔드 모델과 합의 필요 |
| Inbound Registration Response | `inboundEventId`, `batchId`, `mergedBatchId`, `resultQty`, `eventType`, `occurredAt` | 신규 배치 생성 또는 동일 유통기한 배치 합산 결과. F-019 이벤트 로그와 연결 |
| Validation | `skuRequired`, `expiryDateRequired`, `qtyMin`, `locationRequired`, `duplicateBatchPolicy` | 필수값 / 수량 / 동일 유통기한 배치 합산 정책 |

> 02-2 SKU Detail의 "신규 입고" 버튼은 MVP에서 실제 입력 모달/패널을 엽니다. 저장 시 F-019 로그를 남기고 F-009 재고 현황을 즉시 갱신합니다. 수동 입력 직후 플로터 재촬영은 하지 않으며, 정합성 검증은 H-003 정기 순찰(Post-MVP)과 연결합니다 (`checklist §0.2`, `checklist §5.3`).

## 6. 03 Inventory - Zone / Section

Zone / Section은 공간 기반 재고 상태와 현장 이벤트 이력을 담당합니다. Section이 화면 시각화 최소 단위 (Slot은 백엔드 데이터 모델 전용).

### 03-1 Zone Overview - All Zones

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

| 그룹 | 필드 | 설명 |
|---|---|---|
| Profile | `userId`, `name`, `email`, `roleName`, `accessScopeLabel` | 내 정보 |
| Password Change | `currentPassword`, `newPassword` | 비밀번호 변경 |
| Preferences (Post-MVP) | `language`, `theme` | 선택 설정 |

## 13. 10 User Management

재고 운영 관리자(본인 Scope 이하)와 슈퍼 어드민(전체 Scope)이 접근.

| 그룹 | 필드 | 설명 |
|---|---|---|
| User Row | `userId`, `name`, `email`, `roleCode`, `roleName`, `status`, `accessScopeLabel`, `lastLoginAt` | 사용자 목록 |
| Invitation | `email`, `roleCode`, `scope`, `invitedBy`, `expiresAt` | 사용자 초대 |
| Permission Assignment | `targetUserId`, `roleCode`, `companyId`, `regionId`, `warehouseIds`, `zoneIds` | 권한 부여 |
| 권한 변경 이력 | `actionId`, `actorId`, `targetUserId`, `actionType`, `beforeRole`, `afterRole`, `changedAt` | 감사 로그 |

현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

## 14. 11 Company Management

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
| F-014 입고 등록 | MVP 직접 입력 | SKU Detail에서 입고 등록 모달/패널 진입. `POST /inventory/inbound` 후보. `slotId` 직접 입력 방식은 백엔드와 합의 필요 (`pending §2.18`, `checklist §0.2`) |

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
