# ADR-021: Section Capacity/Status 집계 정책

## 날짜
2026-05-11

## 상태
확정

## 배경
GET /inventory/zones/{zone_id}/sections 및 단건 조회 구현 시
section 레벨의 capacity_rate, stock_status 계산 기준이 필요했음.
프론트엔드에서 section 카드 UI에 capacity bar와 status badge를
분리해서 표시하는 요구사항이 있었음.

## 결정
- total_qty: section 내 모든 SKU의 current_qty 합산
- standard_qty: section 내 모든 SKU의 standard_qty 합산
- capacity_rate: total_qty / standard_qty
  (standard_qty 합산이 0이면 0.0 반환)
- stock_status: section 내 SKU들의 stock_status 중 worst-case 승격
  심각도 순위: out_of_stock(0) > critical(1) > warning(2) > watch(3) > normal(4)
  overstock는 위험 승격 대상에서 제외 (normal과 동급 취급)

## 이유
- capacity_rate를 SKU별 평균이 아닌 합산 기준으로 한 이유:
  section 전체 공간 활용률을 직관적으로 표현하기 위함
- stock_status를 worst-case로 한 이유:
  운영자가 section 카드만 봐도 가장 위험한 상태를 즉시 인지 가능
- overstock 제외 이유:
  재고 과잉은 위험 상태가 아니므로 critical/warning 승격에 포함하면
  오탐 발생

## 영향 범위
- GET /inventory/zones/{zone_id}/sections
- GET /inventory/zones/{zone_id}/sections/{section_id}
- inventory_service.py: get_zone_sections, get_zone_section_detail
