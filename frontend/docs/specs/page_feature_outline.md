# Page Feature Outline (v2)

이 문서는 AURA v2 화면의 기능 범위, 사용자 행동, drill-down 흐름을 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. 이전 V0/V1 산출물은 [`version_history.md`](version_history.md) 참고 (보존본은 git history).

## 1. 기본 원칙

- v2는 전체 페이지 카탈로그(00–11)를 먼저 정의하고, 실제 노출 메뉴는 사용자 역할과 접근 Scope에 따라 달라집니다.
- 같은 페이지라도 현장 재고 관리자와 재고 운영 관리자가 보는 데이터 범위는 다릅니다.
- 재고 업무 화면과 AI / 시스템 모니터링 화면은 데이터 해석 방식이 다르므로 분리합니다.
- Shelf, shelfCode, Bin은 사용하지 않습니다. 현재 최소 공간 단위는 Section입니다.
- SKU의 유통기한은 단일 값이 아니라 `SKU + Lot/Batch` 단위로 관리합니다.
- 모든 재고 이벤트를 Alerts로 올리지 않습니다. 단순 입고/출고/수량 변경/picking/placing은 이력으로 조회하고, 사용자의 확인 또는 조치가 필요한 경우만 Alerts로 승격합니다.
- B2B 계정 구조이므로 공개 회원가입은 두지 않고, Super Admin 또는 재고 운영 관리자가 계정을 초대/생성합니다. 로그인 ID는 이메일 기준입니다.

## 2. v2 Page Catalog

| 번호 | 페이지 | 주요 사용자 | 목적 |
|---|---|---|---|
| 00 | Auth | 전체 | 로그인, 비밀번호 재설정 요청 |
| 01 | Dashboard | 현장 / 운영 | 현재 Scope의 재고 상태 요약과 상세 페이지 진입 허브 |
| 02 | Inventory - SKU | 현장 / 운영 | SKU 기준 재고 목록, 상세, 보충 요청 |
| 03 | Inventory - Zone / Section | 현장 / 운영 | 공간 기준 재고 상태 확인 |
| 04 | Validity Tracking | 현장 / 운영 | Lot/Batch 기반 유통기한 및 FEFO 확인 |
| 05 | Alert List | 현장 / 운영 | 조치가 필요한 알림 처리 |
| 06 | Alert Settings | 현장 / 운영 | SKU별 목표 수량과 알림 기준 설정 |
| 07 | Operational Stats | 운영 | 운영 판단, 현장 요청, 보충 후보, 보고서 |
| 08 | AI Monitoring Console | 모니터링 담당자 | 장비, 카메라, 분석 서버, 시스템 로그 확인 (**Grafana 위임** — `pending §3.20`. frontend는 진입점만) |
| 09 | Account Profile | 전체 | 내 정보, 역할, 접근 Scope, 비밀번호 변경 |
| 10 | User Management | 운영 / 슈퍼 어드민 | 계정 초대와 권한 부여 |
| 11 | Company Management | 슈퍼 어드민 | 고객사, 창고, Zone/Section 구조 관리 |

## 3. 역할별 메뉴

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
Account Profile
```

현장 재고 관리자는 한 개 창고 안에서 담당 Zone 전체 또는 일부 Zone만 볼 수 있습니다.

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
Account Profile
```

재고 운영 관리자는 본인에게 할당된 고객사 / 지점 / 창고 Scope 안에서 여러 창고와 Zone을 볼 수 있습니다. User Management에서는 본인 Scope 이하의 사용자만 초대하거나 권한을 줄 수 있습니다.

### AI / 시스템 모니터링 담당자

```text
AI Monitoring Console
Account Profile
```

모니터링 담당자는 재고 업무 메뉴가 아니라 독립 콘솔(Grafana 위임 — `pending §3.20`)에서 장비 상태와 시스템 로그를 봅니다.

### 슈퍼 어드민

```text
User Management
Company Management
Account Profile
```

슈퍼 어드민은 고객사와 사용자 권한을 관리합니다. 운영 화면을 직접 동일하게 사용하는 구조보다는, 후순위 기능으로 특정 Scope를 선택해 운영 화면을 미리보는 `View as Operator` 방식을 고려합니다.

## 4. 00 Auth

