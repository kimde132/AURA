# 02 Inventory SKU — Backend API 요청서

> **작성**: Frontend (BK)
> **요청일**: 2026-05-09
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **대상 페이지**: 02-1 SKU List / 02-2 SKU Detail / 02-3 Refill Request Modal
> **참고 문서**:
> - [page_data_requirements.md §5](../page_data_requirements.md) (필요 데이터 카탈로그)
> - [page_layout_outline.md §7](../page_layout_outline.md) (UI 블록 정의)
> - [metric_definitions.md §5](../metric_definitions.md) (6단계 stockStatus)
> - [backend_dashboard_agreements.md](backend_dashboard_agreements.md) (선례 패턴)

본 문서는 02 Inventory SKU 페이지 작업 진입을 위해 backend에 요청하는 API 보강 사항을 정리합니다. 합의된 내용은 본 문서 §5에 결과로 갱신해서 단일 진실 소스로 사용 예정 (Dashboard 합의서 패턴 동일).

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
| 부족량 | `standard_qty - current_qty` (vs 목표) | `max(0, safety_stock - current)` (vs 안전선) | **두 의미 분리** (§3.2.1 참고) |

> **한 가지 사실**: [inventory_service.py:264](../../../backend/app/services/inventory_service.py#L264) 주석에 명시 — *"DB 컬럼은 capacity_settings.standard_qty이며, /inventory/stock 응답은 하위호환을 위해 'capacity' 키로 노출"*. 즉 backend가 의도적으로 alias를 유지 중. Dashboard 합의 시점에 reconcile 필요.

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

§1.2의 명명 불일치를 해소하기 위해 다음 필드 명을 Dashboard 합의 기준으로 변경 + 누락 필드 추가 요청:

**변경 (rename)**:
- `sku_name` → **`display_name`**
- `capacity` → **`standard_qty`** (DB 컬럼명 그대로 노출, alias 제거)

**추가**:
- `stock_status` (enum, 6단계) — Dashboard와 동일 (`metric_definitions.md §5`)
- `capacity_rate` (float 0~1) — `current_qty / standard_qty`
- `section_id`, `section_name` — slot이 속한 Section 정보 denormalize
- `zone_name` — Zone 이름 denormalize
- `target_shortage_qty` 또는 명명 정리 (3.2.1 참고)

**유지**:
- `total_count`, `current_qty`, `safety_stock`, `monthly_consumption`, `fefo_status`, `last_updated_at`

**선택 (제거 가능)**:
- `capacity_status` (signed int) — 정보 가치 낮음. `stock_status` enum + `capacity_rate`로 대체 가능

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

#### 3.2.1 `shortage_qty` 의미 분리 — 이슈 및 결정 필요

현재 backend의 `shortage_qty = max(0, safety_stock - current)` 공식은 **안전 재고 미달**을 표현합니다. Dashboard Watchlist는 **목표(standard) 미달**을 표현 (`standard_qty - current_qty`).

두 개념은 운영상 다른 의미입니다:

| 개념 | 공식 | 의미 |
|---|---|---|
| **목표 부족** | `standard_qty - current_qty` | 정상 운영 수준 회복 위해 필요한 양. Watchlist `X short` 문구. |
| **안전 미달** | `max(0, safety_stock - current)` | 안전선 미달 — 즉시 경보 대상. |

**제안**: 응답에 두 필드 모두 노출 + 명명 정리:
- `target_shortage_qty` (vs standard) — Dashboard Watchlist와 일치
- `safety_shortage_qty` (vs safety_stock) — 안전 재고 별도 경보

기존 `shortage_qty` 키는 ambiguous하므로 **두 키로 분리**가 명확합니다. backend 결정 따름.

> 만약 backend가 한 키만 노출 가능하다면, Dashboard 합의(`standard_qty - current_qty`)와 통일하는 게 일관성 우선이고, 안전 재고 미달은 frontend에서 `safety_stock - current_qty`로 derive 가능.

### 3.3 단건 SKU 상세 조회 — `GET /inventory/stock/{sku_id}` 신설

02-2 SKU Detail용. 두 가지 옵션 중 선택:

**(옵션 A — 권장)**: 별도 path
```
GET /inventory/stock/{sku_id}
```

**(옵션 B)**: 기존 list endpoint에 단건 필터 허용
```
GET /inventory/stock?sku_id=sku-001
```

옵션 A가 RESTful 관습에 맞고 응답 schema도 list와 분리할 수 있어서 권장.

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

### 3.5 `GET /refill-requests` — 운영자 큐 조회 (후순위)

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

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 search/status/sort query 파라미터 추가 | — | ⏳ |
| 3.2 명명 통일 (`sku_name`→`display_name`, `capacity`→`standard_qty`) | — | ⏳ |
| 3.2 응답 추가 필드 (`stock_status`, `capacity_rate`, `zone_name`, `section_id/name`) | — | ⏳ |
| 3.2.1 `shortage_qty` 의미 분리 (`target_*` / `safety_*`) | — | ⏳ |
| 3.3 단건 SKU 상세 endpoint | — | ⏳ |
| 3.4 POST /refill-requests | — | ⏳ |
| 3.5 GET /refill-requests | — | ⏳ |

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
