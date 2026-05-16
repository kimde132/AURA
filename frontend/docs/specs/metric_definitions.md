# AURA Metric Definitions

이 문서는 AURA 화면에서 사용하는 주요 운영 지표, 상태 판정 기준, 표시 용어를 한곳에 모아 정리합니다.

페이지별 화면 구성과 화면 이동 파라미터는 `page_layout_outline.md`, 페이지별 데이터 필드와 API 후보는 `page_data_requirements.md`에서 관리합니다. 이 문서는 그중에서도 여러 화면에서 반복 사용되는 기준 수치와 용어의 단일 기준 문서입니다.

## 1. Capacity 정의

`Capacity`는 물리적 최대 적재량 대비 사용률이 아니라, 현재 재고가 기준 수량인 `baselineQty` 대비 얼마나 충분하거나 부족한지를 보여주는 운영 지표입니다. 화면에서 기준 수량을 표시할 때는 `Target Qty`보다 `Standard Qty` 또는 `Capacity Standard`를 우선합니다.

### 비즈니스 맥락 (고객사 PoC 협의 기반)

- **창고업 관점에서 보유 공간 자체가 비용**입니다. 따라서 Capacity는 부족뿐 아니라 **초과도 운영 비용 신호**입니다 (스페이스 점유 비용 + 의약품 도메인의 경우 expiry risk 추가).
- **`capacityDelta = 0` (현재 재고 = baseline) 이 최적 상태**입니다. 부족(`capacityDelta < 0`)과 초과(`capacityDelta > 0`)는 **양방향 모두 운영 의사결정 입력값**이며, Dashboard와 SKU 화면에서 둘 다 표시합니다.
- baseline은 PoC 시점에 수작업 전수조사로 입력되는 기준 수량입니다 (`page_data_requirements_checklist.md` §0.2 "MVP 운영 가정"). MVP 핵심 목표는 baseline 대비 **변화량(입출고) 추적**입니다.

즉 Capacity는 아래 질문에 답합니다.

- 기준 수량 대비 현재 재고가 충분한가? 또는 초과되어 있는가?
- 몇 개 SKU가 기준 미달인가? 몇 개 SKU가 기준 초과인가?
- 총 몇 개가 부족한가? 총 몇 개가 초과인가?
- 어떤 SKU가 운영자가 확인해야 할 상태인가?

## 2. Capacity 관련 용어

| 용어 | 의미 | 화면 노출 권장 여부 |
|---|---|---|
| `currentQty` | 현재 재고 수량 | 내부/화면 모두 사용 |
| `baselineQty` | SKU별 기준 수량. Alert Settings에서 설정 | 내부 기준명으로 사용 |
| `capacityRate` | `currentQty / baselineQty` | 화면 노출 가능 |
| `capacityDelta` | `currentQty - baselineQty` | 화면 노출 가능 |
| `shortageQty` | `max(baselineQty - currentQty, 0)` | 화면 노출 가능 |
| `belowStandardSkuCount` | 기준 수량보다 적은 SKU 수 | 화면/API 전달용 필드명으로 사용 |
| `totalShortageQty` | 기준 수량 대비 총 부족 수량 | 화면 노출 가능 |

## 3. 화면 표시 용어 추천

화면에서는 `baseline`을 노출하지 않습니다. `Target Qty`도 목표 판매량이나 목표 주문량처럼 읽힐 수 있으므로, v2 기본 라벨은 `Standard Qty` 또는 `Capacity Standard`로 둡니다.

### 권장 기본안

```text
Standard Qty
Capacity
Below standard
Low capacity
Refill needed
Above standard
```

이유:

- `Standard Qty`는 사용자가 설정한 기준 수량이라는 의미가 분명합니다.
- `Capacity`는 물리적 적재율이 아니라 기준 수량 대비 현재 재고 상태로 설명합니다.
- `Refill needed`는 상태값이 아니라 사용자가 취해야 할 조치 문구로 유지합니다.
- `Above standard`는 `overstock` 상태(rate > 1.05)의 화면 표시 라벨입니다. `Below standard`와 짝을 이뤄 양방향 표기를 일관되게 합니다.

예시:

```text
Aspirin 500mg
32 below standard
```

```text
Capacity
76% vs standard
8 SKUs below standard
```