```text
00_auth
├─ 00-1 Login
│  └─ 이메일 / 비밀번호 로그인
├─ 00-2 Password Reset Request
│  └─ MVP에서는 관리자 재설정 요청 팝업
└─ 00-3 First Login Setup
   └─ Post-MVP 후보 / MVP에서는 사용하지 않음
```

공개 회원가입은 제공하지 않습니다. 계정 생성과 권한 부여는 `User Management`에서 처리하고, 사용자는 이메일 기반 계정으로 로그인합니다.

MVP의 비밀번호 찾기는 이메일 기반 재설정 링크가 아니라 관리자 재설정 요청으로 처리합니다. 사용자가 로그인 화면에서 `관리자에게 재설정 요청`을 누르면 이메일 입력 팝업이 열리고, 요청 이후 임시 비밀번호 발급 또는 초기화는 관리자가 처리합니다. 임시 비밀번호로 로그인하더라도 최초 로그인 강제 변경은 하지 않으며, 사용자는 필요할 때 `09_account_profile`에서 비밀번호를 변경합니다. 이메일 기반 비밀번호 재설정 링크는 Post-MVP 확장으로 둡니다.

## 5. 01 Dashboard

Dashboard는 각 업무 페이지로 진입하는 요약 허브입니다. 현재 Scope의 재고 흐름, 유통기한 위험, 기준 재고 미달 품목, 즉시 조치가 필요한 SKU를 빠르게 확인하고 상세 업무 화면으로 이동합니다.

### 주요 기능

- 기간 선택: Today / 1 Week / 1 Month / Custom. 기본값 Today.
- Inbound / Outbound / Validity / Capacity 카드로 현재 Scope 상태 요약.
- Inbound Top 5 / Outbound Top 5 / Validity Top List / **Stock Watchlist** 3개 본문 카드로 상세 확인.
- 화면 데이터 갱신 시각(`Updated`)을 표시합니다. Socket.io push 기준 최신 수신 시각을 사용하고, MVP mock 단계에서는 frontend `Date.now()`로 자체 기록합니다. 우측 상단 새로고침 버튼은 두지 않습니다. `Last full scan`(정기 스캔 시각)은 정책 데이터로 운영자 UI에 표시하지 않습니다.
- 데이터는 실시간 카운터가 아니라 정기 스캔 + 이벤트 갱신 기준 상태 화면으로 봅니다.

`Stock Watchlist` 카드는 SKU 재고 부족 중 조치 우선순위가 높은 항목 요약입니다. API는 별도 `/dashboard/watchlist`를 쓰지 않고 `/dashboard/capacity` 응답의 `alertSummary`와 `topAttentionList`를 사용합니다. Dashboard row 후보는 `stockStatus=out_of_stock|critical|warning`이며, `out_of_stock → critical → warning` 순으로 최대 5개 정도만 보여줍니다. `watch`는 관찰 단계로 첫 화면 Stock Watchlist에는 표시하지 않고 SKU List 또는 Alert List 상세 필터에서 확인합니다. 기기 이상 / 이상 행동 / 유통기한 위험은 본 카드에 포함하지 않으며 각각 05 Alert List 또는 Validity Top List에서 확인합니다. `overstock`은 MVP Watchlist에 포함하지 않고 Capacity 카드 / SKU List 필터에서 확인합니다.

### Drill-down

```text
Dashboard
├─ Validity 카드 / Top List View more
│  └─ 04_validity_tracking
├─ Inbound Top 5 / Outbound Top 5
│  └─ 02-1_sku_list 또는 02-2_sku_detail
├─ Capacity 카드 / 기준 대비 부족 항목 클릭
│  └─ 02-1_sku_list (stockStatus 필터)
├─ Stock Watchlist (View All)
│  └─ 05_alert_list (alertType=stock_shortage 필터 자동 적용)
├─ Stock Watchlist row 클릭 (선택)
│  └─ 02-2_sku_detail
└─ Zone breadcrumb / ScopeSelector
   └─ 03-2_zone_detail_selected_zone
```

