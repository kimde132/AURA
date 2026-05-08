# Page Layout Outline (v2)

이 문서는 AURA v2 화면별 1차 레이아웃, UI 블록, 화면 이동 파라미터를 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. **백엔드 / 디자이너에게 화면을 공유할 때의 단일 기준 문서**이며, Stitch / Figma 작업 진입 시 본 문서를 따릅니다.

11장 와이어프레임 기준의 V1 보존본은 `frontend/docs/V1/page_layout_outline_v1.md`와 `frontend/docs/V1/wireframe_data_specification_v1.md`에서 확인합니다. 이전 v2 분리 문서였던 `wireframe_data_specification.md`의 내용은 본 문서로 통합되었습니다.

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
│  └─ user profile entry (좌측 하단 클릭 → 09 Account Profile)
├─ Top Bar (노란 헤더)
│  ├─ Scope breadcrumb (예: DHL > Singapore > Warehouse 1 > Zone A)
│  ├─ Updated 시각 (Socket.io push 기준 최신 수신 시각)
│  └─ 언어 / 테마 / 알림 등 우측 유틸리티
└─ Content
   ├─ 굵은 페이지명 (검정)
   ├─ 필터 / Scope 선택 / 액션 버튼
   └─ 페이지별 본문
```

상단 Scope breadcrumb는 `고객사 > 지역 > 창고 > Zone` 트리를 드롭다운으로 선택할 수 있습니다. 권한별로 선택 가능한 옵션이 달라집니다 — 현장 재고 관리자는 담당 창고/Zone으로 고정, 재고 운영 관리자는 할당된 Scope 안에서 선택 가능, 슈퍼 어드민은 고객사부터 선택 가능.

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

09 Account Profile은 모든 역할 공통이며 좌측 하단 사용자 영역 클릭으로 진입합니다.

## 4. v2 페이지 카탈로그

| 번호 | 페이지 | 주 사용자 | 상태 |
|---|---|---|---|
| 00-1 | Login | 공통 | 확정 |
| 00-2 | Password Reset Request Modal | 공통 | 확정 |
| 00-3 | First Login Setup | 공통 | Post-MVP 후보 |
| 01-1 | Dashboard - Field Manager | 현장 재고 관리자 | 실제 UI 조정 중 / 확정 필요 |
| 01-2 | Dashboard - Ops Manager | 재고 운영 관리자 | 실제 UI 조정 중 / 확정 필요 |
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
| 08 | AI Monitoring Console | 모니터링 담당자 | **Grafana 위임** (`pending §3.20`). frontend 진입점만 책임 |
| 09 | Account Profile | 공통 (4 role 모두) | 신규 설계 필요 |
| 10 | User Management | 운영 / 슈퍼 어드민 | 신규 설계 필요 |
| 11 | Company Management | 슈퍼 어드민 | 신규 설계 필요 |

## 5. 00 Auth

### 5.1 화면 목적

회원가입 없이 초대된 계정으로 로그인하고, 비밀번호를 잊은 경우 관리자 재설정 요청을 보내는 진입 화면.

### 00-1 Login

```text
Login
├─ full viewport off-white background
├─ centered login panel (실제 구현에서는 viewport 중앙 정렬)
│  ├─ AURA logo
│  ├─ title: AURA Inventory
│  ├─ subtitle: Login to system
│  ├─ email input
│  │  ├─ mail icon
│  │  └─ placeholder: admin@system.com
│  ├─ password input
│  │  ├─ lock icon
│  │  ├─ placeholder: Enter your password
│  │  └─ show/hide password icon button
│  ├─ inline error area
│  ├─ Sign In button (DHL yellow, email + password 입력 완료 전 disabled)
│  └─ Request password reset link
└─ no remember me / no auto login
```

회원가입 버튼은 두지 않습니다. 계정은 운영 관리자 또는 슈퍼 어드민이 초대/생성합니다. 로그인 ID는 이메일 기준입니다. 자동 로그인 / remember me는 MVP에 넣지 않습니다. 색상은 기존 Dashboard Shell의 DHL yellow 계열을 따릅니다. 카드와 입력창은 흰색 / neutral gray border 중심으로 두고, 오류 상태에서만 red를 사용합니다.

필수값 validation은 사용자가 로그인 시도 전에 이메일과 비밀번호를 모두 입력했는지 확인하는 UI 규칙입니다. MVP에서는 두 필드가 모두 입력되기 전까지 Sign in 버튼을 disabled 상태로 둡니다.

로그인 실패 시에는 보안을 위해 어떤 값이 틀렸는지 구분하지 않고, 패널 내부 inline error로 `Email or password is incorrect.` 또는 한국어 화면 기준 `이메일 또는 비밀번호가 올바르지 않습니다.`를 표시합니다.

상태는 두 가지를 기준으로 제작합니다.

| 상태 | 설명 |
|---|---|
| Default | 오류 메시지 없음. 입력창 neutral border. 이메일과 비밀번호가 모두 입력되면 Sign In 버튼 활성화 |
| Error | 이메일 / 비밀번호 입력값은 유지. Password 아래 inline error 표시. 입력창 border와 error text만 red 계열 |

### 00-2 Password Reset Request Modal

```text
Password Reset Request Modal
├─ overlay: Login 화면 위 neutral gray dim + blur
├─ centered modal card
│  ├─ close X
│  ├─ title: Request password reset
│  ├─ description
│  │  └─ Enter your email address. An administrator will review the request and provide a temporary password.
│  ├─ email input
│  │  ├─ mail icon
│  │  └─ placeholder: admin@system.com
│  ├─ Submit request button (DHL yellow, email 입력 전 disabled)
│  └─ Cancel text button
└─ submitted state
   ├─ success check icon
   ├─ title: Password reset request submitted.
   ├─ description: Please contact your administrator for the temporary password.
   └─ Back to login button
