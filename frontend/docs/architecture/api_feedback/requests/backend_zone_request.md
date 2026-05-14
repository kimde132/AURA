# Zone 도메인 — Backend API 검토 공유 문서

> **작성**: Frontend (BK)
> **공유일**: 2026-05-11
> **최종 갱신**: 2026-05-14 — Backend 신설 완료 사항 반영, §3.3 4필드는 두 옵션 비교로 정리
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **커버 페이지**: 03-1 Zone Overview / 03-2 Zone Detail / 03-3 Section Detail
> **참고 문서**:
> - [page_data_requirements.md §6~8](../../page_data_requirements.md) (Zone / Section 데이터)
> - [page_layout_outline.md §8](../../page_layout_outline.md) (UI 블록)
> - [backend_dashboard_agreements.md §2](../backend_dashboard_agreements.md) (`/scope/zones` 응답 합의)
> - [99_api_design_decisions.md §4](../../../../docs/99_api_design_decisions.md) (section_id 화면 단위 정책)
> - [wireframes/03-2_zone_detail.png](../../../wireframes/03-2_zone_detail.png) (회의 합의된 화면)

본 문서는 03 Zone 도메인 페이지 작업 진입을 위해 frontend 시점에서 정리한 API 갭 / 후보 정리입니다. **backend 시점에서 더 적절한 해법 / 다른 schema가 있으시면 그쪽을 우선해주시면 됩니다.** 합의된 내용은 §5에 결과로 정리합니다.

각 항목은 **왜 필요한가 / 현재 갭 / 가능한 방향** 구조로 정리했습니다.

---

## 1. 진척 요약 (2026-05-14 갱신)

| 항목 | 우선순위 | 적용 상태 | 비고 |
|---|---|---|---|
| §3.1 `/scope/zones` 응답 보강 (3 필드) | 🔴 | ✅ 적용 | `section_count` 실제값 / `low_stock_section_count` 신규 / `below_standard_sku_count` rename |
| §3.2 `GET /inventory/zones/{zone_id}/sections` 신설 | 🔴 | ✅ 적용 | Section aggregate 6 필드. mainSku 제거 정합. wrapper key `items` (도메인 일관성) |
| §3.3 `GET /inventory/zones/{zone_id}/sections/{section_id}` 신설 | 🔴 | 🟡 부분 적용 | endpoint 신설 + skus[] + open_alert_count ✅ / **Section-level 4필드 미적용 (옵션 A/B 결정 대기, §5.5)** |
| §3.4 `/inventory/events`에 `section_id` query 추가 | 🟡 | ✅ 적용 | repository 레벨까지 적용 |
| §3.5 Section 좌표 (x/y/width/height) 정책 | 🔵 | 🔵 Post-MVP | MVP는 frontend config (`src/config/sectionLayout.js` 가칭) |

🔴 / 🟡 모든 backend 신설 endpoint 완료. **§3.3 4필드만 미결** — 옵션 A(frontend 우회)로 우선 진입 가능, 옵션 B(backend 4줄) 회신 시 1줄 전환.

> 본 문서의 자세한 적용 결과 / 코드 라인 인용 / 옵션 A/B 비교는 §5 참조.

---

### 1.1 현재 보유 endpoint

| Endpoint | 용도 |
|---|---|
| `GET /scope/zones` | Zone 목록 + worst stock_status + below_standard_sku_count + section_count + low_stock_section_count |
| `GET /inventory/stock?zone_id=&section_id=` | Zone/Section 필터된 SKU 목록 |
| `GET /inventory/batches?zone_id=&section_id=&sku_id=` | Lot/Batch 조회 |
| `GET /inventory/events?sku_id=&zone_id=&section_id=&event_type=&date=` | 이벤트 이력 |
| `GET /alerts?sku_id=&section_id=&zone_id=` | 관련 알림 |
| `GET /inventory/zones/{zone_id}/sections` | Section 카드 그리드 (✅ 신설 완료) |
| `GET /inventory/zones/{zone_id}/sections/{section_id}` | Section 단건 상세 (✅ 신설 완료, 🟡 4필드 미결) |

### 1.2 DB 좌표 컬럼 (참고)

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

### 3.1 `/scope/zones` 응답 보강 — 🔴 ✅ 적용 완료