| Dashboard 요소 | 이동 대상 | 목적 |
|---|---|---|
| Validity 카드 / Top List | 04 Validity Tracking | Lot/Batch 기준 임박 재고와 FEFO 우선순위 확인 |
| Inbound Top 5 | 02-1 SKU List | 선택 기간 입고량 상위 SKU 확인 |
| Outbound Top 5 | 02-1 SKU List | 선택 기간 출고량 상위 SKU 확인 |
| Capacity 카드 | 02-1 SKU List (stockStatus 필터) | Standard Qty 미달/초과 SKU 양방향 확인 |
| Stock Watchlist / View All | 05 Alert List (`alertType=stock_shortage`, stockStatus=out_of_stock/critical/warning) | Dashboard 기준 기준 미달 재고 항목을 긴급도순으로 확인 |
| Stock Watchlist row 클릭 | 02-2 SKU Detail | 개별 SKU 상세 |
| Zone breadcrumb / ScopeSelector | 03-2 Zone Detail | 특정 Zone의 배치, 수량, 최근 이벤트 확인 |

### 권한별 차이

| 사용자 | Scope 기본값 | 우선 확인 항목 |
|---|---|---|
| 현장 재고 관리자 | 담당 창고 / 접근 Zone 고정 | 담당 Zone의 부족, 임박, 조치 알림 |
| 재고 운영 관리자 | 할당 고객사 안에서 창고/Zone 선택 가능 | 여러 창고/Zone 운영 흐름과 미처리 위험 요약 |

## 6. 02 Inventory - SKU

Inventory SKU는 SKU 기준 재고 목록 화면입니다. Zone별 공간 구조 확인은 `03 Zone / Section`에서 처리합니다.

### 02-1 SKU List 주요 기능

- SKU ID 순서의 재고 리스트를 확인합니다.
- 검색, status 필터, 정렬, 페이지네이션을 지원합니다(기본 pageSize 10).
- 각 row에는 SKU ID, Product Name, Qty, Location, Status를 표시합니다.
- row 클릭 → SKU Detail (02-2). checkbox 선택 → Request Refill 버튼 활성화 → Refill Request Modal (02-3). `신규 입고`는 SKU List 상단 액션 버튼으로 위치만 둡니다(MVP에서는 입력 폼 미정, Post-MVP 설계).
- `Last Updated`와 `Actions` 컬럼은 목록에서 제거하고 SKU Detail에서 보여줍니다.

### 02-2 SKU Detail 주요 기능

- 2026-05-09 Track 1 확정: SKU Detail은 `Status Badge`와 `Capacity Rate`를 가장 크게 강조하는 위험도 중심 헤더를 사용합니다. `Current Qty / Standard Qty`는 묶어서 보조 표시하고, `Location`은 hero header metadata chip/block으로 둡니다.
- `Last Updated` 대신 `Last Scan` indicator를 둡니다. 이는 DB 단일 updatedAt을 그대로 보여주는 값이 아니라 API fetch/socket.io push 수신 시각과 최근 scan/event 시각을 기준으로 한 화면 표시값입니다.
- Stock Trend는 Chart.js line chart + Standard Qty 기준선입니다. MVP는 7일/30일 toggle만 제공합니다.
- Recent Stock Events는 모든 로그 테이블이 아니라 최근 5~10건의 유의미한 inbound/outbound/manual correction/refill request row/list입니다. row 클릭 시 상세 modal/panel로 진입하지만, MVP에서는 근거 사진 1장 + 간단한 motion 설명 + before/after qty 요약 정도만 제공합니다.
- Validity Summary는 nearest expiry + 임박 Lot/Batch Top 3만 표시하고, 전체 확인은 `View All in Validity Tracking`으로 04 페이지에 `skuId` 필터를 걸어 이동합니다.
- SKU Detail의 Request Refill은 02-3 공통 modal을 사용하며, `overstock`이면 disabled입니다. overstock disabled click feedback/toast는 Post-MVP 후보입니다.
- 추가 확정: 화면 전체 updated 시각과 SKU/Batch별 최신 이벤트 시각은 분리합니다. SKU Detail 본문에는 Recent Stock Events 최근 5건만 노출하고, 오래된 로그는 `View All Events` drawer/modal에서 기간/type 필터와 pagination으로 조회합니다. Validity Summary는 빠른 경고용이며, 전체 Lot/Batch 판단은 04 Validity Tracking이 담당합니다.

- SKU 헤더(SKU ID, Product Name, Location, Status), Request Refill 진입점.
- `신규 입고` 입력 폼은 SKU Detail에 두지 않습니다. MVP에서는 SKU List 상단 버튼 위치만 제공하고, 실제 입력 방식은 Post-MVP에서 결정합니다.
- 요약 카드: Current Qty, Target 상태, Location, Last Updated.
- Stock Trend chart (수량 변화 추이).
- SKU Information (카테고리, 공급사, 단위 등 상품 메타).
- Recent Stock Events (최근 입고/출고/수량 변경 이력 + snapshot 후보).
- Validity Summary (`nearestExpiryDate`, `d30Qty`, `d7Qty`, Lot/Batch별 유통기한 요약 — 단일 만료일로 확정하지 않음).