### 페이지별 추천 용어

| 위치 | 추천 표현 |
|---|---|
| Dashboard Capacity 카드 | `Capacity`, `76% vs standard`, `8 SKUs below standard` — 라벨 / 큰 숫자+인라인 보조 문구 / 하단 보조 문장 3줄 구조 |
| Stock Watchlist (Dashboard 카드) | `Capacity 76% vs standard`, `3 urgent`, `8 below standard`. urgent는 critical + out_of_stock, below standard는 urgent + warning. row 후보는 out_of_stock / critical / warning을 긴급도순 제한 노출. watch는 첫 화면 제외. overstock 카운트는 본 카드 표시 X. [View All →]은 alertType=stock_shortage + stockStatus 필터/정렬로 05 진입 |
| SKU Detail 상태 배지 | `Below standard`, `Low capacity`, `Refill needed`, `Above standard`, `Normal` |
| Alert List Type | `Stock Shortage` (MVP). `Overstock`은 Post-MVP |
| Alert Settings 컬럼 | `Standard Qty` 또는 `Capacity Standard` |

화면에서는 `Standard Qty` 또는 `Capacity Standard`를 쓰고, 내부 계산 필드에서는 `baselineQty`를 유지합니다. API/Mock에서 화면 표시용 별칭이 필요하면 `standardQty`를 사용할 수 있습니다.

```text
화면 표시: Standard Qty
화면/API 별칭: standardQty
데이터 필드: baselineQty
```

## 4. Capacity 계산 기준

> **`capacityDelta = 0` 이 최적 상태**입니다. 음수(부족)는 보충 신호이고, 양수(초과)는 스페이스 비용 / expiry risk 신호입니다. UI는 두 방향을 모두 표시합니다.

### SKU 단위

```text
capacityRate = currentQty / baselineQty
capacityDelta = currentQty - baselineQty
shortageQty = max(baselineQty - currentQty, 0)
excessQty   = max(currentQty - baselineQty, 0)
```

예시:

| SKU | baselineQty | currentQty | capacityRate | capacityDelta | 상태 |
|---|---:|---:|---:|---:|---|
| Aspirin 500mg | 500 | 600 | 120% | +100 | Overstock |
| Vitamin C 1g | 500 | 510 | 102% | +10 | Normal |
| Acetaminophen | 500 | 490 | 98% | -10 | Normal |
| Tylenol ER | 500 | 400 | 80% | -100 | Watch |
| Cefixime 100mg | 500 | 250 | 50% | -250 | Warning |
| Metformin 500mg | 500 | 50 | 10% | -450 | Critical |
| Syringe 5ml | 500 | 0 | 0% | -500 | Out of Stock |

### Scope 단위

Dashboard처럼 여러 SKU를 묶어서 보여줄 때는 Scope 전체 기준으로 계산합니다.

```text
capacityCoverage = sum(currentQty) / sum(baselineQty)
standardCoverage = sum(min(currentQty, baselineQty)) / sum(baselineQty)
belowStandardSkuCount = count(sku where stockStatus in {watch, warning, critical, out_of_stock})
dashboardBelowStandardCount = count(sku where stockStatus in {warning, critical, out_of_stock})
aboveStandardSkuCount = count(sku where stockStatus = overstock)
totalShortageQty = sum(max(baselineQty - currentQty, 0))
totalExcessQty   = sum(max(currentQty - baselineQty, 0))
```

권장 기본 지표:

```text
Capacity
├─ capacityCoverage
├─ belowStandardSkuCount
├─ aboveStandardSkuCount
├─ totalShortageQty
└─ totalExcessQty
```

`capacityCoverage`는 기준 수량보다 초과된 재고도 반영합니다. 따라서 100%를 초과할 수 있습니다. 다만 MVP Dashboard Capacity 카드는 부족 측 KPI를 우선 표시하고, 초과 측은 SKU List의 `stockStatus=overstock` 필터 또는 Post-MVP overstock 검토 흐름에서 다룹니다.

```text
부족 측: 76% vs standard
        8 SKUs below standard

초과 측: 112% vs standard
        2 SKUs above standard
        240 units above standard
```

Dashboard MVP 표시:

```text
Capacity
76% vs standard
8 SKUs below standard
```

