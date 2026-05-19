# ADR-041: 재고 관리 기준값 방식 — 절대값 기반 전환

## 날짜
2026-05-16

## 상태
확정

## 배경

초기 설계에서는 SSS가 반환하는 변화량(depth delta)으로 재고를 갱신하는 방식이 검토되었다(`before_qty + delta → after_qty`). 그러나 다음 한계가 확인됨:
- depth 기반 수량 계산은 ADR-025에서 영구 폐기 (Depth Anything V2 Metric Indoor 실측 어려움 + 운영 현실성 부재).
- depth 없이 변화량을 정확히 산정할 방법이 없음. SSS는 전면 감지 결과(개수)를 반환하므로 절대값 기반이 자연스러움.
- ADR-025의 "한 층 진열 정책"이 확정되어 *전면 감지 수 = 실제 재고량*이 등가로 성립.

## 결정

### 절대값 기반 reconcile
- SSS가 반환하는 `scan_qty`(섹션·SKU·expiry_date 단위 절대 개수)와 DB의 `before_qty`(`batches.total_qty`)를 비교해 delta를 산정.
- `delta = scan_qty - before_qty`
  - `delta > 0` → `replenishment` 이벤트 (입고)
  - `delta < 0` → `picking` 이벤트 (출고)
  - `delta == 0` → 이벤트 미생성
- 이벤트는 `inventory_events` 컬렉션에 INSERT (절대값 추적 + 변화 사유 기록).
- `batches.total_qty`는 `scan_qty`로 갱신 (절대값 동기화).

### 초기 스캔 분기 (ADR-042 연계)
`sections.last_scanned_at IS NULL`인 섹션은 초기 스캔으로 판정:
- `batches` 초기화만 수행 (`scan_qty`를 그대로 넣음)
- `inventory_events`는 미생성 (INBOUND 폭발 방지)

### FEFO 위반 감지 유지 (ADR-013 연계)
- 절대값 전환 후에도 FEFO 피킹 위반 감지 로직(ADR-013)은 유지.
- `picking` 이벤트 발생 시 FEFO 순서 위반 여부 검증 (`expiry_date` 빠른 batch가 줄어들지 않고 늦은 batch가 줄어든 경우).
- `replenishment` 이벤트는 FEFO 준수 가정으로 검증 제외.

## 이유

- **depth 폐기로 인한 필연**: 변화량을 직접 측정할 방법이 없으므로 절대값 비교가 유일한 정확 산정.
- **한 층 진열 정책 전제**: ADR-025로 *전면 감지 수 == 재고량*이 보장되어 절대값 기반이 정확.
- **FEFO 유지**: 절대값 방식에서도 batch 단위 차감 추이를 보면 FEFO 위반 감지 가능. ADR-013 로직을 유지하는 게 일관성 ↑.

## 영향 범위

- `backend/app/services/internal_service.py` — `process_scan_result()` 본문 (`scan_qty` vs `before_qty` reconcile)
- `backend/app/repositories/inventory_repo.py` — batches 갱신, inventory_events INSERT
- MongoDB `inventory_events`, `batches` 스키마 (정형 변화 없음, 의미만 절대값 기반)
- ADR-013 FEFO 감지 로직 — picking 이벤트에 한해 검증 유지
- ADR-025 한 층 진열 정책 — 본 ADR의 전제 조건

## 관계
- ADR-013 (FEFO 위반 감지) → 본 ADR에서도 유지
- ADR-025 (한 층 진열) → 본 ADR의 전제
- ADR-042 (초기 스캔 정책) → 본 ADR의 분기 보강
- ADR-044 (batch 단위 유통기한별 확정) → 본 ADR의 reconcile 단위 세분화