```

MVP에서는 이메일 재설정 링크가 아니라 관리자 재설정 요청 흐름으로 둡니다. 사용자는 이메일을 입력해 reset request를 생성하고, 실제 임시 비밀번호 발급 / 전달은 관리자가 처리합니다. Post-MVP에서 이메일 기반 재설정 링크 발송으로 확장 가능.

배경 overlay는 강한 yellow tint를 쓰지 않고 neutral gray dim + blur만 사용합니다. 로그인 화면은 뒤에 인지 가능해야 하며, 모달만 선명하게 떠야 합니다.

상태는 두 가지를 기준으로 제작합니다.

| 상태 | 설명 |
|---|---|
| Request | 이메일 입력, Submit request, Cancel, close X 표시. 이메일 입력 전 Submit disabled |
| Submitted | 요청 접수 완료 메시지와 Back to login 버튼 표시. 새 비밀번호 입력 필드는 없음 |

### 00-3 First Login Setup

MVP에서는 사용하지 않습니다. 운영자가 임시 비밀번호를 전달하더라도 첫 로그인 시 강제 비밀번호 변경 화면으로 이동시키지 않습니다. 사용자는 필요할 때 `09 Account Profile`에서 직접 비밀번호를 변경합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Login button (성공) | 역할별 첫 화면 (운영/현장 → 01 Dashboard, AI 모니터링 → 08 AI Console, 슈퍼 어드민 → 10 User Management) | `accessToken`, `user`, `accessScope` |
| 관리자에게 재설정 요청 link | 00-2 Password Reset Request Modal | — |
| Modal 제출 | Login으로 돌아감 | `requestId`, `status` |

## 6. 01 Dashboard

### 6.1 화면 목적

각 업무 페이지로 진입하는 요약 허브. 현재 Scope의 입출고 / 유통기한 위험 / Standard Qty 대비 부족 재고 / 즉시 조치가 필요한 SKU를 빠르게 확인하고 상세 페이지로 이동.

### 레이아웃

```text
Dashboard
├─ 상단: Scope / 기간 선택
│  ├─ Scope breadcrumb (Top Bar 영역)
│  └─ Today / 1 Week / 1 Month / Custom (Today 기본 선택)
├─ Updated 14:23   ← Socket.io push 기준 최신 수신 시각. 새로고침 버튼 없음
├─ 주요 지표 카드 (4개)
│  ├─ Inbound (caseCount, unitQty, deltaRate)
│  ├─ Outbound (caseCount, unitQty, deltaRate)
│  ├─ Validity (riskItemCount, baseDays, deltaCount)
│  └─ Capacity (standardCoverage, belowBaselineCount)
├─ 본문 Grid (3개 카드)
│  ├─ Inbound Top 5 / Outbound Top 5 → SKU List
│  ├─ Validity Top List → Validity Tracking
│  └─ Stock Watchlist → Alert List (alertType=stock_shortage + stockStatus 필터/정렬 자동 적용)
└─ Zone Summary는 Dashboard 전용 카드가 아니라 TopBar ScopeSelector / zoneStore에서 사용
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