> 한 줄 요약: `/scope/zones` 응답에 `section_count`(실제 값) / `low_stock_section_count`(신규) / `below_standard_sku_count`(rename) 박기. **적용 결과는 §5.1 참조**.

<details>
<summary>요청 원본 (왜 필요한가 / 갭 / 대안 / 제안 schema) — 펼쳐서 보기</summary>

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

</details>

---

### 3.2 `GET /inventory/zones/{zone_id}/sections` 신설 — 🔴 ✅ 적용 완료

> 한 줄 요약: Section 카드 그리드용 신규 endpoint. Section aggregate 필드만 (mainSku 제거). **적용 결과는 §5.2 참조**.

<details>
<summary>요청 원본 (왜 필요한가 / 갭 / 대안 / mainSku 제거 결정 / 제안 schema) — 펼쳐서 보기</summary>

#### 왜 필요한가

03-2 Zone Detail 화면은 Section 카드 그리드를 보여줍니다 ([wireframe](../../../wireframes/03-2_zone_detail.png)). 운영자의 1차 질문은 "**어느 Section이 위험한가**"이며, Section 단위 집계 정보만 필요합니다.

각 Section 카드에 표시할 정보:
- `section_id`, `section_name`
- `total_qty`, `capacity_rate`, `stock_status`
- `sku_count` (Section 안 SKU 종류 수)

#### 현재 갭

backend는 **SKU 단위** 응답만 있음 (`/inventory/stock`). Section 단위 집계 endpoint 없음.

#### 대안 비교

| 대안 | 장점 | 단점 |
|---|---|---|
| ❌ frontend가 `/inventory/stock?zone_id=` 받아서 Section별 client group by | backend 신설 X | 페이지네이션 넘어선 SKU 누락 / 페이지마다 집계 기준 다를 위험 / 일관성 ↓ |
| ✅ backend 신설 endpoint | Section 집계 단일 책임 / 응답 schema 명확 | 신규 endpoint (route + service + repo) |

#### Track 1 회의 합의 — mainSku 필드는 제거

이전 초안에서는 카드에 `main_sku_id` / `main_sku_name` (대표 SKU)를 노출하는 안을 제시했으나, **2026-05-13 Track 1 회의에서 mainSku 필드 제거 결정**:

- 한 Section은 보통 1 SKU지만 최대 3 SKU까지 들어갈 수 있음
- 대표 SKU 선정의 안정된 기준이 없음 (수량 최대 / 사전 지정 / 출고 빈도 등 각각 trade-off)
- 카드에 1개만 노출하면 사용자가 "이 Section엔 그 SKU만 있다"고 오인할 위험

→ Section 카드는 **Section 단위 집계 필드만** 보여주고, SKU 목록은 Section 클릭 시 우측 side panel(§3.3 단건 응답 안)에서 표시합니다.

#### 제안 schema (회의 합의 최종)

```
GET /inventory/zones/{zone_id}/sections
```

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

#### 필드 의미

- `total_qty`: Section 안 모든 SKU 수량 합산
- `capacity_rate`: `sum(current_qty) / sum(standard_qty)` — Section aggregate
- `stock_status`: Section 안 SKU 중 **가장 위험한 stock_status** (worst-wins). aggregate `capacity_rate`가 양호해 보여도 critical SKU가 묻히지 않도록.

</details>

---

### 3.3 `GET /inventory/zones/{zone_id}/sections/{section_id}` 신설 — 🔴 🟡 부분 적용 (Section-level 4필드 미결)

#### 왜 필요한가

03-2 Zone Detail의 Section 클릭 시 우측 side panel에 표시할 Section 상세 + 03-3 Section Detail 페이지 진입 시 메타 조회.

#### 현재 갭

Section 단건 조회 endpoint 없음.

#### Track 1 회의 합의 — 옵션 A 정식 채택

이전 초안에서는 §3.2 list 재활용(옵션 B)을 권장했으나, **2026-05-13 회의에서 별도 단건 endpoint(옵션 A) 신설로 확정**:

- list 재활용은 SKU 목록 / Related Alerts 같은 단건 전용 필드를 list 응답에 못 박는 부담이 있음
- alert link 등으로 03-3에 바로 진입하는 경로에서 zone_id 알지 못해도 동작해야 함
- RESTful 표준이 명확

