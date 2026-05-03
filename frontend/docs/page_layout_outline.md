# Page Layout Outline (v2)

이 문서는 AURA v2 화면별 1차 레이아웃과 UI 블록을 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. 11장 와이어프레임 기준의 V1 보존본은 `frontend/docs/V1/page_layout_outline_v1.md`에서 확인합니다.

## 1. 레이아웃 설계 원칙

- 페이지 레이아웃은 사용자 권한별 메뉴와 Scope를 전제로 구상합니다.
- 노란 상단 헤더에는 현재 페이지 제목을 반복하지 않고, 데이터 Scope 선택과 우측 유틸리티(언어/테마/사용자 정보)만 둡니다.
- 각 페이지의 굵은 페이지명은 Content 영역의 첫 줄에 둡니다 (예: `SKU List`, `Zone Status Overview`, `Alert List`).
- 좌측 navbar의 active 상태는 현재 메뉴 위치를 나타내고, 상단 breadcrumb는 현재 데이터 접근 Scope를 나타냅니다.
- 리스트 페이지의 기본 pagination은 10개 row 기준이며 `Showing 1 to 10 of {totalCount} results`처럼 표시합니다.
- `Inventory > SKU List`, `Inventory > Zone Detail`은 Inventory 내부 탭이 아니라 같은 그룹 아래 별도 메뉴입니다.

## 2. 공통 Shell

```text
App Shell
├─ Left Sidebar
│  ├─ AURA logo / service name
│  ├─ role label
│  ├─ role-based menu
│  └─ user profile entry
├─ Top Bar (노란 헤더)
│  ├─ Scope breadcrumb (예: DHL > Singapore > Warehouse 1 > Zone A)
│  ├─ Last full scan / Updated 시각
│  └─ 언어 / 테마 / 알림 등 우측 유틸리티
└─ Content
   ├─ 굵은 페이지명 (검정)
   ├─ 필터 / Scope 선택 / 액션 버튼
   └─ 페이지별 본문
```

상단 Scope breadcrumb는 `고객사 > 지역 > 창고 > Zone` 트리를 드롭다운으로 선택할 수 있습니다. 권한별로 선택 가능한 옵션이 달라집니다 — 현장 재고 관리자는 담당 창고/Zone으로 고정, 재고 운영 관리자는 할당된 Scope 안에서 선택 가능.

## 3. 권한별 사이드바

### 현장 재고 관리자

```text
Dashboard
Inventory
├─ SKU List
└─ Zone Detail
Validity Tracking
Alerts
├─ Alert List
└─ Alert Settings
─ Account Profile (좌측 하단)
```

### 재고 운영 관리자

```text
Dashboard
Inventory
├─ SKU List
└─ Zone Detail
Validity Tracking
Operational Stats
Alerts
├─ Alert List
└─ Alert Settings
User Management
─ Account Profile (좌측 하단)
```

### 슈퍼 어드민

```text
User Management
Company Management
─ Account Profile (좌측 하단)
```

### AI / 시스템 모니터링 담당자

```text
AI Monitoring Console
─ Account Profile (좌측 하단)
```

## 4. 00 Auth

### 00-1 Login

```text
Login
├─ AURA logo / service name
├─ login id (email) input
├─ password input
├─ login button
└─ 관리자에게 재설정 요청 link
```

회원가입 버튼은 두지 않습니다. 계정은 운영 관리자 또는 슈퍼 어드민이 초대/생성합니다. 로그인 ID는 이메일 기준입니다.

### 00-2 Password Reset Request Modal

```text
Password Reset Request Modal
├─ email input
├─ 관리자에게 재설정 요청 button
└─ 안내 문구 (관리자가 임시 비밀번호 발급 후 이메일/오프라인 안내)
```

MVP에서는 이메일 재설정 링크가 아니라 관리자 재설정 요청 흐름으로 둡니다. Post-MVP에서 이메일 기반 재설정 링크 발송으로 확장 가능.

### 00-3 First Login Setup

MVP에서는 사용하지 않습니다. 운영자가 임시 비밀번호를 전달하면 사용자는 로그인 후 `09 Account Profile`의 비밀번호 변경으로 처리합니다.