### Dashboard 카드 / 리스트 표시 기준

> Capacity, Standard Qty, 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 카드 위치만 정의합니다.

`GET /dashboard/summary` backend endpoint는 없습니다. frontend `dashboardApi.fetchSummary()`가 `/dashboard/inbound`, `/dashboard/outbound`, `/dashboard/validity`, `/dashboard/capacity`, `/dashboard/top-items`, `/dashboard/validity-list`를 합성합니다.

| UI 블록 | 표시값 | API 출처 |
|---|---|---|
| Inbound 카드 | `caseCount`, `unitCount`, `deltaRate` | `/dashboard/inbound` |
| Outbound 카드 | `caseCount`, `unitCount`, `deltaRate` | `/dashboard/outbound` |
| Validity 카드 | `riskItemCount`, `baseDays`, `deltaCount` | `/dashboard/validity` |
| Capacity 카드 | `standardCoverage`, `belowBaselineCount` | `/dashboard/capacity.scopeSummary` |
| Inbound / Outbound Top 5 | `topInboundSkuList[]`, `topOutboundSkuList[]` | `/dashboard/top-items` |
| Validity Top List | `validityTopList[]` | `/dashboard/validity-list` |
| Stock Watchlist | `urgentCount`, `topAttentionList[]` | `/dashboard/capacity.alertSummary`, `/dashboard/capacity.topAttentionList` |

Capacity KPI 카드는 다음 문구를 기준으로 디자인합니다.

```text
Capacity
├─ 76% vs standard
└─ 8 SKUs below standard
```

Capacity 상단 카드는 기존 KPI 카드의 줄 구성을 유지합니다. 첫 줄은 카드 라벨(`Capacity`)과 아이콘, 둘째 줄은 큰 숫자 `76%`와 인라인 보조 문구 `vs standard`, 셋째 줄은 작은 보조 문장 `8 SKUs below standard`입니다. `standardCoverage`는 큰 숫자 KPI로 표시하고, `belowBaselineCount`는 보조 문장으로 표시합니다. `totalShortageQty`는 Dashboard Capacity 카드 기본 문구에 표시하지 않고, Operational Stats 또는 Stock Watchlist row 상세에서 SKU 단위 부족량 문구로 사용합니다. `overstock` 카운트는 MVP Dashboard Capacity 카드와 Stock Watchlist에 직접 표시하지 않고, SKU List의 `stockStatus=overstock` 필터 또는 Post-MVP overstock 흐름에서 다룹니다.

```text
Stock Watchlist
├─ 3 urgent SKUs
├─ 8 SKUs below standard
├─ Top attention rows (priority sorted, max 5)
│  ├─ SKU name / location / currentQty vs standardQty
│  ├─ stockStatus badge (out_of_stock / critical / warning)
│  └─ shortageQty or capacityRate
└─ [View All →]
```

Stock Watchlist row는 전체 Alert List를 그대로 복제하지 않고, `/dashboard/capacity.topAttentionList` 중 재고 상태 기반 주의 항목을 우선순위순으로 요약합니다. Dashboard 첫 화면 후보 상태는 `out_of_stock`, `critical`, `warning`입니다. `watch`는 관찰 단계이므로 Dashboard 첫 화면 Stock Watchlist에는 노출하지 않고 SKU List / Alert List 상세 필터에서 확인합니다.

