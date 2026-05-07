# Backend API Feedback 회신 — 01 Dashboard

> **작성**: Backend 팀
> **작성일**: 2026-05-07
> **참조**: Backend API Feedback — 01 Dashboard (Frontend BK, 2026-05-07)
> **상태**: 구현 완료 (배포 완료, Swagger 확인 가능)

---

## 요약

| # | 항목 | 결정 | 구현 상태 |
|---|---|---|---|
| §1.1 | envelope meta | **거부** | - |
| §1.2 | 비율 0~1 통일 | **수용** | ✅ |
| §1.3 | snake_case 유지 | **수용** | ✅ (기존 유지) |
| §1.4 | capacity → standard_qty | **수용** | ✅ |
| §1.5 | 언어 정책 | **A안 수용** | ✅ |
| §1.6 | /scope/zones 신규 | **수용** | ✅ |
| §1.7 | ID + 이름 denormalize | **수용** | ✅ |
| §2.1.1 | sparkline 제거 | **수용** | ✅ |
| §2.1.2 | prev_period 추가 | **수용** | ✅ |
| §2.2.2 | base_days 추가 | **수용** | ✅ |
| §2.2.3 | delta_count 명명 | **수용** | ✅ |
| §2.3 | /dashboard/capacity 재설계 | **수용** | ✅ |
| §2.3.5 | is_stock_low boolean | **거부** | - |
| §2.4.1 | top-items 단일 응답 | **수용** | ✅ |
| §2.4.2 | display_name | **수용** | ✅ |
| §2.5.1 | slot_id 제거 + section 추가 | **수용** | ✅ |
| §2.5.2 | qty → batch_qty | **수용** | ✅ |
| §2.5.4 | expired status | **수용** | ✅ |
| §2.6 | /dashboard/watchlist 폐기 | **수용** | ✅ |

---

## 거부 항목 상세

### §1.1 — envelope meta 거부

```
거부 사유:
  last_full_scan_at
    → 화면에 표시할 필요 없는 데이터로 판단
    → 제거

  updated_at
    → "화면이 언제 갱신됐는가"는 API 호출 시각
    → 백엔드가 줄 수 있는 값(DB 갱신 시각)과 다름
    → 프론트가 API 호출 시각을 자체 기록하는 게 정확함

결론: meta 필드 전체 제거. 프론트가 호출 시각 자체 기록 권장.
```

### §2.3.5 — is_stock_low boolean 거부

```
거부 사유:
  6단계 stock_status (out_of_stock / critical / warning / watch / normal / overstock)
  로 재고 상태가 이미 충분히 세분화됨.

  절대 수량 1~2개 기준 boolean은 capacityRate 기반 6단계와
  기준이 달라 혼용 시 혼란 가능.

  MVP 범위에서 불필요한 복잡도 추가로 판단.

결론: 미구현. stock_status 6단계로 처리 권장.
```

---

## §1.5 언어 정책 — A안 구현 상세

```
구현 방식:
  DB: skus.sku_name_en 컬럼 추가 (VARCHAR 200, NULL 허용)
  API: Accept-Language 헤더로 분기
    → en 포함 시: sku_name_en 반환
    → 기본값(ko): sku_name 반환

사용 방법:
  GET /dashboard/capacity
  Accept-Language: en-US
  → display_name: "Aspirin 500mg"

  GET /dashboard/capacity
  (헤더 없음 또는 ko)
  → display_name: "아스피린 500mg"

적용 엔드포인트:
  /dashboard/capacity (top_attention_list[*].display_name)
  /dashboard/top-items (inbound/outbound[*].display_name)
  /dashboard/validity-list (items[*].display_name)
```

---

## §1.6 /scope/zones 구현 상세

```
GET /api/v1/scope/zones

응답:
{
  "success": true,
  "data": {
    "zones": [
      {
        "zone_id": "zone-A",
        "zone_name": "Zone A",
        "status": "warning",        // worst stock_status
        "below_baseline_count": 2,
        "section_count": 0          // Post-MVP 구현 예정
      }
    ]
  },
  "message": null
}

stock_status 우선순위:
  out_of_stock > critical > warning > watch > normal > overstock
```

---

## §2.3 /dashboard/capacity 새 응답 구조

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

**standard_coverage 계산식**:
```
sum(min(currentQty, standard_qty)) / sum(standard_qty)  ← (b)안 채택
→ 상한 100% (1.0), overstock SKU가 전체 수치 왜곡 방지
```

**stock_status 6단계 기준**:
```
out_of_stock:  qty == 0
critical:      0 < capacity_rate < 0.20
warning:       0.20 <= capacity_rate < 0.70
watch:         0.70 <= capacity_rate < 0.95
normal:        0.95 <= capacity_rate <= 1.05
overstock:     capacity_rate > 1.05
```

---

## §2.3.4 — standard_coverage 계산식 회신

```
현재 구현: (b)안 채택
  sum(min(currentQty, standard_qty)) / sum(standard_qty)
  → 상한 1.0 (100%)
  → overstock SKU가 수치 왜곡하지 않음
```

---

## §2.4.1 /dashboard/top-items 새 응답 구조

```json
{
  "success": true,
  "data": {
    "inbound": [
      { "sku_id": "sku-001", "display_name": "아스피린 500mg", "quantity": 8, "rank": 1 }
    ],
    "outbound": [
      { "sku_id": "sku-002", "display_name": "타이레놀 500mg", "quantity": 3, "rank": 1 }
    ]
  },
  "message": null
}
```

---

## Swagger 확인

```
https://k14s302.p.ssafy.io/api/v1/docs

변경된 엔드포인트:
  GET /scope/zones              → 신규
  GET /dashboard/capacity       → 응답 구조 재설계
  GET /dashboard/top-items      → type 파라미터 제거, 단일 응답
  GET /dashboard/validity-list  → batch_qty, section 정보
  GET /dashboard/inbound        → sparkline 제거, change_rate 0~1
  GET /dashboard/outbound       → 동일

폐기된 엔드포인트:
  GET /dashboard/watchlist      → 404
```

---

## 미결 사항

없음. 모든 항목 처리 완료.

---

## 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-07 | 회신 초안 작성, 전체 구현 완료 | Backend |
