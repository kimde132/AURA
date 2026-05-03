# AURA v2 Wireframe / Page Specification

이 문서는 AURA v2 페이지 번호 체계(00–11)를 기준으로 각 화면의 목적, 주요 UI 블록, 필요한 데이터, drill-down 흐름을 설명합니다. 11장 와이어프레임 이미지 기준 V1 보존본은 `frontend/docs/V1/wireframe_data_specification_v1.md`에서 확인합니다.

## 1. 문서 목적

- Stitch / Figma로 v2 화면을 다시 생성하기 위한 페이지별 설계 기준입니다.
- API 필드 / 응답 형식의 상세 명세는 `data_specification.md`에서 관리합니다.
- 권한별 메뉴와 Scope는 `role_based_ia.md`를 우선합니다.
- 아직 확정되지 않은 기준은 `pending_design_decisions.md`에 남깁니다.
- Capacity / Target Qty / 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다.

## 2. 공통 화면 프레임

```text
공통 프레임
├─ Left Sidebar
│  ├─ AURA 로고 / 서비스명
│  ├─ 역할별 메뉴
│  └─ 좌측 하단 사용자 정보 (Account Profile 진입)
├─ Top Bar (노란 헤더)
│  ├─ Scope breadcrumb (예: DHL > Singapore > Warehouse 1 > Zone A)
│  ├─ Last full scan / Updated 시각
│  └─ 언어 / 테마 / 알림 / 사용자 메뉴
└─ Content
   ├─ 굵은 검정 페이지명 (예: SKU List, Zone Status Overview, Alert List)
   ├─ 필터 / Scope 선택 / 액션 버튼
   └─ 페이지별 본문
```

상단 Scope breadcrumb는 고객사 > 지역 > 창고 > Zone의 데이터 접근 범위를 의미합니다. 우측 상단 상태 문구는 `Last full scan 08:00 · Updated 14:23`처럼 마지막 정기 스캔 / 화면 데이터 갱신 시각을 표시합니다.

## 3. 권한별 메뉴 프레임

### 현장 재고 관리자

```text
Dashboard
Inventory ├─ SKU List / └─ Zone Detail
Validity Tracking
Alerts ├─ Alert List / └─ Alert Settings
Account Profile
```

담당 창고 1개 안의 전체 또는 일부 Zone만 조회.

### 재고 운영 관리자

```text
Dashboard
Inventory ├─ SKU List / └─ Zone Detail
Validity Tracking
Operational Stats
Alerts ├─ Alert List / └─ Alert Settings
User Management
Account Profile
```

할당 고객사 안에서 여러 창고/Zone 선택 가능. User Management는 본인 Scope 이하만.

### 슈퍼 어드민

```text
User Management
Company Management
Account Profile
```

운영 화면 직접 사용은 후순위. 필요 시 `View as Operator`로 별도 검토.

### AI / 시스템 모니터링 담당자

```text
AI Monitoring Console
Account Profile
```

재고 업무 화면과 분리된 독립 콘솔.

## 4. v2 페이지 카탈로그

| 번호 | 페이지 | 주 사용자 | 상태 |
|---|---|---|---|
| 00-1 | Login | 공통 | v2 설계 필요 |
| 00-2 | Password Reset Request | 공통 | v2 설계 필요 |
| 00-3 | First Login Setup | 공통 | Post-MVP 후보 |
| 01-1 | Dashboard - Field Manager | 현장 재고 관리자 | 재설계 필요 |
| 01-2 | Dashboard - Ops Manager | 재고 운영 관리자 | 재설계 필요 |
| 02-1 | SKU List | 현장 / 운영 | 재설계 필요 |
| 02-2 | SKU Detail | 현장 / 운영 | 재설계 필요 |
| 02-3 | Refill Request Modal | 현장 / 운영 | 재설계 필요 |
| 03-1 | Zone Overview - All Zones | 운영 중심 | 재설계 필요 |
| 03-2 | Zone Detail - Selected Zone | 현장 / 운영 | 재설계 필요 |
| 03-3 | Section Detail | 현장 / 운영 | 재설계 필요 |
| 04 | Validity Tracking | 현장 / 운영 | 재설계 필요 |
| 05 | Alert List | 현장 / 운영 | 재설계 필요 |
| 06 | Alert Settings | 현장 / 운영 | 재설계 필요 |
| 07 | Operational Stats | 운영 | 재설계 필요 |
| 08 | AI Monitoring Console | 모니터링 담당자 | 재설계 필요 |
| 09 | Account Profile | 공통 | 신규 설계 필요 |
| 10 | User Management | 운영 / Super Admin | 신규 설계 필요 |
| 11 | Company Management | Super Admin | 신규 설계 필요 |