요약 카운트 기준:

- `3 urgent SKUs`: `stockStatus in {out_of_stock, critical}`
- `8 SKUs below standard`: `stockStatus in {out_of_stock, critical, warning}`

row의 1차 문구는 SKU명과 부족량입니다. 예: `Aspirin 500mg` / `450 short` 또는 `below standard`. 위치와 `currentQty vs standardQty`는 보조 정보로 둡니다.

표시 우선순위:

1. `out_of_stock` / `critical` — 빨강 강조
2. `warning` — amber/orange 강조. `below standard` 요약 색과 동일 계열 사용
3. `watch` — Dashboard Stock Watchlist 첫 화면 노출 제외

`overstock` SKU는 MVP Stock Watchlist에 포함하지 않습니다. 기준 초과는 Capacity 카드 또는 SKU List `stockStatus=overstock` 필터에서 확인하고, Post-MVP에서 overstock alert / 원인 검토 흐름을 별도로 정의합니다.

Zone Summary는 `/scope/zones`로 분리된 글로벌 Scope 데이터입니다. Dashboard 본문에 독립 카드로 고정하지 않고, TopBar ScopeSelector 또는 필요 시 Zone 진입 보조 UI에서 사용합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Inbound / Outbound Top | 02-1 SKU List | `scope`, `period`, `movementType` |
| Validity Top List / Validity 카드 View more | 04 Validity Tracking | `scope`, `period`, `baseDays` |
| Stock Watchlist / View All | 05 Alert List | `scope`, `alertType=stock_shortage`, `stockStatus=out_of_stock|critical|warning` (Dashboard 기준. watch는 상세 필터에서 별도 확인) |
| Stock Watchlist row 클릭 (선택) | 02-2 SKU Detail | `skuId`, `scope` |
| Capacity 카드 / 기준 미달 항목 | 02-1 SKU List (`stockStatus=critical|warning|watch|out_of_stock` 필터) | `scope`, `stockStatus` |
| Capacity 카드 / 기준 초과 항목 | 02-1 SKU List (`stockStatus=overstock` 필터) | `scope`, `stockStatus=overstock` |
| Zone breadcrumb / ScopeSelector | 03-2 Zone Detail | `warehouseId`, `zoneId` |

## 7. 02 Inventory - SKU

### 7.1 화면 목적

SKU 기준 재고 목록 / SKU 상세 / 보충 요청. Zone별 공간 구조는 03 Zone에서 다루고, 여기는 SKU 단위 흐름.

### 02-1 SKU List

```text
SKU List
├─ 상단: Scope / 검색 / status 필터 / sort
├─ bulk checkbox
├─ Request Refill button (선택 시 활성화. overstock SKU는 선택 불가)
├─ table  ← 기본 정렬: capacityRate 작은순(asc) — 위험도 높은 SKU 우선
│  ├─ checkbox  (overstock SKU는 비활성화)
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Qty
│  ├─ Location (예: A Zone / Sec-1)
│  └─ Status (normal / watch / warning / critical / out_of_stock / overstock)
└─ pagination (Showing 1 to 10 of {totalCount} results. MVP page size 10 고정)
```

`Last Updated`와 `Actions` 컬럼은 목록에서 제거하고 SKU Detail에서 보여줍니다. row click → SKU Detail. checkbox 선택 후 Request Refill 버튼 활성화 → 02-3 Modal. 여러 SKU를 한 번에 선택해 하나의 Request Refill 요청으로 보낼 수 있으며, 서로 다른 Zone / Section의 SKU도 한 요청으로 묶을 수 있습니다. 요청 제출 성공 시 toast/notification으로 성공 상태를 표시합니다.

**기본 정렬은 `capacityRate` 작은순(asc)**입니다 — `out_of_stock` (0%) → `critical` (~20%) → `warning` (20~70%) → `watch` (70~95%) 순으로 위험도가 높은 SKU가 상단에 노출됩니다. `watch`는 즉시 보충보다 관찰 / 추이 확인이 필요한 항목입니다.