## 5. 01 Dashboard

```text
Dashboard
├─ 상단: Scope / 기간 선택
│  ├─ Scope breadcrumb (Top Bar 영역)
│  └─ Today / 1 Week / 1 Month / Custom (Today 기본 선택)
├─ Last full scan 08:00 · Updated 14:23
├─ 주요 지표 카드 (4개)
│  ├─ Inbound (caseCount, unitQty, deltaRate)
│  ├─ Outbound (caseCount, unitQty, deltaRate)
│  ├─ Validity (riskItemCount, withinDays, deltaCount)
│  └─ Capacity (belowTargetSkuCount, totalShortageQty, targetCoverage)
├─ 하단 좌측: Inbound / Outbound Top 5 → SKU List
├─ 하단 중앙: Validity Top List → Validity Tracking
├─ 하단 우측: Stock Watchlist
└─ 보조 영역: Zone Summary / 반복 위험 요약
   ├─ Zone Summary → Zone Detail
   └─ 반복 위험 → Operational Stats
```

### 데이터 표시 / 비교 기준

Dashboard 기본은 `Today` 상태입니다. 실시간 카운터 화면이 아니라 정기 스캔 + 이벤트 갱신 기준 상태 화면으로 봅니다.

| 선택 기간 | 현재 기준 | 비교 기준 |
|---|---|---|
| Today | 오늘 최신 배치/스캔 상태 | 어제 마감 상태 |
| 1 Week | 최근 7일 | 그 이전 7일 또는 같은 요일 4주 평균 |
| 1 Month | 최근 1개월 | 그 이전 1개월 |
| Custom 10 days | 선택된 10일 | 바로 이전 10일 |

Date filter 선택 상태는 검정 강조 대신 부드러운 회색 배경을 사용합니다.

### Capacity / Stock Watchlist 배치

Capacity, Target Qty, 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 카드 위치만 정의합니다.

```text
Stock Watchlist
├─ Aspirin 500mg          32 below target
├─ Tylenol ER             18 below target
├─ Cefixime 100mg         38 below target
└─ Metformin 500mg        14 below target
```

Stock Watchlist는 Validity 위험을 다시 다루지 않습니다. Validity는 중앙 Validity Top List에서, Stock Watchlist는 Target Qty 미달, 부족 수량 큰 SKU, 반복 부족 SKU, 보충 검토가 필요한 SKU를 우선합니다.

## 6. 02 Inventory - SKU

### 02-1 SKU List

```text
SKU List
├─ 상단: Scope / 검색 / status 필터 / sort
├─ bulk checkbox
├─ Request Refill button (선택 시 활성화)
├─ table
│  ├─ checkbox
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Qty
│  ├─ Location (예: A Zone / Sec-1)
│  └─ Status (normal / below_target / low_stock / empty)
└─ pagination (Showing 1 to 10 of {totalCount} results)
```

`Last Updated`와 `Actions` 컬럼은 목록에서 제거하고 SKU Detail에서 보여줍니다. row click → SKU Detail. checkbox 선택 후 Request Refill 버튼 활성화 → 02-3 Modal.

### 02-2 SKU Detail

```text
SKU Detail
├─ Back to SKU List
├─ SKU 헤더 (SKU ID / Product Name / Location / Status)
├─ Request Refill 버튼
├─ 요약 카드
│  ├─ Current Qty
│  ├─ Target 상태 (below target / shortage 표시)
│  ├─ Location (Zone / Section)
│  └─ Last Updated
├─ Stock Trend chart (date × qty)
├─ SKU Information (category, supplier, uom, batchInfo)
├─ Validity Summary (nearestExpiryDate, d30Qty, d7Qty, Lot/Batch별 목록)
└─ Recent Stock Events (최근 입고/출고/수량 변경 이력 + snapshot 후보)
```

SKU 단일 만료일을 확정값처럼 보여주지 않습니다. 유통기한은 Lot/Batch 단위이며 04 Validity Tracking에서 관리합니다.

### 02-3 Refill Request Modal

```text
Refill Request Modal
├─ selected SKU list
├─ requested quantity
├─ reason / note
└─ submit (운영 관리자 검토 큐로 전송)
```

