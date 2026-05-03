# AURA Metric Definitions

이 문서는 AURA 화면에서 사용하는 주요 운영 지표, 상태 판정 기준, 표시 용어를 한곳에 모아 정리합니다.

페이지별 화면 구성은 `page_layout_outline.md`, 페이지별 데이터 필드는 `page_data_requirements.md`, 화면별 설명은 `wireframe_data_specification.md`에서 관리합니다. 이 문서는 그중에서도 여러 화면에서 반복 사용되는 기준 수치와 용어의 단일 기준 문서입니다.

## 1. Capacity 정의

`Capacity`는 물리적 최대 적재량 대비 사용률이 아니라, 현재 재고가 기준 수량인 `baselineQty` 대비 얼마나 충분하거나 부족한지를 보여주는 운영 지표입니다.

즉 Capacity는 아래 질문에 답합니다.

- 기준 수량 대비 현재 재고가 충분한가?
- 몇 개 SKU가 기준 미달인가?
- 총 몇 개가 부족한가?
- 어떤 SKU가 운영자가 확인해야 할 상태인가?

## 2. Capacity 관련 용어

| 용어 | 의미 | 화면 노출 권장 여부 |
|---|---|---|
| `currentQty` | 현재 재고 수량 | 내부/화면 모두 사용 |
| `baselineQty` | SKU별 기준 수량. Alert Settings에서 설정 | 내부 기준명으로 사용 |
| `capacityRate` | `currentQty / baselineQty` | 화면 노출 가능 |
| `capacityDelta` | `currentQty - baselineQty` | 화면 노출 가능 |
| `shortageQty` | `max(baselineQty - currentQty, 0)` | 화면 노출 가능 |
| `belowTargetSkuCount` | 기준 수량보다 적은 SKU 수 | 화면/API 전달용 필드명으로 사용 |
| `totalShortageQty` | 기준 수량 대비 총 부족 수량 | 화면 노출 가능 |

## 3. 화면 표시 용어 추천

화면에서는 `below baseline`이라는 표현이 다소 내부 데이터명처럼 보일 수 있습니다. 사용자가 바로 이해하기 쉬운 운영 용어로 바꾸는 것을 권장합니다.

### 상태 라벨 후보

| 기존 표현 | 추천 표현 | 사용 맥락 |
|---|---|---|
| Below baseline | Below target | 기준 수량보다 부족한 상태를 가장 직관적으로 표현 |
| Below baseline | Under target | 기준 미달을 짧게 표현 |
| Below baseline | Needs refill | 현장 관리자가 조치해야 하는 품목 |
| Below baseline | Refill needed | 보충 필요 상태 |
| Below baseline | Stock gap | 기준 대비 차이를 강조 |
| Below baseline | Low coverage | 기준 충족률이 낮음을 강조 |

권장 기본안:

```text
Below target
```

이유:

- `baseline`보다 사용자 친화적입니다.
- `target`은 기준 수량이라는 의미를 전달하기 쉽습니다.
- 경고/심각 상태와 함께 쓰기 좋습니다.

예시:

```text
Aspirin 500mg
32 below target
```

```text
Capacity
76% vs target
8 SKUs below target
124 units short
```

### 페이지별 추천 용어

| 위치 | 추천 표현 |
|---|---|
| Dashboard Capacity 카드 | `Capacity`, `76% vs target`, `8 SKUs below target` |
| Stock Watchlist | `32 below target`, `Needs refill`, `Critical shortage` |
| SKU Detail 상태 배지 | `Below target`, `Critical`, `Normal` |
| Alert List Type | `Stock Shortage` |
| Alert Settings 컬럼 | `Target Qty` 또는 `Baseline Qty` |

화면에서는 `Target Qty`를 쓰고, 데이터 필드에서는 `baselineQty`를 유지하는 방식이 가장 실용적입니다.

```text
화면 표시: Target Qty
데이터 필드: baselineQty
```

## 4. Capacity 계산 기준

### SKU 단위

```text
capacityRate = currentQty / baselineQty
capacityDelta = currentQty - baselineQty
shortageQty = max(baselineQty - currentQty, 0)
```

예시:

| SKU | baselineQty | currentQty | capacityRate | capacityDelta | 상태 |
|---|---:|---:|---:|---:|---|
| Aspirin 500mg | 500 | 600 | 120% | +100 | Normal |
| Tylenol ER | 500 | 400 | 80% | -100 | Watch |
| Cefixime 100mg | 500 | 250 | 50% | -250 | Warning |
| Metformin 500mg | 500 | 50 | 10% | -450 | Critical |
| Syringe 5ml | 500 | 0 | 0% | -500 | Out of Stock |

### Scope 단위

Dashboard처럼 여러 SKU를 묶어서 보여줄 때는 Scope 전체 기준으로 계산합니다.

```text
capacityCoverage = sum(currentQty) / sum(baselineQty)
baselineCoverage = sum(min(currentQty, baselineQty)) / sum(baselineQty)
belowTargetSkuCount = count(sku where currentQty < baselineQty)
totalShortageQty = sum(max(baselineQty - currentQty, 0))
```

권장 기본 지표:

```text
Capacity
├─ capacityCoverage
├─ belowTargetSkuCount
└─ totalShortageQty
```

`capacityCoverage`는 기준 수량보다 초과된 재고도 반영합니다. 따라서 100%를 초과할 수 있습니다. 초과 상태는 아래처럼 별도 문구로 보여주는 것이 좋습니다.

