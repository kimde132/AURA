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
| Header Status | `lastFullScanAt`, `updatedAt`, `dataAsOf` | 정기 스캔 / 화면 갱신 / 데이터 기준 시각 |
| 상태값 공통 | 재고: `normal`, `warning`, `critical`, `out_of_stock`, `overstock` (MVP 5단계, watch는 Post-MVP 재도입 후보) / Alert 처리: `pending`, `in_process`, `completed`, `cancelled` / Alert 우선순위: `low`, `medium`, `high`, `critical` / 행동: `picking`, `placing`, `abnormal` / 장비: `online`, `offline`, `degraded`, `error` | 공통 상태. 재고 `critical`은 수량 상태이고 `priority=critical`은 업무 긴급도. 임계값과 의미는 `metric_definitions.md` §5 단일 기준 |
| 이미지/파일 | `imageUrl`, `thumbnailUrl`, `downloadUrl`, `snapshotUrl` | 원본 이미지, 썸네일, 다운로드 |
| 이벤트 공통 | `eventId`, `eventType`, `occurredAt`, `beforeQty`, `afterQty`, `qtyDelta`, `snapshotUrl` | 이벤트 / Alert 공통 |

## 2. v2 페이지별 API 후보 요약

Mock / 백엔드 합의 시점에 참고할 엔드포인트 후보 테이블. 실제 엔드포인트명은 백엔드 설계에 따라 조정 가능.

| v2 페이지 | 데이터 목적 | 주요 API 후보 |
|---|---|---|
| 00 Auth | 로그인, 관리자 비밀번호 재설정 요청 | `POST /auth/login`, `POST /auth/password-reset-requests` |
| 01 Dashboard | 운영 상태 요약, drill-down 진입 | `GET /dashboard/summary` |
| 02 Inventory SKU | SKU 목록 / 상세 / 보충 요청 | `GET /inventory/skus`, `GET /inventory/skus/{skuId}`, `POST /refill-requests` |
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
| Reset Request | `email`, `requestedAt` | 관리자에게 비밀번호 재설정 요청 |
| Reset Status | `requestId`, `status`, `message` | 요청 접수 여부 (실제 임시 비밀번호 발급은 관리자 처리) |

## 4. 01 Dashboard

| 그룹 | 필드 | 설명 |
|---|---|---|
| Period | `periodType`, `startDate`, `endDate`, `compareStartDate`, `compareEndDate` | 기간 및 비교 기간 |
| Scan Summary | `lastFullScanAt`, `updatedAt`, `comparePeriodType` | 마지막 정기 스캔 / 화면 갱신 |
| Inbound 카드 | `inboundCaseCount`, `inboundUnitCount`, `inboundDeltaRate`, `inboundTopItems[]` | 선택 기간 입고 |
| Outbound 카드 | `outboundCaseCount`, `outboundUnitCount`, `outboundDeltaRate`, `outboundTopItems[]` | 선택 기간 출고 |
| Validity 카드 | `riskItemCount`, `withinDays`, `increasedCount`, `validityTopList[]` | 임박/위험 |
| Capacity 카드 | `standardCoverage`, `belowStandardSkuCount`, `aboveStandardSkuCount`, `totalShortageQty`, `totalExcessQty` | Standard Qty 대비 충족 (양방향 표시) |
| Capacity Alert 카드 | `needAttentionCount`, `outOfStockCount`, `criticalCount`, `warningCount`, `overstockCount`, `topAttentionList[]` | SKU 재고 관련 알림 요약. 클릭 시 05 Alert List(`alertType=stock_shortage` 필터)로 이동. **본 카드는 SKU 재고만 다루며, 기기/이상행동/유통기한은 Alert List 또는 Validity Top List에서 확인** |
| Zone Summary | `zoneId`, `zoneName`, `status`, `belowStandardSkuCount` | 보조 영역 |
| Alert Summary | `actionableAlertCount`, `criticalAlertCount`, `recentAlerts[]` | 조치 필요 알림 |

> Capacity / 상태 판정은 `metric_definitions.md` 단일 기준을 따릅니다.

### 예시 응답