## 5. 00 Auth

### 00-1 Login

```text
Login
├─ AURA 로고 / 서비스명
├─ login id (email) input
├─ password input
├─ 로그인 버튼
└─ 관리자에게 재설정 요청 버튼
```

회원가입 버튼은 두지 않습니다. 계정은 슈퍼 어드민 또는 재고 운영 관리자가 초대/생성합니다.

필요 데이터: `loginId 또는 email`, `password`, 로그인 응답으로 `accessToken`, `refreshToken`, `user`, `accessScope`, `permissions`.

### 00-2 Password Reset Request Modal

```text
Password Reset Request Modal
├─ email input
├─ 관리자에게 재설정 요청 버튼
└─ 안내 문구
```

MVP에서는 이메일 재설정 링크가 아니라 관리자 재설정 요청 팝업입니다. 필요 데이터: `email`, `requestedAt`. 응답: `requestId`, `status`, `message`. 임시 비밀번호 발급은 관리자가 처리하고 사용자는 09 Account Profile에서 비밀번호를 변경합니다.

### 00-3 First Login Setup

MVP에서는 사용하지 않습니다. Post-MVP 후보로 둡니다.

## 6. 01 Dashboard

Dashboard는 각 업무 페이지로 진입하는 요약 허브입니다.

```text
Dashboard
├─ 기간 선택: Today / 1 Week / 1 Month / Custom
├─ Last full scan / Updated 시각
├─ Inbound 카드 (caseCount, unitQty, deltaRate)
├─ Outbound 카드 (caseCount, unitQty, deltaRate)
├─ Validity 카드 (riskItemCount, withinDays, deltaCount)
├─ Capacity 카드 (belowTargetSkuCount, totalShortageQty, targetCoverage)
├─ Inbound / Outbound Top 5
├─ Validity Top List
└─ Stock Watchlist
```

### 데이터 표시 / 비교 기준

| 선택 기간 | 현재 기준 | 비교 기준 |
|---|---|---|
| Today | 오늘 최신 배치/스캔 상태 | 어제 마감 상태 |
| 1 Week | 최근 7일 | 그 이전 7일 또는 같은 요일 4주 평균 |
| 1 Month | 최근 1개월 | 그 이전 1개월 |
| Custom | 선택 기간 | 직전 동일 길이 기간 |

Dashboard는 실시간 카운터가 아니라 정기 스캔 + 이벤트 갱신 기준 상태 화면입니다.

### 카드별 데이터 / 의미

#### Inbound / Outbound 카드

- 필요 필드: `caseCount`, `unitQty`, `deltaRate`, `topSkuList`.
- 클릭 → SKU List에서 해당 movement 기준 SKU 확인.

#### Validity 카드

- 필요 필드: `riskItemCount`, `baseDays`, `deltaCount`, `topValidityItems`.
- 클릭 → 04 Validity Tracking.

#### Capacity 카드

물리적 공간 사용률이 아니라 Target Qty 대비 현재 재고 충족 상태로 해석합니다.

- 필요 필드: `belowTargetSkuCount`, `totalShortageQty`, `targetCoverage`.
- 클릭 → SKU List (Capacity 상태 필터) 또는 Stock Watchlist.

#### Stock Watchlist

- 필요 필드: `skuId`, `displayName`, `location`, `currentQty`, `targetQty`, `shortageQty`, `reasonCode`, `updatedAt`.
- Validity 위험은 Validity Top List에서 다루므로 여기서는 제외.
- Target Qty 미달, 부족 수량 큰 SKU, 반복 부족 SKU, 보충 검토 SKU 중심.

### Drill-down

