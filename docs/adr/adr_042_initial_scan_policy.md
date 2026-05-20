# ADR-042: 초기 스캔 정책 — last_scanned_at 기준

## 날짜
2026-05-16

## 상태
확정

## 배경

ADR-041로 재고 갱신을 절대값 reconcile로 전환한 직후 다음 문제가 드러났다:
- 시스템 도입 초기에 모든 섹션이 *첫 스캔*이라 `before_qty=0` → `scan_qty=N` → `delta=N`으로 처리됨.
- 결과적으로 첫 스캔 한 번에 모든 SKU·모든 batch가 **INBOUND(replenishment) 이벤트**로 기록 → `inventory_events` 컬렉션 폭발, 알림 발송 폭발, 통계 왜곡.
- 실제 운영 의미("창고에 N개 들어왔다")가 아니라 단순 *초기 데이터 진입*인데 시스템이 입고로 오인.

## 결정

### 초기 스캔 판정 — `sections.last_scanned_at IS NULL`
- MySQL `sections.last_scanned_at` 컬럼을 정본 기준으로 사용.
- 처음 스캔되는 섹션은 `last_scanned_at IS NULL` 상태.
- 정상 스캔이 한 번이라도 끝나면 해당 섹션의 `last_scanned_at`을 갱신해 이후는 일반 reconcile 흐름으로 진입.

### 초기 스캔 처리
`last_scanned_at IS NULL`인 섹션의 스캔 결과:
1. **`batches` 컬렉션 초기화만** — `scan_qty`를 그대로 `total_qty`로 INSERT (또는 upsert)
2. **`inventory_events` 미생성** — replenishment 이벤트 SKIP (INBOUND 폭발 방지)
3. **`sections.last_scanned_at` 갱신** — 현재 시각으로 SET

### 이후 스캔
- `last_scanned_at IS NOT NULL`인 섹션은 ADR-041 절대값 reconcile 정상 흐름.
- `scan_qty vs before_qty(batches.total_qty)` 비교 → delta → picking/replenishment 이벤트 생성.

## 이유

- **운영 의미 일치**: 시스템 도입 시점의 초기 데이터 진입은 입고가 아님. INBOUND 이벤트로 기록하는 것은 의미 왜곡.
- **알림 폭발 방지**: 첫 스캔에서 모든 batch가 INBOUND 알림으로 발송되면 운영자 알림 피로 + 정작 중요한 알림이 묻힘.
- **통계 정확도**: `analytics/consumption`, `dashboard/inbound` 같은 KPI가 첫 스캔 데이터로 왜곡되지 않음.
- **단순 판정**: `last_scanned_at`이라는 단일 컬럼 NULL 체크로 명확 — 별도 플래그·설정 불필요.

## 영향 범위

- `infra/mysql/init/01_ddl.sql` — `sections.last_scanned_at DATETIME NULL` 컬럼 (NULL = 초기 스캔 판정)
- `backend/app/services/internal_service.py` — `process_scan_result()`에서 분기:
  - `last_scanned_at IS NULL` → batches 초기화만, last_scanned_at SET
  - 그 외 → ADR-041 절대값 reconcile
- `backend/app/repositories/inventory_repo.py` — `get_section_last_scanned_at()`, `update_section_last_scanned_at()`

## 관계
- ADR-041 (재고 절대값 reconcile) → 본 ADR의 전제. 본 ADR은 절대값 흐름의 첫 진입 케이스 보완.
- ADR-044 (batch 단위 유통기한별) → 본 ADR의 batches 초기화는 batch unique key 기준으로 들어감.