### 02-3 Refill Request Modal

- 2026-05-09 Track 1 확정: Request Refill은 스마트 제안 + 명시적 확인 방식입니다.
- SKU List 다중 선택과 SKU Detail 단일 SKU 진입을 같은 modal이 처리합니다.
- 각 SKU row에는 `Current Qty / Standard Qty`와 `Suggested Request Qty = max(Standard Qty - Current Qty, 0)`를 보여주며, 사용자는 요청 수량을 수정할 수 있습니다.
- 제출 성공 시 toast가 아니라 확인형 overlay/dialog를 띄우고 OK를 눌러 닫습니다.

- 선택 SKU 목록, 요청 수량, 사유, 제출.
- MVP에서는 요청 생성/큐잉만 처리하고 실제 발주 API 호출은 후순위입니다.
- 현장 재고 관리자가 재고 운영 관리자에게 보내는 검토 진입점입니다.

### Drill-down

```text
SKU List
├─ row click → SKU Detail
│  ├─ Stock Trend chart
│  ├─ Recent Stock Events
│  └─ 관련 Alert 후보
└─ checkbox select → Request Refill 버튼 → Refill Request Modal
   └─ 운영 관리자 검토 큐로 전송
```

`SKU → Zone Detail` 직접 이동은 1차 필수 범위가 아니라 추후 도입 포인트로 둡니다.

### 권한별 차이

| 사용자 | 데이터 범위 | 주요 행동 |
|---|---|---|
| 현장 재고 관리자 | 담당 창고 안에서 접근 가능한 Zone의 SKU | SKU 확인, 수량 추이 확인, 보충/발주 요청, 신규 입고 진입점 확인 |
| 재고 운영 관리자 | 여러 창고 또는 선택 창고/Zone의 SKU | 전체 SKU 확인, 요청 검토, 신규 입고 진입점 확인, 운영 판단 |

SKU 소진 속도나 반복 부족 판단은 Inventory에서 결론을 내기보다 `07 Operational Stats`에서 다룹니다. Inventory는 SKU 목록과 개별 SKU 확인 화면에 가깝습니다.

## 7. 03 Inventory - Zone / Section

Zone 화면은 SKU 수량 목록이 아니라 공간 기반 재고 상태와 현장 이벤트를 확인하는 화면입니다. Section이 현재 최소 공간 단위이며, Section 내부 하위 좌표는 1차 기준에서 제외합니다.

### 03-1 Zone Overview - All Zones

> 2026-05-10 Track 1 decision: Zone Overview cards show current zone risk summary, and the lower list is `Recent Zone Events` for zone/section activity history. It is not a duplicate Dashboard/SKU stock watchlist.

- 운영 관리자가 여러 Zone을 한 번에 비교하는 통합 보기.
- TopBar ScopeSelector에서 Zone이 `All Zones`일 때만 표시. 특정 Zone이 선택되어 있으면 Inventory > Zone 진입 시 03-2 Zone Detail을 바로 표시.
- Zone 카드: zoneName, sectionCount, status, belowStandardSkuCount, lowStockSectionCount.
- Cross-Zone Stock Watchlist: 여러 Zone에 걸친 부족/확인 필요 항목.
- Zone Risk Summary로 위험도 요약.

### 03-2 Zone Detail - Selected Zone

- 2D Zone Layout으로 Section 카드 배치 (실제 좌표 `x`, `y`, `width`, `height`).
- Section 카드에는 sectionName, 대표 SKU, 현재 수량, 상태 색상 등 최소 정보만.
- 우측 패널: 선택 Section의 요약 (이름, 수량, 상태, SKU 목록).
- Recent Section Events: 해당 Zone 또는 선택 Section의 최근 이벤트.
- Section 카드 클릭 → Section Detail (03-3). 이벤트 row 클릭 → snapshot 상세.

### 03-3 Section Detail