`overstock` 상태 SKU는 보충 대상이 아니므로 **checkbox / Request Refill 버튼이 비활성화**됩니다 (`metric_definitions.md` §6, `pending §3.8`). 운영자가 잘못된 보충 요청을 차단하는 MVP 안전장치입니다. 화면에는 긴 설명을 상시 노출하지 않고, disabled checkbox hover/focus 시 `Above standard - refill not available` 수준의 짧은 tooltip만 제공합니다.

### 02-2 SKU Detail

```text
SKU Detail
├─ Back to SKU List
├─ SKU 헤더 (SKU ID / Product Name / Location / Status)
├─ 액션 버튼: Request Refill (overstock 상태면 비활성화) / 신규 입고 (MVP 직접 입력)
├─ 요약 카드
│  ├─ Current Qty
│  ├─ Standard 상태 (below standard / above standard / shortage / excess 표시)
│  ├─ Location (Zone / Section)
│  └─ Last Updated
├─ Stock Trend chart (date × qty)
├─ SKU Information (category, supplier, uom, batchInfo)
├─ Validity Summary (nearestExpiryDate, d30Qty, d7Qty, Lot/Batch별 목록)
└─ Recent Stock Events (최근 입고/출고/수량 변경 이력 + snapshot 후보)
```

SKU 단일 만료일을 확정값처럼 보여주지 않습니다. 유통기한은 Lot/Batch 단위이며 04 Validity Tracking에서 관리합니다.

`신규 입고` 버튼은 MVP에서 실제 입력 모달/패널을 엽니다. SKU Detail의 현재 SKU를 기본값으로 두고, 유통기한, 입고 수량, Zone/Section, slotId 또는 위치 메모를 입력받습니다. 저장 시 신규 배치 생성 또는 동일 유통기한 배치 합산 결과를 반영하고, F-019 이벤트 로그와 F-009 재고 현황을 갱신합니다 (`pending §2.18` 참고).

### 02-3 Refill Request Modal

```text
Refill Request Modal
├─ selected SKU list
├─ requested quantity
├─ reason / note
└─ submit (운영 관리자 검토 큐로 전송)
```

MVP에서는 요청 생성 / 큐잉만 처리하며 실제 발주 API 호출은 후순위입니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| SKU row click | 02-2 SKU Detail | `skuId` |
| checkbox + Request Refill 버튼 | 02-3 Refill Request Modal | `selectedSkuIds[]` |
| Modal Submit | 02-1 SKU List 복귀 + 토스트 | `requestId`, `status` |
| 신규 입고 버튼 (MVP) | 입고 등록 모달/패널 | `skuId`, `zoneId`, `sectionId` |
| Validity Summary row click | 04 Validity Tracking (해당 SKU 필터) | `skuId`, `lotId/batchId` |

## 8. 03 Inventory - Zone / Section

### 8.1 화면 목적

공간 기반 재고 상태와 현장 이벤트 확인. Section이 화면 시각화의 최소 공간 단위 (Slot은 백엔드 데이터 모델 전용).

### 화면 분리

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
├─ 상단: Scope All Zones / Updated 시각
├─ Zone 카드 그리드
│  ├─ Zone A: sectionCount, status, belowStandardSkuCount, lowStockSectionCount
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

1차 구현은 3D가 아니라 2D 렌더링입니다. 가장 작은 클릭 단위는 Section이며, Section은 화면 좌표 `x`, `y`, `width`, `height`를 가질 수 있습니다. Section 내부 하위 좌표(Slot 좌표)는 화면에서 사용하지 않습니다.

### 03-3 Section Detail

```text
Section Detail
├─ 상단: Section 정보 (Section명, Zone명, 대표 SKU, 상태)
├─ 요약 카드 (Current Qty, Capacity / Target 상태, Main SKU, Last Updated)
├─ Section Stock Overview
│  └─ Quantity visualization only (실제 위치가 아닌 수량 도식)
├─ Section Information (창고/Zone/Section/대표 SKU/상태/Updated 시각)
├─ Section SKU List (skuId, productName, currentQty, status)
├─ Related Alerts (alertId, type, description, priority, status)
└─ Recent Section Events
   └─ Event row click → Snapshot 상세
```

