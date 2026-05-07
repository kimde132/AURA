# ADR-011: Frontend 피드백 반영 API 설계 결정사항

- **상태**: 확정
- **날짜**: 2026-05-07
- **배경**: 프론트엔드 팀의 Dashboard API 피드백 문서 검토 후 결정된 사항 기록

---

## 결정 1. envelope meta 거부

### 배경
프론트엔드가 모든 API 응답에 `meta.last_full_scan_at`, `meta.updated_at` 추가를 요청.

### 결정
**거부**

### 이유
```
last_full_scan_at
  → 화면에 표시할 필요 없는 데이터로 판단
  → 스캔 시각은 운영자보다 시스템이 관리하는 값

updated_at
  → "화면이 언제 갱신됐는가" = API 호출 시각
  → 백엔드가 줄 수 있는 값(DB 갱신 시각)과 의미가 다름
  → 프론트가 호출 시각을 자체 기록하는 게 더 정확
  → 모든 API에 meta 추가 시 불필요한 DB 조회 발생
```

### 교훈
```
응답 envelope은 최소한으로 유지.
화면 렌더링용 메타데이터는 프론트가 자체 관리하는 게 책임 분리에 맞음.
```

---

## 결정 2. is_stock_low boolean 거부

### 배경
기능명세 F-002 "잔여 수량 1~2개 이하 별도 뱃지"를 위해
`is_stock_low: boolean` 필드 추가 요청.

### 결정
**거부**

### 이유
```
6단계 stock_status (out_of_stock/critical/warning/watch/normal/overstock)로
재고 상태가 이미 충분히 세분화됨.

절대 수량(1~2개) 기준과 비율(capacityRate) 기준을 혼용하면:
  → SKU별 standard_qty가 다르므로 절대 수량 기준은 SKU마다 의미가 다름
  → 예: standard_qty 5인 SKU의 2개 = critical(40%)
         standard_qty 100인 SKU의 2개 = out_of_stock에 가까움
  → 비율 기반 6단계가 더 정확하고 일관된 판단 기준

MVP 범위에서 불필요한 복잡도.
```

### 교훈
```
절대 수량 기반 임계값보다 비율 기반 임계값이
SKU 다양성이 있는 환경에서 더 일관된 판단 기준을 제공.
```

---

## 결정 3. standard_coverage 계산식 — (b)안 채택

### 배경
capacity 충족률 계산 방식 2가지 중 선택 필요.

```
(a) sum(currentQty) / sum(standard_qty)
    → overstock SKU 포함 시 100% 초과 가능

(b) sum(min(currentQty, standard_qty)) / sum(standard_qty)
    → 상한 100% (충족률 개념)
```

### 결정
**(b)안 채택**

### 이유
```
"기준 대비 충족률"은 100%가 상한이어야 직관적.
overstock SKU가 부족 SKU를 상쇄하는 왜곡 방지.
운영자 입장에서 "76% 충족"이 "124% 충족"보다 의미 명확.
```

---

## 결정 4. 언어 정책 — A안 (Accept-Language) 채택

### 배경
SKU명 등 텍스트 데이터의 다국어 지원 방식 결정 필요.

```
(A) DB에 sku_name_en 컬럼 추가 + Accept-Language 헤더로 분기
(B) MVP는 한국어만 사용
```

### 결정
**A안 채택**

### 이유
```
병원 창고 시스템이지만 DHL 기업 인계 대상.
영문 SKU명은 국제 표준 약품명과 일치 필요.
Accept-Language 헤더 방식은 REST API 표준.
DB 컬럼 추가 비용 낮음 (NULL 허용).
```

### 구현
```
DB: skus.sku_name_en VARCHAR(200) NULL
API: Accept-Language: en → sku_name_en 반환
     기본(ko) → sku_name 반환
응답 필드명: display_name (언어 무관 단일 필드)
```

---

## 결정 5. /dashboard/watchlist 폐기

### 배경
프론트엔드가 Stock Watchlist 카드를 `/dashboard/capacity` 응답으로 통합 요청.

### 결정
**폐기**

### 이유
```
기존 watchlist가 반환하던 status_type (stock_low/capacity_excess/capacity_shortage)은
6단계 stock_status와 매핑이 어색.

/dashboard/capacity의 top_attention_list로 통합하면:
  → API 호출 1회 절감
  → 6단계 stock_status와 일관된 데이터 구조
  → 별도 alerts 컬렉션 조회 불필요
```

---

## 결정 6. slot vs section 노출 기준

### 배경
화면에서 위치 정보를 slot 단위로 표시할지 section 단위로 표시할지 결정 필요.

### 결정
**화면 최소 공간 단위 = section**

### 이유
```
slot은 백엔드 데이터 모델 전용 (카메라 스캔 위치 식별용).
운영자가 인지하는 공간 단위는 section.
slot_id를 화면에 노출하면 운영자가 의미를 파악하기 어려움.
```

### 구현
```
API 응답에서 slot_id 제거 (DB는 유지).
section_id, section_name, zone_id, zone_name 포함.
```