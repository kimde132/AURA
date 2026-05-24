# Page Layout Outline (v2)

이 문서는 AURA v2 화면별 1차 레이아웃, UI 블록, 화면 이동 파라미터를 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. **백엔드 / 디자이너에게 화면을 공유할 때의 단일 기준 문서**이며, Stitch / Figma 작업 진입 시 본 문서를 따릅니다.

이전 V0/V1 산출물은 [`version_history.md`](version_history.md) 참고 (보존본은 git history). 이전 v2 분리 문서였던 `wireframe_data_specification.md`의 내용은 본 문서로 통합되었습니다.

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
─ Account Profile (좌측 하단)
```

> 11 Company Management는 Post-MVP 이연 (§16 + `pending §2.29`). MVP는 슈퍼 어드민이 User Management만 다룸 (운영 관리자 / 현장 관리자 / AI 모니터 계정 생성 + 권한 부여 + Account Profile 조회).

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
| 01-1 | Dashboard - Field Manager | 현장 재고 관리자 | **구현 완료** (01-2와 동일 화면, scope만 차이) |
| 01-2 | Dashboard - Ops Manager | 재고 운영 관리자 | **구현 완료** (01-1과 동일 화면, scope만 차이) |
| 02-1 | SKU List | 현장 / 운영 | 확정 |
| 02-2 | SKU Detail | 현장 / 운영 | 정책 확정 / Stitch 작성 대상 |
| 02-3 | Refill Request Modal | 현장 / 운영 | 정책 확정 / Stitch 작성 대상 |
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
| 11 | Company Management | 슈퍼 어드민 | 🔵 **Post-MVP** (multi-tenant 확장 시점에 진입, `pending §2.29`) |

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

> 구현 기준 갱신 (2026-05-09) — Phase 3 도입 + Period 필터 보강 후 실제 UI 정합.

```text
Dashboard
├─ Scope breadcrumb은 TopBar에 (DHL > Singapore > Warehouse 1 > Zone A)
├─ Header: 타이틀 단독 행 ("Dashboard")
├─ Controls 행 (좌: Period 토글 / 우: Updated 시각)
│  ├─ Period 토글 [Today | 1 Week | 1 Month | Custom]  (Today 기본, 활성은 흰 배경)
│  │  └─ Custom 활성 시 date input 2개 노출 (start ~ end, default 최근 10일)
│  └─ Updated 14:23 (frontend fetch 시각, MVP. Phase 6 진입 시 socket push 시각으로 전환)
├─ KPI 카드 4개 (icon-left 디자인)
│  ├─ Inbound   (cases / units, changeRate)             아이콘: download
│  ├─ Outbound  (cases / units, changeRate)             아이콘: upload
│  ├─ Validity  (totalRiskCount items, Within baseDays · ±deltaCount)
│  │             아이콘: schedule
│  └─ Capacity  (standardCoverage% vs standard, belowBaselineCount SKUs below standard)
│                아이콘: inventory_2 + 카드 하단 노란 progress bar (full-width)
├─ 본문 Grid (3 equal columns)
│  ├─ SKU Movement Top 5
│  │   헤더 토글 [Inbound | Outbound] — split 아닌 활성 탭 전환 (closure state)
│  │   row × 5: SKU 이름 + units 수치 + 노란 막대 (활성 탭 max 대비 비율)
│  │   row click → 02-2 SKU Detail (#/inventory/sku-detail?id=...)
│  ├─ Validity Top List
│  │   3-col 테이블: SKU Name / Location (zone/section) / D-day pill
│  │   D-day pill 색: 빨강(critical) / 주황(warning) / 회색(expired) / 녹색(normal)
│  │   View more → 04 Validity Tracking
│  └─ Stock Watchlist
│      빨강 배경 헤더: ▲ urgent · ⊘ below standard 카운트
│      3-col 테이블: SKU / Shortage / Status 뱃지 (6단계 stockStatus 색)
│      View All → 05 Alert List (alertType=stock_shortage 필터 자동)
└─ Zone Summary는 Dashboard 카드 아님 — TopBar ScopeSelector / zoneStore에서 사용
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

> 필드명은 toCamel 변환 후 frontend가 받는 이름. 실 backend 응답 검증 완료 (2026-05-09).

| UI 블록 | 표시값 (camelCase) | API 출처 |
|---|---|---|
| Inbound 카드 | `cases`, `units`, `changeRate` | `/dashboard/inbound` |
| Outbound 카드 | `cases`, `units`, `changeRate` | `/dashboard/outbound` |
| Validity 카드 | `totalRiskCount`, `baseDays`, `deltaCount` (응답에 sub-카운트 `criticalCount`, `warningCount` 포함되나 MVP UI 미표시) | `/dashboard/validity` |
| Capacity 카드 | `standardCoverage`, `belowBaselineCount` (+ 하단 progress bar) | `/dashboard/capacity.scopeSummary` |
| SKU Movement Top 5 | `inbound[]` / `outbound[]` (헤더 토글로 전환) | `/dashboard/top-items` |
| Validity Top List | `items[]` (`displayName`, `daysRemaining`, `status`, `sectionName`, `zoneName`) | `/dashboard/validity-list` |
| Stock Watchlist | `urgentCount`, `topAttentionList[]` | `/dashboard/capacity.alertSummary`, `/dashboard/capacity.topAttentionList` |

Capacity KPI 카드는 다음 문구를 기준으로 디자인합니다.

```text
Capacity
├─ 76% vs standard
└─ 8 SKUs below standard
```

Capacity 상단 카드 줄 구성 (구현 기준):

- 라벨 좌측에 `inventory_2` 아이콘 + `Capacity` 텍스트
- 큰 숫자 `76%` + 인라인 보조 문구 `vs standard`
- 작은 보조 문장 `8 SKUs below standard`
- **카드 하단에 노란 progress bar (full-width, 4px height) — `standardCoverage` 비율로 채워짐 (Chart.js 아닌 순수 CSS, DHL yellow)**

`standardCoverage`는 큰 숫자 KPI로 표시하고, `belowBaselineCount`는 보조 문장으로 표시합니다. `totalShortageQty`는 Dashboard Capacity 카드 기본 문구에 표시하지 않고, Operational Stats 또는 Stock Watchlist row 상세에서 SKU 단위 부족량 문구로 사용합니다. `overstock` 카운트는 MVP Dashboard Capacity 카드와 Stock Watchlist에 직접 표시하지 않고, SKU List의 `stockStatus=overstock` 필터 또는 Post-MVP overstock 흐름에서 다룹니다.

```text
Stock Watchlist
├─ 빨강 배경 헤더 박스
│  ├─ ▲ 3 urgent              (Material `error` icon, 빨강)
│  └─ ⊘ 8 below standard       (Material `remove_circle` icon, 회색)
├─ 3-col 테이블 (max 5 row)
│  ├─ SKU 이름                 (예: Aspirin 500mg)
│  ├─ Shortage                 (frontend 산출 = standardQty - currentQty, "X short" 형식)
│  └─ Status 뱃지              (6단계 stockStatus 색)
└─ 카드 헤더 우측 [View All →]
```

Stock Watchlist row는 전체 Alert List를 그대로 복제하지 않고, `/dashboard/capacity.topAttentionList` 중 재고 상태 기반 주의 항목을 우선순위순으로 요약합니다. row의 status 뱃지는 6단계 stockStatus(`out_of_stock`/`critical`/`warning`/`watch`/`normal`/`overstock`)를 모두 표현 가능하지만, 백엔드가 `topAttentionList`에 담아 보내는 후보는 주로 `out_of_stock` / `critical` / `warning`입니다.

요약 카운트 기준 (header):

- `3 urgent`: `stockStatus in {out_of_stock, critical}` → `alertSummary.urgentCount`
- `8 below standard`: `stockStatus in {out_of_stock, critical, warning}` → `scopeSummary.belowBaselineCount`

row의 1차 정보는 **SKU명 / 부족량 / 상태 뱃지**. 위치(zone/section)와 `currentQty vs standardQty`는 row 상세 hover 또는 row click 후 SKU Detail에서 확인합니다.

표시 우선순위 (정렬):

1. `out_of_stock` / `critical` — 빨강 강조 뱃지
2. `warning` — amber/orange 뱃지
3. `watch` — Dashboard Stock Watchlist 첫 화면 노출 가능하나, top 5 limit 때문에 더 긴급한 row가 충분하면 후순위로 밀림
4. `overstock` — Watchlist에 미포함 (SKU List `stockStatus=overstock` 필터에서만 확인)

`overstock` SKU는 MVP Stock Watchlist에 포함하지 않습니다. 기준 초과는 Capacity 카드 또는 SKU List `stockStatus=overstock` 필터에서 확인하고, Post-MVP에서 overstock alert / 원인 검토 흐름을 별도로 정의합니다.

Zone Summary는 `/scope/zones`로 분리된 글로벌 Scope 데이터입니다. Dashboard 본문에 독립 카드로 고정하지 않고, TopBar ScopeSelector 또는 필요 시 Zone 진입 보조 UI에서 사용합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| **SKU Movement Top 5 row** (Inbound / Outbound) | **02-2 SKU Detail** | `id` (해시 query, `#/inventory/sku-detail?id=...`) |
| Validity Top List / Validity 카드 View more | 04 Validity Tracking | `scope`, `period`, `baseDays` |
| Stock Watchlist / View All | 05 Alert List | `scope`, `alertType=stock_shortage`, `stockStatus=out_of_stock|critical|warning` (Dashboard 기준. watch는 상세 필터에서 별도 확인) |
| Stock Watchlist row 클릭 (선택) | 02-2 SKU Detail | `skuId`, `scope` |
| Capacity 카드 / 기준 미달 항목 | 02-1 SKU List (`stockStatus=critical|warning|watch|out_of_stock` 필터) | `scope`, `stockStatus` |
| Capacity 카드 / 기준 초과 항목 | 02-1 SKU List (`stockStatus=overstock` 필터) | `scope`, `stockStatus=overstock` |
| Zone breadcrumb / ScopeSelector | 03-2 Zone Detail | `warehouseId`, `zoneId` |

> **변경 (2026-05-09)**: Top Movement row click 목적지를 02-1 SKU List → **02-2 SKU Detail**로 직접 진입으로 변경 ([ui_api_mapping.md §01](architecture/ui_api_mapping.md) 참고). 사유: row가 단일 SKU를 가리키므로 디테일로 즉시 가는 게 클릭 수 ↓.

## 7. 02 Inventory - SKU

### 7.1 화면 목적

SKU 기준 재고 목록 / SKU 상세 / 보충 요청. Zone별 공간 구조는 03 Zone에서 다루고, 여기는 SKU 단위 흐름.

### 02-1 SKU List

```text
SKU List
├─ 상단: Global Scope 적용 상태 / 검색 / status 필터(dropdown) / sort(dropdown)
├─ 우측 상단 액션: 신규 입고 / Request Refill (선택 시 활성화)
├─ bulk checkbox
├─ table  ← 기본 정렬: capacityRate 작은순(asc) — 위험도 높은 SKU 우선
│  ├─ checkbox  (overstock SKU는 비활성화)
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Qty (현재 수량 숫자만)
│  ├─ Capacity Rate (%)
│  ├─ Location (예: A Zone / Sec-1)
│  └─ Status (normal / watch / warning / critical / out_of_stock / overstock)
└─ pagination (Showing 1 to 10 of {totalCount} results. MVP page size 10 고정)
```

`Last Updated`와 `Actions` 컬럼은 목록에서 제거하고 SKU Detail에서 보여줍니다. 목록의 `Last Updated`는 "최근 발주", "최근 입고", "최근 스캔", "최근 수동 보정"을 구분하지 못해 운영 판단을 흐릴 수 있으므로, 정확한 판단은 SKU Detail의 `Recent Stock Events`와 `Stock Trend`에서 확인합니다. 상세 이동은 전체 row click이 아니라 `SKU ID` 또는 `Product Name` 링크 클릭으로 제한합니다. checkbox는 선택 전용이고, 선택 후 `Request Refill` 버튼 활성화 → 02-3 Modal로 이동합니다. 여러 SKU를 한 번에 선택해 하나의 Request Refill 요청으로 보낼 수 있으며, 서로 다른 Zone / Section의 SKU도 한 요청으로 묶을 수 있습니다. 요청 제출 성공 시 toast가 아니라 확인형 overlay/dialog를 띄우고, 사용자가 OK를 눌러 닫습니다.

**기본 정렬은 `capacityRate` 작은순(asc)**입니다 — `out_of_stock` (0%) → `critical` (~20%) → `warning` (20~70%) → `watch` (70~95%) 순으로 위험도가 높은 SKU가 상단에 노출됩니다. `watch`는 즉시 보충보다 관찰 / 추이 확인이 필요한 항목입니다.

TopBar Scope는 데이터 접근 범위를 정하는 전역 필터입니다. SKU List 안에는 scope를 다시 좁히는 Zone 필터를 두지 않고, Zone / Section은 `Location` 컬럼에서만 확인합니다. 화면을 단순하게 유지하기 위해 MVP toolbar는 `Search`, `Status filter`, `Sort`만 둡니다.

MVP 필터 옵션은 `searchQuery`, `stockStatus`입니다. `stockStatus`는 `All / Out of stock / Critical / Warning / Watch / Normal / Above standard(overstock)` 드롭다운으로 노출합니다. MVP 정렬 옵션은 `capacityRate`, `skuId`, `currentQty`이며 기본값은 `capacityRate asc`입니다. `zone` 정렬과 `productName` 정렬은 Post-MVP입니다.

TopBar 우측의 bell/notification은 전역 알림 센터 진입점으로 유지합니다. 단, `Request Refill`처럼 사용자가 명시적으로 전송한 업무 요청의 성공 피드백은 우측 상단 toast가 아니라 확인형 overlay/dialog로 처리합니다.

`overstock` 상태 SKU는 보충 대상이 아니므로 **checkbox / Request Refill 버튼이 비활성화**됩니다 (`metric_definitions.md` §6, `pending §3.8`). 운영자가 잘못된 보충 요청을 차단하는 MVP 안전장치입니다. 화면에는 비활성 사유 설명 문구나 tooltip을 노출하지 않고, 규칙은 metric/page rule 문서에만 둡니다.

### 02-2 SKU Detail

> 2026-05-09 Track 1 확정: SKU Detail은 Option B 정책을 사용합니다. `Status Badge`와 `Capacity Rate(%)`를 가장 크게 강조하고, `Current Qty / Standard Qty`는 하나의 묶음으로 표시합니다. `Location`은 같은 크기의 KPI 카드로 나열하지 않고 SKU hero header 안의 metadata chip/block으로 배치합니다. `Last Updated`는 DB의 단일 updatedAt처럼 보이지 않도록 `Last Scan: 10 mins ago` indicator로 표현하며, 이 값은 API fetch/socket.io push 수신 시각과 최근 scan/event 시각을 기준으로 한 표시값입니다.

확정 레이아웃:

```text
SKU Detail
├─ Back to SKU List
├─ SKU hero header
│  ├─ SKU ID / Product Name
│  ├─ Status badge + Capacity Rate 강조
│  ├─ Current Qty / Standard Qty
│  ├─ Location chip (Warehouse / Zone / Section)
│  ├─ Nearest Expiry mini indicator
│  └─ Last Scan indicator
├─ Action: Request Refill (overstock이면 disabled)
├─ Stock Trend chart (7d/30d toggle, Chart.js line chart + Standard Qty threshold line)
├─ SKU Information
├─ Validity Summary (Top 3 Lot/Batch + View All in Validity Tracking)
└─ Recent Stock Events (최근 5~10건의 유의미한 변동 row/list + row detail)
```

`Stock Trend`는 Chart.js line chart로 구현합니다. MVP에서는 7일 / 30일 toggle만 두고 Custom calendar는 제외합니다. `Standard Qty` 기준선은 Chart.js annotation plugin을 쓰거나, 동일한 y값을 반복하는 두 번째 dataset으로 dotted line을 그릴 수 있습니다. MVP에서는 의존성을 줄이기 위해 두 번째 dataset 방식으로 시작하는 것을 우선합니다.

`Recent Stock Events`는 모든 로그 테이블이 아니라 event timeline 성격의 row/list입니다. 기본 노출은 최근 5~10건의 inbound, outbound, manual correction, refill request 등 유의미한 변동입니다. 수량 변동 없는 정기 scan은 timeline에 쌓지 않고 `Last Scan` indicator로 처리합니다. Event row를 누르면 상세 modal/panel로 진입하되, MVP에서는 정밀 분석 화면으로 키우지 않습니다. 상세는 근거 사진 1장, 간단한 motion 설명(예: picking motion), 그리고 "이 이벤트로 재고가 N개에서 M개로 변경됨" 정도의 요약만 제공합니다.

`Validity Summary`는 Top 3 Lot/Batch 요약 + drill-down으로 확정합니다. 헤더에는 `Nearest Expiry`를 작게 표시하고, 본문에는 임박한 batch/lot 3개만 보여줍니다. `View All in Validity Tracking`을 누르면 04 Validity Tracking으로 이동하며 `skuId` 필터가 자동 적용됩니다. 이 이동은 SKU Detail의 주목적을 재고 파악으로 유지하고, 유통기한 전체 분석은 04 페이지에서 정확한 lot/batch 기준으로 보게 하기 위함입니다.

SKU Detail의 `Request Refill`은 02-3 공통 modal을 사용합니다. `stockStatus === overstock`이면 disabled입니다. MVP에서는 disabled 버튼 클릭 시 별도 toast를 띄우지 않고, Post-MVP 후보로 overstock 사유 click feedback/toast를 검토합니다.

```text
SKU Detail
├─ Back to SKU List
├─ SKU 헤더 (SKU ID / Product Name / Location / Status)
├─ 액션 버튼: Request Refill (overstock 상태면 비활성화)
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

SKU List에서 제거한 `Last Updated` 판단은 SKU Detail에서 처리합니다. `Stock Trend`는 기간별 수량 흐름을 보여주고, `Recent Stock Events`는 최근 입고/출고/스캔/수동 보정 같은 이벤트 타입과 시각을 분리해 보여줍니다.

SKU 단일 만료일을 확정값처럼 보여주지 않습니다. 유통기한은 Lot/Batch 단위이며 04 Validity Tracking에서 관리합니다.

`신규 입고`는 SKU Detail이 아니라 02-1 SKU List 상단 액션으로 진입합니다. MVP에서는 버튼 위치만 정의하고 실제 입력 폼/저장 방식은 Post-MVP에서 설계합니다 (`pending §2.18` 참고).

#### 02-2 추가 확정: SKU/Batch별 최신 시각과 과거 이벤트 조회

화면 전체 updated 시각과 SKU/Batch 단위 최신 이벤트 시각은 분리합니다. Dashboard나 TopBar의 updated 시각은 API fetch 또는 socket.io push를 받은 화면 단위 시각입니다. 반면 SKU Detail의 `Last Scan` / `Last Event`는 해당 SKU 또는 해당 Batch에 실제로 연결된 마지막 scan/event 시각입니다. 백엔드가 SKU/Batch별 `lastEventAt`, `lastScanAt`, `batchUpdatedAt`을 내려주면 그 값을 우선 표시하고, 없으면 프론트 수신 시각(`receivedAt`)은 보조 indicator로만 사용합니다.

이 값들은 MVP에서 반드시 신규 API 필드로 요구하지는 않습니다. `GET /inventory/events`의 `created_at`과 MongoDB `inventory`의 `last_scanned_at` / `last_updated_at`처럼 이미 존재하는 값으로 표시할 수 있으면 우선 사용합니다. 단, API 비교 시 백엔드가 `sku_last_event_at`, `sku_last_scan_at`, `batch_last_event_at` 같은 명시 필드를 줄 수 있는지는 요청 후보로 검토합니다.

SKU Detail 본문의 `Recent Stock Events`는 최근 5건만 기본 노출합니다. 더 오래된 로그는 새 페이지를 만들지 않고 `View All Events`로 같은 SKU의 전체 이벤트 drawer/modal을 열어 확인합니다. 전체 이벤트 보기에서는 기간 필터(7일/30일/custom 후보), event type 필터, pagination을 제공하여 며칠 전 로그도 조회할 수 있게 합니다. 이 구조는 Detail 첫 화면을 가볍게 유지하면서도 추적성은 잃지 않기 위한 기준입니다. 별도 `02-4 Event History` 페이지는 만들지 않습니다.

Event detail의 목적은 "정밀 모션 분석 검증"이 아니라 "재고 변화가 왜 발생했는지 납득할 수 있는 최소 근거 제공"입니다. 따라서 MVP Event detail은 사진 1장 + 짧은 motion label/description + before/after qty 요약만 둡니다. confidence, detected action 원시값, 상세 motion log는 필요 시 Post-MVP 또는 AI Monitoring/운영 로그 영역에서 다룹니다.

Validity Summary의 목적은 재고 판단 화면에서 만료 위험을 빠르게 경고하는 것입니다. 전체 Lot/Batch 유통기한과 수량을 정확히 분석하는 목적은 04 Validity Tracking이 담당합니다. 따라서 SKU Detail은 "이 SKU가 지금 위험한가"를 빠르게 보는 페이지이고, Validity Tracking은 "이 SKU의 어떤 batch/lot을 언제까지 처리해야 하는가"를 판단하는 페이지입니다.

### 02-3 Refill Request Modal

> 2026-05-09 Track 1 확정: Request Refill은 스마트 제안 + 명시적 확인 방식으로 확정합니다. SKU List의 다중 선택과 SKU Detail의 단일 SKU 진입을 같은 modal이 처리합니다.

확정 레이아웃:

```text
Refill Request Modal
├─ selected SKU list (single/multiple)
│  ├─ SKU ID / Product Name / Location
│  ├─ Current Qty / Standard Qty
│  └─ Suggested Request Qty = max(Standard Qty - Current Qty, 0)
├─ editable requested quantity per SKU
├─ reason / note
├─ submit (운영 관리자 검토 큐로 전송)
└─ success confirmation overlay/dialog (OK를 눌러 닫음)
```

요청 수량 기본값은 `Math.max(standardQty - currentQty, 0)`로 제안하고 사용자가 수정할 수 있습니다. 여러 SKU를 선택한 경우 각 SKU를 리스트업하고, 각 row에 제안 수량과 수정 가능한 요청 수량을 둡니다. 제출 성공 후에는 우측 상단 toast를 쓰지 않고 "요청이 성공적으로 전달되었습니다." 확인형 overlay/dialog를 띄우며, 사용자가 OK를 눌러야 닫힙니다.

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
| Modal Submit | 02-1 SKU List 복귀 + 확인형 success overlay/dialog | `requestId`, `status` |
| 신규 입고 버튼 (MVP) | Post-MVP 입고 등록 흐름 진입점 placeholder | `scope` |
| Validity Summary row click | 04 Validity Tracking (해당 SKU 필터) | `skuId`, `lotId/batchId` |

### 02-4 New Inbound Modal

> **v2 narrative status (2026-05-24)** — 본 modal은 **fallback 운영 도구**로만 살아있음.
> v2 정상 흐름에서는 사람이 보충하면 SSS가 박스의 barcode + expiry를 scan하고
> `POST /internal/scan/result` 응답에 `ScanItem.expiry_date`가 포함되어 backend가
> batches를 자동 reconcile + 등록한다 (수동 modal 호출 없음).
> 이 modal은 다음 경우의 fallback path: (1) SSS 다운/지연, (2) 미등록 SKU의 초기
> 검증 데이터 시드, (3) SSS가 못 읽은 박스 사람 손 보정. 시연 narrative ([SimPage v2](../../../docs/demo/demo_scenario_v2.md))
> 에서는 modal trigger를 호출하지 않는다. 자동 path 정합: ADR-024, ADR-039, ADR-044.

> 2026-05-15 Track 2 decision candidate: `New Inbound`은 별도 페이지를 만들지 않고 02-1 SKU List 상단 액션에서 여는 focused modal로 둔다. 기존에는 버튼 위치만 MVP에 두고 입력 UI를 Post-MVP로 미뤘지만, 비상 상황에서 수동 입고가 필요할 수 있으므로 MVP 후보로 재검토한다.

#### 목적

SSS scan으로 자동 등록되지 못한 상황(서비스 다운, 미등록 SKU, 인식 실패 보정 등)에 한해 현장 운영자가 특정 SKU를 특정 Section에 수동 입고 등록한다. v2 정상 흐름의 inbound 등록은 SSS scan 응답이 담당하며, 이 modal은 그 흐름이 안 될 때를 위한 제한된 fallback 운영 도구다.

#### 진입점

- 02-1 SKU List 상단 우측 `New Inbound` 버튼.
- SKU row를 선택하지 않아도 열 수 있다.
- SKU row가 1개 선택된 상태에서 열면 해당 SKU와 Location을 prefill한다.
- 여러 SKU가 선택된 상태에서는 prefill하지 않고, 단일 SKU 입고 입력으로 시작한다. 다중 SKU 일괄 입고는 Post-MVP 후보로 둔다.
- SKU Detail과 Section Detail에는 기본 진입 버튼을 두지 않는다. 입고 등록의 시작점은 SKU List로 유지한다.

#### Modal Layout

```text
New Inbound Modal
├─ Header
│  ├─ title: New Inbound
│  └─ subtitle: Register received quantity for one SKU in one section.
├─ Context row
│  ├─ Scope: DHL / Singapore / Warehouse 1
│  └─ Current mode: Manual inbound
├─ Form
│  ├─ SKU selector
│  │  ├─ search/select by SKU ID or Product Name
│  │  └─ selected SKU preview: SKU ID, Product Name, current status
│  ├─ Location selector
│  │  ├─ Zone select
│  │  └─ Section select
│  ├─ Expiry Date input
│  ├─ Inbound Qty input
│  └─ Read-only preview
│     ├─ Current Qty
│     ├─ Standard Qty
│     └─ Expected Qty After Inbound
├─ Inline warning area
│  └─ Existing backend limitation / validation message
└─ Footer
   ├─ Cancel
   └─ Register Inbound
```

#### 입력 필드

| Field | Required | Source | Rule |
|---|---:|---|---|
| SKU | Yes | `GET /inventory/stock` rows or current selected row | `sku_id`를 submit한다. 표시명은 Product Name + SKU ID. |
| Zone | Yes | TopBar scope / stock row location / zone list | 특정 Zone 선택. All Zones 상태에서는 사용자가 선택한다. |
| Section | Yes | selected Zone의 section list | `section_id`를 submit한다. |
| Expiry Date | Yes | user input | today 이전 날짜는 차단한다. |
| Inbound Qty | Yes | user input | positive integer only. 0, negative, decimal은 차단한다. |

현재 백엔드 `POST /inventory/inbound` request body는 `{ sku_id, section_id, expiry_date, qty }`만 받는다. 따라서 supplier, memo, barcode, batch code, approval status, reason은 MVP 모달에 넣지 않는다. 해당 필드는 API schema가 확장될 때 Post-MVP로 추가한다.

#### Submit Flow

```text
User clicks Register Inbound
├─ frontend validation
│  ├─ SKU selected
│  ├─ Section selected
│  ├─ Expiry Date valid
│  └─ Qty positive integer
├─ POST /inventory/inbound
│  └─ body: { sku_id, section_id, expiry_date, qty }
├─ success
│  ├─ close modal
│  ├─ show confirmation dialog, not toast-only
│  ├─ refresh SKU List
│  └─ invalidate/refetch related SKU Detail / Section Detail if mounted later
└─ failure
   ├─ 400 validation message shown inside modal
   └─ keep user inputs for correction
```

#### 백엔드 제약 반영

현재 백엔드 구현은 `(site_id, section_id, sku_id)`에 해당하는 기존 Mongo `batches` 문서가 있어야 입고 등록이 진행된다. 기존 문서가 없으면 400으로 실패할 수 있다. 따라서 MVP 모달은 다음 메시지를 처리해야 한다.

- 기존 SKU/Section 재고 문서가 있는 경우: expiry date가 같으면 batch qty merge, 다르면 새 batch 추가.
- 기존 SKU/Section 재고 문서가 없는 경우: "현재 API는 기존 SKU-Section 재고 문서가 있는 항목만 입고 등록할 수 있습니다. 최초 입고 생성을 위해 백엔드 초기 batch 생성 지원이 필요합니다." 수준의 명확한 안내.

#### 상태와 권한

- `Register Inbound` 버튼은 form validation 통과 전 disabled.
- submit 중에는 버튼 loading 상태와 중복 제출 방지.
- 성공 후에는 toast가 아니라 확인형 dialog/overlay를 사용한다.
- 실패 시에는 modal을 닫지 않고 inline error를 보여준다.
- 권한은 현재 인증 user의 `site_id`에 묶이며, submit body에는 site/user를 직접 넣지 않는다. 백엔드가 token에서 `site_id`, `registered_by`를 유도한다.

#### 구현 계획

1. `inventoryApi.registerInbound(payload)` 추가.
2. mock mode용 `mockRegisterInbound(payload)` 추가. mock에서는 selected SKU/section row의 qty를 증가시키고, batch/event mock 데이터에도 최소 반영한다.
3. `NewInboundModal.js` 생성.
4. `SkuListPage.js`의 `data-action="new-inbound"` 클릭을 modal open으로 변경.
5. 단일 selected row가 있으면 SKU/Zone/Section/currentQty/standardQty prefill.
6. 성공 시 SKU List refetch 및 confirmation dialog 표시.
7. live API mode에서는 400 실패 메시지를 backend limitation으로 구분 표시.

#### 화면 전이 보정

- `New Inbound` button: 02-1 SKU List → 02-4 New Inbound Modal.
- Submit success: modal close → confirmation dialog → 02-1 SKU List refresh.
- Submit failure: modal remains open with inline error.
- There is no standalone `02-4 Inbound Registration` page in MVP.

## 8. 03 Inventory - Zone / Section

> Zone Overview is shown only when the global TopBar scope is set to `All Zones`. Its purpose is to compare zone-level stock risk and review recent zone/section activity from a field-area perspective. It is not an all-SKU list.

> 2026-05-10 Track 1: Zone Overview also works as a quiet alert surface. Zone cards should use restrained status color signals so the user can notice which zone needs attention, then drill into the field context. Use a subtle tinted header/left border/background accent, not a full alarm-style card.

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
├─ 상단: TopBar Scope에서 Zone = All Zones 선택된 상태 / Updated 시각
├─ Zone 카드 그리드
│  ├─ Zone A: sectionCount, status, belowStandardSkuCount, lowStockSectionCount
│  ├─ Zone B: ...
│  ├─ Zone C: ...
│  └─ Zone D: ...
├─ Zone Risk Summary
└─ Cross-Zone Stock Watchlist (zoneId, sectionId, skuId, issueType, currentQty, status)
```

Zone Overview는 TopBar ScopeSelector에서 Zone이 `All Zones`일 때만 보여줍니다. 특정 Zone이 선택된 상태에서 Inventory > Zone으로 진입하면 03-1 Overview를 거치지 않고 03-2 Zone Detail로 이동합니다. 특정 Section 선택은 03-3 Section Detail로 내려갑니다.

운영 관리자가 여러 Zone을 비교하는 통합 화면. Zone 카드 클릭 → Zone Detail.

#### 03-1 Zone Overview final lower-list decision

- Zone Overview cards carry current state/risk summary.
- The lower list is `Recent Zone Events`, not `Cross-Zone Stock Watchlist`.
- Reason: SKU shortage/risk is already handled by Dashboard/SKU List. Zone screens should keep the field/area event perspective.
- `Recent Zone Events` shows 5 rows by default, up to 8 if the viewport allows.
- Row fields: `eventId`, `zoneId`, `sectionId`, `eventType`, `skuId`, `qtyDelta`, `occurredAt`, `snapshotUrl`.
- Event `section/location` click opens 03-3 Section Detail.
- Event `SKU` click opens 02-2 SKU Detail.
- Event `View snapshot` opens event evidence modal/panel.
- Do not turn this into an all-event log table. Full history belongs in Zone Detail/Section Detail filtered history.

### 03-2 Zone Detail - Selected Zone

03-1 Zone Overview는 모든 SKU를 나열하지 않습니다. 하단 Cross-Zone Stock Watchlist에는 Zone 관점에서 조치가 필요한 항목만 제한적으로 표시합니다.

Zone card content is intentionally compact: `Zone name`, `status badge`, `primary issue count`, `section count`, optional `top attention item`, and `View Zone`. The top attention item is shown only when a clearly highest-priority SKU/section exists; do not force a representative SKU for every zone.

Cross-Zone Stock Watchlist shows 5 rows by default. It may show up to 8 only if viewport space allows. More exploration should happen through drill-down, not by turning this page into a large SKU table.

Drill-down rules:
- `View Zone` changes the effective scope to that Zone and opens 03-2 Zone Detail.
- Watchlist `section/location` click opens 03-3 Section Detail.
- Watchlist `SKU` click opens 02-2 SKU Detail.
- If the user chooses to view more related SKU rows, navigate to 02-1 SKU List with the global TopBar scope set to the selected Zone, not with a separate local Zone filter.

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

#### 03-2 Zone Detail 추가 확정

Zone Detail의 목적은 특정 Zone 안에서 어떤 Section이 위험한지 색/상태 신호로 빠르게 파악하고, 선택한 Section의 요약과 최근 이벤트를 확인한 뒤 Section Detail로 내려가는 것입니다.

- 화면 구성은 `2D Section Layout + Selected Section Panel + Recent Section Events`로 확정합니다.
- Section tile에는 모든 정보를 넣지 않습니다. 표시 정보는 `Section name`, `status color/icon`, `main SKU 또는 Mixed Stock/Empty`, optional `short issue text` 정도로 제한합니다.
- Section tile의 색 신호는 상태 인지용입니다. 전체를 강한 빨강으로 채우기보다 border/tint/dot/icon을 조합합니다.
- `baseline` 문구는 화면에 쓰지 않고 `Below standard`, `Low stock`, `Normal`, `Empty`를 사용합니다.
- Selected Section Panel에는 선택한 Section의 상세 요약을 표시합니다. 단일 대표 SKU가 명확하면 `main SKU`, `currentQty`, `standardQty`, `shortageQty`를 보여주고, Mixed Stock이면 `skuCount`, `issueCount`, `topIssue` 중심으로 보여줍니다.
- MVP Zone Detail의 1차 액션은 `View Section Detail`입니다. `Generate Restock Ticket`은 MVP 기본 액션으로 두지 않습니다.
- Recent Section Events는 선택된 Section 기준 최근 3~5건만 표시합니다. 전체 이력은 Section Detail 또는 filtered history drawer에서 확인합니다.
- Event row의 `View snapshot`은 snapshot modal/panel을 엽니다.
- Section card click은 우측 Selected Section Panel을 갱신하고, 명시적 `View Section Detail` 버튼으로 03-3에 진입합니다.

API 확인:
- `GET /inventory/stock`은 `zone_id`, `section_id` query를 지원하므로 Section별 SKU/수량 요약의 기반으로 사용할 수 있습니다.
- `GET /inventory/batches`는 `zone_id`, `section_id`, `slot_id`, `sku_id` query를 지원하므로 Section 내 Batch/FEFO 보조 정보의 기반으로 사용할 수 있습니다.
- `GET /inventory/events`는 현재 문서상 `zone_id` query는 있으나 `section_id` query가 명시되어 있지 않습니다. Section events를 정확히 보여주려면 `section_id` filter와 `snapshotUrl` 또는 snapshot reference field를 백엔드 요청 후보로 둡니다.
- Section layout 좌표(`x`, `y`, `width`, `height`)는 frontend fixed config로 시작할 수 있으나, 정식 구현에서는 `/inventory/zones/{zoneId}` 또는 `/inventory/sections` 계열 응답에 포함되도록 요청 후보로 둡니다.

#### 03-2 Zone Detail MVP refinement

- MVP Section Layout uses equal rectangular Section tiles. It does not require point-coordinate based 2D/3D spatial visualization.
- CCTV/image polygon mapping, real coordinate metadata, and 3D spatialization are Post-MVP candidates.
- A Section usually contains one SKU and can contain up to about three SKUs.
- If one SKU is clearly representative, show that SKU name on the Section tile. If no single SKU is representative, show `Mixed Stock`.
- Tile click selects the Section and updates the right Selected Section Panel. The explicit `View Section Detail` button opens 03-3 Section Detail.
- This select-first flow is intentional: Zone Detail is an inspection surface for comparing Sections before drilling down.
- Zone Overview bottom content is a current attention/watchlist surface, not a chronological event list. Rename to `Cross-Zone Attention List` if `Stock Watchlist` is confusing.
- Zone Detail bottom content is `Recent Events for Selected Section`, used to explain what recently happened in the selected Section.
- `Generate Restock Ticket` is not part of MVP Zone Detail.
- MVP does not require backend Section layout coordinate fields. Backend request candidates remain section-level stock summary, section-level event filtering, and event snapshot references.

#### 03-2 Zone Detail final Track1 adjustment

This supersedes the earlier representative-SKU tile rule for MVP.

- Page purpose: Section status overview for the selected Zone. The user should quickly see which Section is risky.
- MVP does not show SKU names on Section tiles.
- Section tile content:
  - `section_name`
  - `total_qty`
  - `stock_status` color/badge using backend enum values
  - `sku_count`
- Section tile does not show `main_sku`, `representative SKU`, or `Mixed Stock`.
- Status labels should use the backend stock enum directly in user-facing title case:
  - `normal` -> `Normal`
  - `watch` -> `Watch`
  - `warning` -> `Warning`
  - `critical` -> `Critical`
  - `out_of_stock` -> `Out of stock`
  - `overstock` -> `Overstock`
  - `empty` is frontend-derived from `total_qty === 0` and shown as a gray/dashed no-fill state.
- Color mapping:
  - `normal`: green
  - `watch`: yellow
  - `warning`: orange
  - `critical`: red
  - `out_of_stock`: stronger red
  - `overstock`: blue/purple or neutral cool accent
  - `empty`: gray / dashed / no fill
- MVP removes Zone Detail search. SKU location search remains available through SKU List, and `GET /inventory/stock?zone_id=&search=` can be reused in Post-MVP if a `Find SKU in Zone` control is later added.
- Tile click selects a Section and updates the right panel. It does not navigate immediately.
- Right panel content:
  - selected `section_name` + `stock_status`
  - `Section Capacity`: `total_qty / standard_qty` + percent bar
  - `SKU List`: up to 3 SKU rows with `sku_id`, `display_name`, `current_qty`, `stock_status`
  - `Open Alerts`: count only, no alert message list
  - `View Section Detail` button
- `Section Capacity` and `stock_status` have different meanings:
  - `capacity_rate` is section aggregate coverage: `sum(current_qty) / sum(standard_qty)`.
  - `stock_status` is the worst SKU stock status in that Section.
  - This avoids hiding a critical SKU inside a Section whose total aggregate capacity still looks acceptable.
- `Open Alerts` count should mean unfinished actionable alerts for this Section, e.g. `status in pending | in_process` and `target.section_id == selected section_id`.
- Device issue alerts are not shown in the Zone Detail side panel. Device issues belong in 05 Alert List / monitoring views.
- Visual direction follows the compact second Stitch draft:
  - No page-level `Generate Report` or `Refresh Data` actions on Zone Detail.
  - No long description text under the page title.
  - Main layout is `Section Layout grid + Selected Section side panel + Recent Section Events`.
  - Section tiles stay mostly white/neutral, with status communicated by border, icon, text color, and very low-opacity background tint.
  - Use light transparent status fills rather than heavy solid fills:
    - warning/orange tint around 6-10% opacity
    - critical/out_of_stock red tint around 6-10% opacity
    - watch yellow tint around 6-10% opacity
    - normal green tint around 4-8% opacity
    - empty stays gray dashed/no-fill
  - Selected tile uses a stronger border and slightly stronger tint, but should not become a fully colored card.
  - The right side panel may use the same subtle status tint for the status badge only; the panel body remains white.
  - Keep the visual density close to the second draft: compact tiles, clear side panel, and full-width event table.

```text
Section Detail
├─ 상단: Section 정보 (Section명, Zone명, 대표 SKU, 상태)
├─ 요약 카드 (Current Qty, Capacity / Target 상태, Main SKU, Last Updated)
├─ Section Stock Overview
│  └─ Quantity visualization only (실제 위치가 아닌 수량 도식)
├─ Section Information (창고/Zone/Section/대표 SKU/상태/Updated 시각)
├─ Section SKU List (skuId, productName, currentQty, status)
├─ Related Alerts (alertId, type, description, severity, status)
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

#### 03-3 Section Detail MVP decision

- `Last Full Scan` is not required in MVP. Use `Last Updated` or latest event time.
- Keep `Request Refill` on Section Detail and reuse the same 02-3 Request Refill modal.
- Add checkbox selection only inside `Section SKU List`; do not create a Section-only refill picker modal.
- `Request Refill` is disabled until at least one refill-eligible SKU is selected.
- `overstock` rows are non-selectable. `normal` rows can also be non-selectable unless the product policy allows refill.
- `Related Alerts` shows actual linked alerts only. Do not show normal-state messages such as `No device issue detected` unless a real device-health summary API is provided.
- `Related Alerts` shows up to 3 linked alerts. More alerts move to 05 Alert List with section filtering.
- `Recent Section Events` shows 5 rows. `View snapshot` opens a modal/panel, not a new page.
- API request candidates for Track2: `GET /inventory/events` `section_id` filter, event snapshot URL fields, and `GET /alerts` target `section_id` or normalized location fields.

## 9. 04 Validity Tracking

> Purpose: Validity Tracking lets users quickly understand how many Batch/Lot items are at expiry risk in the current scope, which ones must be handled first, and whether any FEFO Violation signal requires follow-up.

> 2026-05-10 Track 1: The page is not a plain SKU-style list. It includes status summary chips for `Expired`, `Critical`, `Warning`, and `FEFO Violation`; the list controls remain `Search`, `Status`, and `Sort`, with `Expiry asc` as the default sort.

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

Validity Tracking에는 MVP bulk action이 없으므로 선택 checkbox를 두지 않습니다. 일괄 확인 / 일괄 폐기·출고 요청 / FEFO 대상 다중 선택을 제공하지 않고, row click 또는 SKU/Lot 링크로 개별 상세를 확인합니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| row click | Lot/Batch 상세 (모달 또는 별도 화면) | `validityItemId` (`skuId + batchId + expiryDate`) |
| 위치 link | 03-3 Section Detail | `zoneId`, `sectionId` |
| SKU link | 02-2 SKU Detail | `skuId` |
| 수동 보정 제출 | 본 화면 복귀 + 토스트 | `expiryId`, `newExpiryDate`, `reason` |

#### 04 추가 확정: Batch row, 정렬, 상세 모달, FEFO 위치

> 2026-05-10 Track 1 확정: Validity Tracking은 SKU 목록이 아니라 Batch/Lot 단위 만료 리스크 목록입니다.

- Row 기준은 `SKU + Batch/Lot + Expiry Date`입니다. 같은 SKU가 여러 expiry date를 가진 경우 같은 SKU ID / Product Name이 여러 row에 반복될 수 있으며, 이는 도메인 특성으로 허용합니다.
- 중복처럼 보이는 문제는 row grouping으로 해결하지 않고, `Product Name + SKU ID`를 한 셀에 2줄로 묶고 `Batch/Lot`과 `Expiry Date`를 명확히 노출해 row identity를 Batch로 인식시키는 방식으로 처리합니다.
- Dashboard에서 진입하면 현재 TopBar scope 내 전체 Batch/Lot을 보여주고 기본 정렬은 `expiryDate asc` / `daysRemaining asc`입니다.
- SKU Detail의 `View All in Validity Tracking`에서 진입하면 `skuId` 필터를 자동 적용하고, 해당 SKU의 Batch/Lot만 `expiryDate asc`로 보여줍니다.
- `status`는 프론트가 기본 계산하지 않고 백엔드 응답값을 우선 사용합니다. `/expiry/batches`의 `status`(`normal | warning | critical | expired`)를 신뢰하고, 응답이 없을 때만 D-30 warning / D-7 critical / D-0 expired fallback 표시를 검토합니다.
- 컬럼 순서는 만료 리스크 판단을 우선합니다. 권장 순서: `Expiry / D-day`, `Product`, `Batch/Lot`, `Qty`, `Location`, `Status`.
- MVP 상세는 별도 페이지가 아니라 view-only modal입니다. 수정/보정 기능은 MVP에 포함하지 않고 Post-MVP 후보로만 둡니다.
- 상세 모달에는 row 기본 정보 외에 `read_method`, OCR/barcode 근거, snapshot, captured/scanned time, FEFO 관련 신호를 보조 정보로 표시합니다. OCR/snapshot은 목록에 직접 노출하지 않고 상세에서만 확인합니다.
- FEFO 준수율/위반 여부는 04와 03의 역할을 분리합니다. 04 Validity Tracking은 Batch 만료 위험과 FEFO 우선 출고 대상/위반 신호를 보여주고, 03 Section Detail은 실제 위치/행동 이벤트와 snapshot을 통해 왜 위반이 발생했는지 확인하는 화면으로 둡니다.

## 10. 05 Alert List

### 10.1 화면 목적

사용자의 확인 또는 조치가 필요한 이벤트만 모아 처리.

### 레이아웃

```text
Alert List
├─ 상단: Summary chips (3개 — 운영자 actionable 위주)
│  ├─ Pending          (= unread_count, 즉시 조치 대상)
│  ├─ In Process       (조치 중)
│  └─ Critical         (severity=critical 카운트, cross-status 강조)
│  └─ Completed / Cancelled는 chip 미노출 — "전체보기" 토글 시 list에만 표시
├─ 검색 / type / status / severity filters / sort
├─ table
│  ├─ Type (stock_shortage / validity_risk / device_issue / abnormal_access)
│  ├─ Description
│  ├─ Location
│  ├─ Status (pending / in_process / completed / cancelled)
│  ├─ Severity (info / warning / critical) — backend `severity` enum 그대로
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

Alert List에는 MVP에서 선택 checkbox를 두지 않습니다. Alert는 근거 확인과 상태 전이 이력이 중요한 조치 대상이므로 row click 후 상세에서 개별 처리합니다. `completed`, `cancelled`, `in_process` 전환은 alert 단위로 수행합니다. 제한적 bulk(`assign to me`, `mark as in_process`)는 Post-MVP 검토 후보일 뿐 구현 예정으로 확정하지 않습니다.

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

#### 06 Alert Settings MVP decision

- Keep two areas: `Stock Thresholds` and `Alert Rules`.
- `Stock Thresholds` is for SKU-level standard quantity and severity/threshold criteria values.
- `Alert Rules` can show rule cards and enabled toggles.
- SMS/email/dashboard banner/push action channels are Post-MVP.
- Current backend API only exposes generic `alert_type`, `threshold_value`, `threshold_unit`, `is_active`; Track2 should request SKU-level threshold update and scope-aware rule settings if this page needs editing.
- MVP UI exposes `Standard Qty` as the primary editable stock criterion. The stock critical trigger remains the backend default policy value (20% of Standard Qty) and is not shown as a separate input. If the API requires it, frontend may send the default value as a hidden policy field. Visible per-SKU trigger override is Post-MVP.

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

#### 07 Operational Stats final MVP adjustment

Use the existing hand-drawn wireframe direction, but reduce it to analytics-backed MVP panels.

MVP page role:
- Operations manager analytics view.
- Shows operational performance, flow, and recent events.
- It is not an AI/OCR monitoring page and does not show OCR accuracy in MVP.
- It is not an active purchase-order submission page in MVP; purchase order creation is a placeholder modal only.

Top controls:
- Scope stays in the global TopBar, consistent with the other pages.
- Keep the local Period selector: Today / 7 Days / 30 Days / Month.
- Replace the separate Filter icon/button with a compact dropdown in the top control band.
  - The dropdown is a local view selector, not a second scope selector.
  - MVP options should stay simple, such as `All Zones` / zone options, and only affect panels where `zone_id` is supported.
  - Do not add per-card filters in MVP; they add visual noise and make comparison harder.
- Keep two admin action entry buttons:
  - `Refill Requests`
  - `Create Purchase Order`
- `Refill Requests` opens or navigates to the field refill request list.
- `Create Purchase Order` opens a placeholder modal explaining that the external purchase-order API is not connected yet.
- Remove active `Export Report` / `Generate Report`.
- Report export/generation is Post-MVP because `POST /reports` is not available.

MVP panels:
- Operational Signals:
  - primary wide card at the top-left of the content area
  - combines Top Picked SKUs and FEFO Watch
  - FEFO Watch shows Compliance Rate, Violations, and Latest Issue
- Right action/KPI rail:
  - `Refill Requests`
  - `Create Purchase Order`
  - Inventory Accuracy KPI snapshot
- Total Picking Events and Total Replenishment Events are available analytics values, but they are not required as separate top KPI cards in this visual direction.
  - Picking is surfaced through Top Picked SKUs.
  - Replenishment is surfaced through Recent Operational Events unless a later design needs a dedicated card.
- Do not show change-rate badges on the KPI cards in MVP.
  - If change rates are reintroduced, they must use the same previous-period calculation policy as Dashboard.
- Top Picked SKUs:
  - sourced from `/analytics/outbound-frequency`
  - label as picked SKUs because the current aggregation is based on picking events, not a separate outbound shipment API.
  - compact ranked rows inside Operational Signals
- FEFO Watch:
  - sourced from `/analytics/stats` and `/analytics/kpi`
  - show compliance rate, violation count, and latest issue if available
  - do not replace this with expiry countdown rows, because expiry countdowns belong primarily to Validity Tracking
- KPI Trend:
  - sourced from `/analytics/kpi`
  - line or restrained bar chart for inventory accuracy and FEFO compliance
- SKU Consumption:
  - sourced from `/analytics/consumption`
  - this is historical consumption for the selected period/month, not forecasting
  - do not label it as velocity, AI prediction, or demand forecast in MVP
  - avoid Class A/B/C unless backend provides an agreed classification rule
- Zone Activity:
  - sourced from `/analytics/zone-access`
  - show access count, confirmed count or derived confirmation rate, and average dwell time
  - do not show `OPTIMAL` / `CONGESTED` status labels in MVP because backend does not provide threshold-backed status
- Recent Operational Events:
  - sourced from `/analytics/events`
  - full-width table at the bottom

Post-MVP / placeholder-only for MVP:
- Active purchase order submission flow
- Decision Candidates
- AI report generation
- Export Report button
- Inbound Top aggregation
- OCR quality/accuracy panels

Panel layout should follow the latest Stitch direction:
- top control band:
  - right-aligned Period selector and local zone dropdown under the global TopBar
- top content row:
  - left wide: Operational Signals
    - Top Picked SKUs
    - FEFO Watch with Compliance Rate, Violations, Latest Issue
  - right narrow: action/KPI rail
    - Refill Requests
    - Create Purchase Order with API Offline status
    - Inventory Accuracy
- full-width middle row:
  - KPI Trend
- lower two-column row:
  - left: SKU Consumption
  - right: Zone Activity
- bottom full-width Recent Operational Events table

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

#### 09 Account Profile MVP decision

- Account Profile is a compact read-only account/scope confirmation page plus password change.
- Do not add fields that require new backend columns only for presentation.
- Omit account status, last login, avatar image, language/theme unless already available.
- Use only likely available fields: `name`, `email`, `roleName`, `accessScopeLabel`.
- Recommended layout:

```text
Account Profile
├─ Header Summary
│  ├─ name
│  ├─ email
│  └─ role badge
├─ Account Information
│  ├─ name
│  ├─ email
│  └─ role
├─ Access Scope (read-only)
│  ├─ company / warehouse / zone labels if available
│  └─ scope cannot be edited here
└─ Security
   └─ Change Password
```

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

10-2 Invite User Modal (= Create User 흐름)
├─ Request state
│  ├─ username input (실제 로그인 ID — backend `users.username` 컬럼)
│  ├─ email input
│  ├─ role selector (본인 권한 이하 옵션만 — ops_manager는 field_manager까지)
│  ├─ scope assignment — 부여자 / 대상 role 조합에 따라 UI 분기 (§15-4 참고)
│  └─ Create button
└─ Submitted state (backend `POST /admin/users` 응답 받은 후)
   ├─ 임시 비밀번호 표시 (큰 글씨, 한 번만 표시 — DB는 bcrypt hash라 이후 조회 불가)
   ├─ 복사 버튼 + (선택) 인쇄용 print view
   ├─ 안내: "운영자가 사용자에게 직접 전달해주세요. 닫으면 다시 확인할 수 없습니다."
   └─ Close (confirmation 한 번 — "비밀번호 복사 / 전달 완료하셨나요?")

10-3 User Detail
├─ 사용자 기본 정보 (username, email, role, is_active, last_login_at, created_at)
├─ 현재 권한 / 접근 Scope (zone 목록 — backend `GET /admin/users/{id}/permissions`)
└─ 우측 액션 패널
   ├─ Edit User (기본 정보 수정 — `PATCH /admin/users/{id}`)
   ├─ Edit Zone Access (10-4 Permission Assignment 진입)
   ├─ Reset Password (운영자 비번 재발급 — `POST /admin/users/{id}/reset-password`)
   │  └─ Confirmation modal → 응답에 새 임시 비번 → 한 번만 표시 + 복사 (Invite Modal과 동일 UX)
   └─ Disable User (`PATCH /admin/users/{id}` { is_active: false })

10-4 Permission Assignment
├─ targetUserId (대상 사용자 표기)
├─ targetUserRole (대상 사용자 role 표시)
├─ scope assignment — **대상 role에 따라 UI 분기 (role-based scope picker)**:
│   · 대상 = `field_manager` → zone 다중 선택 체크박스 (본인 scope 이하만)
│   · 대상 = `ops_manager`  → warehouse 다중 선택 (자동으로 그 warehouse 안 모든 zone 권한 부여)
│   · 대상 = `super_admin`  → scope assignment 영역 자체 숨김 (super_admin은 site 전체 default 권한, scope 부여 불필요)
│   · 대상 = `ai_monitor`   → scope picker 대신 "AI Monitoring Console 접근권" 단일 토글
└─ Save / Cancel
```

**권한 모델 정합** (Backend `zone_permissions` 단일 모델):

backend는 zone 단위 권한만 저장 (`POST /admin/users/{id}/permissions { zone_ids: [...] }`). region / warehouse 단위 권한 모델 별도로 없음. 따라서:

- frontend가 대상 role에 따라 다른 scope picker UI를 보여주되,
- warehouse 선택 시 그 안의 zone_ids[]로 frontend에서 expand해서 backend 호출.
- 즉 **UI는 role-based 분기 / backend 모델은 zone 단위 단일**.

운영 흐름:
- 운영 관리자가 현장 관리자 권한 부여 → zone 단위 (운영자 본인 scope 안의 zone만 옵션 노출)
- 슈퍼 어드민이 운영 관리자 권한 부여 → warehouse 단위 (frontend가 자동으로 그 안 zone들 모두 부여)
- 현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

### 화면 이동

| 클릭 영역 | 이동 화면 | 필요 파라미터 |
|---|---|---|
| User row | 10-3 User Detail | `userId` |
| Invite button | 10-2 Invite User Modal | — |
| Edit Permissions | 10-4 Permission Assignment | `targetUserId` |
| Reset Password | Confirmation modal → 임시 비번 응답 표시 (한 번만) | `userId` (backend가 새 임시 비번 발급) |
| Disable | 확인 모달 + 본 화면 복귀 | `userId` |

#### 10 User Management account creation final MVP adjustment

Account creation, role assignment, and access-scope assignment belong to 10 User Management in MVP.

Reason:
- 10 User Management is user/account-centric.
- Current backend permission model is `zone_permissions(user_id, zone_id)`.
- 11 Company Management is facility/scope master data management, not the source of truth for assigning permissions to a newly created user.

Create Account modal should include:
- Basic account fields:
  - username or email, depending on backend field
  - display name
  - temporary password or generated initial password policy, if backend supports it
- Role:
  - field manager
  - ops manager
  - AI monitor
  - super admin, if allowed by current user role
- Scope assignment:
  - field manager: hierarchical scope picker using Company > Warehouse > Zone, including `All` options where allowed
  - ops manager: hierarchical scope picker using Company > Warehouse > Zone, including `All` options where allowed
  - AI monitor: no stock scope picker; grant AI Monitoring Console access if supported
  - super admin: no zone picker; site/global access by role policy
- Submit result:
  - create user
  - assign role
  - assign zone permissions
  - show explicit success dialog, not a disappearing toast
  - show returned `temporary_password` once with a `Copy` button

11 Company Management may be brought back from Post-MVP only for company/site/warehouse/zone/section CRUD or scope master data. It should not replace the user creation and permission assignment flow.

Recommended 10 User Management sub-pages:
- `10-1 User List`: browse/search users, status, role, access scope summary.
- `10-2 Create Account`: create a new account and assign initial role/scope. In MVP this is a full-size modal or right drawer launched from `10-1 User List`, not a tiny confirmation modal, because role/scope assignment is core to testing and operations.
- `10-3 User Detail`: inspect one user's account, role, status, and assigned scopes.
- `10-4 Edit Permissions`: update role/scope for an existing user.

Implementation/testing note:
- The page used to create test accounts in the real app is `10 User Management > User List > Create Account`.
- Stitch / UI review must include the modal-open state over `10-1 User List`, because the shell, list context, and account creation form need to be checked together.
- After submit, redirect to `10-3 User Detail` for the created user or show an explicit success dialog with `View User` / `Create Another`.
- 11 Company Management is not needed to create user accounts for MVP testing.

#### 10 User Management list/detail layout final adjustment

TopBar scope:
- User Management is a company/account administration page.
- Show company-level scope only, e.g. `DHL`.
- Do not show Warehouse / Zone breadcrumbs such as `DHL > Singapore > Warehouse 1 > Zone A` in this page header.
- Site / Warehouse / Zone information belongs inside the user detail scope section or the Create/Edit Zone Access picker.

10-1 User List should use a two-area desktop layout:
- Left/main area: user list table.
- Right fixed area: selected user detail panel.

Table columns:
- User: avatar/initials + display name + optional employee ID.
- Role.
- Account Status.
- No Actions column in desktop MVP.

Do not show Email, Last Login, Created At, Updated At, or Access Scope as primary table columns in MVP. These are detail-panel fields because they are useful after selecting a user but add width and repetition to the list. Email is shown in the selected user detail panel because most users share the same company email domain and email adds width without improving list scanning. Zone Access is shown only after row selection through `GET /admin/users/{user_id}/permissions`. Search may still match hidden email if the backend supports it, but the visible placeholder should prioritize `Search by name or username`.

Account Status meaning:
- MVP status is backend `is_active` only: Active / Disabled.
- Do not use this field for attendance, shift status, online/offline presence, or "came to work today".
- `last_login_at` may be shown in the selected-user detail panel as an activity clue, but it is not an online status.
- Attendance / schedule / online presence would require separate backend support and is Post-MVP.

Right selected-user detail panel:
- Always reserve the right panel on desktop.
- Default state: select a user from the list.
- Row click selects a user and refreshes the panel; it does not open a modal.
- Do not use row kebab (`...`) actions on desktop MVP because they duplicate the fixed detail panel actions. Kebab may be used only in narrow/mobile layouts where the detail panel collapses.
- Panel content:
  - avatar/initials
  - display name
  - role
  - status badges
  - email
  - username
  - site/warehouse, if available
  - zone access chips
  - last login / created at
  - action buttons: Edit User, Edit Zone Access, Disable/Enable
- On mobile/narrow viewport, the right panel can collapse into a drawer.

Final visual baseline from Stitch review:
- The default 10-1 User Management screen uses the no-reset state: company-only TopBar (`DHL`), compact summary cards, user table, and fixed right detail panel.
- The right detail panel should not be pushed down by optional notices in the default state. The profile block should keep a stable vertical position across normal user selection.
- If the selected user has a pending password reset request, show a compact conditional alert strip at the very top of the right detail panel.
- The reset strip should be thin, approximately 48-64px high, with one-line content: icon, `Password reset requested`, and a short `Reset` action button.
- Do not use a large yellow card above the profile. A tall reset card makes the panel feel shifted and reduces detail readability.
- `Reset` in this strip is a conditional request-handling action only. It is not part of the default base action stack.
- The base action stack remains: `Edit User`, `Edit Zone Access`, `Disable/Enable`.
- Row overflow dots may appear as a secondary visual affordance in the table, but desktop MVP should not depend on them for primary edit/permission/disable flows. The fixed right detail panel owns those actions.

Edit flows:
- Edit User opens a focused modal/drawer for editable account fields. Current backend supports `email` and `is_active` via `PATCH /admin/users/{user_id}`. Role, display name, employee ID, and site transfer require backend expansion and should not be promised as MVP editable fields unless Track2 confirms them.
- Edit Zone Access opens a modal/drawer with the role-based scope picker. The selected-user panel's zone chips are read-only; do not add a separate inline `Add Zone` action in the panel because it duplicates Edit Zone Access.
- Edit Zone Access uses existing permission APIs: `GET /admin/users/{user_id}/permissions`, `POST /admin/users/{user_id}/permissions`, and `DELETE /admin/users/{user_id}/permissions/{zone_id}`.
- Disable/Enable opens a confirmation modal.
- There is no hard Delete User action in MVP. Account removal is represented by Disable (`is_active=false`) so audit/history and permission records are not destroyed.
- After any edit, refresh the selected-user panel and the changed row.

Current API request plan:
- User list:
  - `GET /admin/users`
  - Available fields: `user_id`, `username`, `email`, `role`, `is_active`, `last_login_at`, `created_at`
  - Frontend can compute summary cards from this list: active users, disabled users, ops managers, field managers.
- Selected-user detail:
  - Use the selected row data from `GET /admin/users`.
  - Then call `GET /admin/users/{user_id}/permissions` for Zone Access.
- User table Access Scope:
  - Current `GET /admin/users` does not include zone permissions or an access-scope summary.
  - MVP should either omit Access Scope from the table or show a lightweight role-derived placeholder.
  - If Access Scope must appear in every row, Track2 should request an enriched list response such as `access_scope_label` or `zone_permissions_summary`; otherwise frontend must make one permission request per visible user row.
- Add User:
  - First call `POST /admin/users` with `username`, `email`, `role`, `site_id`.
  - Response returns `user_id`, `username`, and `temporary_password`.
  - If zones were selected, call `POST /admin/users/{user_id}/permissions` with `zone_ids`.
  - Show the temporary password once in an explicit success dialog.
- Edit User:
  - Current `PATCH /admin/users/{user_id}` supports `email` and `is_active` only.
  - Role, display name, employee ID, and site/warehouse transfer are not current MVP API fields.
- Edit Zone Access:
  - Read current zones with `GET /admin/users/{user_id}/permissions`.
  - Add zones with `POST /admin/users/{user_id}/permissions`.
  - Remove zones with `DELETE /admin/users/{user_id}/permissions/{zone_id}`.
- Reset Password:
  - Remove from 10 User Management MVP.
  - `PATCH /auth/password` is for the currently logged-in user's own password change, not an admin reset flow.
  - New account initial password is handled only in the Create Account success dialog via `temporary_password` + `Copy`.
- Password reset request:
  - Login screen `Request password reset` is a separate unauthenticated auth flow.
  - If backend already provides this endpoint, frontend should use it. If not, Track2 should confirm/add `POST /auth/password-reset-requests`.
  - User Management does not show requested time in MVP.

## 16. 11 Company Management 🔵 Post-MVP

> **Post-MVP 이연 결정 (2026-05-11)**: site-001 단일 운영 환경에선 company 도메인 자체가 운영 가치 ↓. backend 도메인 전무 (모델 / 테이블 / endpoint 다 신설 필요). v1 안정화 + multi-tenant 확장 필요 시점에 진입. 자세한 사유 / 장단점은 `pending §2.29` 참고. 본 §16은 향후 설계 참고용 보존.

### 16.1 화면 목적

슈퍼 어드민 전용. 고객사 / 지점 / 창고 / Zone / Section 트리와 운영 관리자 배정 관리.

### 레이아웃

```text
11 Company Management responsibility boundary (2026-05-11)
- 10 User Management: user/account/role/zone access management.
- 11 Company Management: organization and facility structure management.
- MVP/Track2 status: 11 is Post-MVP. Current backend has facility tables but no Company/Scope CRUD API routes.
- Layout should still include future add controls as Post-MVP affordances, not active MVP actions.
- 11 is not merely a company assignment page. It is the master-data/scope page for the facility hierarchy.
- Operator assignment in 11, if shown, is only a scope-centric overview/shortcut. Permission editing source of truth remains 10 User Management.

11-1 Company List
├─ table (companyId, companyName, status)
└─ Detail / Add Company

11-2 Company Scope Management
Future add controls:
- Add Company/Site from the page header.
- Add Warehouse under selected Site.
- Add Zone under selected Warehouse.
- Add Section under selected Zone.
- Add/Edit layout image and Section area mapping are Post-MVP.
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

MVP에서는 02-1 SKU List 상단 액션 영역에 `신규 입고` 버튼 위치만 둡니다. 입고는 SKU별 상세에서 하나씩 처리하기보다 여러 SKU를 한 자리에서 보고 일괄 입력할 가능성이 높으므로, 진입점은 SKU Detail이 아니라 SKU List입니다.

실제 입력 폼, 저장 API, barcode only / batch id + expiration date + qty 방식, 별도 입고 페이지는 Post-MVP에서 다시 설계합니다. 따라서 MVP 레이아웃에는 버튼만 표시하고 모달/패널 필드는 확정하지 않습니다 (`pending §2.18`, `pending §3.18`).