Section 안의 칸은 실제 위치, 선반, 하위 구획을 의미하지 않습니다. 화면 문구로 `Quantity visualization only`를 표시합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Zone card (03-1) | 03-2 Zone Detail | `warehouseId`, `zoneId` |
| Cross-Zone Watchlist row (03-1) | 03-3 Section Detail 또는 02-2 SKU Detail | `zoneId`, `sectionId`, `skuId` |
| Section card (03-2) | 03-3 Section Detail | `zoneId`, `sectionId` |
| Recent Section Event row | Snapshot 상세 | `eventId`, `snapshotUrl` |
| Section SKU row (03-3) | 02-2 SKU Detail | `skuId` |
| Related Alerts row (03-3) | 05 Alert List 상세 | `alertId` |

## 9. 04 Validity Tracking

### 9.1 화면 목적

`SKU + Lot/Batch + expiryDate` 단위 임박 재고 확인 + FEFO 우선순위.

### 레이아웃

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
   ├─ 원본 이미지 후보 / crop 이미지 후보 (분석 서버 응답 확정 시)
   ├─ OCR 결과 후보 (확정 시)
   └─ 수동 보정 (F-014 보정 부분)
```

같은 SKU라도 Lot/Batch가 다르면 서로 다른 row로 표시됩니다.

분석 서버 outer envelope(`scan_id`, `target_item_id`, `retry_target_ids`, `detected_item_count`)은 본 화면에 노출되지 않으며, **08 AI Monitoring Console (Grafana)** 에서만 노출됩니다. 본 화면은 Cloud FastAPI가 `items[]`을 Batch 단위로 가공한 결과만 표시합니다 (`SKU + Batch + expiryDate` row). `read_method` (barcode / ocr)는 기본 목록 컬럼이 아니라 row 상세/보조 정보로 표시합니다.

선택 checkbox의 용도(일괄 조치 등)는 향후 확정 대상입니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| row click | Lot/Batch 상세 (모달 또는 별도 화면) | `validityItemId` (`skuId + batchId + expiryDate`) |
| 위치 link | 03-3 Section Detail | `zoneId`, `sectionId` |
| SKU link | 02-2 SKU Detail | `skuId` |
| 수동 보정 제출 | 본 화면 복귀 + 토스트 | `expiryId`, `newExpiryDate`, `reason` |

## 10. 05 Alert List

### 10.1 화면 목적

사용자의 확인 또는 조치가 필요한 이벤트만 모아 처리.

### 레이아웃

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

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Alert row click | Alert 상세 (모달 또는 별도 화면) | `alertId` |
| 관련 SKU link | 02-2 SKU Detail | `skuId` |
| 위치 link | 03-3 Section Detail | `zoneId`, `sectionId` |
| Snapshot link | Snapshot 상세 | `eventId`, `snapshotUrl` |
| 처리 상태 액션 | 본 화면 복귀 + 토스트 | `alertId`, `nextStatus`, `comment` |

## 11. 06 Alert Settings

### 11.1 화면 목적

SKU별 Standard Qty / 안전 재고 + Alert Rule on/off 설정.

### 레이아웃

```text
Alert Settings
├─ 상단: Scope summary
├─ Stock Thresholds
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Current Qty
│  ├─ Standard Qty
│  └─ Alert When 조건
├─ Alert Rules
│  ├─ Validity Risk toggle (warningDays / criticalDays)
│  ├─ Device Issue toggle (heartbeatTimeoutSec / streamTimeoutSec / collectionDelayMin)
│  └─ Abnormal Access toggle (detectionRule / actionRequired)
├─ 설정 변경 정보 (updatedBy / updatedAt)
└─ Save / Reset
```

SKU별 기준 수량은 `Standard Qty` 또는 `Capacity Standard`로 표시합니다. 내부 계산에서 `baselineQty`를 유지하더라도 화면에는 baseline이라는 단어를 노출하지 않습니다. 부족 재고의 1차 기준은 SKU별 기준이며 Section 점유율은 보조 시각화로만 둡니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Save | 본 화면 복귀 + 토스트 | rule payload |
| Reset | 본 화면 (변경 전 값으로 복원) | — |

## 12. 07 Operational Stats

### 12.1 화면 목적

재고 운영 관리자 전용 분석 화면. 반복 부족 / 빠른 소진 / 출고 흐름 / 현장 요청 → 보충·발주 판단.

### 레이아웃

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

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Inbound / Outbound / Shortage Top 3 row | 02-2 SKU Detail | `skuId` |
| Field Requests row | Request 상세 | `requestId` |
| Decision Candidate row | 02-2 SKU Detail 또는 별도 후보 상세 | `skuId`, `signal` |
| 발주 신청 버튼 | 발주 품목 sub-page | `scope`, `period` |
| 발주하기 (MVP) | "Post-MVP 예정" 안내 모달 | — |
| Generate Report | Report draft / 다운로드 | `reportId` |

## 13. 08 AI Monitoring Console — Grafana 위임

### 13.1 화면 목적

AI / 시스템 모니터링 담당자 독립 콘솔. **2026-05-06 결정: Grafana로 위임** (`pending §3.20`). frontend는 5 패널을 직접 설계하지 않고 진입점만 책임집니다.

### 레이아웃

```text
08 AI Monitoring Console (frontend 책임 범위)
└─ 진입점 (외부 링크 / iframe / redirect 중 결정 — pending §2.20)
   └─ Grafana 대시보드 (5 패널 모두 Grafana에서 제공)
      ├─ Camera / Device Status
      ├─ Scan Progress (scan_id, mode, target_item_id, read_success_count, read_fail_count, items[])
      ├─ Plotter Position
      ├─ Performance & Telemetry
      ├─ Detection / Motion Events
      └─ System Logs
