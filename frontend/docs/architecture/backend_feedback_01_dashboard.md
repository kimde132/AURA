# Backend API Feedback — 01 Dashboard

> **문서 목적**: AURA frontend가 [docs/06_api_spec.md](../../../docs/06_api_spec.md)의 `/dashboard/*` 엔드포인트를 검토한 결과 발견한 갭과 변경 요청을 백엔드 팀과 공유하는 단일 문서.
>
> **대상 페이지**: 01 Dashboard ([page_layout_outline §6](../page_layout_outline.md), [page_data_requirements §4](../page_data_requirements.md))
>
> **검토 범위**: `/dashboard/inbound`, `/dashboard/outbound`, `/dashboard/validity`, `/dashboard/capacity`, `/dashboard/top-items`, `/dashboard/validity-list`, `/dashboard/watchlist` (7개 endpoint)
>
> **상태**: ✅ **백엔드 회신 완료** (2026-05-07, [backend_api_feedback_reply.md](backend_api_feedback_reply.md))
> - **17개 수용** — 구현 완료, Swagger 배포 (https://k14s302.p.ssafy.io/api/v1/docs)
> - **2개 거부** — §1.1 envelope meta (양측 합의 폐기), §2.3.5 is_stock_low (frontend 자체 처리로 합의)
>
> **회신 결과는 §5 회신 영역 참조**.

---

## 0. 컨텍스트

본 문서는 Dashboard (01) 화면 한정 갭을 다룹니다. 도메인 차원의 큰 정책 (Capacity / Standard Qty / 6단계 stockStatus / Overstock 처리)은 별도로 전달된 **`요구사항_명세서_수정_제안.pdf`** 에서 정리됐으니 함께 검토 부탁드립니다. 본 문서는 그 정책이 합의됐다는 전제 위에서 dashboard 응답 schema에 어떻게 반영되어야 하는지에 초점을 둡니다.

---

## 1. 글로벌 변경 요청 (모든 endpoint 영향)

### 1.1 ❌ envelope meta — 양측 합의 폐기

**합의 내용**:
- `last_full_scan_at`: 운영자 UI 표시 가치 X → 제거
- `updated_at`: API 호출 시각이라 frontend가 `Date.now()`로 자체 기록하는 게 정확

**결과**: backend envelope `{ success, data, message }` 그대로 유지. frontend는 응답 받는 순간 `Date.now()` 박아 "Updated 14:23" 표시. Phase 6 socket 활성 시점에 push 이벤트 timestamp 포함 여부 별도 결정.

**갱신 모델**:
- Phase 1~5 (mock): 페이지 mount 1회 + 새로고침 버튼
- Phase 6 (socket): mount 1회 + push 자동 갱신 (새로고침 버튼 제거)

---

### 1.2 ✅ 비율 단위 통일 — % → 비율 (0~1+)

**현재**: 응답 안에 단위 혼재
- `utilized_pct: 76.4` (% 단위, 100 곱한 값)
- `change_rate: 8.3` (% 단위 추정)

**요청**: 모든 비율 필드를 **0~1+ 범위 비율**로 통일.

**예시**:
- `utilized_pct: 76.4` → `standard_coverage: 0.764`
- `change_rate: 8.3` → `change_rate: 0.083`

**이유**:
- 응답 안에서 단위 일관성
- `_pct` suffix 불필요 (모든 비율 필드가 같은 모양)
- JSON API 표준 (Stripe / GitHub API 등)

**자유도**: 백엔드 측에서 % 단위가 더 편하면 (% 통일도 OK). **응답 내 일관성만 보장**되면 됩니다. 사용 단위만 명시 부탁드립니다.

---

### 1.3 ✅ snake_case → camelCase 정규화는 frontend 책임

frontend `core/normalize.js`에서 응답을 camelCase로 변환합니다. backend는 **snake_case 그대로** 보내주시면 됩니다 (FastAPI 자동 직렬화 일치).

---

### 1.4 ✅ `capacity` 필드명 → `standard_qty`로 통일

PDF 제안 1 (Capacity / Standard Qty / Baseline Qty 용어 정리)에 따라, 응답 필드명도 통일 부탁드립니다.

```diff
- "capacity": 20,
- "utilized_pct": 80.0
+ "standard_qty": 20,
+ "capacity_rate": 0.80
```

**적용 범위**: `/dashboard/capacity`, `/inventory/stock`, `/admin/capacity-settings` 등.

---

### 1.5 🟡 언어 정책 — 영어 우선 vs 한국어 only

**현재**: 06_api_spec.md 모든 예시에 `"sku_name": "아스피린 500mg"` 한국어.

**Frontend 요구**: **영어 우선 표시**. 두 옵션 중 백엔드 결정 부탁드립니다:

| 옵션 | 백엔드 작업 | Frontend 처리 |
|---|---|---|
| **(A) 영어 컬럼 추가 + Accept-Language 처리** | DB에 영어 컬럼 추가, 헤더로 분기 | `Accept-Language: en-US` 보냄 |
| **(B) MVP는 한국어만 사용** | 변경 없음 | i18n 한국어 사전 채움, 영어 deferred |

→ 백엔드 일정 따라 (B)도 OK. **결정 후 회신 부탁드립니다**.

---

### 1.6 ✅ Zone Summary 신규 endpoint — `/scope/zones`

**요청**: 글로벌 endpoint 신설. dashboard 뿐 아니라 모든 페이지에서 호출.

```
GET /scope/zones?warehouse_id=W-1
```

```json
{
  "success": true,
  "data": {
    "zones": [
      {
        "zone_id": "zone_A",
        "zone_name": "A Zone",
        "status": "warning",                  // 6단계 중 worst SKU 상태
        "below_baseline_count": 3,
        "section_count": 8
      }
    ]
  },
}
```

**이유**: 모든 페이지의 TopBar ScopeSelector(`>` 드롭다운)가 zone 목록 + 상태를 표시. dashboard만의 데이터가 아니라 글로벌 scope 정보. 페이지별로 동일한 호출 → frontend `zoneStore` 캐시.

**Status 계산**: zone에 포함된 SKU 중 가장 위험한 stockStatus 대표 ([page_data_requirements §6 line 209](../page_data_requirements.md)).

→ 본 결정으로 [§2.3.2](#232--응답-schema-확장) `/dashboard/capacity` 응답의 `zones[]` 필드는 **제거**됩니다 (dashboard만의 응답이 아니라 글로벌 endpoint로 분리).

---

### 1.7 ✅ ID + 사람 읽기 이름 함께 반환 (denormalize)

`/dashboard/validity-list` 등 표시용 응답에서:

**현재**:
```json
{ "slot_id": "A-3", "zone_id": "zone_A" }
```

**요청**:
```json
{
  "section_id": "sec_A1",
  "section_name": "Sec-1",
  "zone_id": "zone_A",
  "zone_name": "A Zone"
}
```

**이유**: frontend가 `<a href="/zones/zone_A">A Zone</a>` 형태로 표시 + 라우팅. 별도 lookup하면 N+1 쿼리 발생. 표시용 응답에서는 ID + 이름 둘 다 보내는 게 표준 (denormalized read model).

→ slot_id 표시는 frontend 결정으로 제외 ([§3.2.4](#324-slot-vs-section---화면-노출-결정-원칙) 참조).

---

## 2. Endpoint별 변경 요청

### 2.1 `/dashboard/inbound` + `/dashboard/outbound`

#### 2.1.1 ✅ `sparkline[]` 필드 제거

**현재 응답**:
```json
{
  "cases": 12,
  "units": 48,
  "change_rate": 8.3,
  "sparkline": [
    { "date": "2026-04-25", "units": 38 }, ...
  ]
}
```

**요청**: `sparkline` 필드 **제거**.

**이유**: frontend layout에 sparkline 표시 영역 없음. 페이로드 절감.

---

#### 2.1.2 ✅ `compare_to`에 `prev_period` 옵션 추가

**현재**: `compare_to: prev_day | prev_week | prev_month` (3종)

**요청**: `prev_period` 추가 — 동일 길이 직전 기간 자동 계산.

**예시**: 사용자가 Custom 10일 (2026-04-20 ~ 2026-04-30)을 선택하면 frontend는:
```
GET /dashboard/inbound?start_date=2026-04-20&end_date=2026-04-30&compare_to=prev_period
```
backend는 `(end - start) = 10일`을 계산해 직전 10일 (2026-04-10 ~ 2026-04-19) 데이터를 비교 기준으로 사용.

**단순화 가능**: `compare_to: prev_period | none` 두 옵션만 두고 기간 길이는 start/end_date로 자동 결정해도 됩니다.

---

#### 2.1.3 ✅ `change_rate` 단위 — 1.2 비율 통일에 따라 변경

`change_rate: 8.3` → `change_rate: 0.083`

---

### 2.2 `/dashboard/validity`

#### 2.2.1 ✅ Validity status enum — `normal / warning / critical / expired` (현재 명세 그대로 채택)

`/expiry/batches`에 박혀 있는 4단계 enum (`normal | warning | critical | expired`)을 **그대로 유지**하기로 했습니다. backend 변경 없음. 이유와 frontend 측 처리 방안만 공유드립니다.

**검토 배경**:

Dashboard 화면에 inventory 6단계 (`normal / warning / critical / out_of_stock / overstock` 중 critical, warning)와 validity 4단계가 동시 노출됩니다. 같은 단어 (`critical`, `warning`)가 두 도메인에서 쓰여 충돌 우려가 있어 다른 단어로 분리하는 옵션도 검토했습니다.

| 도메인 | `critical` 의미 |
|---|---|
| Inventory | 재고 수량이 Standard Qty의 20% 미만 |
| Validity | 유통기한 7일 이하 |

**조사 결과 (산업 표준)**:

| 도메인 | 보편 표현 | `critical` 사용 |
|---|---|---|
| 일반 WMS / SAP / Oracle | `In Stock / Low / Out of Stock`, `Below Reorder Point` | 거의 안 씀 (행동 기반 라벨 선호) |
| **Pharma WMS (의약품)** | **`Critical Low / Reorder / Adequate / Overstock`**, **`Approaching Expiry / Near Expiry / Expired` 또는 `Critical / Warning / Expired`** | **양 도메인 모두 사용** |
| 의료 알림 시스템 (HIS/EMR) | `Info / Warning / Critical` | 우선순위 라벨 표준 |

**채택 근거**:

1. **AURA 도메인 정합 (의약품)** — Pharma WMS 표준은 재고와 유통기한 양쪽 모두 `critical` 라벨 사용. `critical`이 의약품 도메인에서 "즉시 행동 필요"의 표준 단어.
2. **두 도메인 의미상 일관** — Inventory `critical` = "보충 즉시 필요", Validity `critical` = "처리 즉시 필요". 둘 다 **"즉시 행동 필요"**라는 공통 우선순위 의미. 같은 단어 사용이 오히려 일관됨.
3. **Frontend UI 분리로 충돌 완화 가능** — 카드 그룹핑 (Inventory 카드 vs Validity 카드 분리), 색상 분화 (inventory critical = 진한 빨강, validity critical = 보라/주황 계열), i18n key 분리 (`inventory.status.critical` vs `validity.status.critical`)로 시각적 혼동 회피. **이건 frontend 측 작업이라 backend 부담 없음**.
4. **변경 비용 zero** — `/expiry/batches` 응답이 이미 4단계로 박혀 있어 backend 변경 불필요.

**Backend 측 작업**:

- 그대로 유지. 명세 그대로 4단계 (`normal / warning / critical / expired`) 채택.
- 단 §2.5.3에서 다루는 `/dashboard/validity-list` 응답에도 동일 enum 적용 부탁드립니다 (현재 일부 응답에 status 필드 누락).

**임계값 (alert_settings 참고)**:

```text
expired   | days_remaining <= 0
critical  | 0 < days_remaining <= 7
warning   | 7 < days_remaining <= 30
normal    | days_remaining > 30
```

7일 / 30일 임계값은 frontend `alert_settings`의 `validity_critical_days` / `validity_warning_days`로 운영자 조정 가능. backend는 status 분류 시 본 임계값 참조 부탁드립니다.

#### 2.2.2 ✅ `base_days` 응답 포함

**요청**: 응답에 `base_days: 30` 같은 frontend 임계값 추가. alert_settings의 `validity_warning_days` 또는 기본값 30.

**이유**: frontend "12 SKUs at risk · within 30 days" 표시 시 임계값을 별도 호출 없이 받기 위함.

#### 2.2.3 ✅ `delta_count` 명명 + 비교 기준 명확화

**현재**: `new_since_yesterday: 2` (어제 close 대비)

**요청**: `delta_count`로 명명 변경 + `compare_to` 파라미터에 따라 계산:
- Today + `compare_to=prev_day` → `delta_count` = 어제 close 대비 새 risk 항목 수
- 1 Week + `compare_to=prev_week` → 그 이전 1주 대비
- Custom + `compare_to=prev_period` → 같은 길이 직전 기간 대비

**이유**: 비교 기준이 일관되어야 사용자가 "+3" 숫자의 의미를 명확히 인지 가능.

#### 2.2.4 ✅ `critical_count`, `warning_count` 활용 정책

backend가 분리해서 주는 `critical_count`, `warning_count`는 frontend가 활용합니다 — KPI 카드 큰 숫자(`total_risk_count`) 아래 작은 글씨로 "Critical 3 / Warning 8" 표시. 추가 변경 없음.

---

### 2.3 `/dashboard/capacity` — **가장 많은 변경**

#### 2.3.1 ✅ Capacity 카드 + Stock Watchlist 카드 단일 endpoint로 통합

**Frontend UI 결정**:
- "Capacity" 카드: Standard Qty 대비 비율
- "Stock Watchlist" 카드 (V1 명명 유지, UI label만): SKU 재고 부족 SKU 요약

→ 두 카드는 같은 데이터 도메인. **API 호출도 `/dashboard/capacity` 단일 호출**로 모두 받고자 합니다.

→ §2.7 `/dashboard/watchlist` 폐기와 함께.

#### 2.3.2 ✅ 응답 schema 확장

**요청 응답**:
```json
{
  "success": true,
  "data": {
    "scope_summary": {
      "standard_coverage": 0.764,           // 비율 통일 (utilized_pct에서 변경)
      "below_baseline_count": 8,            // Standard 미달 SKU 수
      "total_shortage_qty": 124             // 총 부족 수량 (신규)
    },
    "alert_summary": {
      "urgent_count": 3                     // critical + out_of_stock 합 (신규)
    },
    "top_attention_list": [                 // 신규 — Stock Watchlist 카드 row
      {
        "sku_id": "SKU-002",
        "display_name": "Tylenol 500mg",
        "stock_status": "critical",         // ← §2.3.3 6단계 enum
        "current_qty": 50,
        "standard_qty": 500,
        "section_id": "sec_A3",
        "section_name": "Sec-3",
        "zone_id": "zone_A",
        "zone_name": "A Zone"
      }
    ]
    // zones[]는 본 응답에 포함하지 않음 — §1.6 글로벌 /scope/zones endpoint로 분리
  },
}
```

**제거 / 제외 필드**:
- `utilized_pct` → `scope_summary.standard_coverage`로 변경
- `items[]` → `top_attention_list`로 대체 (전체 SKU 아닌 critical + out_of_stock 위주 5~10개)
- `above_baseline_count`, `total_excess_qty` 등 overstock 관련 카운트 → MVP 본 카드에서 표시 안 함 (PDF 제안 4 Overstock 처리 정책 참고)

#### 2.3.3 ✅ stockStatus enum

`top_attention_list[*].stock_status`는 PDF 제안 2의 6단계 (`out_of_stock / critical / warning / watch / normal / overstock`) 적용.

**`top_attention_list` 정렬**:
1. stockStatus 위험도 (`out_of_stock > critical > warning > watch`)
2. capacityRate 작은순 (= shortageQty 큰 순)
3. `overstock`은 본 리스트 미포함

#### 2.3.4 ✅ `standard_coverage` 계산식 명시

**Frontend 정의** ([metric_definitions §4 line 121](../metric_definitions.md)):
```
standard_coverage = sum(min(currentQty, baselineQty)) / sum(baselineQty)
```

**계산 옵션 2가지**:
- (a) `sum(currentQty) / sum(baselineQty)` — 전체 합산 비율 (overstock SKU 포함 → 100% 초과 가능)
- (b) `sum(min(currentQty, baselineQty)) / sum(baselineQty)` — 상한 100% (Standard 충족률)

→ **(b) 권장**. "Capacity 76% vs standard"는 "기준 대비 충족률"이므로 100% 상한이 직관적.

**백엔드 회신**: ✅ (b) 채택 — `sum(min(currentQty, standard_qty)) / sum(standard_qty)`. 상한 1.0, overstock SKU 수치 왜곡 방지.

#### 2.3.5 ❌ is_stock_low (F-002) — Backend 거부 / Frontend 자체 처리로 합의

**Backend 거부 사유**: 6단계 stock_status로 충분히 세분화. capacityRate 기반 6단계와 절대 수량 기반 boolean이 혼용 시 혼란.

**합의 결과**: Frontend가 자체 처리. F-002의 의도(잔여 1~2개 별도 뱃지)는 대부분 6단계 critical로 자동 흡수됨. 단 `standard_qty <= 2` 같은 엣지 케이스는 frontend 컴포넌트에서 `current_qty <= 2` 조건으로 별도 뱃지 표시.

```js
// SKU row 컴포넌트 (frontend 자체)
const isStockLow = item.current_qty <= 2;
```

→ backend 응답 변경 없음. metric_definitions.md §11에 정책 추가 예정.

---

### 2.4 `/dashboard/top-items`

#### 2.4.1 ✅ 단일 응답으로 inbound + outbound 통합

**현재**: `/dashboard/top-items?type=inbound|outbound` 2회 호출 필요.

**요청**: 단일 호출에 둘 다 반환:
```
GET /dashboard/top-items?limit=5
```
```json
{
  "data": {
    "inbound": [
      { "sku_id": "...", "display_name": "Aspirin", "quantity": 412, "rank": 1 }
    ],
    "outbound": [
      { "sku_id": "...", "display_name": "Tylenol", "quantity": 126, "rank": 1 }
    ]
  }
}
```

**이유**: 네트워크 호출 1회 절감. Promise.all 호출 수 감소.

#### 2.4.2 ✅ `sku_name` → `display_name`

§1.5 언어 정책 결정에 따라 단일 필드로 통일. 한국어/영어 분기는 Accept-Language 헤더로.

#### 2.4.3 ✅ Top 5 막대 차트 max 값 — backend 추가 필드 불필요

frontend가 `Math.max(...quantities)`로 자체 계산. backend는 `quantity`만 보내면 됩니다.

---

### 2.5 `/dashboard/validity-list`

#### 2.5.1 ✅ slot_id 제거 + section/zone 정보 추가

**현재**:
```json
{
  "sku_id": "SKU-001",
  "sku_name": "아스피린 500mg",
  "slot_id": "A-3",
  "zone_id": "zone_A",
  ...
}
```

**요청**:
```json
{
  "sku_id": "SKU-001",
  "display_name": "Aspirin 500mg",
  "section_id": "sec_A1",
  "section_name": "Sec-1",
  "zone_id": "zone_A",
  "zone_name": "A Zone",
  ...
}
```

**근거**: [page_data_requirements.md §6 line 250](../page_data_requirements.md):
> "Slot은 백엔드 데이터 모델 전용 — 화면에 노출 X. frontend 최소 공간 단위 = section."

→ slot_id 표시는 frontend 결정으로 제외. backend 응답에서도 slot_id 빼주시면 됩니다 (DB는 그대로 유지하고 응답에서만 제외).

#### 2.5.2 ✅ `qty` → `batch_qty` 명명 명확화

**현재**: `qty: 5` (의미 모호 — SKU 총 수량인지 batch 수량인지)

**요청**: `batch_qty: 5`로 명명 변경. Validity Top List는 batch 단위 row이므로 batch 수량이 맞음.

#### 2.5.3 ✅ status — §2.2.1 결정 따라감

§2.2.1에서 결정한 validity status 표현 방식이 본 endpoint 응답에도 적용됩니다.

#### 2.5.4 ✅ `expired` status 도입 — `days_remaining` 음수 회피

**현재**: 만료된 batch의 `days_remaining`이 음수일지 0일지 명세 모호.

**요청**: 만료된 batch는 `status: "expired"` (또는 §2.2.1 결정에 따른 동치 표현) + `days_remaining`은 **0 또는 양수만**. 만료 후 며칠 지났는지 표시 필요 시 별도 필드 `days_since_expiry: 3` 추가 검토.

---

### 2.6 `/dashboard/watchlist` — **endpoint 폐기 요청**

**Frontend 결정**: V1의 Stock Watchlist 카드는 v2에서 `/dashboard/capacity` 응답의 `top_attention_list`로 대체 (§2.3.2 참조).

→ `/dashboard/watchlist` endpoint **폐기** 요청.

**근거**:
- backend `status_type: stock_low | capacity_excess | capacity_shortage` (3종)는 frontend 6단계 stockStatus와 매핑 어색
- `description: "Capacity 초과 (105%)"` 같은 텍스트 파싱은 위험
- UI 카드명은 "Stock Watchlist"로 유지하되, **API 호출은 `/dashboard/capacity` 단일 endpoint**로 통합

→ backend `/dashboard/watchlist` 코드 + 데이터 소스 제거 가능.

---

## 3. 정리 — 백엔드 회신 결과 (2026-05-07)

✅ **17개 수용 + 구현 완료** (Swagger 배포: https://k14s302.p.ssafy.io/api/v1/docs)
❌ **2개 거부 — 양측 합의** (frontend 처리로 갈림)

### 🟢 수용 + 구현 완료 (Phase 7 실 API 전환 시 그대로 사용)

- §1.2 비율 통일 (0~1)
- §1.3 snake_case 유지
- §1.4 capacity → standard_qty
- §1.5 언어 정책 (A안: 영어 컬럼 + Accept-Language)
- §1.6 `/scope/zones` 신규 endpoint
- §1.7 ID + 이름 denormalize
- §2.1.1 sparkline 제거 / §2.1.2 prev_period
- §2.2.1 validity status enum / §2.2.2 base_days / §2.2.3 delta_count
- §2.3.1 ~ §2.3.4 `/dashboard/capacity` 재설계 (응답 확장 + standard_coverage (b)안)
- §2.4.1 top-items 단일 응답 / §2.4.2 display_name
- §2.5.1 slot_id 제거 / §2.5.2 batch_qty / §2.5.4 expired status
- §2.6 `/dashboard/watchlist` 폐기

### ❌ 거부 — Frontend 처리로 합의

| # | 백엔드 거부 사유 | 합의 결과 |
|---|---|---|
| §1.1 envelope meta | `last_full_scan_at`은 표시 가치 X, `updated_at`은 호출 시각이라 frontend 자체 기록이 정확 | Frontend가 `Date.now()`로 자체 기록. Phase 6 socket push timestamp 별도 결정 |
| §2.3.5 is_stock_low | 6단계 stock_status로 충분 세분화. boolean 혼용 시 혼란 | Frontend 컴포넌트에서 `current_qty <= 2` 조건으로 자체 derive (metric_definitions §11) |

### 미결 사항

없음. 모든 항목 처리 완료.

---

## 4. 변경 이력

| 일자 | 변경 내용 | 작성자 |
|---|---|---|
| 2026-05-07 | 초안 작성 — Dashboard 01 7개 endpoint 검토 결과 정리 | Frontend (BK) |
| 2026-05-07 | 백엔드 회신 반영 — 17 수용 / 2 거부 (envelope meta + is_stock_low 양측 합의 폐기) | Frontend (BK) |

---

## 5. 회신 / 합의 결과 (Backend 회신 완료)

| # | 항목 | 백엔드 회신 | 합의 결과 |
|---|---|---|---|
| §1.1 | envelope meta | ❌ 거부 (운영자 UI 표시 가치 X / 호출 시각은 frontend 자체) | Frontend `Date.now()` 자체 기록 |
| §1.2 | 비율 통일 | ✅ 수용 | 모든 비율 필드 0~1 통일 (구현 완료) |
| §1.3 | snake_case | ✅ 수용 | 기존 유지, frontend가 camelCase 변환 |
| §1.4 | capacity → standard_qty | ✅ 수용 | 명명 변경 완료 |
| §1.5 | 언어 정책 | ✅ A안 수용 | DB `sku_name_en` 컬럼 + Accept-Language 헤더 분기 |
| §1.6 | `/scope/zones` | ✅ 수용 | 신규 endpoint 배포. `section_count`는 Post-MVP |
| §1.7 | denormalize | ✅ 수용 | section_id + section_name + zone_id + zone_name 함께 반환 |
| §2.1.1 | sparkline 제거 | ✅ 수용 | 응답에서 제거 |
| §2.1.2 | prev_period | ✅ 수용 | compare_to에 prev_period 옵션 추가 |
| §2.2.2 | base_days | ✅ 수용 | 응답에 포함 |
| §2.2.3 | delta_count | ✅ 수용 | new_since_yesterday → delta_count, compare_to 기준 계산 |
| §2.3 | /dashboard/capacity 재설계 | ✅ 수용 | scope_summary + alert_summary + top_attention_list 구조 |
| §2.3.4 | standard_coverage 계산식 | ✅ (b)안 채택 | `sum(min(current, standard)) / sum(standard)`, 상한 1.0 |
| §2.3.5 | is_stock_low | ❌ 거부 (6단계로 충분) | Frontend가 `current_qty <= 2` 자체 derive |
| §2.4.1 | top-items 단일 응답 | ✅ 수용 | type 파라미터 제거, `{ inbound, outbound }` 단일 응답 |
| §2.4.2 | display_name | ✅ 수용 | sku_name → display_name 명명 변경 |
| §2.5.1 | slot_id 제거 + section | ✅ 수용 | slot_id 제거, section_id/section_name/zone_name 추가 |
| §2.5.2 | batch_qty | ✅ 수용 | qty → batch_qty 명명 변경 |
| §2.5.4 | expired status | ✅ 수용 | `days_remaining > 0`일 때 status enum, 만료 시 status='expired' |
| §2.6 | /dashboard/watchlist 폐기 | ✅ 수용 | endpoint 제거 (404) |