- Section 요약 카드 (Current Qty, Target 상태, Main SKU, Last Updated).
- `Quantity visualization only`: 실제 위치 좌표가 아니라 수량을 직관적으로 보여주는 도식.
- Section SKU List, Related Alerts, Recent Section Events / Snapshot.
- 이벤트 유형: `inbound`, `outbound`, `count_change`, `picking`, `placing`, `abnormal`.
- 단순 이벤트는 Section 상세에서 조회하고, 조치/확인이 필요한 항목만 Alerts로 승격됩니다.

### Drill-down

```text
Zone Overview (All Zones)
└─ Zone card click → Zone Detail (03-2)

Zone Detail
├─ Section card click → Section Detail (03-3)
└─ Recent Section Event click → Snapshot detail

Section Detail
└─ Event row click → Snapshot detail
   └─ eventType / beforeQty / afterQty / qtyDelta / snapshotUrl
```

### 권한별 차이

| 사용자 | 데이터 범위 | 화면 해석 |
|---|---|---|
| 현장 재고 관리자 | 담당 창고 안의 접근 가능한 Zone / Section | 현장 배치와 조치 필요 여부 확인 |
| 재고 운영 관리자 | 여러 창고, 창고 전체, 특정 Zone | 여러 창고/Zone 비교 및 현장 대응 감독 |
| AI / 시스템 모니터링 담당자 | 장비/카메라 상태 확인 맥락에서 참조 가능 | 재고 판단이 아니라 수집 위치와 장애 맥락 확인 |

## 8. 04 Validity Tracking

유통기한은 `SKU + Lot/Batch + expiryDate` 단위로 관리합니다. 같은 SKU라도 Lot/Batch가 다르면 유통기한이 여러 개 존재할 수 있으며 화면 row도 분리됩니다.

### 주요 기능

- 임박/만료 재고를 D-day 기준 리스트로 표시 (D-day 필터 / status 필터 / 검색).
- FEFO 기준으로 먼저 처리해야 할 Lot/Batch 정렬.
- OCR 결과가 확정되지 않은 항목은 `requiresReview` 상태로 표시 가능.
- 1차 화면은 요약 카드보다 리스트와 row 상세를 우선합니다.

### SKU / Lot / Batch 기준

- SKU ID는 "어떤 상품인가"를 식별합니다.
- Lot 번호 / Batch ID는 같은 SKU 안에서 생산/입고 묶음을 구분합니다.
- 유통기한은 SKU 단독 값이 아니라 Lot/Batch에 귀속됩니다.
- FEFO는 SKU 기준으로 출고 대상을 찾고 해당 SKU의 Lot/Batch 중 유통기한이 가장 빠른 묶음부터 처리합니다.
- SKU Detail의 Validity Summary는 단일 만료일이 아니라 nearest expiry, D-30/D-7 수량, Lot/Batch별 목록으로 요약합니다.

### 분석 서버 응답 (2026-05-06 SSAFY 연동 PDF 기준)

장비 FastAPI(`/shot-image`)는 촬영 JPEG 바이너리를 반환하고, 분석 서버(`/analyze/overview`, `/analyze/retry`)는 outer envelope(`scan_id`, `mode`, `section_id`, `frame_id`, `next_action`, `next_action_mm`, `reason`, `target_item_id`, `retry_target_ids`, `detected_item_count`, `read_success_count`, `read_fail_count`)과 item 단위 결과 배열(`items[]`)을 반환합니다. 각 item은 `item_id`, `sku`, `barcode`, `expiry_date`, `read_success`, `read_method`, `quantity`, `reason` 필드를 가집니다.

분석 서버는 `sku`를 확정하지 않습니다 — barcode + ocr_text + expiry_date raw만 반환하고, SSAFY 측이 `products` 마스터 테이블로 매핑합니다. `read_success` (판독)와 `sku_identified` (마스터 매칭)는 분리 관리합니다 (`pending §3.10`). confidence / crop image / requiresReview는 분석 서버 응답에 명시되지 않으므로 frontend에서 우선 사용하지 않습니다.

### Drill-down

Validity Tracking의 목적은 현재 scope에서 만료 위험이 있는 Batch/Lot의 건수와 우선순위를 빠르게 파악하고, 가장 먼저 처리해야 할 유통기한 리스크와 FEFO Violation 신호를 확인하는 것입니다.

```text
Validity Tracking
└─ row click → Lot / Batch detail
   ├─ SKU ID / Lot 또는 Batch ID
   ├─ 유통기한 / D-day
   ├─ 위치 요약
   ├─ OCR 후보 이미지
   └─ 수동 보정
```