#### 제안 schema (회의 합의 최종)

```
GET /inventory/zones/{zone_id}/sections/{section_id}
```

```json
{
  "section_id": "sec-A1",
  "section_name": "Sec-1",
  "total_qty": 162,
  "standard_qty": 200,
  "stock_status": "warning",
  "capacity_rate": 0.81,
  "skus": [
    { "sku_id": "SKU-001", "display_name": "Aspirin 500mg", "current_qty": 118 },
    { "sku_id": "SKU-008", "display_name": "Aspirin 100mg", "current_qty": 44 }
  ],
  "alerts": [
    { "alert_id": "alert-001", "alert_type": "stock_shortage", "message": "32 units below baseline" }
  ]
}
```

#### 필드 의미

- `total_qty` / `standard_qty` / `capacity_rate` / `stock_status`: §3.2와 동일 의미 (Section aggregate + worst-wins).
- `skus[]`: Section 안 모든 SKU (max 3 — Section 정책상). 카드는 `sku_id / display_name / current_qty` 단순 객체만 사용.
- `alerts[]`: 해당 Section의 actionable alert preview (status in `pending | in_process`). 단순 message만 노출, 상세는 05 Alert List로 이동.

---

### 3.4 `/inventory/events`에 `section_id` query 추가 — 🟡 ✅ 적용 완료

> 한 줄 요약: 03-3 Section Detail의 "Recent Section Events"용으로 events query에 `section_id` 추가. **적용 결과는 §5.4 참조**.

<details>
<summary>요청 원본 (왜 필요한가 / 갭 / 대안 / 제안) — 펼쳐서 보기</summary>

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

기존 zone_id / sku_id 처리와 동일한 흐름으로 WHERE 절에 section_id를 추가하는 방향이 자연스러울 것 같습니다.

</details>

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

## 5. Backend 적용 상태 (2026-05-14 감사)

> 회신 / 적용 결과 상세. 진척 요약은 §1 표 참조. 완전 합의 시 본 문서가 `agreements/` 폴더로 이동 (api_connection_plan §7.2 정합). 현재는 §3.3 4필드 미결로 본 문서가 request 단계 유지.

### 5.1 03-1 Zone Overview (§3.1)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.1 `/scope/zones` 응답 보강 (section_count 실제 값 + low_stock_section_count + 명명 정합) | — | ✅ 적용 ([scope_service.py:61-90](../../../../../backend/app/services/scope_service.py#L61)) · `find_section_counts_by_zone` repo 메서드 신설 |

### 5.2 03-2 Zone Detail (§3.2)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.2 `GET /inventory/zones/{zone_id}/sections` 신설 (Section aggregate 필드 6개, mainSku 제거) | — | ✅ 적용 ([inventory.py:106-117](../../../../../backend/app/api/v1/inventory.py#L106) + [inventory_service.py:253-299](../../../../../backend/app/services/inventory_service.py#L253)). 응답 wrapper key는 `items` (도메인 간 일관성 — `/inventory/stock` / `/inventory/batches` 와 동일). `standard_qty` 무해 보강 |

### 5.3 03-3 Section Detail (§3.3, §3.4)

