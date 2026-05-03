# AURA v2 Data Specification

이 문서는 v2 페이지 번호 체계(00–11)를 기준으로 프론트엔드가 백엔드에 요청해야 하는 데이터 그룹과 API 후보를 정리한 백엔드 전달용 명세입니다. 11장 와이어프레임 이미지 기준 V1 보존본은 `frontend/docs/V1/data_specification_v1_wireframe.md`에서 확인합니다.

## 1. 데이터 명세 원칙

- 이 문서는 화면 위치나 UI 레이아웃을 설명하지 않습니다. 화면별 데이터 그룹, 주요 필드, 조회/수정 API 후보, 화면 간 이동에 필요한 식별자를 정리합니다.
- 화면별 구체적인 UI 요소와 drill-down 흐름은 `wireframe_data_specification.md`에서 관리합니다.
- 권한별 접근 범위는 `role_based_ia.md`를 기준으로 합니다.
- 공통 기준 수치와 용어는 `metric_definitions.md`를 단일 기준으로 합니다.
- `baselineQty`는 내부 계산 필드로 유지할 수 있지만, UI / 백엔드 전달에서는 가능하면 `targetQty`, `targetCoverage`, `shortageQty`, `belowTarget` 계열 표현을 우선합니다.

## 2. 공통 Scope / 권한 데이터

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| User | `userId`, `displayName`, `email`, `roleCode`, `roleName` | 로그인 사용자 |
| Access Scope | `companyId`, `regionId`, `warehouseIds`, `zoneIds`, `sectionIds` | 사용자가 접근 가능한 범위 |
| Current Scope | `selectedCompanyId`, `selectedRegionId`, `selectedWarehouseId`, `selectedZoneId` | 화면에서 선택된 범위 |
| Permission | `canInviteUser`, `canAssignPermission`, `canManageCompany`, `canRequestRefill`, `canHandleAlert` | 액션 권한 |
| Header Status | `lastFullScanAt`, `updatedAt`, `dataAsOf` | 마지막 정기 스캔 / 화면 갱신 / 데이터 기준 시각 |
| 상태값 | 재고: `normal`, `below_target`, `low_stock`, `empty` / Alert: `pending`, `in_process`, `completed`, `cancelled` / 우선순위: `low`, `medium`, `high`, `critical` / 행동: `picking`, `placing`, `abnormal` / 장비: `online`, `offline`, `degraded`, `error` | 공통 상태 |

## 3. v2 페이지별 API 요약

| v2 페이지 | 데이터 목적 | 주요 API 후보 |
|---|---|---|
| 00_auth | 로그인, 관리자 비밀번호 재설정 요청 | `POST /auth/login`, `POST /auth/password-reset-requests` |
| 01_dashboard | 운영 상태 요약, drill-down 진입 | `GET /dashboard/summary` |
| 02_inventory_sku | SKU 목록 / 상세 / 보충 요청 | `GET /inventory/skus`, `GET /inventory/skus/{skuId}`, `POST /refill-requests` |
| 03_zone | Zone / Section 공간 상태 | `GET /inventory/zones`, `GET /inventory/zones/{zoneId}`, `GET /inventory/sections/{sectionId}` |
| 04_validity_tracking | Lot/Batch 기반 유통기한 / FEFO | `GET /validity/items`, `GET /validity/items/{validityItemId}` |
| 05_alert_list | 조치 필요 알림 조회 / 처리 | `GET /alerts`, `PATCH /alerts/{alertId}` |
| 06_alert_settings | 재고 / 유통기한 / 장비 / 이상 행동 기준 | `GET /alert-settings`, `PUT /alert-settings` |
| 07_operational_stats | 운영 판단 후보 / 요청 / 통계 | `GET /operational-stats`, `GET /refill-requests`, `POST /reports` |
| 08_ai_monitoring_console | 카메라 / 장비 / 분석 서버 / 로그 | `GET /monitoring/devices`, `GET /monitoring/scan-progress`, `GET /monitoring/system-logs` |
| 09_account_profile | 내 정보 / 비밀번호 변경 | `GET /account/me`, `PATCH /account/me`, `POST /account/password` |
| 10_user_management | 사용자 초대 / 권한 부여 | `GET /users`, `POST /users/invitations`, `PATCH /users/{userId}/permissions` |
| 11_company_management | 고객사 / 창고 / Zone 구조 관리 | `GET /companies`, `POST /companies`, `PATCH /companies/{companyId}/scopes`, `POST /companies/{companyId}/operators` |