| 클릭 영역 | 이동 화면 | 필요한 파라미터 |
|---|---|---|
| Inbound / Outbound Top | 02-1 SKU List | `scope`, `period`, `movementType` |
| Validity Top List | 04 Validity Tracking | `scope`, `period`, `baseDays` |
| Stock Watchlist row | 02-2 SKU Detail | `skuId`, `scope` |
| Zone 카드 | 03-2 Zone Detail | `warehouseId`, `zoneId` |

### 권한별 차이

| 사용자 | Scope 기본값 |
|---|---|
| 현장 재고 관리자 | 담당 창고 / 접근 Zone 고정 (01-1) |
| 재고 운영 관리자 | 할당 고객사 안에서 창고/Zone 선택 가능 (01-2) |

## 7. 02 Inventory SKU

### 02-1 SKU List

```text
SKU List
├─ 검색 / status 필터 / sort
├─ 선택 checkbox
├─ Request Refill 버튼
├─ table
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Qty
│  ├─ Location (예: A Zone / Sec-1)
│  └─ Status
└─ Pagination (기본 pageSize 10)
```

필요 데이터: `searchQuery`, `statusFilter`, `sortKey`, `page`, `pageSize`. row: `skuId`, `displayName`, `currentQty`, `locationLabel`, `status`. 선택: `selectedSkuIds[]`.

| 클릭 영역 | 이동 화면 | 필요한 파라미터 |
|---|---|---|
| SKU row | SKU Detail | `skuId` |
| Request Refill | Refill Request Modal | `selectedSkuIds[]` |

### 02-2 SKU Detail

```text
SKU Detail
├─ Back to SKU List
├─ SKU 헤더 (SKU ID / Product Name / Location / Status)
├─ Request Refill 버튼
├─ 요약 카드 (Current Qty / Target 상태 / Location / Last Updated)
├─ Stock Trend chart
├─ SKU Information (category, supplier, uom)
├─ Validity Summary (nearestExpiryDate, d30Qty, d7Qty, Lot/Batch별)
└─ Recent Stock Events
```

필요 데이터:

- 기본: `skuId`, `displayName`, `category`, `supplier`, `uom`.
- 현재 상태: `currentQty`, `targetQty`, `shortageQty`, `status`, `lastUpdatedAt`.
- 위치: `warehouseId`, `zoneId`, `zoneName`, `sectionId`, `sectionName`, `locationLabel`.
- 추이: `period`, `qtySeries`.
- Validity 요약: `nearestExpiryDate`, `expiryRiskCount`, `d30Qty`, `d7Qty`, `validityItems[]`.
- 이벤트: `eventId`, `eventType`, `occurredAt`, `qtyDelta`, `resultQty`, `snapshotUrl`.

SKU 단일 만료일을 확정값처럼 보여주지 않습니다. 유통기한은 Lot/Batch 단위로 04 Validity Tracking에서 관리합니다.

### 02-3 Refill Request Modal

```text
Refill Request Modal
├─ 선택 SKU 목록
├─ 요청 수량
├─ 요청 사유
└─ 요청 제출
```

필요 데이터: `requestId`, `skuIds[]`, `requestedQty`, `reason`, `requestedBy`, `requestedAt`, `status`. MVP에서는 요청 큐잉만 처리하며 외부 발주 API 연동은 후순위입니다.

## 8. 03 Inventory Zone / Section

### 03-1 Zone Overview - All Zones

```text
Zone Overview
├─ Scope: All Zones
├─ Zone 카드 그리드
├─ Zone Risk Summary
└─ Cross-Zone Stock Watchlist
```

여러 Zone을 비교하는 운영 관리자 통합 보기. Zone 카드 클릭 → Zone Detail.

| 데이터 그룹 | 필드 |
|---|---|
| Zone 카드 | `zoneId`, `zoneName`, `sectionCount`, `status`, `belowTargetSkuCount`, `lowStockSectionCount` |
| Cross-Zone Watchlist | `zoneId`, `sectionId`, `skuId`, `displayName`, `issueType`, `currentQty`, `shortageQty`, `status` |

### 03-2 Zone Detail - Selected Zone

```text
Zone Detail
├─ Zone Layout (Section 카드 기반 2D)
│  ├─ Section ID / Name
│  ├─ x, y, width, height
│  ├─ 상태 색상 (normal / below_target / low_stock)
│  └─ 대표 SKU / 수량 요약
├─ Selected Section 패널
│  ├─ Section 이름 / 현재 수량 / 기준 / SKU 목록
└─ Recent Section Events
   └─ View snapshot → Snapshot 상세
```