MVP에서는 요청 생성 / 큐잉만 처리하며 실제 발주 API 호출은 후순위입니다.

## 7. 03 Inventory - Zone / Section

Zone 화면은 3개로 분리합니다.

```text
Zone Overview - All Zones
├─ 여러 Zone 카드
├─ Zone별 상태 요약
└─ Cross-Zone Stock Watchlist

Zone Detail - Selected Zone
├─ Section 카드 기반 Zone Layout
├─ 선택 Section 요약 패널
└─ Recent Section Events

Section Detail - Selected Section
├─ Section 요약 카드
├─ Quantity visualization only
├─ Section SKU List
├─ Related Alerts
└─ Recent Section Events / Snapshot
```

### 03-1 Zone Overview - All Zones

```text
Zone Overview
├─ 상단: Scope All Zones / Last full scan / Updated
├─ Zone 카드 그리드
│  ├─ Zone A: sectionCount, status, belowTargetSkuCount, lowStockSectionCount
│  ├─ Zone B: ...
│  ├─ Zone C: ...
│  └─ Zone D: ...
├─ Zone Risk Summary
└─ Cross-Zone Stock Watchlist (zoneId, sectionId, skuId, issueType, currentQty, status)
```

운영 관리자가 여러 Zone을 비교하는 통합 화면. Zone 카드 클릭 → Zone Detail.

### 03-2 Zone Detail - Selected Zone

```text
Zone Detail
├─ 상단: Scope / 창고 / Zone / Last Updated
├─ 중앙: 2D Zone Layout
│  ├─ Section 카드 (x, y, width, height + 상태 색상)
│  ├─ Section별 SKU ID 또는 SKU 개수 (최소 정보)
│  ├─ 유통기한 위험 색상
│  └─ 최근 조치 필요 이벤트 마커
├─ 우측 패널: 선택 Section 요약 (mainSku, currentQty, baselineQty, skuCount)
└─ 하단: Recent Section Events
   └─ View snapshot → Snapshot 상세
```

2D Layout에는 모든 상세를 한 번에 넣지 않습니다. Section 카드에는 SKU ID, SKU 개수, 상태 색상 정도만 표시하고 상세는 Section Detail에서 확인합니다.

#### 2D Layout 기준

1차 구현은 3D가 아니라 2D 렌더링입니다. 가장 작은 클릭 단위는 Section이며, Section은 화면 좌표 `x`, `y`, `width`, `height`를 가질 수 있습니다. Section 내부 하위 좌표는 현재 데이터 기준에서 확정하지 않습니다.

### 03-3 Section Detail

```text
Section Detail
├─ 상단: Section 정보 (Section명, Zone명, 대표 SKU, 상태)
├─ 요약 카드 (Current Qty, Capacity / Target 상태, Main SKU, Last Updated)
├─ Section Stock Overview
│  └─ Quantity visualization only (실제 위치가 아닌 수량 도식)
├─ Section Information (창고/Zone/Section/대표 SKU/상태/Last full scan/Updated)
├─ Section SKU List (skuId, productName, currentQty, status)
├─ Related Alerts (alertId, type, description, priority, status)
└─ Recent Section Events
   └─ Event row click → Snapshot 상세
```

Section 안의 칸은 실제 위치, 선반, 하위 구획을 의미하지 않습니다. 화면 문구로 `Quantity visualization only`를 표시합니다.

## 8. 04 Validity Tracking

```text
Validity Tracking
├─ 상단: Scope / 검색 / Zone 필터 / D-day 기준 / status 필터
├─ table
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Lot / Batch
│  ├─ Expiry Date
│  ├─ D-day
│  ├─ Qty
│  ├─ Location
│  └─ Status
└─ row click → Lot / Batch 상세 화면 또는 상세 창
   ├─ SKU ID / Lot ID / Batch ID
   ├─ 유통기한 / D-day
   ├─ 위치 요약
   ├─ 원본 이미지 후보 / crop 이미지 후보
   ├─ OCR 결과 후보
   ├─ scan_id / mode / read_success_count / read_fail_count
   ├─ next_action / next_action_mm / target_slot_id
   └─ 수동 보정
```