## 9. 05 Alert List

Alerts는 사용자의 확인 또는 조치가 필요한 이벤트만 모아 보는 페이지입니다.

### Alert 유형 / 상태 / 우선순위

```text
Alert Type
├─ stock_shortage   재고 부족
├─ validity_risk    유통기한 임박
├─ device_issue     장비 이상
└─ abnormal_access  이상 행동 / 비정상 접근

Status                   Priority
├─ pending  미확인       ├─ low
├─ in_process 처리중     ├─ medium
├─ completed 해결완료    ├─ high
└─ cancelled 취소됨      └─ critical
```

OCR 확인 필요는 분석 서버 응답이 확정된 뒤 별도 Alert 유형으로 승격할 수 있는 후보입니다. 1차는 위 4가지 유형 기준입니다.

### 주요 기능

- Summary chips: Pending / In Process / Completed / Critical 카운트.
- 검색 / Type / Status / Priority 필터, 정렬.
- Alert 테이블 컬럼: Type, Description, Location, Status, Priority, Created At.
- Alert row 클릭 → Alert 상세 화면 또는 상세 창 (발생 위치, 관련 SKU, before/after 수량, detectedAction, snapshot, 처리 상태).
- 상태 액션: Pending / In Process / Completed / Cancelled로 처리 상태 변경.

### 하드웨어 알림 예시

```text
현장 장비 이상
├─ 담당 Zone 카메라 꺼짐
├─ 카메라 스트림 끊김
├─ 스캔 장비 연결 끊김
└─ 데이터 수집 지연

운영 관리자는 위 알림에 더해 현장 조치 지연 / 미처리 알림을 감독 관점으로 확인합니다.
```

Motion Detection은 별도 업무 페이지로 분리하지 않고 Alerts의 근거 정보로 사용합니다. picking / placing은 일반 이벤트로 Section Detail에 남기고, abnormal 행동은 Alerts에 노출합니다.

## 10. 06 Alert Settings

Alert Settings는 SKU별 기준 재고와 주요 Alert Rule을 설정하는 화면입니다. Alerts와 같은 그룹 아래 별도 페이지로 둡니다.

```text
Alert Settings
├─ Stock Thresholds (SKU별 Standard Qty)
│  ├─ SKU ID / Product Name
│  ├─ Current Qty / Standard Qty
│  └─ Alert When 조건
└─ Alert Rules (유형별 on/off + 기준값)
   ├─ Validity Risk (warningDays, criticalDays)
   ├─ Device Issue (heartbeatTimeoutSec, streamTimeoutSec, collectionDelayMin)
   └─ Abnormal Access (detectionRule, actionRequired)
```

부족 재고 기준은 `0개 도달`만으로 보지 않습니다. SKU마다 보관 방식과 필요 재고가 다르므로 1차 기준은 SKU별 Standard Qty / 안전 재고 / 위험 재고를 우선합니다. Section 점유율은 Zone Detail에서 공간 상태를 보조적으로 보여주는 값이며 부족 Alert의 기본 판정 기준은 아닙니다.

`baselineQty`는 내부 계산 필드로 유지할 수 있지만, UI에는 `Standard Qty`, `Below standard`, `Low capacity`, `Refill needed`처럼 조치 중심 용어를 우선합니다.

## 11. 07 Operational Stats

Operational Stats는 재고 운영 관리자 전용 분석 화면입니다. 반복 부족, 빠른 소진, 출고 흐름, 현장 요청을 보고 발주 또는 보충 판단을 합니다.

### 주요 기능

- Scope / Period 선택과 KPI 카드 (Inbound Top, Outbound Top, Shortage Candidates, Field Requests).
- Inbound / Outbound Trend (기간별 입출고 추이).
- Shortage Top 3, Validity Risk Top 3 (Lot/Batch 기준).
- 반복 부족 SKU와 빠르게 소진되는 SKU 확인.
- 현장 재고 관리자가 보낸 최근 요청사항 확인.
- Operational Decision Candidates (rule-based signal + evidence + suggestedAction).
- 발주 신청 버튼 / 발주 품목 화면 (MVP에서는 placeholder, 외부 발주 API 연동은 후순위).
- AI 보고서 생성 / 다운로드 후보.
- 1차는 시계열 예측을 제외하고 rule-based 수치를 보여주고 운영자가 판단합니다. 예측 모델은 Post-MVP 확장입니다.