| 데이터 그룹 | 필드 |
|---|---|
| Zone 기본 | `zoneId`, `zoneName`, `warehouseId`, `status`, `lastUpdatedAt` |
| Section Layout | `sectionId`, `sectionName`, `x`, `y`, `width`, `height`, `status` |
| Section 요약 | `mainSkuId`, `mainSkuName`, `currentQty`, `targetQty`, `skuCount` |
| 최근 이벤트 | `eventId`, `eventType`, `occurredAt`, `skuId`, `qtyDelta`, `snapshotUrl` |

Section이 현재 최소 공간 단위. Shelf / Bin은 사용하지 않습니다. Section 내부 하위 좌표는 1차 기준에서 제외합니다.

### 03-3 Section Detail

```text
Section Detail
├─ Section 정보 (Zone, Section, 대표 SKU, 상태)
├─ 요약 카드 (Current Qty / Target / Main SKU / Last Updated)
├─ Quantity visualization only (수량 시각화 — 실제 위치 아님)
├─ Section SKU List (skuId, productName, currentQty, status)
├─ Related Alerts (alertId, type, description, priority, status)
└─ Recent Section Events / Snapshot
```

내부 칸 표현은 항상 `Quantity visualization only` 문구를 동반합니다.

| 데이터 그룹 | 필드 |
|---|---|
| Section 기본 | `sectionId`, `sectionName`, `zoneId`, `zoneName`, `warehouseId`, `status`, `lastUpdatedAt` |
| 수량 상태 | `currentQty`, `targetQty`, `shortageQty`, `mainSkuId`, `mainSkuName` |
| Section SKU | `skuId`, `displayName`, `currentQty`, `status` |
| Section 이벤트 | `eventId`, `eventType`, `skuId`, `qtyDelta`, `beforeQty`, `afterQty`, `occurredAt`, `snapshotUrl` |
| Related Alerts | `alertId`, `alertType`, `description`, `priority`, `status` |

이벤트 유형: `inbound`, `outbound`, `count_change`, `picking`, `placing`, `abnormal`. 단순 이벤트는 Section Detail의 이력으로, 조치 필요 이벤트는 Alerts로 승격됩니다.

## 9. 04 Validity Tracking

```text
Validity Tracking
├─ 검색 / Zone 필터 / D-day 기준 / status 필터
├─ table
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Lot / Batch
│  ├─ Expiry Date
│  ├─ D-day
│  ├─ Qty
│  ├─ Location
│  └─ Status
└─ row click → Lot / Batch 상세
   ├─ 원본 이미지 후보 / crop 이미지 후보
   ├─ OCR 결과 후보
   ├─ scan_id / mode / read_success_count / read_fail_count
   ├─ next_action / next_action_mm / target_slot_id
   └─ 수동 보정
```

같은 SKU라도 Lot/Batch가 다르면 row가 분리됩니다. 유통기한은 `SKU + Lot/Batch + expiryDate` 단위.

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

이 응답은 OCR 텍스트 전체가 아니라 분석 진행 상태와 다음 장비 제어 지시값입니다. SKU ID, 유통기한 텍스트, 수량 판독값이 별도 필드로 내려오는지는 추가 확인이 필요합니다.

| 데이터 그룹 | 필드 |
|---|---|
| Validity Row | `validityItemId`, `skuId`, `lotId`, `batchId`, `displayName`, `expiryDate`, `dDay`, `qty`, `zoneId`, `sectionId`, `status` |
| Batch / Lot | `skuId`, `lotId`, `batchId`, `receivedAt`, `expiryDate`, `currentQty` |
| FEFO 위반 | `expectedLotId`, `expectedExpiryDate`, `pickedLotId`, `pickedExpiryDate`, `violationType`, `violationAt` |
| OCR 후보 (보류) | `imageId`, `detectedText`, `detectedSku`, `detectedQty`, `confidence`, `cropImageUrl`, `requiresReview` |

## 10. 05 Alert List

