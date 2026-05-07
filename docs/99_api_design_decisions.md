# API 설계 원칙

> 작성 기준: 2026-05-07
> 배경: Frontend-Backend 협업 피드백 과정에서 도출된 원칙
> 대상: 백엔드 개발자, 기업 인계 후 유지보수 담당자

---

## 1. 비율 필드는 0~1 범위로 통일

```
✅ capacity_rate: 0.764
✅ change_rate: 0.083

❌ utilized_pct: 76.4
❌ change_rate: 8.3
```

**이유**
- JSON API 표준 (Stripe, GitHub API 등)
- `_pct` suffix 없이 필드명 단순화
- 프론트에서 % 변환 시 단순히 * 100

---

## 2. 표시용 응답은 ID + 이름 함께 반환 (denormalize)

```
✅ {
  "zone_id": "zone-A",
  "zone_name": "Zone A",
  "section_id": "sec-A1",
  "section_name": "Section A1"
}

❌ { "zone_id": "zone-A" }  // 프론트가 별도 lookup 필요
```

**이유**
- 별도 lookup 시 N+1 쿼리 발생
- 표시용 read API는 denormalize가 표준
- DB 정규화는 유지, 응답만 비정규화

---

## 3. 다국어는 Accept-Language 헤더로 처리

```
GET /api/v1/inventory/stock
Accept-Language: en-US
→ display_name: "Aspirin 500mg"

GET /api/v1/inventory/stock
Accept-Language: ko
→ display_name: "아스피린 500mg"
```

**구현 방식**
- DB: `sku_name` (한국어), `sku_name_en` (영어) 분리 저장
- API: `display_name` 단일 필드로 반환 (언어에 따라 값 분기)
- 기본값: 한국어 (Accept-Language 없을 경우)

---

## 4. 화면 최소 공간 단위 = section

```
✅ section_id, section_name 반환
❌ slot_id 화면 노출 금지
```

**이유**
- slot은 카메라 스캔 위치 식별용 백엔드 모델
- 운영자가 인지하는 공간 단위는 section
- DB에는 slot 유지, 응답에서만 제외

---

## 5. 재고 상태는 비율 기반 6단계로 통일

```
out_of_stock:  qty == 0
critical:      0 < capacity_rate < 0.20
warning:       0.20 <= capacity_rate < 0.70
watch:         0.70 <= capacity_rate < 0.95
normal:        0.95 <= capacity_rate <= 1.05
overstock:     capacity_rate > 1.05

capacity_rate = currentQty / standard_qty
```

**절대 수량 기준 사용 금지**
```
❌ is_stock_low: true  (1~2개 기준)
→ SKU별 standard_qty가 다르므로 절대 수량은 의미가 다름
→ 비율 기반 6단계가 더 일관됨
```

---

## 6. 충족률(coverage) 계산은 상한 100%로

```
✅ standard_coverage = sum(min(currentQty, standard_qty)) / sum(standard_qty)
❌ sum(currentQty) / sum(standard_qty)  // overstock 시 100% 초과
```

**이유**
- "기준 대비 충족률"은 100%가 상한이어야 직관적
- overstock SKU가 부족 SKU를 상쇄하는 왜곡 방지

---

## 7. 관련 데이터는 단일 엔드포인트로 통합

```
✅ GET /dashboard/capacity
   → scope_summary + alert_summary + top_attention_list 통합

❌ GET /dashboard/capacity  (capacity만)
   GET /dashboard/watchlist (watchlist 별도)
```

**이유**
- 같은 데이터 도메인은 단일 호출로 처리
- 네트워크 호출 최소화
- 프론트 Promise.all 단순화

---

## 8. envelope은 최소한으로 유지

```
✅ { "success": true, "data": {...}, "message": null }
❌ { "success": true, "data": {...}, "message": null, "meta": {...} }
```

**이유**
- 화면 렌더링용 메타데이터는 프론트가 자체 관리
- 모든 API에 meta 추가 시 불필요한 DB 조회 발생
- 단순한 envelope이 유지보수에 유리

---

## 9. 상태 라벨은 코드값으로, 번역은 프론트 i18n

```
백엔드
  → alert_type: "expiry_critical"
  → stock_status: "warning"

프론트 i18n.js
  → expiry_critical: "유통기한 위험"
  → warning: "재고 주의"
```

**이유**
- 백엔드는 코드값만 전달 (언어 무관)
- 다국어 라벨 변환은 프론트 책임
- 코드값은 프로그래밍적으로 처리 가능

---

## 10. 비교 기간은 prev_period로 통일

```
compare_to: prev_period
→ (end_date - start_date) 길이만큼 직전 기간 자동 계산
→ Custom 기간 선택 시 일관된 비교 기준 제공
```

**이유**
- prev_day/prev_week/prev_month는 기간 선택과 비교 기준이 불일치할 수 있음
- 동일 길이 직전 기간 비교가 가장 직관적