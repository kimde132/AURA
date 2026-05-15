# ADR-035: refill-requests 복수 SKU 개별 수량 지정

## 날짜
2026-05-15

## 상태
확정

## 배경
기존 모델: `{ sku_ids: list[str], requested_qty: int, reason }`

문제:
- `requested_qty`가 요청한 모든 SKU에 동일하게 적용됨
- 실제 운영: SKU마다 현재 재고 부족량이 다름 → SKU별 독립 수량 지정 필요
- 프론트엔드 요청 형식이 이미 `items` 배열로 구현되어 불일치 발생 (W10)

## 결정

### 요청 모델 교체

기존:
```json
{ "sku_ids": ["sku-001", "sku-002"], "requested_qty": 10, "reason": "재고 부족" }
```

수정:
```json
{
  "items": [
    { "sku_id": "sku-001", "requested_qty": 5 },
    { "sku_id": "sku-002", "requested_qty": 10 }
  ],
  "reason": "재고 부족"
}
```

### 저장 방식
- 각 `items` 항목이 독립적인 `refill_requests` 행으로 저장
- SKU별 `requested_qty`는 `refill_requests.requested_qty` 컬럼에 개별 저장
- DDL에 `requested_qty INT NOT NULL` 이미 존재 → 컬럼 변경 없음

### overstock 검증
기존과 동일: `items` 내 각 `sku_id` 기준으로 재고 상태 확인.

## 거부된 대안
- `sku_ids + qty_map: dict` — 배열/딕셔너리 혼용, 프론트 정렬 보장 어려움
- `sku_ids` 유지 + 수량 별도 endpoint — 요청 2회 필요, 트랜잭션 복잡

## 이유
- SKU별 수량 지정이 실제 운영 요구사항과 일치
- 프론트엔드 기존 구현(`items` 배열)과 정합성 확보
- DDL 변경 없이 적용 가능 (컬럼 이미 존재)

## 영향 범위
- 클라우드 백엔드 `api/v1/inventory.py`: POST /inventory/refill-requests 요청 모델 변경
- 클라우드 백엔드 `models/inventory.py`: `RefillRequestCreate` 모델 교체
- 프론트엔드 `inventoryApi.js`: 기존 `items` 배열 형식과 일치, 변경 불필요