같은 SKU라도 Lot/Batch가 다르면 서로 다른 row로 표시됩니다. 유통기한은 `SKU + Lot/Batch + expiryDate` 단위로 봅니다.

장비 FastAPI는 촬영 JPEG를 제공하고, 분석 서버 응답은 이미지 업로드 후 스캔 진행 상태와 다음 이동 지시값을 반환합니다. SKU ID, 날짜, 수량, crop image, confidence는 분석 서버 응답이 확정된 뒤 화면 반영 범위를 정합니다.

선택 checkbox의 용도(일괄 조치 등)는 향후 확정 대상입니다.

## 9. 05 Alert List

```text
Alert List
├─ 상단: Summary chips
│  ├─ Pending
│  ├─ In Process
│  ├─ Completed
│  └─ Critical
├─ 검색 / type / status / priority filters / sort
├─ table
│  ├─ Type (stock_shortage / validity_risk / device_issue / abnormal_access)
│  ├─ Description
│  ├─ Location
│  ├─ Status (pending / in_process / completed / cancelled)
│  ├─ Priority (low / medium / high / critical)
│  └─ Created At
└─ Alert row click → Alert 상세 화면 또는 상세 창
   ├─ 발생 위치 (Zone / Section)
   ├─ 관련 SKU
   ├─ before / after 수량
   ├─ detectedAction
   ├─ snapshot
   └─ 처리 상태 액션 (Pending → In Process → Completed / Cancelled)
```

표시 문구는 화면에서 `미확인`, `처리중`, `해결완료`, `취소됨` 한국어를 함께 사용할 수 있습니다.

## 10. 06 Alert Settings

```text
Alert Settings
├─ 상단: Scope summary
├─ Stock Thresholds
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Current Qty
│  ├─ Target Qty
│  └─ Alert When 조건
├─ Alert Rules
│  ├─ Validity Risk toggle (warningDays / criticalDays)
│  ├─ Device Issue toggle (heartbeatTimeoutSec / streamTimeoutSec / collectionDelayMin)
│  └─ Abnormal Access toggle (detectionRule / actionRequired)
├─ 설정 변경 정보 (updatedBy / updatedAt)
└─ Save / Reset
```

SKU별 목표 수량은 `Target Qty`로 표시합니다. 내부 계산에서 `baselineQty`를 유지하더라도 화면에는 baseline이라는 단어를 가급적 노출하지 않습니다. 부족 재고의 1차 기준은 SKU별 기준이며 Section 점유율은 보조 시각화로만 둡니다.

## 11. 07 Operational Stats

```text
Operational Stats
├─ 상단: Scope / Period selector
├─ KPI 카드
│  ├─ Inbound Top
│  ├─ Outbound Top
│  ├─ Shortage Candidates (skuCount, totalShortageQty)
│  └─ Field Requests (pendingCount, urgentCount)
├─ Inbound / Outbound Trend chart
├─ Shortage Top 3 / Validity Risk Top 3
├─ Field Requests 목록 (requestId, title, requestedBy, status, priority)
├─ Operational Decision Candidates (skuId, signal, evidence, suggestedAction, status)
├─ 우측 액션 버튼
│  ├─ 현장 관리자 최근 요청사항 자세히 보기 → Request List
│  ├─ Refill Candidates → Candidate detail
│  ├─ 발주 신청 → 발주 품목 (MVP placeholder)
│  └─ Generate Report → Report draft / 다운로드 후보
└─ 발주 품목 (sub-page)
   ├─ SKU ID
   ├─ Product Name
   ├─ Requested Qty
   └─ 발주하기 버튼 (MVP placeholder)
```

`발주 신청`과 `발주하기` 버튼은 MVP에서 외부 발주 API를 호출하지 않는 placeholder입니다. 1차 구현은 시계열 예측이 아니라 rule-based 수치와 후보 표시입니다.

## 12. 08 AI Monitoring Console

V1의 `AI / System Performance` + `System Logs`를 단일 페이지의 5개 패널로 통합합니다.