| 항목 | 요청 | 결과 |
|---|---|---|
| 3.3 `GET /inventory/zones/{zone_id}/sections/{section_id}` 신설 (skus[] max 3 + alerts preview) | — | 🟡 **부분 적용** — endpoint 신설 + `skus[]` + `zone_id/zone_name` 보강 + `open_alert_count` 정합 (layout outline §8 final `count only` 정합). **Section-level 4필드(`total_qty / standard_qty / capacity_rate / stock_status`) 미적용** — 아래 §5.5 참조 |
| 3.4 `/inventory/events`에 `section_id` query 추가 | — | ✅ 적용 ([inventory.py:142](../../../../../backend/app/api/v1/inventory.py#L142)) — sku_id/zone_id와 동일 처리 |

### 5.4 Post-MVP (§3.5)

| 항목 | 결과 |
|---|---|
| Section 좌표 정책 — MVP frontend config / Post-MVP backend 응답 마이그레이션 | 🔵 Post-MVP — 진행 안 함 (예정대로) |

### 5.5 미결 항목 — §3.3 Section-level 4필드 처리 방안 (Backend 선택 요청)

**필요한 필드** (`GET /inventory/zones/{zone_id}/sections/{section_id}` 응답):

- `total_qty` — Section 안 모든 SKU 수량 합산
- `standard_qty` — Section 안 모든 SKU 기준 수량 합산
- `capacity_rate` — `total_qty / standard_qty`
- `stock_status` — `_classify_stock(total_qty, standard_qty)`

**사용처**: wireframe `03-2_zone_detail.png` 우측 패널의 `Storage Capacity 162/250 (65%)` 표시 + Section status badge.

#### 5.5.1 두 가지 처리 옵션 비교

| 옵션 | 처리 방식 | 장점 | 단점 |
|---|---|---|---|
| **B (Backend 보강)** | **§3.3 응답에 4필드 같이 노출** | §3.3 self-contained — 진입 경로 무관 1회 호출로 완결 / Section aggregate 단일 진실 / Race·stale 위험 0 / Frontend api 어댑터 단순 | Backend 측 작업 필요 (다만 §3.2 `get_zone_sections`에 이미 같은 형태 합산 로직이 있어서 흐름은 비슷합니다) |
| **A (Frontend 우회)** | Frontend가 §3.2 응답을 재사용해서 4필드 추출 후 §3.3 응답과 합성 | Backend 변경 없음 | 4필드 단일 진실 분리 — §3.2 응답이 stale 되면 §3.3과 어긋남 / 03-3 직접 진입(alert link · dashboard top_attention · deep-link 등)에서 §3.2 추가 호출 필요 (2 round-trip) / Race condition: 두 응답 사이 batch 이벤트 들어오면 `total_qty` 불일치 가능 (small window) |

#### 5.5.2 진입 경로별 round-trip 비교 (옵션 A 채택 시 영향)

| 진입 경로 | 옵션 B | 옵션 A |
|---|---|---|
| 03-2 Zone Detail → Section 카드 클릭 (side panel) | §3.3 1회 | §3.2(이미 보유) + §3.3 ✅ |
| 03-2 Zone Detail → "View Section Detail" → 03-3 페이지 | §3.3 1회 | §3.2(이미 보유) + §3.3 ✅ |
| **05 Alert List에서 Section link → 03-3 직접 진입** | §3.3 1회 | §3.2 + §3.3 (2 호출) ⚠ |
| **Dashboard top_attention → Section link → 03-3** | §3.3 1회 | §3.2 + §3.3 (2 호출) ⚠ |
| URL 직접 입력 (deep-link) | §3.3 1회 | §3.2 + §3.3 (2 호출) ⚠ |

#### 5.5.3 Backend 측에 여쭙고 싶은 부분

§3.2 `get_zone_sections`([inventory_service.py:282-297](../../../../../backend/app/services/inventory_service.py#L282))에서 이미 같은 형태의 합산을 구현해두신 것 같아서, 같은 로직을 `get_zone_section_detail`에도 적용하는 게 부담스럽지 않으시다면 **옵션 B (4필드 추가)** 방향이 깔끔할 것 같습니다.

다만 일정 / 아키텍처 사정에 따라 어려우시면 **옵션 A** (frontend가 §3.2 응답 재사용)로도 충분히 동작 가능합니다. 둘 중 편하신 쪽 알려주시면 그에 맞춰 frontend 진행하겠습니다.

#### 5.5.4 옵션 B 채택 시 — 제안 schema

```json
{
  "section_id": "sec-A1",
  "section_name": "Sec-1",
  "zone_id": "zone-A",
  "zone_name": "Zone A",
  "total_qty": 162,
  "standard_qty": 250,
  "capacity_rate": 0.648,
  "stock_status": "warning",
  "skus": [ ... ],
  "open_alert_count": 1
}
```

#### 5.5.5 옵션 A 채택 시 — Frontend 우회 패턴

```js
// frontend/src/api/zoneApi.js
export async function fetchSectionDetail(zoneId, sectionId) {
  const [sectionsRes, detailRes] = await Promise.all([
    http.get(`/inventory/zones/${zoneId}/sections`),
    http.get(`/inventory/zones/${zoneId}/sections/${sectionId}`),
  ]);
  const aggregate = sectionsRes.data.items.find((s) => s.sectionId === sectionId);
  return {
    ...detailRes.data,
    totalQty:     aggregate?.totalQty,
    standardQty:  aggregate?.standardQty,
    capacityRate: aggregate?.capacityRate,
    stockStatus:  aggregate?.stockStatus,
  };
}
```

→ Frontend는 백엔드 회신 대기 없이 본 패턴으로 우선 진입 가능. 옵션 B 채택 회신 받으면 `fetchSectionDetail` 안의 `Promise.all` 제거하고 §3.3만 호출하도록 1줄 변경하여 전환 완료.

### 5.6 핵심 응답 schema (Frontend 참고 — 현재 적용본)

#### `/scope/zones`

```json
{
  "success": true,
  "data": {
    "zones": [
      {
        "zone_id": "zone-A",
        "zone_name": "Zone A",
        "status": "warning",
        "below_standard_sku_count": 2,
        "section_count": 4,
        "low_stock_section_count": 1
      }
    ]
  }
}
```

#### `GET /inventory/zones/{zone_id}/sections`

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "section_id": "sec-A1",
        "section_name": "Sec-1",
        "total_qty": 118,
        "standard_qty": 150,
        "capacity_rate": 0.7867,
        "stock_status": "warning",
        "sku_count": 2
      }
    ]
  }
}
```

#### `GET /inventory/zones/{zone_id}/sections/{section_id}` (현재 schema, §5.5 옵션 B 채택 시 Section-level 4필드 추가 예정)

```json
{
  "success": true,
  "data": {
    "section_id": "sec-A1",
    "section_name": "Sec-1",
    "zone_id": "zone-A",
    "zone_name": "Zone A",
    "skus": [
      {
        "sku_id": "SKU-001",
        "display_name": "Aspirin 500mg",
        "current_qty": 118,
        "standard_qty": 150,
        "capacity_rate": 0.7867,
        "stock_status": "warning",
        "fefo_status": "compliant"
      }
    ],
    "open_alert_count": 1
  }
}
```

---

## 6. 우선순위

| 우선순위 | 항목 | 차단 영향 |
|---|---|---|
| 🔴 즉시 | §3.1 `/scope/zones` 응답 보강 + §3.2 Section 집계 endpoint + §3.3 Section 단건 endpoint | 03 Zone 전체 페이지 작업 차단 |
| 🟡 1차 | §3.4 `/inventory/events` `section_id` query | 03-3 Section Detail의 Recent Events 영역만 부분 영향 |
| 🔵 Post-MVP | §3.5 Section 좌표 정책 | 2D Layout 시각화 (MVP는 frontend config로 우회) |

🔴 항목만 합의되어도 frontend는 03 Zone 도메인 mock + 컴포넌트 작업 진입 가능.

---

## 7. 보조 — SKU 검색 (backend 신설 없음)

03-2 Zone Detail 상단 검색바 — "이 Zone 안 어디에 이 SKU가 있나?"는 기존 endpoint 재활용으로 처리:

```
GET /inventory/stock?zone_id={zone_id}&search={query}
```

Frontend가 응답 rows를 `section_id`로 group by 후 매칭된 Section 카드를 강조. 백엔드 신설 불필요.

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-11 | 초안 작성 — 03 Zone 도메인 5건 정리 (§3.5는 Post-MVP) | Frontend (BK) |
| 2026-05-13 | Track 1 회의 결과 반영 — §3.2 mainSku 필드 제거(Section aggregate 6필드로 단순화), §3.3 옵션 A(별도 단건 endpoint) 정식 채택 + skus[]/alerts[] preview 포함, §7 SKU 검색 정책 명시 | Frontend (BK) |
| 2026-05-14 | Backend 회신 + 구현 감사 (§3.1·§3.2·§3.4 적용 / §3.3 부분 적용). §5에 Backend 적용 상태 표기 + §5.5 미결 항목(Section-level 4필드) 옵션 A/B 비교 + Backend 선택권 + Frontend 우회 코드 패턴 추가 + §5.6 핵심 응답 schema 흡수 | Frontend (BK) |