```text
Alert List
├─ Summary chips (Pending / In Process / Completed / Critical)
├─ 검색 / type / status / priority 필터 / sort
├─ table
│  ├─ Type
│  ├─ Description
│  ├─ Location
│  ├─ Status
│  ├─ Priority
│  └─ Created At
└─ Alert row click → Alert 상세
   ├─ 발생 위치 (Zone / Section)
   ├─ 관련 SKU
   ├─ before / after 수량
   ├─ detectedAction
   ├─ snapshot
   └─ 처리 상태 액션
```

### Alert 분류

| Type | 설명 |
|---|---|
| `stock_shortage` | 기준 재고 미달 |
| `validity_risk` | 유통기한 임박 |
| `device_issue` | 장비 이상 |
| `abnormal_access` | 비정상 접근 / 이상 행동 |

| Status | 표시 | Priority |
|---|---|---|
| `pending` | 미확인 | low / medium / high / critical |
| `in_process` | 처리중 | |
| `completed` | 해결완료 | |
| `cancelled` | 취소됨 | |

### Alert row 예시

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

OCR 확인 필요는 분석 서버 응답이 확정된 뒤 별도 Alert 유형으로 승격할 수 있는 후보입니다.

## 11. 06 Alert Settings

```text
Alert Settings
├─ Scope 표시
├─ Stock Thresholds (SKU별 Target Qty)
│  ├─ SKU ID / Product Name
│  ├─ Current Qty
│  ├─ Target Qty
│  └─ Alert When
├─ Alert Rules
│  ├─ Validity Risk (warningDays / criticalDays)
│  ├─ Device Issue (heartbeatTimeoutSec / streamTimeoutSec / collectionDelayMin)
│  └─ Abnormal Access (detectionRule / actionRequired)
├─ 설정 변경 정보 (updatedBy / updatedAt)
└─ Save / Reset
```

부족 재고의 1차 기준은 SKU별 기준입니다. Section 점유율은 Zone Detail에서 보조적으로 보여주는 값일 뿐 부족 Alert의 기본 판정 기준이 아닙니다.

`Target Qty`는 화면 표시용. 내부 계산에서 `baselineQty`를 유지하더라도 UI에는 baseline 단어를 노출하지 않습니다.

## 12. 07 Operational Stats

재고 운영 관리자 전용 화면.

```text
Operational Stats
├─ Scope / Period
├─ KPI 카드
│  ├─ Inbound Top
│  ├─ Outbound Top
│  ├─ Shortage Candidates (skuCount, totalShortageQty)
│  └─ Field Requests (pendingCount, urgentCount)
├─ Inbound / Outbound Trend chart
├─ Shortage Top 3 / Validity Risk Top 3
├─ Field Requests 목록
├─ Operational Decision Candidates
├─ 액션 버튼: Request List / Refill Candidates / 발주 신청 / Generate Report
└─ 발주 품목 (sub-page, MVP placeholder)
```

| 데이터 그룹 | 필드 |
|---|---|
| Trend | `date`, `inboundUnits`, `outboundUnits`, `periodBuckets` |
| Shortage Top 3 | `skuId`, `displayName`, `shortageQty`, `repeatedCount`, `severity`, `rank` |
| Field Request | `requestId`, `title`, `requestedBy`, `skuId`, `status`, `priority`, `createdAt` |
| Decision Candidate | `skuId`, `signal`, `evidence`, `suggestedAction`, `status`, `ruleId`, `reasonCode` |
| Report | `reportId`, `scope`, `period`, `generatedAt`, `summary`, `downloadUrl`, `status` |

1차 구현은 시계열 예측이 아니라 rule-based 수치를 보여주고 운영자가 판단하는 구조입니다. 외부 발주 API 호출은 MVP에서 placeholder.

## 13. 08 AI Monitoring Console

V1의 `AI / System Performance` + `System Logs`를 단일 페이지의 5개 패널로 통합.