### Drill-down

```text
Operational Stats
├─ Inbound Top / Outbound Top / Shortage Top 3 클릭
│  └─ SKU 비교 차트 또는 품목 상세
├─ Field Requests → Request List
├─ Refill Candidates → Candidate detail
├─ 발주 신청 → 발주 품목 (MVP placeholder)
└─ Generate Report → Report draft / 다운로드 후보
```

## 12. 08 AI Monitoring Console — Grafana 위임

AI Monitoring Console은 AI / 시스템 모니터링 담당자의 독립 콘솔입니다. **2026-05-06 결정: Grafana로 위임** (`pending §3.20`). frontend는 5 패널을 직접 설계하지 않고 진입점만 책임집니다.

Grafana에서 노출하는 패널 (백엔드/SRE 협업 항목, frontend 직접 설계 X):

```text
Grafana 대시보드 (08 페이지에서 진입)
├─ Camera / Device Status
├─ Scan Progress (scan_id, mode, target_item_id, read_success_count, read_fail_count, items[])
├─ Plotter Position
├─ Performance & Telemetry (FPS, latency, CPU/GPU, MQTT 상태)
├─ Detection / Motion Events
└─ System Logs
```

운영 관리자가 보는 Alerts와 같은 사건에서 파생될 수 있지만, 모니터링 담당자는 원시 장비 상태와 시스템 로그를 Grafana에서 봅니다. OCR 실패, SKU 매칭 실패, 장애 재현용 원본 데이터 검토도 모두 Grafana에서 처리합니다.

frontend 진입 형태(외부 링크 / iframe / redirect)와 권한 게이트 위치는 `pending §2.20`에서 추적합니다.

## 13. 09 Account Profile

좌측 하단 사용자 영역 클릭으로 진입하는 공통 계정 화면입니다.

```text
Account Profile
├─ 기본 정보 (name, email, role, accessScope)
├─ 계정 보안 (비밀번호 변경 버튼)
└─ 개인 설정 후보 (language, theme — Post-MVP 확장)
```

역할(role)과 접근 Scope는 사용자가 직접 수정하지 않고 읽기 전용으로 표시합니다. 권한 변경은 `User Management`에서 처리합니다.

## 14. 10 User Management

재고 운영 관리자와 슈퍼 어드민이 접근하는 사용자 관리 화면입니다.

```text
10 User Management
├─ 10-1 User List (이름, 이메일, 역할, 상태, accessScopeLabel, lastLoginAt)
├─ 10-2 Invite User (email, roleCode, scope, invitedBy, expiresAt)
├─ 10-3 User Detail (사용자 정보, 권한, 변경 이력)
└─ 10-4 Permission Assignment (targetUserId, roleCode, companyId, warehouseIds, zoneIds)
```

### 권한 부여 규칙

```text
Super Admin
├─ 모든 고객사 / 지점 / 창고 / Zone / Section 접근 범위 관리
├─ 재고 운영 관리자와 현장 재고 관리자를 모두 초대/권한 부여
└─ 특정 운영 관리자에게 사용자 초대 권한을 부여 가능

재고 운영 관리자
├─ 본인에게 할당된 Scope 이하만 권한 부여 가능
├─ 현장 재고 관리자를 초대/권한 부여 가능
└─ 본인보다 상위 Scope 또는 다른 고객사 Scope는 부여 불가

현장 재고 관리자
└─ User Management 메뉴에 접근하지 않음 (사용자 초대 권한 없음)
```

같은 화면 구조라도 역할에 따라 선택 가능한 Scope 옵션이 달라집니다. 현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

## 15. 11 Company Management

슈퍼 어드민 전용 화면입니다. 고객사 / 지점 / 창고 / Zone / Section의 트리 구조와 운영 관리자 배정을 관리합니다.

