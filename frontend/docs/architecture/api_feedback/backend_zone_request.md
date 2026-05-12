# Zone 도메인 — Backend API 요청서

> **작성**: Frontend (BK)
> **요청일**: 2026-05-11
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 03-1 Zone Overview / 03-2 Zone Detail / 03-3 Section Detail
> **참고 문서**:
> - [page_data_requirements.md §6~8](../../page_data_requirements.md) (Zone / Section 데이터)
> - [page_layout_outline.md §8](../../page_layout_outline.md) (UI 블록)
> - [backend_dashboard_agreements.md §2](../backend_dashboard_agreements.md) (`/scope/zones` 응답 합의)
> - [99_api_design_decisions.md §4](../../../../docs/99_api_design_decisions.md) (section_id 화면 단위 정책)

본 요청서는 03 Zone 도메인 페이지 작업 진입을 위한 backend API 정합 항목 정리. 합의된 내용은 §5에 결과 갱신.

각 요청 항목은 **왜 필요한가 / 현재 갭 / 대안 비교 / 장단점** 구조로 정리.

---

## 1. 현재 보유 endpoint

| Endpoint | 용도 |
|---|---|
| `GET /scope/zones` | Zone 목록 + worst stock_status + below_baseline_count + section_count (현재 0, Dashboard agreements §2 명시) |
| `GET /inventory/stock?zone_id=&section_id=` | Zone/Section 필터된 SKU 목록 |
| `GET /inventory/batches?zone_id=&section_id=&sku_id=` | Lot/Batch 조회 |
| `GET /inventory/events?sku_id=&zone_id=&event_type=&date=` | 이벤트 이력 |
| `GET /alerts?sku_id=` (alerts_request §3.1 신규 + `section_id`/`zone_id`) | 관련 알림 |

### 1.1 DB 좌표 컬럼 (참고)

