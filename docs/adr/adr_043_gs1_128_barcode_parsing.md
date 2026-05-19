# ADR-043: GS1-128 바코드 파싱 — GTIN + expiry_date 추출

## 날짜
2026-05-17

## 상태
확정

## 배경

ADR-044가 batch unique key에 `expiry_date`를 포함시키려면 모든 스캔에서 유통기한이 거의 항상 확보되어야 한다. 그러나 SSS 응답의 `expiry_date` 필드가 `null`로 오는 케이스가 다수 확인됨:
- SSS OCR 모듈이 유통기한 텍스트 인식에 실패하는 경우
- 라벨 텍스트가 가려지거나 흐릿한 경우

다행히 약품 바코드는 **GS1-128 표준**을 따르는 경우가 많아, 바코드 문자열 자체에 GTIN과 유통기한 정보가 인코딩되어 있다 (Application Identifier 기반).

## 결정

### GS1-128 Application Identifier 파싱
바코드 문자열에서 다음을 추출하는 헬퍼 함수 도입:

#### `_extract_gtin(barcode: str) -> str | None`
- **AI(01) GTIN 14자리** 추출.
- `(01)` 직후 14자리 숫자를 GTIN으로 인식.
- SKU 매핑 키 (`skus.barcode`와 비교)로 사용.

#### `_extract_expiry(barcode: str) -> str | None`
- **AI(17) YYMMDD** → `YYYY-MM-DD` 변환.
- `(17)` 직후 6자리 숫자를 유통기한으로 해석.
- YY는 2000년대로 가정 (예: `260828` → `2026-08-28`).
- **DD=00 케이스는 해당 월의 말일로 변환** (예: `260800` → `2026-08-31`). 일부 제조사 관행 대응.

### SSS expiry_date 우선, fallback은 바코드 파싱
- SSS가 `expiry_date` 채워서 응답하면 그 값 우선.
- `expiry_date is None`이고 `barcode`가 GS1-128 패턴이면 `_extract_expiry()` 호출해 자동 추출.
- 둘 다 실패하면 `expiry_date=null`로 저장 (ADR-044 batch unique key는 null 허용).

## 이유

- **ADR-044의 필수 공급원**: batch가 `(section_id, sku_id, expiry_date)`로 묶이려면 expiry_date 확보가 필수. SSS만으로 부족할 때 바코드 자체에서 추출.
- **GS1-128 표준 활용**: 약품 산업에서 GS1-128은 사실상 표준. 바코드를 한 번 읽었다면 GTIN과 유통기한을 함께 확보 가능 — SSS의 별도 OCR 실패에 의존하지 않아도 됨.
- **DD=00 변환**: 실 데이터에서 DD를 00으로 표기하는 제조사가 있음 ("이 달 말까지 유효"의 의미). 운영 시 OCR 오인이 아닌 정상 케이스로 인식해야 데이터 손실 없음.

## 영향 범위

- `backend/app/services/internal_service.py` — `_extract_gtin()`, `_extract_expiry()` 헬퍼 함수 + scan item 처리에서 호출
- `backend/app/repositories/inventory_repo.py` — batches upsert 시 expiry_date 자동 추출값 활용
- ADR-044 batch unique key에 expiry_date 항상 확보 (null 허용)
- ADR-013 FEFO 감지 — expiry_date 확보율 ↑로 FEFO 정확도 ↑

## 관계
- ADR-044 (batch 단위 유통기한별) → 본 ADR의 데이터 공급원 역할
- ADR-013 (FEFO 감지) → 본 ADR로 expiry_date 확보율 ↑
- ADR-041 (절대값 reconcile) → 본 ADR의 expiry_date가 reconcile 단위 결정에 사용
