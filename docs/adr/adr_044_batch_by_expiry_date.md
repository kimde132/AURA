# ADR-044: batch 단위 — (section_id, sku_id, expiry_date)

## 날짜
2026-05-17

## 상태
확정 (2026-05-24 노트 추가 — expiry_date 출처 우선순위 명시)

> **2026-05-24 갱신 노트 — expiry_date 출처**
>
> 본 ADR이 `expiry_date`를 batch entry 키로 정의했으나, 그 값이 어디서 오는지는 명시 안 했음. v2 narrative에서 명확히:
>
> 1. **Primary (auto)** — `POST /internal/scan/result` 의 `ScanItem.expiry_date` ([backend/app/models/internal.py:17-29](../../backend/app/models/internal.py#L17-L29)). SSS가 박스의 GS1-128 (ADR-043) 또는 OCR로 expiry 읽어 응답에 포함. `process_scan_result`가 이 값으로 batch entry를 자동 등록/누적.
> 2. **Fallback (manual)** — `POST /inventory/inbound` 의 `expiry_date` 입력. SSS 다운/미등록 SKU/인식 실패 보정 경로에서만 사용. [page_layout_outline §02-4](../../frontend/docs/specs/page_layout_outline.md) 참조.
>
> 두 path 모두 같은 doc의 `batches[]` entry로 합쳐짐 (같은 expiry → qty 합산, 다른 expiry → 새 entry). v2 시연 narrative ([demo_scenario_v2.md](../demo/demo_scenario_v2.md))에서는 primary path만 사용.

## 배경

ADR-041 절대값 reconcile은 `(section_id, sku_id)` 단위로 batch 비교를 가정했으나, 다음 이슈가 드러났다:
- 같은 SKU가 같은 섹션에 들어와도 유통기한(expiry_date)이 다른 묶음은 별도로 관리되어야 FEFO 순서가 의미를 가짐.
- 입고 시점(`received_at`)은 스캔만으로 알 수 없으므로 batch의 unique key로 부적합. 반면 유통기한은 GS1-128 AI(17) 파싱으로 거의 항상 확보 가능 (ADR-043).

## 결정

### batch 단위 = (section_id, sku_id, expiry_date) — *임베디드 entry 단위*

본 ADR이 정의하는 "batch"는 **`batches` 도큐먼트 안의 `batches[]` 임베디드 배열 entry 단위**다. 도큐먼트 자체의 unique 키는 별개.

| 수준 | 단위 | 위치 |
|---|---|---|
| **MongoDB doc** | `(site_id, section_id, sku_id)` UNIQUE | `batches` 컬렉션 doc 한 행 |
| **임베디드 batch entry** | `(section_id, sku_id, expiry_date)` 논리 단위 | doc 안의 `batches[]` 배열 element |

즉:
- 한 섹션의 한 SKU = `batches` 컬렉션의 doc 1개
- 그 doc의 `batches[]` 안에 expiry_date별 entry 분리
- 같은 `expiry_date` 추가 입고 → 해당 entry의 `qty` 합산
- 다른 `expiry_date` 입고 → 새 entry 추가
- `expiry_date == null` 허용 (GS1-128이 아닌 일반 바코드 대응)

MongoDB 인덱스(`init-indexes.js`)는 doc 단위 unique `(site_id, section_id, sku_id)`만 강제하면 충분 — 임베디드 entry 분리는 BE reconcile 로직(`internal_service.process_scan_result`) 책임.

### 입고 시점 추적
- batch에는 `received_at` 같은 입고 시각 필드를 두지 않는다.
- 입고 시점은 `inventory_events`(replenishment 이벤트)로만 추적 — 시계열로 충분.
- 수동 입고(`POST /inventory/inbound`)는 운영자 입력으로 lot 번호까지 기록 가능 (선택 필드).

### FEFO 기준 강화 (ADR-013 연계)
- 본 ADR로 FEFO 기준이 `expiry_date`별 batch 단위로 명확해짐.
- ADR-013 FEFO 위반 감지는 expiry_date가 빠른 batch부터 차감되었는지를 본 ADR의 batch 단위로 판정.

## 이유

- **expiry_date는 항상 확보 가능**: ADR-043에 따라 GS1-128 AI(17) 파싱 + DD=00 → 월말일 변환으로 거의 모든 약품에서 유통기한 추출 가능. SSS expiry_date가 null이어도 바코드에서 자동 추출.
- **received_at은 스캔으로 알 수 없음**: 스캔 시점이 입고 시점과 일치한다고 가정할 수 없음 (이미 진열된 약품을 스캔할 뿐). batch의 정체성을 받침으로 부적합.
- **FEFO 의미가 명확해짐**: 같은 SKU라도 유통기한이 다른 묶음을 별도 관리해야 FEFO 위반을 감지할 수 있음.
- **ADR-043의 논리적 완성**: GS1-128 파싱으로 expiry_date를 확보하는 결정이 본 ADR의 unique key로 직접 활용됨.

## 영향 범위

- MongoDB `batches` 컬렉션 unique 인덱스 — `(site_id, section_id, sku_id, expiry_date)`로 확정 (null 허용)
- `backend/app/repositories/inventory_repo.py` — batches 조회·갱신 키 확장
- `backend/app/services/internal_service.py` — `process_scan_result()` reconcile에서 expiry_date별 묶음 처리
- ADR-013 FEFO 감지 — batch 단위 기준으로 갱신
- ADR-043 GS1-128 파싱 — 본 ADR의 데이터 공급원
- `POST /inventory/inbound` (수동 입고) — lot 번호 기록 가능

## 관계
- ADR-013 (FEFO 위반 감지) → 본 ADR의 batch 단위로 기준 강화
- ADR-041 (절대값 reconcile) → 본 ADR로 reconcile 단위 세분화
- ADR-043 (GS1-128 파싱) → 본 ADR의 데이터 공급원