Dashboard Capacity 카드의 `8 SKUs below standard`는 `dashboardBelowStandardCount` 기준입니다. 즉 `warning + critical + out_of_stock`을 포함하고, `watch`는 관찰 단계라 첫 화면 Capacity/Stock Watchlist 요약에서는 제외합니다. SKU List / Alert List 상세 필터에서는 `watch`를 별도로 확인할 수 있습니다.

`totalShortageQty`는 계산 필드로 유지하되 Dashboard 첫 화면의 Capacity KPI 기본 문구에는 표시하지 않습니다. 부족 총량은 Operational Stats 또는 Stock Watchlist row 상세에서 `450 short`처럼 SKU 단위 행동 문구로 노출합니다.

## 5. 상태 판정 기준

초기 표준 예시는 아래와 같습니다. **MVP 기본값**이며, **SKU별 / 카테고리별 운영 설정 조정은 Post-MVP**에서 도입합니다 (`pending §3.8`).

| 상태 | 조건 (MVP 기본값) | 의미 | 화면 색상 |
|---|---|---|---|
| Out of Stock | `currentQty = 0` | 재고 없음 | Red 강조 |
| Critical | `0 < capacityRate < 0.2` | 기준 대비 심각한 부족. 우선 조치 필요 | Red |
| Warning | `0.2 <= capacityRate < 0.7` | 기준 대비 부족. 보충 검토 필요 | Orange |
| Watch | `0.7 <= capacityRate < 0.95` | 기준보다 조금 부족. 추이 확인 필요 | Yellow / muted orange |
| Normal | `0.95 <= capacityRate <= 1.05` | 기준 수량 ±5% 이내 (운영 허용 범위, 최적) | Green |
| Overstock | `capacityRate > 1.05` | 기준 초과. 스페이스 비용 / 의약품 expiry risk 신호 | Orange |

### 임계값 근거 (`warning` / `normal` / `overstock` 구간)

- **`overstock` 임계값 1.05 (5%)** — Pharma WMS 도메인의 재고 정확도 KPI 표준 임계값. 의약품처럼 유통기한이 민감한 품목은 5% 초과부터 expiry risk를 동반하므로 조기 감지가 필요합니다. 일반 소매(FMCG)는 보통 10% (1.10)을 쓰지만, AURA 고객사 도메인이 의약품 중심이라 더 보수적인 5%를 채택합니다.
- **`normal` 구간 `0.95 ~ 1.05`** — 카메라 인식 오차 + 물류센터 운영 현실(정확히 baseline 100% 유지가 어려움)을 고려한 ±5% 허용 범위. capacityDelta = 0이 이상적이지만, 운영에서는 이 범위 내면 "정상"으로 봅니다.
- **`watch` 구간 `0.7 ~ 0.95`** — `warning`을 0.2~0.95 전체로 두면 범위가 너무 넓어 운영자가 모두 같은 부족 신호로 받아들일 수 있습니다. `watch`는 아직 즉시 보충 액션보다는 관찰 / 추이 확인이 필요한 구간으로 분리합니다.
- **`warning` 상한 0.7** — 기준 대비 70% 미만부터 보충 검토가 필요한 부족 상태로 봅니다. 같은 1개 부족이라도 SKU별 기준 수량이 다르므로 절대 수량이 아니라 `capacityRate` 기반 상대 비율을 채택합니다.
- **`Overstock Alert` 도입은 Post-MVP** — MVP에서는 시각 표시(badge / 색상)와 Request Refill 버튼 비활성화로 처리합니다 (§6 참고).

### Industry Standard 참고 (Buffer 폭 비교)

`overstock` / `normal` 임계값을 결정할 때 참고한 일반 도메인별 기준입니다.

| Buffer 폭 | 일반적 사용 도메인 | 특징 | AURA 적용 |
|---|---|---|---|
| ±2% | 제약, 의료기기, 고가 보석 | 매우 빡빡. Cycle counting ISO 표준이 ±2% 정도 | (참고) — MVP에는 너무 빡빡 |
| **±5% (1.05)** | **의약품, 식품 (유통기한 민감), 중간 가격대 소모품** | **Pharma WMS에서 자주 쓰는 정확도 KPI 임계값** | **✅ MVP 채택** |
| ±10% (1.10) | 일반 소매, FMCG (Fast Moving Consumer Goods), 비유통기한 품목 | 운영 현실성 우선. 가장 흔한 default | (참고) — 의약품 도메인엔 헐거움 |
| ±15~20% | 비핵심 부자재, 안정 수요 저가품 | 알림 빈도 최소화 우선 | (해당 없음) |

