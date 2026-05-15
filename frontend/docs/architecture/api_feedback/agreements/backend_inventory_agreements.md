# Inventory 도메인 — Backend API Agreements

> **작성**: Frontend (BK)
> **최초 요청일**: 2026-05-09
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 02 SKU (List / Detail / Refill Modal) + 03 Zone (Overview / Detail / Section Detail) — Inventory 도메인 묶음
> **참고 문서**:
> - [page_data_requirements.md §5~6](../page_data_requirements.md) (필요 데이터 카탈로그)
> - [page_layout_outline.md §7~8](../page_layout_outline.md) (UI 블록 정의)
> - [metric_definitions.md §5](../metric_definitions.md) (6단계 stockStatus)
> - [backend_dashboard_agreements.md](backend_dashboard_agreements.md) (선례 패턴)
> - [99_api_design_decisions.md](../../../docs/99_api_design_decisions.md) (Backend ADR — 정합 기준)

본 문서는 Inventory 도메인 페이지 작업 진입을 위해 backend에 요청하는 API 보강 사항을 정리합니다. 합의된 내용은 §5에 결과로 갱신 → 단일 진실 소스로 사용 (Dashboard 합의서 패턴 동일).

**구조**: §1~§2는 도메인 공통, §3은 페이지군별 요청.
- §3 (현재 작성됨): 02 SKU 페이지군
- §4 (예정): 03 Zone 페이지군 — 작업 진입 시점에 추가

---

## 1. 현재 보유 endpoint (확인 완료, 2026-05-09)

[backend/app/api/v1/inventory.py](../../../backend/app/api/v1/inventory.py) 기준:

| Endpoint | Method | 현재 query | 용도 |
|---|---|---|---|
| `/inventory/stock` | GET | `zone_id`, `section_id`, `page`, `limit` | 02-1 SKU List 메인 |
| `/inventory/batches` | GET | `zone_id`, `section_id`, `slot_id`, `sku_id` | 02-2 SKU Detail의 Lot/Batch 영역 |
| `/inventory/events` | GET | `sku_id`, `zone_id`, `event_type`, `start_date`, `end_date`, `page`, `limit` | 02-2 SKU Detail의 Recent Stock Events |
| `/inventory/manual` | POST | body | 수동 조정 (관리자 직접 수정) |
| `/inventory/inbound` | POST | body | F-014 입고 등록 |

