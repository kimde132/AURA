# ADR-018: Inventory API 명명 및 응답 정책

- **상태**: 확정
- **날짜**: 2026-05-11

## 배경

`/inventory/*` 도메인 API 의 응답 필드명·구조가 다음 세 축에서 불일치 상태였다.

```
1. DB 컬럼 vs API 필드명 불일치
   - capacity_settings.standard_qty → 응답에선 'capacity' 로 노출
   - skus.sku_name → 응답에선 'sku_name' 노출 (다국어 미반영)

2. Dashboard 합의 명명 vs Inventory 명명 불일치
   - /dashboard/* 는 이미 display_name, standard_qty, stock_status 사용
   - /inventory/stock 만 legacy 명명 유지 → 프론트가 두 엔드포인트 변환 부담

3. 화면 최소 단위(section) 미반영
   - 응답에 zone_id/slot_id 만 있고 section_id/section_name 없음
   - 07_decisions.md `slot vs section` 정책과 어긋남
```

세 가지 모두 FE 요청서(490) 에서 정합 요구로 들어옴.

---

## 결정 1. 필드명 정합 — display_name / standard_qty

### 결정

**`sku_name` → `display_name`, `capacity` → `standard_qty` 로 통일**

```
display_name : Accept-Language 헤더 기반 (en → sku_name_en, 그 외 → sku_name)
standard_qty : DB 컬럼명과 일치 (capacity_settings.standard_qty)
             : legacy alias 'capacity' 응답 키 해제
```

### 이유

```
다국어 분기 일관화
  → /dashboard/* 가 이미 display_name 사용 중
  → FE 가 동일 SKU 카드 컴포넌트 재사용 가능

DB 컬럼명과 응답 키 일치
  → 'capacity → standard_qty' 컬럼 변경(ADR-011) 후 응답이 따라가지 못한 잔재 정리
  → backfill/마이그레이션 추가 없이 노출명만 정정
```

---

## 결정 2. stock_status 6단계 enum + capacity_rate 추가

### 결정

**`stock_status` 6단계 enum 응답 필드 + `capacity_rate` float 필드 추가**

```
stock_status (capacity_rate = current_qty / standard_qty 기반):
  out_of_stock : qty == 0
  critical     : 0    < rate < 0.20
  warning      : 0.20 ≤ rate < 0.70
  watch        : 0.70 ≤ rate < 0.95
  normal       : 0.95 ≤ rate ≤ 1.05
  overstock    : rate > 1.05

capacity_rate : float (0 ~ 1+, 1 초과 가능)
```

### 이유

```
ADR-012 / alert_jobs 분류와 동일 기준
  → 알림 발송 임계값(stock_warning 등)과 응답 stock_status 가 같은 분류 규칙
  → "왜 빨강인데 알림 안 왔지?" 같은 불일치 제거

frontend i18n 단순화
  → 6 단계 enum 코드값만 라벨 매핑 (ADR-007 정책)
  → 비율 계산을 FE 가 직접 하지 않아도 capacity_rate 제공
```

---

## 결정 3. denormalize — section_id / section_name / zone_name

### 결정

**응답에 `section_id`, `section_name`, `zone_name` 추가 (DB 조회 1회로 backend 가 채움)**

```
denormalize 출처
  → sections JOIN zones (inventory_repo.find_sections)
  → 요청당 1회 lookup → 메모리 map → 항목별 채우기
```

### 이유

```
화면 최소 단위 = section (07_decisions.md)
  → section_name 이 응답에 있어야 FE 가 두 번 API 호출하지 않음

zone_name denormalize
  → 같은 이유로 zone 별 그룹 헤더에 한글명 노출 즉시 가능

slot_id 는 유지
  → 백엔드 데이터 모델 식별자로 응답에 남음 (FE 가 사용 안 해도 무해)
```

---

## 결정 4. 단건 조회 신설 — GET /inventory/stock/{sku_id}

### 결정

**같은 명세에 단건 조회 엔드포인트 신설. StockItem + 메타데이터 5필드 추가**

```
추가 필드
  category       : skus.category
  supplier       : skus 테이블 미존재 컬럼 → 항상 null (후속 작업에서 컬럼 추가)
  uom            : skus.unit 매핑 (개/캡슐/정 등)
  warehouse_id   : site_id (1 site = 1 warehouse 가정)
  location_label : "{zone_name} / {section_name}" — backend 산출

SKU 가 여러 슬롯에 분포 시
  current_qty : 슬롯 합산
  location    : 첫 슬롯 기준
```

### 이유

```
별도 path 분리
  → /inventory/stock 은 목록·검색용, /{sku_id} 는 상세 카드용
  → 응답 스키마가 달라 단일 endpoint 분기보다 명확

location_label 은 backend 제공
  → "{zone} / {section}" 포맷이 한 곳에 고정 → i18n/순서 변경도 backend 한 줄로 처리
  → FE 가 컴포넌트마다 다른 포맷 쓰는 일 차단
```

---

## 거부된 방향

```
capacity_status 필드 제거
  → 양수=초과, 음수=부족 의미로 일부 대시보드 차트에서 직접 사용 중
  → 하위 호환 위해 유지

location_label 을 frontend 산출
  → 포맷 일관성 보장 안 됨 (zone-section vs section-zone, 구분자 차이 등)
  → backend 산출로 단일화

supplier 컬럼 즉시 추가
  → DDL 변경 범위는 본 ADR 밖
  → 응답에 null 로 자리만 잡고 후속 작업에서 컬럼·시드 추가
```

---

## 의존 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| ADR-011 | display_name / standard_qty 명명 정합의 상위 결정 | 본 ADR 과 정합 유지 |
| `inventory_repo.find_sections` | section/zone denormalize 용 신규 쿼리 | BE (구현 완료) |
| supplier 컬럼 | skus 테이블 ALTER 필요 (후속) | BE/DBA |