```text
112% vs target
240 units above target
```

## 5. 상태 판정 기준

초기 표준 예시는 아래와 같습니다. 실제 운영에서는 SKU별 소비 속도, 품목 중요도, 발주 리드타임에 따라 조정할 수 있습니다.

| 상태 | 조건 예시 | 의미 | 화면 색상 |
|---|---|---|---|
| Normal | `capacityRate >= 1.0` | 기준 수량 이상 확보 | Green |
| Watch | `0.8 <= capacityRate < 1.0` | 기준보다 조금 부족하지만 즉시 조치 대상은 아님 | Blue/Gray |
| Warning | `0.2 <= capacityRate < 0.8` | 기준 대비 부족. 보충 검토 필요 | Orange |
| Critical | `0 < capacityRate < 0.2` | 기준 대비 심각한 부족. 우선 조치 필요 | Red |
| Out of Stock | `currentQty = 0` | 재고 없음 | Red 강조 |

예시:

```text
baselineQty = 500
currentQty = 400
capacityRate = 80%
capacityDelta = -100
status = Watch
```

```text
baselineQty = 500
currentQty = 250
capacityRate = 50%
capacityDelta = -250
status = Warning
```

```text
baselineQty = 500
currentQty = 50
capacityRate = 10%
capacityDelta = -450
status = Critical
```

## 6. Alert / Notice 기준

Capacity 기반 알림은 재고 운영 화면에서 관리자가 확인해야 할 업무 항목으로 사용합니다.

| 알림 유형 | 조건 예시 | 설명 |
|---|---|---|
| Below Target | `currentQty < baselineQty` | 기준 수량 미달 |
| Low Capacity | `capacityRate < 0.8` | 기준 대비 80% 미만 |
| Critical Capacity | `capacityRate < 0.2` | 기준 대비 20% 미만 |
| Out of Stock | `currentQty = 0` | 재고 없음 |
| Refill Candidate | 반복적으로 기준 미달 또는 빠른 소진 | Operational Stats에서 보충 후보로 표시 |

Stock Watchlist는 아래 순서로 정렬하는 것을 권장합니다.

1. Critical 또는 Out of Stock
2. `shortageQty`가 큰 SKU
3. `capacityRate`가 낮은 SKU
4. 반복적으로 기준 미달이 발생한 SKU

## 7. 상태값과 조치 문구의 관계

`Critical`은 시스템이 정렬, 필터, 우선순위 판단에 사용하는 상태값입니다. 사용자가 화면에서 바로 이해해야 하는 조치 문구는 `Refill needed`, `Urgent refill`, `Needs review`처럼 별도로 둡니다.

즉, `Critical` 하나로 모든 의미를 통일하지 않습니다.

```text
status = normal | watch | warning | critical | out_of_stock
actionLabel = monitor | needs_review | refill_needed | urgent_refill
alertType = stock_shortage | refill_candidate | validity_risk | device_issue | abnormal_access
priority = low | medium | high | critical
```

### 재고 상태와 조치 문구 예시

| 기준 | 상태값 | 화면 문구 | 사용자가 이해해야 하는 의미 | Alert 필터 의미 |
|---|---|---|---|---|
| `capacityRate >= 1.0` | `normal` | Normal | 기준 수량 이상으로 충분함 | 기본 알림 제외 |
| `0.8 <= capacityRate < 1.0` | `watch` | Below target | 기준보다 조금 부족하므로 관찰 필요 | Stock Watchlist 낮은 우선순위 |
| `0.2 <= capacityRate < 0.8` | `warning` | Needs review | 보충 검토가 필요함 | Alert List에서 High 또는 Medium |
| `0 < capacityRate < 0.2` | `critical` | Refill needed | 기준 대비 매우 부족하여 보충이 필요함 | Critical 필터에서 우선 확인 |
| `currentQty = 0` | `out_of_stock` | Urgent refill | 재고가 없어 즉시 보충 필요 | Critical 필터 최상단 |

따라서 운영자는 Alert List에서 `priority = critical` 또는 재고 상태 `critical/out_of_stock`만 필터링하여 주문 또는 보충이 시급한 항목을 빠르게 확인할 수 있습니다.

Dashboard의 Stock Watchlist는 이 중 재고 기준과 직접 연결된 항목만 요약합니다. Validity Risk, Device Issue, Abnormal Access는 Alerts에는 포함되지만 Stock Watchlist의 핵심 항목에서는 제외합니다.

## 8. 재고 데이터와 모니터링 데이터 분리

Capacity는 재고 운영 화면의 데이터입니다. OAK-D, Plotter, camera heartbeat, stream status 같은 장비 원시 상태와 섞지 않습니다.

| 영역 | 데이터 성격 | 예시 |
|---|---|---|
| 재고 화면 | 운영자가 재고 상태를 판단하는 데이터 | currentQty, baselineQty, capacityRate, shortageQty, alertStatus |
| 모니터링 화면 | 장비/AI 담당자가 시스템 상태를 판단하는 데이터 | cameraId, streamStatus, heartbeat, fps, latency, xMm, yMm, zMm |

같은 사건에서 출발하더라도 재고 화면에는 조치가 필요한 알림으로, 모니터링 화면에는 원시 로그/장비 상태로 보여줍니다.