```json
{
  "scope": {
    "customerName": "DHL",
    "regionName": "Singapore",
    "warehouseName": "Warehouse 1",
    "zoneName": "Zone A"
  },
  "lastFullScanAt": "08:00",
  "updatedAt": "14:23",
  "period": "today",
  "comparisonRange": "yesterday_close",
  "inbound": { "caseCount": 247, "unitQty": 1832, "deltaRate": 12 },
  "outbound": { "caseCount": 183, "unitQty": 904, "deltaRate": -3 },
  "validity": { "riskItemCount": 12, "baseDays": 30, "deltaCount": 3 },
  "capacity": {
    "belowStandardSkuCount": 8,
    "aboveStandardSkuCount": 2,
    "totalShortageQty": 124,
    "totalExcessQty": 32,
    "standardCoverage": 0.76
  },
  "capacityAlert": {
    "needAttentionCount": 8,
    "outOfStockCount": 1,
    "criticalCount": 2,
    "warningCount": 5,
    "overstockCount": 2,
    "topAttentionList": [
      { "skuId": "SKU-001", "displayName": "Aspirin 500mg", "stockStatus": "critical", "currentQty": 50, "standardQty": 500 }
    ]
  },
  "topInboundSkuList": [{ "skuId": "SKU-001", "displayName": "Aspirin", "unitQty": 412 }],
  "validityTopList": [
    { "skuId": "SKU-001", "displayName": "Aspirin 500mg", "zoneName": "A Zone", "sectionName": "Sec-1", "dDay": -3 }
  ]
}
```

```text
capacityAlert.topAttentionList 정렬 (MVP):
  1) stockStatus 위험도 (out_of_stock > critical > warning > overstock)
  2) capacityRate 작은순 (= shortageQty 큰 순) — 위험도 동일 시 더 부족한 SKU 우선
  3) overstock은 별도 영역으로 묶거나 리스트 후순위에 노출 (UI 결정은 layout 문서)
※ 카드 클릭 시 05 Alert List로 이동하며 `alertType=stock_shortage` 필터를 자동 적용합니다.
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
| Selection | `selectedSkuIds[]` | 보충 요청 활성화 기준. **`status = overstock`인 SKU는 선택 불가 / Request Refill 비활성화** (`metric_definitions.md` §6) |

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

> 02-2 SKU Detail의 "신규 입고" 버튼은 MVP placeholder. 클릭 시 "Post-MVP 예정" 안내 모달만 표시 (`pending §2.18`, `checklist §0.2`).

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
| 검토 대기 큐 (`read_success=true & sku_identified=false`) | `scanId`, `itemId`, `barcode`, `ocrText`, `expiryDate` | 신규 상품 후보 (Post-MVP F-014 등록 흐름과 연결) |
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
| Stock Standard Rule | `skuId`, `standardQty`, `warningRatio`, `criticalRatio`, `enabled` | 임계비 |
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
| F-014 입고 등록 | MVP placeholder, Post-MVP 실 구현 | `pending §2.18`, `checklist §0.2` |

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
| F-014 입고 등록 | `slotId`, `expiryDate`, `qty`, `inboundType` | Post-MVP 실 구현 |

## 17. AI Monitoring / OAK-D / Plotter 데이터 분리 의미

재고 화면과 AI 모니터링 콘솔은 데이터 목적이 다릅니다.

| 구분 | 필요 데이터 | 사용 화면 |
|---|---|---|
| 재고 운영 데이터 | `skuId`, `currentQty`, `standardQty`, `zoneId`, `sectionId`, `alertStatus`, `snapshotUrl` | Dashboard, Inventory, Zone, Validity, Alerts |
| 장비 원시 상태 | `cameraId`, `streamStatus`, `lastHeartbeatAt`, `fps`, `latencyMs`, `cpuUsage` | AI Monitoring Console |
| Plotter 상태 | `xMm`, `yMm`, `zMm`, `currentSectionId`, `nextAction`, `nextActionMm`, `reason` | AI Monitoring Console |
| 스캔 상태 (item 단위) | `scanId`, `mode`, `sectionId`, `frameId`, `targetItemId`, `retryTargetIds`, `detectedItemCount`, `readSuccessCount`, `readFailCount`, `items[]` | AI Monitoring Console (Grafana) |

이 분리를 명확히 해두면 백엔드에서 "운영 화면 API"와 "장비/모니터링 API"의 책임을 나누기 쉽습니다.