## 4. 00 Auth

### 00-1 Login

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Login Request | `email`, `password` | 회원가입 없이 초대/생성된 계정으로 로그인 |
| Login Response | `accessToken`, `refreshToken`, `user`, `accessScope`, `permissions` | 사용자 + 접근 범위 |

### 00-2 Password Reset Request

MVP에서는 이메일 재설정 링크가 아니라 관리자 재설정 요청을 남깁니다.

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Reset Request | `email`, `requestedAt` | 사용자 입력 |
| Reset Status | `requestId`, `status`, `message` | 요청 접수 상태 (실제 임시 비밀번호 발급은 관리자) |

## 5. 01 Dashboard

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Scan Summary | `lastFullScanAt`, `updatedAt`, `periodType`, `comparePeriodType` | 오늘 상태 / 이전 비교 기준 |
| Inbound Summary | `inboundCaseCount`, `inboundUnitCount`, `inboundDeltaRate`, `inboundTopItems[]` | 선택 기간 입고 |
| Outbound Summary | `outboundCaseCount`, `outboundUnitCount`, `outboundDeltaRate`, `outboundTopItems[]` | 선택 기간 출고 |
| Validity Summary | `riskItemCount`, `withinDays`, `increasedCount`, `topValidityItems[]` | 임박/위험 |
| Capacity Summary | `targetCoverage`, `belowTargetSkuCount`, `totalShortageQty`, `watchlist[]` | 기준 대비 재고 충족 |
| Alert Summary | `actionableAlertCount`, `criticalAlertCount`, `recentAlerts[]` | 조치 필요 알림 |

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
    "belowTargetSkuCount": 8,
    "totalShortageQty": 124,
    "targetCoverage": 0.76
  },
  "topInboundSkuList": [{ "skuId": "SKU-001", "displayName": "Aspirin", "unitQty": 412 }],
  "validityTopList": [
    { "skuId": "SKU-001", "displayName": "Aspirin 500mg", "zoneName": "A Zone", "sectionName": "Sec-1", "dDay": -3 }
  ],
  "stockWatchlist": [
    { "skuId": "SKU-001", "displayName": "Aspirin 500mg", "shortageQty": 32, "reason": "below_target" }
  ]
}
```

### 화면 이동 파라미터

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Inbound / Outbound Top | 02-1 SKU List | `scope`, `period`, `movementType` |
| Validity Top List | 04 Validity Tracking | `scope`, `period`, `baseDays` |
| Stock Watchlist row | 02-2 SKU Detail | `skuId`, `scope` |
| Zone 카드 | 03-2 Zone Detail | `warehouseId`, `zoneId` |

## 6. 02 Inventory SKU

### 02-1 SKU List

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| SKU Row | `skuId`, `displayName`, `currentQty`, `locationLabel`, `status` | 목록 row |
| Filter | `searchQuery`, `statusFilter`, `sortKey`, `page`, `pageSize` | 검색/필터/정렬/페이지네이션 (기본 pageSize 10) |
| Pagination | `totalCount`, `page`, `pageSize` | 페이지 처리 |
| Selection | `selectedSkuIds[]` | 보충 요청 활성화 기준 |

#### row 예시

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "locationLabel": "A Zone / Sec-1",
  "status": "below_target"
}
```

### 02-2 SKU Detail

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| SKU 기본 | `skuId`, `displayName`, `category`, `supplier`, `uom` | 상품 메타 |
| 현재 상태 | `currentQty`, `targetQty`, `shortageQty`, `status`, `lastUpdatedAt` | Target 대비 |
| 위치 | `warehouseId`, `zoneId`, `zoneName`, `sectionId`, `sectionName`, `locationLabel` | 배치 위치 |
| Stock Trend | `period`, `qtySeries[]` | 수량 변화 |
| Recent Stock Events | `eventId`, `eventType`, `occurredAt`, `qtyDelta`, `resultQty`, `snapshotUrl` | 최근 이벤트 |
| Validity Summary | `nearestExpiryDate`, `lotCount`, `d30Qty`, `d7Qty`, `validityItems[]` | Lot/Batch 요약 |

#### 예시

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "targetQty": 150,
  "shortageQty": 32,
  "status": "below_target",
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

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Refill Request | `requestId`, `skuIds[]`, `requestedQty`, `reason`, `requestedBy`, `requestedAt`, `status` | 현장 → 운영 관리자 보충 요청 |

## 7. 03 Zone / Section