```text
AI Monitoring Console
├─ Camera / Device Status
│  ├─ cameraId, cameraName, zoneId, sectionId
│  ├─ streamStatus, lastHeartbeat
│  └─ FPS, latencyMs
├─ Scan Progress
│  ├─ scanId, mode, scanStatus
│  ├─ targetSlotId
│  └─ readSuccessCount, readFailCount
├─ Plotter Position
│  ├─ xMm, yMm, zMm
│  ├─ currentSectionId
│  └─ nextAction, nextActionMm, reason
├─ Performance & Telemetry
│  ├─ FPS / Latency
│  ├─ deviceId, cpuUsage, cpuTemp, memoryUsage
│  └─ mqttStatus, mqttTimeout
├─ Detection / Motion Events
│  ├─ eventId, eventType, occurredAt
│  ├─ cameraId, zoneId, sectionId
│  ├─ detectedAction, confidence, snapshotUrl
│  └─ actionRequired
└─ System Logs
   ├─ logId, timestamp, category, eventName, message, severity
   └─ row click → 상세 (deviceId, cameraId, modelVersion, requestId, stackTrace)
```

### Motion Event 후보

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

`action_required: true`이면 Alert 후보로 승격합니다. picking / placing은 일반 이벤트로 Section Detail에 남기고 abnormal은 Alerts로 보냅니다.

## 14. 09 Account Profile

```text
Account Profile
├─ 기본 정보
│  ├─ name
│  ├─ email
│  ├─ role
│  └─ access scope (읽기 전용)
├─ 계정 보안
│  └─ 비밀번호 변경 button (currentPassword, newPassword)
└─ 개인 설정 후보 (language, theme — Post-MVP)
```

좌측 하단 사용자 영역 클릭으로 진입. 역할과 접근 Scope는 사용자가 직접 수정하지 않습니다.

## 15. 10 User Management

```text
10-1 User List (table: name, email, role, status, accessScopeLabel, lastLoginAt)
10-2 Invite User Modal (email, roleCode, scope, invitedBy, expiresAt)
10-3 User Detail (사용자 정보 + 권한 변경 이력)
10-4 Permission Assignment (targetUserId, roleCode, companyId, regionId, warehouseIds, zoneIds)
```

운영 관리자는 본인 Scope 이하의 현장 관리자만 초대/권한 부여 가능. 슈퍼 어드민은 전체 Scope. 현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

## 16. 11 Company Management

슈퍼 어드민 전용.

```text
11-1 Company List (companyId, companyName, status)
11-2 Company Scope Management (Region / Warehouse / Zone / Section 트리, Section 좌표 등록)
11-3 Operator Assignment (운영 관리자 ↔ Company / Warehouse / Zone)
```

## 17. 다음 v2 Wireframe 생성 순서

1. 공통 사이드바 / Top Bar 프레임 확정
2. 00 Auth (Login + Password Reset Request Modal)
3. 01 Dashboard (Field Manager / Ops Manager 분기 검토)
4. 02 SKU List / SKU Detail / Refill Request Modal
5. 03 Zone Overview / Zone Detail / Section Detail
6. 04 Validity Tracking
7. 05 Alert List
8. 06 Alert Settings
9. 07 Operational Stats
10. 08 AI Monitoring Console (5 패널 통합)
11. 09 Account Profile
12. 10 User Management
13. 11 Company Management

## 18. 화면 표시 가이드 / 보완 기준

### Capacity / Target Qty

> Capacity / Target Qty / 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다.

화면 명칭은 `Capacity`를 유지하되 내부 기준은 Target Qty 대비 재고 상태로 해석합니다.

### Section 내부 시각화

Section 내부 칸은 실제 위치가 아니라 수량 시각화입니다. 화면에는 항상 `Quantity visualization only`로 표기합니다.

### OCR 결과

분석 서버 응답에서 SKU ID / 유통기한 텍스트 / 수량 판독값이 직접 내려오는지는 확정 전까지 보류 데이터로 둡니다. confidence / crop image도 확정된 뒤 반영합니다.

### Motion Event

모션 인식 팀에서 `action_required` 필드가 확정되면 Alerts와 Section 이벤트 이력에 연결합니다. abnormal은 Alerts, picking / placing은 Section Detail의 이벤트 이력에 남깁니다.

### 재고 화면 ↔ AI Monitoring 데이터 분리

- 재고 화면 데이터: `skuId`, `currentQty`, `targetQty`, `zoneId`, `sectionId`, `alertStatus`, `snapshotUrl`.
- AI Monitoring 데이터: `cameraId`, `streamStatus`, `lastHeartbeatAt`, `fps`, `latencyMs`, plotter 좌표, 스캔 카운트, 시스템 에러 로그.