```text
11 Company Management

10 vs 11 responsibility boundary (2026-05-11)
- 10 User Management is user-centric: create accounts, activate/deactivate users, assign roles, and grant access to existing scopes such as Zones.
- 11 Company Management is scope/facility-centric: manage Company/Site, Warehouse, Zone, Section, and future layout metadata.
- Zone permission assignment remains in 10 User Management for MVP because the current backend stores permissions as `zone_permissions(user_id, zone_id)`.
- 11 may show assigned operators from the selected Company/Warehouse/Zone perspective, but it should not duplicate the primary permission editing flow.
- Simple rule: 10 answers "who can access what?", 11 answers "what companies/facilities/zones/sections exist?"
- Track2 direction: 11 is Post-MVP because current backend has `sites`, `zones`, `sections`, `slots` tables but no Company/Scope CRUD API routes.
- Future add controls belong to 11 as Post-MVP affordances: `Add Company/Site`, `Add Warehouse`, `Add Zone`, `Add Section`, and layout/section area mapping.
├─ 11-1 Company List (companyId, companyName, status)
├─ 11-2 Company Scope Management (Region / Warehouse / Zone / Section 트리)
└─ 11-3 Operator Assignment (운영 관리자 ↔ Company / Warehouse / Zone)
```

운영 화면 미리보기는 후순위 기능이며 필요 시 `View as Operator` 형태로 별도 검토합니다.

## 16. 보류 / 후순위 기능

- 예측 기반 재고 판단 / 자동 발주 추천
- 실제 발주 API 호출 (Operational Stats 발주 신청 버튼)
- 이메일 기반 비밀번호 재설정 링크 (현재 MVP는 관리자 재설정 요청)
- `00-3 First Login Setup` (현재 MVP는 사용하지 않음. 임시 비밀번호도 강제 변경하지 않고 09 Account Profile에서 선택적으로 변경)
- Super Admin의 `View as Operator`
- OCR이 SKU / 수량 / 유통기한 텍스트를 직접 반환하는 구조 (분석 서버 응답 확정 전까지 보류)
- Section 내부 실제 좌표 / Bin / Shelf 단위 표현
- 다국어(i18n 한국어), 테마 분기 — Post-MVP

## 17. 같은 페이지 이름이라도 달라지는 데이터 의미

| 페이지 | 현장 재고 관리자 | 재고 운영 관리자 | AI / 시스템 모니터링 담당자 |
|---|---|---|---|
| Dashboard | 담당 창고/Zone의 입출고/유통기한/조치 알림 | 여러 창고 또는 선택 Scope의 운영 현황 요약 | 사용하지 않음 |
| Inventory SKU | 담당 Zone의 SKU 리스트 | 여러 창고/Zone SKU 리스트와 현장 요청 검토 | 장애 분석 시 참조 가능 |
| Validity Tracking | 담당 Zone 임박 품목과 OCR 확인 후보 | 여러 Scope의 임박 품목과 FEFO 위반/준수 검토 | OCR 실패/저신뢰도 원인 분석 |
| Zone Detail | 담당 Zone의 공간 기반 재고 확인 | 창고 전체 또는 특정 Zone drill-down | 카메라/장비/수집 위치 확인 시 참조 |
| Operational Stats | 사용하지 않음 | 입출고/부족/Zone별 운영 흐름, 보충/발주 판단 근거 | 사용하지 않음 |
| Alerts | 본인 Scope의 조치 필요 알림 | 현장 알림 전체와 담당자 조치 상태 감독 | 장애/로그/모델 실패 알림은 AI Console에서 |
| AI Console | 사용하지 않음 | 운영 영향이 있는 시스템 알림은 Alerts로 요약 | 원본 로그, 장비 telemetry, 모델 실패 분석 |

## 18. 2026-05-13 Operational Stats MVP feature decision

- Operational Stats is an operations analytics page, not an OCR quality page.
- Scope is controlled by the global TopBar. The page only adds Period and a compact local dropdown.
- The local dropdown replaces the previous Filter icon/button and starts with simple zone options such as `All Zones`.
- MVP panels are: Operational Signals, action/KPI rail, KPI Trend, SKU Consumption, Zone Activity, and Recent Operational Events.
- Operational Signals combines Top Picked SKUs and FEFO Watch. FEFO Watch shows Compliance Rate, Violations, and Latest Issue, not expiry countdown rows.
- Top Picked SKUs is based on picking-event aggregation, so do not label it as outbound shipment/order analytics.
- Zone Activity uses existing access count, confirmed count or derived confirmation rate, and average dwell time only. Do not add status labels until backend provides thresholds.
- `Refill Requests` opens the field refill request list entry.
- `Create Purchase Order` opens an integration-not-ready placeholder modal only.
- OCR accuracy, AI report generation, active external purchase-order submission, and per-card filters are excluded from MVP.