**채택 근거**:
- AURA 고객사 도메인 = 의약품 중심 (Aspirin, Tylenol, Cefixime 등)
- 의약품은 유통기한 민감 → 초과 보유 = expiry risk 동반 → 조기 감지 필요
- ±10%는 의약품 KPI로 헐거우므로 ±5%가 적합
- ±2%는 카메라 인식 오차 + 운영 현실(±수개 변동) 고려 시 알림 과다
- SKU별 / 카테고리별 임계값 조정은 **Post-MVP 운영 설정**에서 도입 (`pending §3.8`)

예시:

```text
baselineQty = 500
currentQty = 400
capacityRate = 80%
capacityDelta = -100
status = Warning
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

```text
baselineQty = 500
currentQty = 600
capacityRate = 120%
capacityDelta = +100
status = Overstock
```

## 6. Alert / Notice 기준

Capacity 기반 알림은 재고 운영 화면에서 관리자가 확인해야 할 업무 항목으로 사용합니다.

| 알림 유형 | 조건 예시 | 설명 | 범위 |
|---|---|---|---|
| Below Standard | `currentQty < baselineQty` | 기준 수량 미달 | MVP |
| Low Capacity | `capacityRate < 0.7` | 기준 대비 70% 미만 | MVP |
| Watch Capacity | `0.7 <= capacityRate < 0.95` | 기준보다 조금 부족 | MVP |
| Critical Capacity | `capacityRate < 0.2` | 기준 대비 20% 미만 | MVP |
| Out of Stock | `currentQty = 0` | 재고 없음 | MVP |
| Refill Candidate | 반복적으로 기준 미달 또는 빠른 소진 | Operational Stats에서 보충 후보로 표시 | MVP |
| **Overstock Alert** | `capacityRate > 1.05` 지속 | 기준 초과. 스페이스 비용 / expiry risk 신호 | **Post-MVP** |

### MVP에서의 Overstock 처리

MVP에서는 **별도 Alert를 생성하지 않고** 다음 두 가지로 처리합니다:

1. **시각 표시**: SKU List / SKU Detail에 `Above standard +N` 배지 + Orange 색상. **Dashboard Stock Watchlist 카드에는 overstock 카운트 표시 X** (alert로 들어가야 확인)
2. **Request Refill 버튼 비활성화**: SKU의 `stockStatus = overstock`이면 Refill 요청을 막아 **운영자의 잘못된 보충 요청을 차단**. SKU List에서는 checkbox도 disabled 처리하며, 별도 설명 문구나 tooltip은 노출하지 않는다.

### Post-MVP 재고 검토 필요 항목

> ⚠️ Overstock Alert를 Post-MVP에 도입한다고 해도, 알림은 그 자체로 의미가 있는 것이 아니라 **알림 → 운영 액션** 흐름이 정의되어야 합니다. 현재 운영자가 overstock 상황에서 취할 수 있는 행동(반품, 폐기, 다른 매장 이송, 가격 조정 등)은 외부 시스템 연동 또는 별도 워크플로우가 필요하므로, **Post-MVP 시점에 알림 흐름과 운영 액션을 함께 재고**합니다.

Post-MVP에서는 overstock을 즉시 조치 명령으로 다루기보다, 운영자가 "왜 기준보다 많은지"를 남기고 추이를 분석하는 검토 흐름을 우선 검토합니다. 후보 필드는 `overstockReviewStatus`, `overstockReasonCode`, `operatorComment`, `reviewedBy`, `reviewedAt`입니다. 원인 후보는 수요 감소, 외부 이슈, 잘못된 입고, 기준 수량 노후화, 시즌성 변화, 이송 필요, 폐기 / 반품 필요, 원인 미확인 등입니다.

### Dashboard `Stock Watchlist` 카드 (MVP 진입점)

> **2026-05-07 명명 정정**: UI 카드명을 `Capacity Alert` → **`Stock Watchlist`** (V1 명명 유지)로 변경. API 호출은 `/dashboard/capacity` 단일 endpoint에 통합 (별도 watchlist endpoint 미사용). 카드는 SKU 재고 관련만 노출하고 기기 이상 / 이상 행동 / 유통기한 위험은 각각 Alert List와 Validity Top List에서 확인합니다.

Dashboard (01)의 `Stock Watchlist` 카드는 **즉시 조치 필요한 SKU 요약**입니다.

**MVP 표시 권장 형식 (단순화)**:

```text
Stock Watchlist
├─ Capacity 76% vs standard           ← 큰 비율 (standardCoverage)
├─ ⚠ 3 SKUs urgent                    ← 작은 글씨: critical + out_of_stock
├─ Top attention list (5)             ← out_of_stock / critical / warning 후보를 긴급도순 제한 노출
│  ├─ Tylenol 500mg · Critical · 50/500
│  └─ ...
└─ [View All →]   ← 클릭 시 05 Alert List로 이동 (alertType=stock_shortage + stockStatus 필터/정렬 자동 적용)
```

**MVP 정책**:
- **`urgent_count` (critical + out_of_stock)** 만 강조 표시. 6단계 분리 카운트(`warning_count`, `watch_count` 등)는 02 SKU List 화면에서 확인
- **`above_baseline_count` / overstock 카운트는 본 카드에 표시하지 않음** — overstock SKU는 Alert에 들어가야 확인 (02 SKU List 정렬에서 후순위로 자연스럽게 노출)
- **`top_attention_list`** 는 Dashboard row 후보로 `stockStatus in {out_of_stock, critical, warning}`을 포함하되 `out_of_stock → critical → warning` 순으로 제한 노출. `watch`는 첫 화면 Stock Watchlist에서 제외하고 SKU List / Alert List 상세 필터에서 확인. overstock은 본 리스트에 포함하지 않음

**API 호출 통합**:
- 카드 1개를 위해 별도 endpoint 호출 X
- `/dashboard/capacity` 단일 호출이 (a) Capacity 카드 + (b) Stock Watchlist 카드 데이터 모두 반환
- 자세한 응답 schema는 [page_data_requirements.md §4](page_data_requirements.md) 참고

**Alert List(05)의 효과적 분류 / Watchlist 형태 통합은 Post-MVP** ([pending §2.22](../progress/pending_design_decisions.md)):

- MVP Alert List: list + filter 형식 (`alertType` 4종 필터로 테마별 확인)
- Post-MVP: Alert List에 Watchlist 카테고리 / 그룹핑 추가

## 7. 상태값과 조치 문구의 관계

`Critical`은 재고 상태와 Alert 우선순위 양쪽에서 쓰일 수 있으므로 필드명을 반드시 분리합니다. 재고 상태의 `critical`은 기준 수량 대비 20% 미만이라는 수량 상태이고, Alert 우선순위의 `priority=critical`은 운영자가 먼저 처리해야 하는 긴급도입니다.

즉, `Critical` 하나로 모든 의미를 통일하지 않습니다. 사용자가 화면에서 바로 이해해야 하는 조치 문구는 `Refill needed`로 통일하고, 긴급성은 `priority`, 색상, 정렬 순서로 표현합니다.

```text
stockStatus = normal | watch | warning | critical | out_of_stock | overstock
              (※ MVP 6단계)