### 1.1 `/inventory/stock` 현재 응답 shape (Swagger 확인 + [inventory_service.py:54-67](../../../backend/app/services/inventory_service.py#L54) 분석)

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "sku_id": "sku-001",
        "sku_name": "Aspirin 500mg",
        "slot_id": "slot-A1-001",
        "zone_id": "zone-A",
        "current_qty": 13,
        "monthly_consumption": 5,
        "capacity": 20,
        "capacity_status": -7,
        "safety_stock": 5,
        "shortage_qty": 0,
        "fefo_status": "compliant",
        "last_updated_at": "2026-05-08T14:23:00Z"
      }
    ],
    "total_count": 0
  },
  "message": null
}
```

### 1.2 ⚠️ Dashboard 합의 명명과의 불일치

Dashboard `top_attention_list` 합의 명명 vs `/inventory/stock` 현재 명명을 비교하면 **두 endpoint가 같은 데이터를 다르게 부르고 있는 상태**입니다.

| 의미 | Dashboard 합의 ([backend_dashboard_agreements §1](backend_dashboard_agreements.md)) | `/inventory/stock` 현재 | 결정 필요 |
|---|---|---|---|
| SKU 표시 이름 | `display_name` | `sku_name` | 통일: **`display_name`** |
| 기준 수량 | `standard_qty` | `capacity` (legacy alias) | 통일: **`standard_qty`** |
| 6단계 stockStatus | `stock_status` (enum) | 없음 — `capacity_status` (signed int) | **`stock_status` 추가** |
| 충족도 비율 | `capacity_rate` (0~1) | 없음 | 추가 (또는 frontend derive) |
| Section 정보 | `section_id`, `section_name` | `slot_id`만 (section 미노출) | denormalize 필요 |
| Zone 이름 | `zone_name` | `zone_id`만 (이름 미노출) | denormalize 필요 |
| 부족량 (`shortage_qty`) | — | `MAX(0, safety_stock - current)` 공식 유지 | **본 단계 변경 X** (§3.2.1, post-MVP 이연) |

> **한 가지 사실**: [inventory_service.py:264](../../../backend/app/services/inventory_service.py#L264) 주석에 명시 — *"DB 컬럼은 capacity_settings.standard_qty이며, /inventory/stock 응답은 하위호환을 위해 'capacity' 키로 노출"*. 즉 backend가 의도적으로 alias를 유지 중. Dashboard 합의 시점에 reconcile 필요.

### 1.3 관련 정책 출처 (대조용)

본 요청서의 항목들은 대부분 **99_api_design_decisions / 기능명세서에 이미 정리된 정책**과의 정합을 inventory endpoint에 적용하는 작업입니다. 각 항목별 출처는 아래 표 참고.

| 갭 | 출처 정책 | 정책 요지 |
|---|---|---|
| `sku_name` → `display_name` rename | [`99_api_design_decisions.md §3`](../../../../../docs/99_api_design_decisions.md) | 다국어를 `Accept-Language` 헤더로 분기, API 응답은 `display_name` 단일 필드. 본문 예시에 `GET /api/v1/inventory/stock` 명시 |
| `slot_id` 단독 → `section_id/name + zone_name` denormalize | [`99_api_design_decisions.md §4`](../../../../../docs/99_api_design_decisions.md) | 화면 최소 공간 단위 = section. slot_id 화면 노출 금지 |
| `stock_status` enum 미포함 | [`99_api_design_decisions.md §5`](../../../../../docs/99_api_design_decisions.md) | 재고 상태는 `capacity_rate` 기반 6단계로 통일 |
| 응답 통합 (관련 데이터 단일 endpoint) | [`99_api_design_decisions.md §7`](../../../../../docs/99_api_design_decisions.md) | 같은 데이터 도메인은 단일 호출로 (Dashboard `/dashboard/capacity` 패턴 참고) |
| `stock_status` 라벨은 코드값 | [`99_api_design_decisions.md §9`](../../../../../docs/99_api_design_decisions.md) | backend는 enum 코드 (`warning`), 다국어 라벨은 frontend i18n 책임 |

> 위 정책들은 99_api / 기능명세서에 이미 정리된 결정으로, 본 요청서는 inventory endpoint에 같은 기준으로 정합화하는 작업입니다.

---

## 2. 글로벌 합의 (Dashboard 선례와 동일)

| 항목 | 정책 |
|---|---|
| envelope | `{ success, data, message }` (Dashboard와 동일) |
| 응답 case | snake_case 유지, frontend에서 `core/normalize.js` 통해 camel 변환 |
| 비율 단위 | 0~1 (예: `capacity_rate`, `change_rate`) |
| stockStatus enum | 6단계 (`out_of_stock` / `critical` / `warning` / `watch` / `normal` / `overstock`), `metric_definitions.md` §5 |
| 시각 필드 | ISO 8601, frontend가 `Date.now()` M1 패턴으로 별도 기록 |

---

## 3. 요청 항목

### 3.1 `GET /inventory/stock` — 추가 query 파라미터

SKU List는 검색 / 필터 / 정렬이 핵심 UX입니다. 다음 파라미터 추가 요청:

| 파라미터 | 타입 | 의미 | 예시 |
|---|---|---|---|
| `search` | string | SKU ID 또는 `display_name` 부분 일치 (case-insensitive) | `aspirin`, `sku-001` |
| `status` | enum (또는 csv) | `stockStatus` 필터 — 단일 또는 복수 (`?status=critical,warning`) | `critical` |
| `sort_by` | enum | `capacity_rate` (default) / `current_qty` / `display_name` | `display_name` |
| `order` | enum | `asc` (default) / `desc` | `desc` |

**기본 정렬**: `capacity_rate asc` — 위험도 높은 SKU 상단 노출 ([page_layout_outline.md §7.1](../page_layout_outline.md)). 운영자 부담 분산을 위해 95% 이상 watch 항목은 자연스럽게 뒤로 밀림.

**복수 status 처리**: 가능하면 csv 받아서 `WHERE stock_status IN (...)`. 단일만 가능하면 frontend가 화면 측 추가 필터로 처리 가능 (단 페이지네이션 정확도 ↓).

### 3.2 `GET /inventory/stock` — 응답 schema 보강 + Dashboard 명명 통일

§1.2의 명명 정합을 위해 다음 필드명 변경 + 추가 필드 요청 (각 항목 출처 명시).

**변경 (rename)**:

| 현재 | 변경 후 | 근거 |
|---|---|---|
| `sku_name` | **`display_name`** | [`99_api §3`](../../../docs/99_api_design_decisions.md) — Accept-Language 분기 i18n. `inventory/stock` 본문 예시에 명시. `core/http.js`가 헤더 자동 송신 |
| `capacity` (응답 키) | **`standard_qty`** | DB 컬럼명(`capacity_settings.standard_qty`)과 일치. [`inventory_service.py:264`](../../../backend/app/services/inventory_service.py#L264) 주석의 "legacy alias" 해제. Dashboard 합의 명명과 통일 |

**추가**:

| 필드 | 타입 | 근거 |
|---|---|---|
| `stock_status` | enum (6단계) | [`99_api §5`](../../../docs/99_api_design_decisions.md) — `capacity_rate` 기반 6단계 분류. Dashboard `top_attention_list`에는 이미 박혀서 옴 |
| `capacity_rate` | float (0~1+) | `99_api §5` — `current_qty / standard_qty`. backend가 `stock_status` 분류에 사용하는 값 그대로 노출 |
| `section_id`, `section_name` | string | [`99_api §4`](../../../docs/99_api_design_decisions.md) — 화면 최소 공간 단위 = section. slot이 속한 section 정보 denormalize |
| `zone_name` | string | `99_api §4` — id 단독이 아니라 이름 denormalize. Dashboard 합의 §1 동일 |

**유지**:
- `total_count`, `current_qty`, `safety_stock`, `monthly_consumption`, `fefo_status`, `last_updated_at`
- `monthly_consumption` / `fefo_status`는 inventory 고유 필드 — Dashboard에 없는 의미 있는 정보 그대로 유지 OK

**선택 (제거 가능)**:
- `capacity_status` (signed int = `current - capacity`) — 정보 가치 낮음. `stock_status` enum + `capacity_rate`로 대체 가능. 다만 기능명세서 F-009 "Capacity 현황" 컬럼 정의이므로 backend가 유지 결정 시 의견 수용 가능.

목표 응답 형태:

```json
{
  "success": true,
  "data": {
    "total_count": 45,
    "page": 1,
    "limit": 20,
    "items": [
      {
        "sku_id": "sku-001",
        "display_name": "Aspirin 500mg",
        "slot_id": "slot-A1-001",
        "zone_id": "zone-A",
        "zone_name": "Zone A",
        "section_id": "sec-A1",
        "section_name": "Section A1",
        "current_qty": 13,
        "standard_qty": 20,
        "safety_stock": 5,
        "stock_status": "warning",
        "capacity_rate": 0.65,
        "target_shortage_qty": 7,
        "safety_shortage_qty": 0,
        "monthly_consumption": 5,
        "fefo_status": "compliant",
        "last_updated_at": "2026-05-08T14:23:00Z"
      }
    ]
  },
  "message": null
}
```

핵심 필드별 용도:

| 필드 | UI 위치 |
|---|---|
| `total_count` | 페이지네이션 텍스트 `Showing 1 to 10 of {total_count} results` |
| `current_qty` / `standard_qty` | row의 Qty 컬럼 |
| `stock_status` | row의 Status 뱃지 (6단계 색) |
| `capacity_rate` | 정렬 키 (default sort) + 잠재적 mini progress bar |
| `target_shortage_qty` | row 부족량 문구 (`7 short`) — Dashboard Watchlist와 동일 의미 |
| `safety_shortage_qty` | 안전 재고 미달 별도 경보 (선택 표시) |
| `monthly_consumption` | (List 미표시) 02-2 SKU Detail의 보조 정보 |
| `fefo_status` | (List 미표시) 02-2 SKU Detail에서 FEFO 위반 여부 표시 |
| `zone_name` + `section_name` | row의 Location 컬럼 (`Zone A / Section A1`) |
| `last_updated_at` | (List 미표시, Detail에서 사용) |

#### 3.2.1 `shortage_qty` 처리 — 본 요청서 범위 외 (Post-MVP / Alert Settings 시점에 정리)

현재 backend의 `shortage_qty = MAX(0, safety_stock - current_qty)` 공식은 [기능명세서 F-009 / F-013](../../../../../docs/03_기능_명세.md)을 충실히 따른 결과입니다. Dashboard 합의에서 `standard_qty - current_qty` 의미가 도입되며 layer가 갈라졌지만 — **본 SKU List 단계에서는 화면에 부족량 수치 표기 안 함**.

**결정**:
- `shortage_qty` 응답 필드는 backend 현 상태(`MAX(0, safety_stock - current_qty)`) **그대로 유지** — 이름 변경 / 신규 키 요청 X
- frontend는 받아도 화면 미표시 (post-MVP에 이름·layer 분리 재검토)
- `safety_stock` raw 값도 별도 요청 X — 06 Alert Settings 페이지 작업 시점에 `/alert-settings` endpoint와 함께 정리

> 즉 §1.1 현재 응답을 그대로 두고, 명명 분리 / 의미 layer 정리는 06 Alert Settings 작업 진입 시점으로 이연.

### 3.3 단건 SKU 상세 조회 — `GET /inventory/stock/{sku_id}` 신설

#### 왜 신설이 필요한가

**현재 상태**: `GET /inventory/stock`에 `sku_id` 필터 없음 ([inventory.py:24-38](../../../../../backend/app/api/v1/inventory.py#L24)). 단건 조회 경로가 없음.

**Frontend 사용처**:
- 02-2 SKU Detail 페이지 진입 시 헤더 + 현재 상태 영역
- Dashboard Top 5 row → SKU Detail 이동 시 바로 해당 SKU 단건 조회
- 검색 결과에서 단일 SKU 클릭 시 상세 진입

**대안 비교**:

| 방식 | 단점 |
|---|---|
| 전체 목록 받아 client-side filter | 페이지네이션 너머의 SKU 못 찾음. 비효율 (N개 받아 1개 사용) |
| `GET /inventory/stock?sku_id=...` 필터 옵션 | 응답 schema가 list 또는 single object로 ambiguous |
| ✅ **`GET /inventory/stock/{sku_id}`** 별도 path | RESTful 관습 일치, 응답 schema 단건 object로 명확, 추가 필드(category 등) 분리 깔끔 |

기존 `get_stock`의 단건 조회 path 분리. 기존 endpoint는 수정 없이 **추가만**.

응답 schema (3.2의 row 필드 + 다음 추가):

```json
{
  "success": true,
  "data": {
    "sku_id": "sku-001",
    "display_name": "Aspirin 500mg",
    "category": "해열진통제",
    "supplier": null,
    "uom": "정",
    "current_qty": 13,
    "standard_qty": 20,
    "shortage_qty": 7,
    "stock_status": "warning",
    "action_label": "needs_review",
    "capacity_rate": 0.65,
    "warehouse_id": "wh-001",
    "zone_id": "zone-A",
    "zone_name": "Zone A",
    "section_id": "sec-A1",
    "section_name": "sec-A1",
    "location_label": "Zone A / sec-A1",
    "last_updated_at": "2026-05-08T14:23:00Z"
  },
  "message": null
}
```

추가 필드 용도:
- `category` / `supplier` / `uom` — SKU Information 섹션
- `warehouse_id` — scope 컨텍스트 표시 + Zone Detail 진입 시 파라미터
- `location_label` — frontend 산출 가능하지만 backend 제공이 일관성 좋음

> Stock Trend chart (`qtySeries[]`)와 Validity Summary는 별도 endpoint(`/inventory/events`, `/validity/items?sku_id=`)로 합성 예정. 본 endpoint는 SKU 메타 + 현재 상태만 책임.

### 3.4 `POST /refill-requests` 신설 — 보충 요청 큐

02-3 Refill Request Modal용. 현장 관리자 → 운영 관리자 검토 큐로 전송.

**요청**:
```json
{
  "sku_ids": ["sku-001", "sku-002"],
  "requested_qty": 50,
  "reason": "낮은 재고 보충 필요",
  "requested_by": "user-003"
}
```

> `sku_ids`는 array — Refill Modal이 SKU List에서 다중 선택을 허용. `overstock` 상태 SKU는 frontend에서 선택 차단(checkbox disabled)하지만, backend도 422 검증 권장.

**응답**:
```json
{
  "success": true,
  "data": {
    "request_id": "req-001",
    "status": "pending",
    "created_at": "2026-05-09T10:30:00Z"
  },
  "message": null
}
```

### 3.5 `GET /inventory/stock/{sku_id}/trend` 신설 — Stock Trend chart용

02-2 SKU Detail의 Stock Trend chart에 일자별 잔량 시계열 plot. 주간 단위(7일)로 line chart 그림.

**제안 응답 schema**:
```json
{
  "success": true,
  "data": {
    "sku_id": "sku-001",
    "period": "7d",
    "items": [
      { "date": "2026-05-03", "qty": 25, "inbound_qty": 5, "outbound_qty": 3 },
      { "date": "2026-05-04", "qty": 27, "inbound_qty": 0, "outbound_qty": 2 },
      ...
      { "date": "2026-05-09", "qty": 13, "inbound_qty": 0, "outbound_qty": 1 }
    ]
  }
}
```

**Query**: `period=7d` (또는 `30d` / `custom` + start/end), `granularity=day`

**왜 별도 endpoint?** 대안 비교:

| 방식 | 단점 |
|---|---|
| events 기반 frontend 집계 | events만으론 7일 전 시작 잔량 역산 불가. 별도 호출 필요해서 결국 호출 수 ↑ |
| events에 `group_by=day` 추가 | frontend가 delta 누적해서 잔량 계산 → **누적 오차 / 부동소수 / 누락 이벤트 시 버그 가능성 ↑** |
| ✅ **`/stock/{sku_id}/trend`** 별도 endpoint | backend가 한 번 사전 집계, frontend는 raw data → chart 직접 plot. 누적 계산 책임 backend 단일 |

> 시작 잔량 / 일자 갭 / 부동소수 등 변수가 늘어나는 영역이라 **누적 산출은 backend 단일 책임으로 두는 편이 정합성 측면에서 안정적**입니다.

### 3.6 `GET /refill-requests` — 운영자 큐 조회 (후순위)

운영 관리자가 받은 요청을 처리하는 화면용. **02-3 Modal 제출만 우선이고, 큐 조회는 Phase 4 후반 또는 07 Operational Stats에서 다룸**. 본 요청서에서는 명세만 정리:

| Query | 비고 |
|---|---|
| `status` | `pending` / `in_review` / `approved` / `rejected` (csv 가능) |
| `page` / `limit` | 페이지네이션 |
| `requested_by` | 특정 사용자 요청만 (선택) |

응답: `{ total_count, page, limit, items[] }`. Item 필드: `request_id`, `sku_id`, `display_name`, `requested_qty`, `reason`, `status`, `requested_by`, `requested_at`, `handled_by`, `handled_at`.

---

## 4. Frontend 자체 처리 항목 (backend 변경 X)

| 항목 | 처리 방법 |
|---|---|
| `receivedAt` | `core/http.js`가 `Date.now()` 박음 (M1 패턴) |
| `location_label` | `zone_name + ' / ' + section_name` 산출 (3.3에서 backend 제공이면 그대로 사용) |
| `shortage_qty` | `standard_qty - current_qty` 산출 (backend 제공이면 그대로) |
| stockStatus 색상 매핑 | CSS 클래스 (`bg-status-{key}`) |
| `overstock` SKU 선택 차단 | checkbox `disabled` + Request Refill 버튼 비활성화 |

---

## 5. 합의 결과 (backend 회신 후 갱신 예정)

> **이 섹션은 backend dev이 회신하시면 frontend가 갱신합니다.** Dashboard 합의서 §1 "합의 결과 (요청 → 결과)" 패턴.

### 5.1 02 SKU 페이지군 합의 결과

> **갱신 2026-05-15 (audit)**: Phase 5 진입 시 backend 코드 cross-check 결과, 모든 ⏳ 항목이 실제로 구현되어 있음을 확인. ⏳ → ✅ 정합 정정.

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 search/status/sort query 파라미터 추가 | — | ✅ `backend/app/api/v1/inventory.py:37-40` (search, status, sort_by, order, page, limit 모두 구현) |
| 3.2 명명 통일 (`sku_name`→`display_name`, `capacity`→`standard_qty`) | — | ✅ `backend/app/models/inventory.py:116, 123` (StockItem) |
| 3.2 응답 추가 필드 (`stock_status`, `capacity_rate`, `zone_name`, `section_id/name`) | — | ✅ `backend/app/models/inventory.py:117-126` (StockItem 모든 필드 포함) |
| 3.2.1 `shortage_qty` 처리 — 본 단계엔 변경 없음. Post-MVP / Alert Settings 작업 시점에 재검토 | — | (이연) — backend StockItem에는 `shortage_qty` 필드 추가됨 (`models/inventory.py:128`) |
| 3.3 단건 SKU 상세 endpoint (`GET /inventory/stock/{sku_id}` 신설) | — | ✅ `backend/app/api/v1/inventory.py:73`, `models/inventory.py:140` (StockDetail) |
| 3.4 POST /refill-requests 신설 | — | ✅ `backend/app/api/v1/inventory.py:161`, `models/inventory.py:242` (RefillRequestCreateRequest) |
| 3.5 `GET /inventory/stock/{sku_id}/trend` 신설 (SKU Detail Stock Trend chart) | — | ✅ `backend/app/api/v1/inventory.py:56` (period=7d\|30d query 정확히 구현) — **Phase 5.4 진입 가능** |
| 3.6 GET /refill-requests (후순위) | — | ✅ `backend/app/api/v1/inventory.py:182`, `models/inventory.py:269` (RefillRequestListResponse) |

### 5.2 03 Zone 페이지군 합의 결과

> 03 Zone 작업 진입 시점에 §4 Zone 요청 작성 후 본 §5.2에 항목 누적.

---

## 6. 미결 정책 (Frontend 측 결정 사항)

본 요청서 진입 전에 frontend 쪽에서 결정해야 할 항목 (`pending_design_decisions.md` 참고):

- **§2.5** 정렬 옵션 — `capacity_rate asc`만 default? 다른 sort_by 도입 여부
- **§2.7** `overstock` SKU checkbox 비활성 정책 — 화면 처리만 vs backend도 422 검증
- **§2.18** F-014 입고 등록 — `slot_id` 직접 입력 vs Zone/Section 드롭다운만

이 항목들은 backend 작업 시작 전에는 결정 불필요 — frontend 컴포넌트 작업 시점에 확정.

---

## 7. 일정 / 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | 3.1 query 파라미터 + 3.2 응답 schema 확정 | SKU List 작업 차단 |
| 🟡 1차 합의 | 3.3 단건 SKU 상세 | SKU Detail 작업 차단 |
| 🟢 후순위 | 3.4 / 3.5 refill-requests | 02-3 Modal 작업 시점 (Phase 4 후반) |

🔴 항목만 합의되어도 frontend는 SKU List mock + api + store + 컴포넌트 골격을 평행하게 시작 가능합니다. 🟡은 SKU Detail 진입 시점, 🟢은 Modal 시점.

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-09 | 초안 작성 — Dashboard 합의서 선례 따라 1~3 항목 정리 | Frontend (BK) |
| 2026-05-11 | §5.1 합의 결과 갱신 — §3.1/§3.2/§3.3 ✅ 확정 (ADR-018), §3.4/§3.5/§3.6 🟢 후순위 (Phase 4 후반), §3.2.1 shortage_qty (이연) | Backend |
