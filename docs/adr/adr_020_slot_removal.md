# ADR-020: slot 개념 제거 및 section 단위 재고 관리

- **상태**: 확정
- **날짜**: 2026-05-11

## 배경

`slot`(선반의 물리적 칸) 단위로 재고를 관리하도록 초기 설계됐으나, 실 구현·연동 과정에서
세 가지 어긋남이 누적됐다.

```
1. 물리적 칸 단위 감지 불가
   - 플로터 depth 카메라로 선반을 스캔하면 칸 경계가 명확히 잡히지 않음
   - 같은 SKU 의 여러 박스가 한 슬롯에 쌓여있을 때 칸 단위 절단선이 안 나옴
   - "slot" 이라는 데이터 모델만 남고 실제로는 칸 단위로 측정한 적이 없음

2. 기업 분석 서버도 section 단위 결과 반환
   - `docs/api/legacy/enterprise_integration_spec.md` 기준 분석 서버는 section 단위 응답
   - target_slot_id 등 일부 슬롯스러운 필드명이 있었으나 실제로는
     "스캔 시 감지 항목의 임시 ID (item_id)" 로 의미가 잡힘
   - slot 과 item_id 가 다른 개념인데 동일 용어로 혼용됐음

3. Frontend 는 이미 slot_id 사용 0건
   - ADR-011 / ADR-018 의 "화면 최소 단위 = section" 정책에 따라 frontend
     src 코드에는 slot_id 흔적이 없음
   - Backend 응답만 slot_id 를 노출 중 — 양쪽 정합 비대칭
```

실 데이터가 아직 없는 시점이므로 **마이그레이션 부담 없이 일괄 제거**가 가능하다.

---

## 결정 1. slots 테이블 제거 + section_id 가 재고 관리 최소 단위

### 결정

**`slots` MySQL 테이블 삭제, 모든 `slot_id` 참조를 `section_id` 로 통일**

```
공간 계층:
  Zone → Section → Batch        (slot 레이어 제거)

재고 관리 최소 단위:
  section (이전: slot)

플로터 담당 단위 / 타이머 단위:
  section (ADR-014, ADR-015 와 일치)

화면 최소 단위:
  section (ADR-011, ADR-018 과 일치 — 변경 없음)
```

### 영향 범위

```sql
-- DDL 변경
DROP TABLE slots;

ALTER TABLE capacity_settings
  DROP COLUMN slot_id,
  ADD COLUMN section_id VARCHAR(36) NULL AFTER sku_id,
  ADD FOREIGN KEY (section_id) REFERENCES sections(section_id),
  -- UNIQUE: (site_id, sku_id, slot_id) → (site_id, sku_id, section_id)
;
```

```
MongoDB batches 컬렉션 키:
  (site_id, slot_id, sku_id)  →  (site_id, section_id, sku_id)

MongoDB inventory_events / scan_logs / scan_items:
  slot_id 필드 제거 → section_id 사용

Redis 키:
  stock_status:{site_id}:{sku_id}:{slot_id}
  →  stock_status:{site_id}:{sku_id}:{section_id}
```

### 이유

```
도메인 정합
  → 플로터 측·분석 서버·frontend 모두 section 단위로 동작
  → backend 만 slot 을 들고 있는 비대칭 해소

검증 가능한 모델만 유지
  → 비즈니스 가치를 만들 수 없는 추상화는 부채
  → "측정 못 하는 단위" 는 데이터 모델에 둘 가치 없음
```

---

## 결정 2. item_id 도입 — 분석 서버 스캔 항목 임시 ID

### 결정

**`item_id` 를 분석 서버 응답 페이로드의 항목 식별자로 정식 채택. scan_items 컬렉션에 저장**

```
용어 정리:
  item_id = 분석 서버가 1회 스캔 응답에서 감지 항목마다 부여하는 임시 ID
            (스캔 세션 내 고유, 영구 키 아님)
  retry 시 → target_item_id 로 어느 항목을 재촬영할지 지정

기존 용어 매핑:
  target_slot_id  →  target_item_id   (ScanResultRequest 의 retry 대상)
```

### 모델 영향

```python
# models/internal.py
class SlotResult(BaseModel):
    section_id: str               # 어느 섹션의 항목인지 (구 slot_id)
    item_id: int | None = None    # 스캔 응답 내 임시 식별자
    barcode: str | None = None
    ocr_text: str | None = None
    ...

class ScanResultRequest(BaseModel):
    target_item_id: int | None = None   # 구 target_slot_id
    slot_results: list[SlotResult] = []
    slot_depth: list[SlotDepth] = []    # section 단위 depth
```

### 이유

```
용어 분리
  → slot (물리 칸, 제거됨) vs item (스캔 항목, 분석 서버 임시 ID)
  → 두 개념이 다름에도 동일 명칭으로 섞여있던 혼란 해소

retry 흐름 명시
  → 분석 서버가 next_action=RETRY 응답 시 어떤 item 인지 명확
  → target_item_id 가 retry 의 1차 키
```

---

## 결정 3. 마이그레이션 없음 — 실 데이터 부재로 일괄 적용

### 결정

**기존 데이터에 대한 별도 마이그레이션 스크립트 없이 DDL + 코드만 변경**

```
근거
  → 운영 데이터가 아직 들어가지 않은 상태
  → seed/test 데이터만 존재 — DDL/seed 재실행으로 충분

배포 절차
  1. backend 컨테이너 재배포 (코드 변경)
  2. MySQL: 기존 DB 드롭 후 init 스크립트 재실행
  3. MongoDB: 기존 컬렉션 드롭 후 init-indexes.js 재실행
  4. Redis: FLUSHDB
```

### 이유

```
타이밍 최적
  → 실 데이터 누적 후엔 마이그레이션 비용·위험 급증
  → 지금이 비파괴적으로 정리할 마지막 기회

ADR-019 의 alerts status 마이그레이션과 차이
  → 그때는 일부 도큐먼트가 이미 존재하여 변환 스크립트 필요
  → 본 ADR 은 그 단계 이전 상태에서 일괄 정리
```

---

## 거부된 방향

```
slot 유지 (현행 보존)
  → depth 카메라로 칸 구분 불가 → 비즈니스 근거 없음
  → frontend/분석 서버와의 비대칭만 영구 부채로 남음

점진적 제거 (Post-MVP 로 이연)
  → 실 데이터 누적 후엔 마이그레이션 비용 증가
  → 추후 ADR 정정·롤백 부담만 커짐

slot_id 별칭 유지 (응답에 둘 다 노출)
  → 두 키가 같은 값이면 혼란만 가중
  → frontend 가 이미 slot_id 미사용이므로 별칭 가치 없음
```

---

## 의존 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| ADR-011 / ADR-018 | "화면 최소 단위 = section" 정책의 데이터 모델 정합 | 본 ADR 과 정합 |
| ADR-014 / ADR-015 | section 단위 플로터 담당 / 타이머 — 데이터 모델도 section 으로 통일 | 본 ADR 과 정합 |
| `docs/api/legacy/enterprise_integration_spec.md` | item_id 정의 (스캔 임시 ID) 원천 | 외부 명세 (legacy) |
| `infra/mysql/init/01_ddl.sql` | slots DROP + capacity_settings 컬럼 변경 | 본 ADR 에서 수행 |
| `infra/mongodb/init-indexes.js` | batches/inventory_events/scan_logs 인덱스 변경 | 본 ADR 에서 수행 |
| `backend/app/**/*.py` | 약 20개 파일 slot_id → section_id (인터페이스·서비스·repo·모델·API) | 본 ADR 에서 수행 |