actionLabel = monitor | needs_review | refill_needed
              (※ overstock 전용 actionLabel 분화는 Post-MVP. MVP는 monitor 사용)
alertType = stock_shortage | refill_candidate | validity_risk | device_issue | abnormal_access
              (※ overstock alertType은 Post-MVP)
priority = low | medium | high | critical
```

### 재고 상태와 조치 문구 예시

| 기준 | 상태값 | 화면 문구 | 사용자가 이해해야 하는 의미 | Alert / 액션 의미 |
|---|---|---|---|---|
| `currentQty = 0` | `out_of_stock` | Refill needed | 재고가 없어 즉시 보충 필요 | Critical 필터 최상단 |
| `0 < capacityRate < 0.2` | `critical` | Refill needed | 기준 대비 매우 부족하여 보충이 필요함 | Critical 필터에서 우선 확인 |
| `0.2 <= capacityRate < 0.7` | `warning` | Low capacity | 보충 검토가 필요함 | Alert List에서 High 또는 Medium. SKU List 정렬은 capacityRate 작은순으로 (위험도 높은 순) |
| `0.7 <= capacityRate < 0.95` | `watch` | Watch | 기준보다 조금 부족하여 추이 확인이 필요함 | 기본 알림은 낮은 우선순위 또는 화면 필터로 확인 |
| `0.95 <= capacityRate <= 1.05` | `normal` | Normal | 기준 수량 ±5% 이내 (운영 허용 범위) | 기본 알림 제외 |
| `capacityRate > 1.05` | `overstock` | Above standard | 기준 초과. 스페이스 비용 / expiry risk | **MVP**: Request Refill 비활성화 + Orange 배지. **Post-MVP**: Overstock Alert |

따라서 운영자는 Alert List에서 `priority = critical` 또는 재고 상태 `critical/out_of_stock`만 필터링하여 보충 또는 Post-MVP 발주 검토가 시급한 항목을 빠르게 확인할 수 있습니다. 재고 상태는 재고량 축이고, Alert 우선순위는 업무 처리 순서 축입니다.

Dashboard의 `Stock Watchlist` 카드는 이 중 재고 기준과 직접 연결된 기준 미달 항목을 긴급도순으로 요약합니다. MVP Dashboard row 후보는 `stockStatus in {out_of_stock, critical, warning}`입니다. `watch`는 관찰 단계로 첫 화면 Stock Watchlist에는 포함하지 않습니다. Validity Risk, Device Issue, Abnormal Access는 Alert List에는 포함되지만 `Stock Watchlist` 카드에는 포함하지 않습니다 (Validity는 Validity Top List에서, 기기/이상행동은 Alert List에서 확인).

## 8. 재고 데이터와 모니터링 데이터 분리

Capacity는 재고 운영 화면의 데이터입니다. OAK-D, Plotter, camera heartbeat, stream status 같은 장비 원시 상태와 섞지 않습니다.

| 영역 | 데이터 성격 | 예시 |
|---|---|---|
| 재고 화면 | 운영자가 재고 상태를 판단하는 데이터 | currentQty, baselineQty, capacityRate, shortageQty, alertStatus |
| 모니터링 화면 | 장비/AI 담당자가 시스템 상태를 판단하는 데이터 (Grafana) | cameraId, streamStatus, heartbeat, fps, latency, xMm, yMm, zMm |

같은 사건에서 출발하더라도 재고 화면에는 조치가 필요한 알림으로, 모니터링 화면(Grafana 위임 — `pending §3.20`)에는 원시 로그/장비 상태로 보여줍니다.

## 9. SKU 식별 상태 (read_success / sku_identified)

> 2026-05-06 SSAFY 연동 PDF 기준. 분석 서버 응답 schema 결정과 함께 도입된 직교(orthogonal) 상태 축. 재고 상태(§5)와는 별개로 관리합니다.

분석 서버는 `sku`를 확정하지 않습니다 — barcode + ocr_text + expiry_date raw만 반환하고, SSAFY 측이 `products` 마스터 테이블로 매핑합니다. 따라서 판독 단계와 매핑 단계를 두 boolean으로 분리해서 관리합니다.

| 필드 | 의미 | 책임 |
|---|---|---|
| `read_success` | 분석 서버가 barcode 또는 OCR 판독에 성공했는지 (이미지 → 텍스트/숫자 추출) | 분석 서버 (기업측) |
| `sku_identified` | SSAFY 측이 `products` 마스터 매칭에 성공했는지 | SSAFY 백엔드 |

### 4가지 조합과 처리

| `read_success` | `sku_identified` | 의미 | 처리 |
|---|---|---|---|
| true | true | 정상 SKU | 재고에 집계 |
| true | false | 판독은 됐는데 마스터에 없음 | **검토 대기 큐** (신규 상품 후보, F-014 입고 등록 / 관리자 보조 흐름과 연결) |
| false | false | 판독 자체 실패 | UNKNOWN, retry 후 계속 실패 시 보류 |
| false | true | 불가능 조합 | — |

### 화면 표시 정책

- SKU List / Validity Tracking 등 운영 화면은 기본적으로 `sku_identified=true` 항목만 노출
- `sku_identified=false` 항목은 기본 운영 목록에 섞지 않고 검토 대기 큐 / Grafana / 관리자 보조 화면에서 처리
- `read_method`는 기본 목록 컬럼이 아니라 row 상세/보조 정보로 표시
- AI Monitoring Console (Grafana)에서는 `read_success`, `read_method`, `items[]` raw 모두 노출

### 기존 confidence 기반 pendingReview 큐와의 관계

기존에는 분석 서버가 `confidence < 0.8` 항목을 pendingReview 큐로 분류하는 방식을 가정했습니다. 2026-05-06 PDF에서 `confidence` 필드가 명시되지 않아, 위 두 boolean 분리 관리로 대체합니다. pendingReview 큐 = `read_success=true & sku_identified=false` (의미: "분석 서버가 텍스트는 읽었지만 우리 DB에 매칭되는 상품이 없음").

## 10. Validity Status — 유통기한 상태 정의

> 2026-05-07 결정: `/expiry/batches` API의 4단계 enum (`normal | warning | critical | expired`)을 그대로 채택. 단어 충돌 검토 결과 Pharma WMS 도메인 표준 정합 + UI 분리로 처리. 자세한 채택 근거는 [backend_dashboard_agreements.md §1 "함께 결정한 정책"](architecture/backend_dashboard_agreements.md) 참조.

Validity status는 SKU별 가장 임박한 batch의 `days_remaining`을 기준으로 분류합니다. 같은 SKU가 여러 batch를 가질 때 **가장 가까운 만료의 batch가 SKU의 worst status**를 결정합니다.

### 4단계 정의 (MVP 기본값)

| 상태 | 조건 | 의미 | 화면 색상 권장 |
|---|---|---|---|
| `expired`  | `days_remaining <= 0`         | 이미 만료. 격리 / 폐기 검토 | Red 강조 (또는 Gray = 정지) |
| `critical` | `0 < days_remaining <= 7`     | 매우 임박. 즉시 처리 검토 | Orange 강조 |
| `warning`  | `7 < days_remaining <= 30`    | 임박. 추이 모니터링 | Yellow / Light Orange |
| `normal`   | `days_remaining > 30`         | 정상 | Green |

### 임계값 정책

7일 / 30일 임계값은 06 Alert Settings의 다음 필드로 운영자가 조정합니다:

```text
validity_critical_days  (기본 7)
validity_warning_days   (기본 30)
```

backend `/expiry/batches`는 본 임계값을 참조해서 status 분류. frontend 응답에 `base_days: 30` 함께 노출 가능 ("within 30 days" 표시용).

### Inventory `critical`과의 단어 충돌 처리

같은 단어가 양 도메인에 쓰이지만 의미 축이 다릅니다:

| 도메인 | `critical` 의미 | 의미 축 |
|---|---|---|
| Inventory (§5) | 재고가 Standard Qty의 20% 미만 | 수량 비율 |
| Validity (§10) | 유통기한 7일 이하 | 남은 일수 |

Pharma WMS 표준은 양 도메인 모두 `critical` 사용. 의약품 도메인의 "즉시 행동 필요" 공통 우선순위 의미. **Frontend UI 분리 3가지로 시각적 충돌 회피**:

1. **카드 그룹핑** — Inventory 카드 vs Validity 카드 시각 분리 (Dashboard, SKU Detail)
2. **i18n key** — `inventory.status.critical` vs `validity.status.critical` (다국어 시 단어 자유롭게 분화 가능)
3. **색상 분화** — Inventory `critical` = 진한 Red / Validity `critical` = Orange (Red는 `expired` 전용)

### Inventory stockStatus와 직교 관계

같은 SKU가 두 축에서 각각 다른 상태를 가질 수 있습니다:

```text
SKU-001 Aspirin 500mg
├─ stockStatus    = critical (수량 50/500, capacityRate 10%)
└─ validityStatus = warning  (가장 임박한 batch가 21일 남음)
```

→ 두 상태를 **별도 필드**로 관리. SKU List / SKU Detail 화면에서 양쪽 배지 동시 표시 가능. 알림 분류도 별도 (`alertType=stock_shortage` vs `alertType=validity_risk`).

### Stock Watchlist 카드와의 관계

Dashboard의 [Stock Watchlist 카드 (§6)](#dashboard-stock-watchlist-카드-mvp-진입점)는 **Inventory stockStatus만** 다룹니다. Validity 위험은 본 카드에 포함하지 않고 Validity Top List에서 별도 표시.

### 시간 단위 (Post-MVP)

MVP는 day 단위 정밀도 (`days_remaining: 5`). 식품 / 의약 batch에서 시간 단위가 필요한 시점에 `time_remaining` 또는 `hours_remaining` 필드 추가 검토 ([pending §2.23](../progress/pending_design_decisions.md)).

## 11. Stock Low (F-002) — Frontend 자체 derive 정책

> 2026-05-07 결정: backend `is_stock_low` 별도 boolean 필드 거부됨. 6단계 stockStatus로 대부분 케이스 흡수되지만, 엣지 케이스(`standard_qty <= 2`)를 위해 frontend가 자체 derive.

### F-002 의도와 6단계 stockStatus의 관계

[03_기능_명세.md F-002](../../docs/03_기능_명세.md):
> "잔여 수량 1~2개 이하인 SKU는 유통기한과 무관하게 `stock_low` 경고 뱃지를 별도 표시한다"

대부분의 SKU는 6단계 stockStatus(비율 기반)로 자동 처리됩니다:

| SKU 예시 | standard_qty | current_qty | capacityRate | stockStatus |
|---|---|---|---|---|
| 일반 SKU | 20 | 1 | 0.05 | `critical` ✅ (자동 critical) |
| 일반 SKU | 500 | 2 | 0.004 | `critical` ✅ |
| **엣지 케이스** | 2 | 1 | 0.5 | `warning` ⚠️ (놓칠 가능성) |
| **엣지 케이스** | 1 | 1 | 1.0 | `normal` ❌ (놓침) |

→ `standard_qty <= 2`인 드문 SKU에 대해서만 보완 필요.

### Frontend derive 규칙

SKU row 컴포넌트에서 다음 조건으로 별도 뱃지 표시:

```js
const isStockLow = item.current_qty <= 2;
```

UI 표시:
- 6단계 stockStatus 배지 (기본)
- `isStockLow=true`이면 추가 뱃지 (`Low Stock` 또는 `Reserve` 같은 라벨)

### 적용 범위

- 02-1 SKU List row
- 02-2 SKU Detail 헤더
- 01 Dashboard `top_attention_list` row (선택)

→ Backend 응답 변경 없음. 모든 SKU 응답에 `current_qty`가 포함되므로 frontend 단독 derive 가능.

## 12. SKU List Capacity Rate Display Policy

`Capacity Rate` is retained on the SKU List as a stock sufficiency metric. It answers whether the current SKU-level inventory is enough compared with `Standard Qty`.

```text
capacityRate = currentQty / standardQty
```

Display policy:

- SKU List is SKU-level aggregated inventory. It is not a Batch/Lot or expiry-risk list.
- `Capacity Rate` is independent from expiry/FEFO risk. Expiry and Batch/Lot decisions belong to SKU Detail Validity Summary and Validity Tracking.
- In SKU List, the `Status` pill is the primary severity signal.
- The Capacity Rate bar is a secondary visual aid for percentage length only.
- Use quiet neutral/gray or very low-saturation bars in SKU List so the bar does not compete with the Status pill.
- Keep the percentage value visible as text. The bar must not be the only representation of the metric.

## 13. Section Detail Current Qty and Standard Gap

Section Detail summarizes inventory at the selected section scope. It should not introduce a separate `Main SKU` concept.

```text
sectionCurrentQty = sum(sectionSku.currentQty)
sectionStandardQty = sum(sectionSku.standardQty)
sectionStandardGap = max(sectionStandardQty - sectionCurrentQty, 0)
```

Display policy:

- `Current Qty` shows `sectionCurrentQty`.
- `Standard Gap` shows `sectionStandardGap` as `{n} below standard` when the gap is greater than 0.
- If `sectionStandardGap` is 0, use a neutral/positive status such as `meets standard`.
- `Standard Gap` is a section-level stock sufficiency signal, not a validity/FEFO signal.
- Section Detail should use `standard`, not `baseline`, `target`, or `minimum level`.
- SKU count is metadata in the section header or Section SKUs card; it is not a primary metric card.
- `Recent Section Events` remains a recent preview. Full event history belongs behind `View all events`.