[`infra/mysql/init/01_ddl.sql:65~85`](../../../../infra/mysql/init/01_ddl.sql#L65) 확인:

```sql
slots (
  position_x INT, position_y INT,                  -- 화면 시각화용 좌표
  start_x_mm INT, start_y_mm INT, start_z_mm INT,  -- 제어부(플로터/카메라) mm 좌표
  z_axis_baseline_mm INT
)

sections (
  -- 좌표 컬럼 없음
)
```

→ **slot 단위 좌표는 DB에 이미 있음** (제어부 통신용). Section 단위 좌표는 별도 정의 필요. §3.5 참고.

---

## 2. 글로벌 합의 (Dashboard / Inventory / Alerts 선례)

- envelope: `{ success, data, message }`
- snake_case + frontend toCamel 변환
- denormalize (`zone_name`, `section_name`) 99_api §4
- stock_status 6단계 enum (backend 분류)
- Accept-Language i18n (display_name 패턴)

---

## 3. 요청 항목

### 3.1 `/scope/zones` 응답 보강 — 🔴

#### 왜 필요한가

03-1 Zone Overview 화면은 Zone 카드 그리드로 구성되며, 각 카드에 운영자가 위험 분포를 한눈에 보도록 다음 카운트가 필요합니다:

- `sectionCount`: 그 zone 안 총 section 수
- `belowStandardSkuCount`: 그 zone 안 standard 미달 SKU 수
- `lowStockSectionCount`: 그 zone 안 critical / warning 상태 section 수

#### 현재 갭

`/scope/zones` 응답 ([Dashboard agreements §2](../backend_dashboard_agreements.md)):
```json
{
  "zone_id": "zone-A",
  "zone_name": "Zone A",
  "status": "warning",                  // worst stock_status
  "below_baseline_count": 2,            // ← `belowStandardSkuCount`와 명명 정합 필요
  "section_count": 0                    // ← 현재 0 고정 (Post-MVP 명시), 실제 값으로
}
```

- `section_count` 0 → 실제 값
- `low_stock_section_count` 신규 필드
- `below_baseline_count` → `below_standard_sku_count` 명명 정합 (선택, 99_api §3 명명 통일과 일관성)

#### 대안 비교

| 대안 | 장점 | 단점 |
|---|---|---|
| ❌ frontend가 zone마다 `/inventory/stock?zone_id=`로 개별 호출 + client 카운트 | backend 변경 X | zone 수만큼 호출 (N+1) / 페이지네이션 넘어선 SKU 누락 위험 |
| ✅ `/scope/zones` 응답에 카운트 박기 | 1회 호출 / backend 집계 단일 책임 / RESTful | zone별 3개 집계 쿼리 (한 번 작성 시 자동 적용) |

#### 제안 schema

```json
{
  "zones": [{
    "zone_id": "zone-A",
    "zone_name": "Zone A",
    "status": "warning",
    "section_count": 4,                    // 기존 0 → 실제
    "below_standard_sku_count": 2,         // rename
    "low_stock_section_count": 1           // 신규
  }]
}
```

---

### 3.2 `GET /inventory/zones/{zone_id}/sections` 신설 — 🔴

#### 왜 필요한가

03-2 Zone Detail 화면은 Section 카드 그리드를 보여줍니다. 각 카드에:
- `section_id`, `section_name`
- 대표 SKU (`main_sku_id`, `main_sku_name`) — 그 Section을 대표하는 SKU
- 현재 수량 / 기준 수량 / 상태
- skuCount (Section 안 SKU 종류 수)

#### 현재 갭

backend는 **SKU 단위** 응답만 있음 (`/inventory/stock`). Section 단위 집계 endpoint 없음.

#### 대안 비교

| 대안 | 장점 | 단점 |
|---|---|---|
| ❌ frontend가 `/inventory/stock?zone_id=` 받아서 Section별 client group by + mainSku 선정 | backend 신설 X | 페이지마다 mainSku 선정 기준 다를 위험 / 페이지네이션 넘어선 SKU 누락 / 일관성 ↓ |
| ✅ backend 신설 endpoint | Section 집계 단일 책임 / mainSku 선정 기준 backend 결정 일관 | 신규 endpoint (route + service + repo) |

#### 제안 schema

```
GET /inventory/zones/{zone_id}/sections
```

```json
{
  "sections": [{
    "section_id": "sec-A1",
    "section_name": "Section A1",
    "main_sku_id": "sku-001",
    "main_sku_name": "Aspirin 500mg",     // display_name (Accept-Language)
    "current_qty": 13,                     // Section 합산 또는 mainSku 기준 (정책 결정)
    "standard_qty": 20,                    // mainSku 기준
    "stock_status": "warning",
    "sku_count": 3                          // Section 안 SKU 종류 수
  }]
}
```

#### 추가 결정 필요

- **mainSku 선정 기준**: (1) 가장 많은 수량의 SKU / (2) Section에 사전 지정된 대표 SKU / (3) 가장 자주 출고된 SKU. 백엔드 의견 따름.
- **current_qty / standard_qty 의미**: mainSku 기준만 vs Section 합산. mainSku 기준이 더 직관적일 듯.

---

### 3.3 Section Detail 단건 메타 조회 — 🔴

#### 왜 필요한가

03-3 Section Detail 페이지 진입 시 해당 Section의 메타 정보 (위 §3.2와 동일 필드 + 추가 상세).

#### 현재 갭

Section 단건 조회 endpoint 없음.

#### 대안 비교

| 옵션 | 장점 | 단점 |
|---|---|---|
| **A**: `GET /inventory/sections/{section_id}` 신설 | RESTful 표준 / 응답 schema 단건 object 명확 | 신설 1건 추가 |
| **B**: §3.2 `/inventory/zones/{zone_id}/sections` 활용 (sectionId 알면 list에서 추출) | 신설 X | frontend 입장에서 list[1] unpack 또는 zone_id 알아야 함 |
| **C**: §3.2 endpoint에 `section_id` query 옵션 추가 | 신설 최소화 | 응답이 list 또는 single object 두 형태 (ambiguous) |

#### Frontend 권장

**옵션 B**. 사용자가 03-3 Section Detail 진입 시 직전 화면(03-2 Zone Detail)에서 zone_id 알고 있음 → §3.2 list 받아서 sectionId로 필터. 신설 부담 X.

만약 03-3 진입 경로가 다양해서 zone_id 모르는 경우(예: alert link로 바로 진입) → 옵션 A 신설 권장.

---

### 3.4 `/inventory/events`에 `section_id` query 추가 — 🟡

#### 왜 필요한가

03-3 Section Detail의 "Recent Section Events" 영역에 그 Section에서 발생한 events 표시.

#### 현재 갭

events query 파라미터: `sku_id`, `zone_id`, `event_type`, `start_date`, `end_date`, `page`, `limit`. **`section_id` 없음**.

#### 대안 비교

| 대안 | 장점 | 단점 |
|---|---|---|
| ❌ frontend가 zone 단위 events 받아서 client filter | backend 변경 X | 페이지네이션 너머 events 누락 |
| ✅ query에 `section_id` 추가 | 단순 1 파라미터 / 정합성 | 거의 없음 |

#### 제안

```
GET /inventory/events?section_id=sec-A1&start_date=...&end_date=...
```

WHERE 절 한 줄 추가. 작업 부담 매우 작음.

---

### 3.5 Section 좌표 (x/y/width/height) 정책 — 🔵 Post-MVP

#### 왜 필요한가

03-2 Zone Detail의 2D Layout 시각화 — Section 카드를 zone 위에 좌표 기반 배치 (예: 창고 평면도처럼).

#### 현재 갭

`sections` 테이블엔 좌표 컬럼 없음. `slots` 테이블엔 좌표 컬럼 있음 (§1.1):
- `position_x`, `position_y` — 화면 시각화용
- `start_x_mm`, `start_y_mm`, `start_z_mm` — 제어부 mm 좌표 (플로터 / 카메라)

#### 대안 비교

| 옵션 | 장점 | 단점 |
|---|---|---|
| **A**: MVP frontend config — 코드 안에 hardcode 좌표 | backend 부담 0 / MVP 빠름 | 좌표 변경 시 재배포 / 다중 site / 다중 layout 미지원 |
| **B-1**: Post-MVP — `sections` 테이블에 `x`, `y`, `width`, `height` 컬럼 추가 | 운영자가 admin tool에서 좌표 편집 가능 / 다중 layout | backend 모델 + admin endpoint 신설 |
| **B-2**: Post-MVP — slot 좌표 범위로 Section 경계 산출 (min/max x/y) | 기존 slot 좌표 재활용 | Section이 사각형이 아닐 수 있어 경계 부정확 |

#### MVP 권장

**옵션 A (frontend config)**. pending §2.12와 정합.

#### Post-MVP 검토 사항

- 옵션 B-1 또는 B-2 중 결정
- **제어부 위치 실시간 시각화** (플로터가 현재 어디로 이동 중인지) — slot의 `start_x_mm` / `start_y_mm` 활용 가능. ADR-010 Socket.io push로 frontend에 실시간 전달
- 08 AI Monitoring Console (Grafana) 진척에 맞춰 검토

→ 본 요청서는 **MVP frontend config로 진행하고 Post-MVP에 backend 응답 마이그레이션 검토**로 기록.

---

## 4. Frontend 자체 처리 (backend 변경 X)

| 항목 | 처리 |
|---|---|
| `receivedAt` | `core/http.js`가 Date.now() 박음 (M1) |
| MVP Section 좌표 | `frontend/src/config/sectionLayout.js` (가칭) 같은 정적 config |
| Cross-Zone Watchlist (03-1) | Dashboard `/dashboard/capacity.top_attention_list` 재사용 (별도 요청 X) |

---

## 5. 합의 결과 (backend 회신 후 갱신)

### 5.1 03-1 Zone Overview (§3.1)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `/scope/zones` 응답 보강 (section_count 실제 값 + low_stock_section_count + 명명 정합) | — | ⏳ |

### 5.2 03-2 Zone Detail (§3.2)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.2 `GET /inventory/zones/{zone_id}/sections` 신설 + mainSku 선정 기준 합의 | — | ⏳ |

### 5.3 03-3 Section Detail (§3.3, §3.4)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.3 Section 단건 조회 — 옵션 B (§3.2 list 재활용) 권장. 옵션 A/C는 backend 의견 따름 | — | ⏳ |
| 3.4 `/inventory/events`에 `section_id` query 추가 | — | ⏳ |

### 5.4 Post-MVP (§3.5)

| 항목 | 결과 |
|---|---|
| Section 좌표 정책 — MVP frontend config / Post-MVP backend 응답 마이그레이션 | 향후 검토 |

---

## 6. 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.1 `/scope/zones` 보강 + §3.2 Section 집계 endpoint + §3.3 Section 단건 조회 | 03 Zone 전체 페이지 작업 차단 |
| 🟡 1차 | §3.4 events `section_id` query | 03-3 Section Detail의 Recent Events 영역만 부분 영향 |
| 🔵 Post-MVP | §3.5 Section 좌표 정책 | 2D Layout 시각화 (MVP는 frontend config로 우회) |

🔴 항목만 합의되어도 frontend는 03-1 Zone Overview + 03-2 Zone Detail (Section 카드 list) mock + 컴포넌트 작업 가능.

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-11 | 초안 작성 — 03 Zone 도메인 5건 정리 (§3.5는 Post-MVP) | Frontend (BK) |
# Track1 feedback addendum - Zone Detail UI/API adjustment

This addendum supersedes earlier `main_sku_id` / `main_sku_name` requests for MVP Zone Detail.

## Updated Zone Detail purpose

03-2 Zone Detail is a Section status overview page for one selected Zone.

Primary question:
- Which Section is currently risky?

Secondary question:
- If I need a specific SKU, which Section contains it?

## Section card content

Do not show `main_sku_id` / `main_sku_name` on the Section card in MVP.

Reason:
- A Section can contain up to 3 SKUs.
- There is no stable representative SKU selection rule.
- Showing one SKU on the card can mislead users into thinking the Section contains only that SKU.

Section card should show only compact Section-level facts:
- `section_id`
- `section_name`
- `total_qty`
- `stock_status`
- `capacity_rate`
- `sku_count`

## SKU search inside Zone Detail

Use a top Search bar for the question: "Where is this SKU in the selected Zone?"

MVP implementation:
- Call existing `GET /inventory/stock?zone_id={zone_id}&search={query}`.
- Frontend groups result rows by `section_id`.
- Matching Section cards are highlighted or the grid is filtered.
- Search result can show a small helper text such as `3 sections matched`.

No new backend endpoint is required for basic SKU search if `/inventory/stock` already supports `zone_id` and `search`.

## Section click side panel

Section click should select the Section and update the right side panel.

Side panel content:
- Section name + status
- Current Qty / Baseline with capacity bar
- SKU List, showing all SKUs in the Section, max 3
  - `sku_id`
  - `display_name`
  - `current_qty`
- Related Alerts preview
- `View Section Detail` button

Do not include `Generate Restock Ticket` in MVP Zone Detail. It remains Post-MVP / Operational Stats territory.

## API request adjustment

Recommended Section grid endpoint:

```text
GET /inventory/zones/{zone_id}/sections
```

Required response fields:

```json
{
  "sections": [{
    "section_id": "sec-A1",
    "section_name": "Sec-1",
    "total_qty": 118,
    "stock_status": "warning",
    "capacity_rate": 0.79,
    "sku_count": 2
  }]
}
```

Recommended Section detail endpoint:

```text
GET /inventory/zones/{zone_id}/sections/{section_id}
```

Required response fields:

```json
{
  "section_id": "sec-A1",
  "section_name": "Sec-1",
  "total_qty": 162,
  "standard_qty": 200,
  "stock_status": "warning",
  "capacity_rate": 0.81,
  "skus": [
    {"sku_id": "SKU-001", "display_name": "Aspirin 500mg", "current_qty": 118},
    {"sku_id": "SKU-008", "display_name": "Aspirin 100mg", "current_qty": 44}
  ],
  "alerts": [
    {"alert_id": "alert-001", "alert_type": "stock_shortage", "message": "32 units below baseline"}
  ]
}
```

---
