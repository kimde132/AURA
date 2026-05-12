# Dashboard 01 — Backend API 합의서

> **작성**: Frontend (BK) / Backend 합의 결과 정리
> **합의일**: 2026-05-07
> **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs
> **상태**: 19 합의 / 2 폐기 / Frontend 자체 처리 2

본 문서는 [docs/06_api_spec.md](../../../docs/06_api_spec.md)의 `/dashboard/*` 엔드포인트 변경 결과만 정리한 단일 합의서입니다. 협업 이력은 git log로 추적.

---

## 1. 합의 결과 (요청 → 결과)

### 글로벌 변경

| 항목 | 요청 | 결과 |
|---|---|---|
| envelope `meta` 추가 | `last_full_scan_at`, `updated_at` 글로벌 박기 | ❌ 폐기 — Frontend `Date.now()` 자체 기록. 자세한 패턴은 [api_connection_plan §3.8 (M1)](api_connection_plan.md) |
| 비율 단위 통일 | `_pct` 혼재 → 0~1 비율 통일 | ✅ 모든 응답 0~1 |
| snake_case 유지 | Backend snake / Frontend camel 변환 | ✅ Frontend `core/normalize.js`가 변환 |
| `capacity` → `standard_qty` 명명 | metric_definitions §1~§3 정합 | ✅ 적용 |
| 언어 정책 | 영어 우선 표시 | ✅ DB `sku_name_en` 컬럼 + `Accept-Language` 헤더 분기 |
| `/scope/zones` 신규 endpoint | 글로벌 ScopeSelector 데이터 소스 | ✅ 신설 (`section_count`는 Post-MVP) |
| ID + 이름 denormalize | `slot_id` 단독 → `section_id/name + zone_id/name` | ✅ |

### `/dashboard/*` endpoint별

| 항목 | 요청 | 결과 |
|---|---|---|
| `/dashboard/inbound`, `/outbound` | `sparkline[]` 제거 | ✅ |
| `/dashboard/inbound`, `/outbound` | `compare_to: prev_period` 옵션 추가 (custom 기간 비교) | ✅ |
| `/dashboard/inbound`, `/outbound` | `change_rate` 0~1 비율로 변경 | ✅ |
| `/dashboard/validity` | `base_days` 응답 포함 (alert_settings 임계값) | ✅ |
| `/dashboard/validity` | `new_since_yesterday` → `delta_count` (compare_to 기준 계산) | ✅ |
| `/dashboard/validity` | `critical_count`/`warning_count` 활용 | ✅ Frontend 카드 sub-카운트 표시 |
| `/dashboard/capacity` | 응답 schema 재설계 (`scope_summary` + `alert_summary` + `top_attention_list`) | ✅ |
| `/dashboard/capacity` | 6단계 stockStatus enum 적용 | ✅ |
| `/dashboard/capacity` | `standard_coverage` 계산식 명시 | ✅ (b)안 — `sum(min(current, standard)) / sum(standard)`, 상한 1.0 |
| `/dashboard/capacity` | `is_stock_low` 별도 boolean 추가 | ❌ 폐기 — Frontend `current_qty <= 2` 자체 derive |
| `/dashboard/top-items` | 단일 응답 통합 (`{ inbound, outbound }`) | ✅ |
| `/dashboard/top-items` | `sku_name` → `display_name` | ✅ |
| `/dashboard/validity-list` | `slot_id` 제거 + `section_id/name + zone_name` 추가 | ✅ |
| `/dashboard/validity-list` | `qty` → `batch_qty` 명명 | ✅ |
| `/dashboard/validity-list` | `expired` status 도입 (음수 `days_remaining` 회피) | ✅ |
| `/dashboard/watchlist` | endpoint 폐기 → `/dashboard/capacity`에 흡수 | ✅ 폐기 (404) |

### 함께 결정한 정책 (Backend 변경 X)

| 항목 | 결정 |
|---|---|
| Validity status 단어 충돌 | 4단계 (`normal/warning/critical/expired`) 그대로 채택. Pharma WMS 표준 정합. Frontend는 카드 그룹핑 / 색상 분화 / i18n key로 충돌 회피. 자세히는 [metric_definitions §10](../metric_definitions.md) |

---

## 2. 핵심 응답 schema (Frontend 참고)

### `/dashboard/capacity`

```json
{
  "success": true,
  "data": {
    "scope_summary": {
      "standard_coverage": 0.764,
      "below_baseline_count": 2,
      "total_shortage_qty": 15
    },
    "alert_summary": {
      "urgent_count": 1
    },
    "top_attention_list": [
      {
        "sku_id": "sku-002",
        "display_name": "타이레놀 500mg",
        "stock_status": "critical",
        "current_qty": 2,
        "standard_qty": 20,
        "capacity_rate": 0.10,
        "section_id": "sec-A1",
        "section_name": "Section A1",
        "zone_id": "zone-A",
        "zone_name": "Zone A"
      }
    ]
  },
  "message": null
}
```

### `/dashboard/top-items`

```json
{
  "success": true,
  "data": {
    "inbound":  [{ "sku_id": "sku-001", "display_name": "Aspirin", "quantity": 8, "rank": 1 }],
    "outbound": [{ "sku_id": "sku-002", "display_name": "Tylenol", "quantity": 3, "rank": 1 }]
  }
}
```

### `/scope/zones`

```json
{
  "success": true,
  "data": {
    "zones": [
      {
        "zone_id": "zone-A",
        "zone_name": "Zone A",
        "status": "warning",
        "below_baseline_count": 2,
        "section_count": 0
      }
    ]
  }
}
```

---

## 3. Frontend 자체 처리 항목

### 3.1 데이터 신선도 표시 — `Date.now()` 자체 기록

`core/http.js`가 응답 받는 순간 `receivedAt: Date.now()` 박아서 store에 전달. UI 헤더 `Updated 14:23` 표시. 자세한 패턴은 [api_connection_plan §3.8](api_connection_plan.md) M1.

### 3.2 F-002 stock_low — 6단계 stockStatus + 절대값 derive

대부분 SKU는 6단계 stockStatus로 자동 critical 분류. `standard_qty <= 2` 엣지 케이스만 frontend 컴포넌트에서 `current_qty <= 2` 조건으로 별도 뱃지. 의약품 도메인 사전 경고 의미는 [pending §2.24](../pending_design_decisions.md).

### 3.3 6단계 stockStatus 분류 — Frontend derive (D1 패턴)

응답의 raw 수치(`current_qty`, `standard_qty`)로 `core/normalize.js` 또는 store에서 `metric_definitions.md` §5 기준으로 stockStatus 파생. 임계값 변경 시 backend 배포 불필요.

---

## 4. 미결 사항

없음. 모든 항목 처리 완료.

---

## 5. 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-07 | Frontend 측 변경 요청 작성 (구 `backend_feedback_01_dashboard.md`) | Frontend (BK) |
| 2026-05-07 | Backend 회신 + 구현 + Swagger 배포 (구 `backend_api_feedback_reply.md`) | Backend |
| 2026-05-07 | 두 문서 합쳐서 본 합의서로 압축 — 협업 이력은 git log로 추적 | Frontend (BK) |