### 03-1 Zone Overview - All Zones

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Zone Card | `zoneId`, `zoneName`, `sectionCount`, `status`, `belowTargetSkuCount`, `lowStockSectionCount` | 통합 보기 |
| Cross-Zone Watchlist | `zoneId`, `sectionId`, `skuId`, `displayName`, `issueType`, `currentQty`, `shortageQty`, `status` | 확인 필요 항목 |

#### Zone row 예시

```json
{
  "zoneId": "zone-a",
  "zoneName": "Zone A",
  "sectionCount": 8,
  "status": "attention_needed",
  "belowTargetSkuCount": 3
}
```

### 03-2 Zone Detail - Selected Zone

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Zone Detail | `zoneId`, `zoneName`, `warehouseId`, `status`, `lastUpdatedAt` | Zone 헤더 |
| Section Card | `sectionId`, `sectionName`, `x`, `y`, `width`, `height`, `currentQty`, `mainSkuId`, `status` | 2D Layout 최소 단위 |
| Section Event Preview | `eventId`, `sectionId`, `eventType`, `skuId`, `qtyDelta`, `occurredAt`, `snapshotUrl` | 선택 Section 최근 이벤트 |

#### Section 예시

```json
{
  "sectionId": "sec-1",
  "sectionName": "Sec-1",
  "x": 0, "y": 0, "width": 1, "height": 1,
  "status": "below_target",
  "mainSkuId": "SKU-001",
  "mainSkuName": "Aspirin 500mg",
  "currentQty": 118,
  "targetQty": 150
}
```

### 03-3 Section Detail

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Section Detail | `sectionId`, `sectionName`, `zoneId`, `currentQty`, `targetQty`, `status`, `mainSkuId`, `lastUpdatedAt` | Section 상세 |
| Quantity Visualization | `unitCount`, `unitDisplayMode` | 실제 좌표가 아닌 수량 시각화 |
| Section SKU List | `skuId`, `displayName`, `currentQty`, `status` | Section 내 SKU |
| Section Events | `eventId`, `eventType`, `skuId`, `qtyDelta`, `beforeQty`, `afterQty`, `occurredAt`, `snapshotUrl` | 이벤트 |
| Related Alerts | `alertId`, `type`, `status`, `priority`, `description` | 연결된 알림 |

Section 내부 시각화는 항상 `Quantity visualization only` 문구를 동반합니다.

## 8. 04 Validity Tracking

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Validity Row | `validityItemId`, `skuId`, `displayName`, `lotId`, `batchId`, `expiryDate`, `dDay`, `qty`, `zoneId`, `sectionId`, `status` | `SKU + Lot/Batch + expiryDate` row |
| Batch / Lot | `skuId`, `lotId`, `batchId`, `receivedAt`, `expiryDate`, `currentQty` | 다른 유통기한 묶음 |
| FEFO Signal | `expectedLotId`, `expectedExpiryDate`, `pickedLotId`, `pickedExpiryDate`, `violationType`, `violationAt` | 선기한 선출 |
| 분석 서버 응답 | `scan_id`, `mode`, `next_action`, `next_action_mm`, `reason`, `target_slot_id`, `read_success_count`, `read_fail_count` | 이미지 업로드 후 반환 |
| OCR Review (보류) | `scanId`, `imageId`, `originalImageUrl`, `cropImageUrl`, `ocrText`, `confidence`, `requiresReview` | 분석 서버 응답 확정 후 |

### 분석 서버 응답 예시

```json
{
  "scan_id": 101,
  "mode": "overview",
  "next_action": "MOVE_LEFT",
  "next_action_mm": 80,
  "reason": "retry_target_is_on_left_side",
  "target_slot_id": 2,
  "read_success_count": 7,
  "read_fail_count": 1
}
```

이 응답은 OCR 텍스트 전체가 아니라 분석 진행 상태와 다음 장비 제어 지시값입니다. SKU / 유통기한 / 수량 판독값이 별도 필드로 내려오는지는 추가 확인이 필요합니다.

## 9. 05 Alert List

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Alert Summary | `pendingCount`, `inProcessCount`, `completedCount`, `criticalCount` | 상단 chips |
| Alert Row | `alertId`, `type`, `description`, `locationLabel`, `status`, `priority`, `createdAt`, `updatedAt` | 목록 |
| Alert Detail | `alertId`, `type`, `sourceEventId`, `skuId`, `sectionId`, `deviceId`, `snapshotUrl`, `actionNote` | 상세 |
| Alert Action | `status`, `handledBy`, `handledAt`, `comment` | 확인/처리중/완료/취소 |