```text
AI Monitoring Console
├─ 상단: 장비 / 모델 / 기간 필터
├─ Camera / Device Status (cameraId, streamStatus, lastHeartbeat, fps, latencyMs, deviceTelemetry)
├─ Scan Progress (scan_id, mode, scan_status, target_slot_id, read_success_count, read_fail_count)
├─ Plotter Position (xMm, yMm, zMm, currentSectionId, nextAction, nextActionMm, reason)
├─ Performance & Telemetry (FPS, latency, CPU/GPU, MQTT 상태)
├─ Detection / Motion Events (event_type, detected_action, confidence, snapshot, action_required)
└─ System Logs
   ├─ 검색 / category / severity / 기간
   ├─ 로그 리스트 (timestamp, category, eventName, message, severity)
   └─ 로그 row 클릭 → 로그 상세 (requestId, deviceId, cameraId, modelVersion, stackTrace)
```

이 화면은 재고 관리자 업무 화면이 아니라 AI / 시스템 모니터링 담당자의 독립 콘솔입니다. 운영 관리자의 Alerts와 같은 사건이 파생될 수 있지만 직접 연결을 필수로 두지 않습니다.

## 13. 09 Account Profile

```text
Account Profile
├─ 기본 정보
│  ├─ name
│  ├─ email
│  ├─ role
│  └─ access scope (읽기 전용)
├─ 계정 보안
│  └─ 비밀번호 변경 button
└─ 개인 설정 (Post-MVP 후보)
   ├─ language
   └─ theme
```

좌측 하단 사용자 영역 클릭으로 진입합니다. 역할과 접근 Scope는 사용자가 직접 수정하지 않습니다.

## 14. 10 User Management

```text
10-1 User List
├─ 상단: Scope / search / role filter / status filter
├─ table
│  ├─ name
│  ├─ email
│  ├─ role
│  ├─ status
│  ├─ access scope label
│  └─ last login
└─ row 액션: Detail / Edit Permissions / Disable

10-2 Invite User Modal
├─ email input
├─ role selector (현장 / 운영 — 본인 Scope에 따라 옵션 제한)
├─ scope assignment (회사 / 창고 / Zone)
├─ invitedBy / expiresAt
└─ Send invitation

10-3 User Detail
├─ 사용자 기본 정보
├─ 현재 권한 / 접근 Scope
├─ 권한 변경 이력 (changedBy, changedAt, beforeRole, afterRole)
└─ Edit Permissions / Disable User

10-4 Permission Assignment
├─ targetUserId
├─ roleCode
├─ companyId / regionId / warehouseIds / zoneIds 선택
└─ Save / Cancel
```

운영 관리자는 본인 Scope 이하의 현장 관리자만 초대/권한 부여 가능. 슈퍼 어드민은 전체 Scope를 다룹니다. 현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

## 15. 11 Company Management

슈퍼 어드민 전용입니다.

```text
11-1 Company List
├─ table (companyId, companyName, status)
└─ Detail / Add Company

11-2 Company Scope Management
├─ Region / Warehouse / Zone / Section 트리
├─ Section 좌표 (x, y, width, height) 등록
└─ Save / Cancel

11-3 Operator Assignment
├─ Company 선택
├─ 운영 관리자 후보 검색
├─ Warehouse / Zone 권한 할당
└─ Save
```

고객사 / 지점 / 창고 / Zone / Section 트리와 운영 관리자 배정을 관리합니다.

## 16. 화면 표시 가이드 보완

### Capacity / Target Qty

> Capacity, Target Qty, 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 화면 표시 위치와 UI 블록만 관리합니다.

`Target Qty`는 SKU별 목표/기준 재고입니다. 내부 계산에서 `baselineQty`를 유지하더라도 화면에는 `Target Qty`, `below target`, `shortage`, `critical` 같은 조치 중심 용어를 사용합니다.

### Section 내부 시각화

Section 내부의 칸은 실제 위치 좌표가 아닙니다. 화면 문구는 항상 `Quantity visualization only`로 표시합니다.

### Alert Settings 두 영역 구조

```text
Alert Settings
├─ Stock Thresholds (SKU별 Target Qty 설정)
└─ Alert Rules (Validity / Device / Abnormal Access on/off + 기준값)
```

이 두 영역을 별도 카드/섹션으로 구분합니다.