```

frontend가 직접 구현해야 할 항목은 다음 중 하나입니다 (`pending §2.20`):

- AI / 시스템 모니터링 담당자만 접근 가능하도록 라우터 가드 + 진입 버튼/링크
- iframe 임베딩(권한·CORS 정책 필요) 또는 별도 탭 redirect

분석 서버 응답 outer envelope(`scan_id`, `target_item_id`, `retry_target_ids`)과 item 단위 raw 데이터(`items[]`)는 모두 Grafana에서만 노출됩니다. 04 Validity Tracking 등 운영 화면은 Cloud FastAPI가 가공한 Batch 결과만 표시합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| 좌측 메뉴 `AI Monitoring Console` | Grafana 대시보드 (외부 링크 또는 iframe) | — (Grafana 자체 인증 또는 SSO) |

## 14. 09 Account Profile

### 14.1 화면 목적

모든 역할의 공통 계정 화면. 좌측 하단 사용자 영역 클릭으로 진입. 이름 / 이메일 / 역할 / 접근 Scope 확인 + 비밀번호 변경.

### 레이아웃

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

역할과 접근 Scope는 사용자가 직접 수정하지 않습니다. 권한 변경은 10 User Management에서 처리합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| 비밀번호 변경 button | 비밀번호 변경 모달 | `currentPassword`, `newPassword` |
| 변경 완료 | 본 화면 복귀 + 토스트 | — |

## 15. 10 User Management

### 15.1 화면 목적

운영 관리자(본인 Scope 이하)와 슈퍼 어드민(전체 Scope)의 사용자 초대 + 권한 부여.

### 레이아웃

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

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| User row | 10-3 User Detail | `userId` |
| Invite button | 10-2 Invite User Modal | — |
| Edit Permissions | 10-4 Permission Assignment | `targetUserId` |
| Disable | 확인 모달 + 본 화면 복귀 | `userId` |

## 16. 11 Company Management

### 16.1 화면 목적

슈퍼 어드민 전용. 고객사 / 지점 / 창고 / Zone / Section 트리와 운영 관리자 배정 관리.

### 레이아웃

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

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| Company row | 11-2 Company Scope Management | `companyId` |
| Add Company | Company 등록 모달 | — |
| Operator Assignment | 11-3 | `companyId` |

## 17. 다음 v2 Wireframe 생성 순서

Stitch / Figma 작업 진입 시 권장 순서:

1. 공통 사이드바 / Top Bar 프레임 확정 (§2 + §3)
2. 00 Auth (Login + Password Reset Request Modal)
3. 01 Dashboard (Field Manager / Ops Manager 분기는 Scope만 차이로 처리할지 결정 — `pending §2.1` 참고)
4. 02 SKU List / SKU Detail / Refill Request Modal
5. 03 Zone Overview / Zone Detail / Section Detail
6. 04 Validity Tracking
7. 05 Alert List
8. 06 Alert Settings
9. 07 Operational Stats
10. 08 AI Monitoring Console (Grafana 위임 — frontend는 진입점만)
11. 09 Account Profile
12. 10 User Management (4 sub-page)
13. 11 Company Management (3 sub-page)

## 18. 화면 표시 가이드 보완

### Capacity / Standard Qty / Safety Stock

> Capacity, Standard Qty, Safety Stock, 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 화면 표시 위치와 UI 블록만 관리합니다.

화면 표시:

- `Standard Qty` / `Capacity Standard`: SKU별 기준 재고
- `Below standard`, `Low capacity`, `Shortage`, `Refill needed`: 조치 중심 용어
- `baselineQty`: 내부 계산 필드명. 화면에는 노출하지 않음
- `Safety Stock` ↔ `Capacity`는 06 Alert Settings에서 별도 입력 필드로 분리 (`pending §2.17`, `checklist §0.2` 참고)

### Section 내부 시각화

Section 내부의 칸은 실제 위치 좌표가 아닙니다. 화면 문구는 항상 `Quantity visualization only`로 표시합니다. Slot 단위는 백엔드 데이터 모델 전용이며 frontend 화면에서는 사용하지 않습니다 (08 AI Monitoring Console은 Grafana 위임이므로 frontend 화면 예외 없음).

### Alert Settings 두 영역 구조

```text
Alert Settings
├─ Stock Thresholds (SKU별 Standard Qty / Safety Stock 설정)
└─ Alert Rules (Validity / Device / Abnormal Access on/off + 기준값)
```

이 두 영역을 별도 카드/섹션으로 구분합니다.

### 분석 서버 원본 응답 노출 정책 (2026-05-06 SSAFY 연동 PDF 기준)

| 화면 | 분석 서버 원본 필드 노출 |
|---|---|
| 04 Validity Tracking row 상세 | ❌ Cloud FastAPI가 `items[]`을 Batch 단위로 가공한 결과만. SKU 매칭 실패(`sku_identified=false`) 항목 표시 정책은 `pending §2.10` |
| 08 AI Monitoring Console (Grafana) | ✅ outer envelope (`scan_id`, `mode`, `target_item_id`, `retry_target_ids`, `detected_item_count`, `read_success_count`, `read_fail_count`) + `items[]` raw 모두 |
| 그 외 화면 | ❌ |

판독 성공 / SKU 매칭 두 단계는 `read_success` + `sku_identified`로 분리 관리합니다 (`pending §3.10`).

### 신규 입고 버튼 (F-014 입고 부분)

02-2 SKU Detail 헤더 액션 영역에 "신규 입고" 버튼을 배치합니다. 클릭 시 MVP 입고 등록 모달/패널을 열고 다음 값을 입력받습니다.

```text
Inbound Registration
├─ SKU (현재 SKU 기본 선택)
├─ Expiry Date
├─ Inbound Qty
├─ Zone / Section
├─ Slot ID 또는 위치 메모 (백엔드 모델 합의 필요)
└─ Save / Cancel
```

저장 후 신규 배치 생성 또는 동일 유통기한 배치 수량 합산 결과를 반영합니다. 수동 입력 직후 즉시 플로터 재촬영은 하지 않고, 정합성 검증은 H-003 정기 순찰(Post-MVP)과 연결합니다 (`checklist §5.3`, `pending §2.18`).