```text
Alert type: stock_shortage / validity_risk / device_issue / abnormal_access
Status: pending / in_process / completed / cancelled
Priority: low / medium / high / critical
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

## 10. 06 Alert Settings

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Stock Target Rule | `skuId`, `targetQty`, `warningRatio`, `criticalRatio`, `enabled` | SKU별 기준 수량 |
| Validity Rule | `warningDays`, `criticalDays`, `enabled` | D-day 기준 |
| Device Rule | `heartbeatTimeoutSec`, `streamTimeoutSec`, `collectionDelayMin`, `enabled` | 장비 기준 |
| Abnormal Access Rule | `detectionRule`, `actionRequired`, `enabled` | 이상 행동 기준 |
| Audit | `updatedBy`, `updatedAt` | 변경 이력 |

## 11. 07 Operational Stats

재고 운영 관리자 전용.

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| KPI Cards | `inboundTop`, `outboundTop`, `shortageCandidates (skuCount, totalShortageQty)`, `fieldRequests (pendingCount, urgentCount)` | 상단 요약 |
| Inbound/Outbound Trend | `date`, `inboundQty`, `outboundQty`, `periodBuckets` | 흐름 |
| Shortage Top 3 | `skuId`, `displayName`, `shortageQty`, `repeatedCount`, `severity` | 부족 상위 |
| Field Requests | `requestId`, `title`, `skuId`, `requestedBy`, `requestedAt`, `status`, `priority` | 현장 요청 |
| Decision Candidates | `skuId`, `signal`, `evidence`, `suggestedAction`, `status` | rule-based 후보 |
| Report Candidate | `reportId`, `period`, `scope`, `generatedAt`, `summary`, `downloadUrl` | 보고서 |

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

발주 API 호출은 MVP에서 placeholder. `Request Refill`, `Generate Report` 등은 진입점으로 둡니다.

## 12. 08 AI Monitoring Console

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Camera Status | `cameraId`, `cameraName`, `zoneId`, `sectionId`, `streamStatus`, `lastHeartbeat`, `fps`, `latencyMs` | OAK-D / 카메라 |
| Plotter Status | `plotterId`, `xMm`, `yMm`, `zMm`, `positionType`, `currentSectionId`, `scanStatus`, `lastMoveAt` | 플로터 |
| Scan Result | `scanId`, `mode`, `nextAction`, `nextActionMm`, `reason`, `targetSlotId`, `readSuccessCount`, `readFailCount` | 분석 서버 응답 |
| Analysis Server | `serverStatus`, `queueSize`, `avgInferenceMs`, `errorRate` | 분석 서버 상태 |
| AI Performance | `modelVersion`, `detectionAccuracy`, `falsePositive`, `falseNegative`, `averageConfidence` | 모델 성능 |
| Performance | `measuredAt`, `fps`, `latencyMs` | 처리 성능 |
| Device Telemetry | `deviceId`, `cpuUsage`, `cpuTemp`, `gpuUsage`, `memoryUsage`, `errorCode` | 장비 상태 |
| Connection | `mqttStatus`, `mqttTimeout`, `disconnectCount` | 네트워크 |
| Motion Event | `eventId`, `eventType`, `occurredAt`, `cameraId`, `zoneId`, `sectionId`, `detectedAction`, `confidence`, `snapshotUrl`, `actionRequired` | 행동 이벤트 |
| System Log | `logId`, `timestamp`, `category`, `eventName`, `message`, `severity`, `deviceId`, `cameraId`, `modelVersion`, `requestId`, `stackTrace` | 원본 로그 |

#### Motion Event 예시

```json
{
  "event_id": "evt-001",
  "event_type": "motion",
  "occurred_at": "2026-05-01T14:20:00",
  "camera_id": "oakd-a-01",
  "zone_id": "zone-a",
  "section_id": "sec-1",
  "detected_action": "picking",
  "confidence": 0.87,
  "snapshot_url": "/images/events/evt-001.jpg",
  "action_required": false
}
```

## 13. 09 Account Profile

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Profile | `userId`, `displayName`, `email`, `roleName`, `accessScopeLabel` | 내 정보 |
| Password Change | `currentPassword`, `newPassword` | 비밀번호 변경 |
| Preferences (Post-MVP) | `language`, `theme` | 선택 설정 |

## 14. 10 User Management

재고 운영 관리자와 슈퍼 어드민이 접근. 단, 운영 관리자는 본인 Scope 이하만 권한 부여 가능.

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| User Row | `userId`, `displayName`, `email`, `roleName`, `status`, `accessScopeLabel`, `lastLoginAt` | 사용자 목록 |
| Invitation | `email`, `roleCode`, `scope`, `invitedBy`, `expiresAt` | 초대 |
| Permission Assignment | `targetUserId`, `roleCode`, `companyId`, `regionId`, `warehouseIds`, `zoneIds` | 권한 부여 |
| Audit | `actionId`, `actorId`, `targetUserId`, `actionType`, `beforeRole`, `afterRole`, `createdAt` | 권한 변경 이력 |

## 15. 11 Company Management

슈퍼 어드민 전용.

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| Company | `companyId`, `companyName`, `status` | 고객사 |
| Region | `regionId`, `regionName`, `companyId` | 지역/지점 |
| Warehouse | `warehouseId`, `warehouseName`, `regionId` | 창고 |
| Zone | `zoneId`, `zoneName`, `warehouseId` | Zone |
| Section | `sectionId`, `sectionName`, `zoneId`, `x`, `y`, `width`, `height` | 좌표 포함 |
| Operator Assignment | `userId`, `companyId`, `warehouseIds`, `zoneIds` | 운영 관리자 배정 |

## 16. 백엔드 확인 / 결정 필요 항목

| 항목 | 현재 상태 | 결정 / 확인 방향 |
|---|---|---|
| SKU List pagination 기본값 | `pageSize=10` 후보 | 백엔드와 확정 |
| 검색 자동완성 / Elastic Search 도입 | 미정 | MVP 범위 확인 |
| `targetQty` 설정 주체 / 변경 이력 | 미정 | Alert Settings에서 운영 관리자 수정 시 audit 필요 |
| `critical` ↔ `refillNeeded` 관계 | 미정 | Alert priority `critical`이 곧 보충/발주 필요인지, 별도 플래그가 필요한지 |
| Validity OCR 결과 | 분석 서버 응답에 SKU/날짜/수량 텍스트 미확정 | 별도 판독 결과 필드 제공 여부 확인 |
| Zone/Section 2D 좌표 | 미정 | 백엔드 제공 vs 프론트 config 관리 |
| Section 내부 위치 | Section이 최소 단위, 내부 좌표 없음 | `Quantity visualization only`로 표시. 실제 좌표 도입 시 SKU 부피/적재 규칙 확정 필요 |
| Motion Event 반환 형식 | 후보 정리됨 | 모션 인식 팀 확정 |
| 발주 API 연동 | MVP placeholder | Post-MVP 외부 발주 API 연동 시점 확정 |
| 임시 비밀번호 발급 흐름 | 관리자 수동 처리 (MVP) | 이메일 자동 발송은 Post-MVP |

## 17. Post-MVP / 보류 후보 데이터

| 데이터 그룹 | 주요 필드 | 설명 |
|---|---|---|
| 발주 요청 | `orderRequestId`, `skuId`, `requestedQty`, `reason`, `requestedBy`, `requestedAt` | 현장 요청 또는 시스템 후보 |
| 발주 승인 | `approvedBy`, `approvalStatus`, `approvedAt`, `rejectedReason` | 운영 관리자 승인 |
| 외부 발주 API | `externalOrderId`, `apiStatus`, `requestedPayload`, `responsePayload` | Post-MVP |
| 보고서 다운로드 | `reportId`, `generatedAt`, `downloadUrl`, `status` | 생성 / 다운로드 |
| 예측 데이터 | `skuId`, `predictedDepletionDate`, `recommendedRefillQty`, `modelVersion` | 예측 모델 도입 시 |
| OCR 확장 | `confidence`, `cropImageUrl`, `correctionStatus` | 분석 서버 확정 후 |
| 이메일 기반 비밀번호 재설정 | `resetToken`, `expiresAt`, `email` | Post-MVP |

## 18. 관련 문서

- `wireframe_data_specification.md`: 화면별 UI 블록과 drill-down 흐름
- `page_data_requirements.md`: 페이지별 내부 설계용 데이터 카탈로그
- `metric_definitions.md`: Capacity / Target Qty / 상태 판정 / 알림 기준 단일 소스
- `role_based_ia.md`: 권한별 메뉴 / 데이터 접근 범위
- `pending_design_decisions.md`: 미확정 설계 기준
