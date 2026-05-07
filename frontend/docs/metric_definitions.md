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
124 units short
```

### 페이지별 추천 용어

| 위치 | 추천 표현 |
|---|---|
| Dashboard Capacity 카드 | `Capacity`, `76% vs standard`, `8 SKUs below standard`, `2 SKUs above standard` |
| Capacity Alert (Dashboard 카드) | `8 SKUs need attention`, `2 SKUs above standard`, [View All →]. Top N 표시는 Post-MVP |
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
| Tylenol ER | 500 | 400 | 80% | -100 | Warning |
| Cefixime 100mg | 500 | 250 | 50% | -250 | Warning |
| Metformin 500mg | 500 | 50 | 10% | -450 | Critical |
| Syringe 5ml | 500 | 0 | 0% | -500 | Out of Stock |

### Scope 단위

Dashboard처럼 여러 SKU를 묶어서 보여줄 때는 Scope 전체 기준으로 계산합니다.

```text
capacityCoverage = sum(currentQty) / sum(baselineQty)
standardCoverage = sum(min(currentQty, baselineQty)) / sum(baselineQty)
belowStandardSkuCount = count(sku where stockStatus in {warning, critical, out_of_stock})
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

`capacityCoverage`는 기준 수량보다 초과된 재고도 반영합니다. 따라서 100%를 초과할 수 있습니다. 부족과 초과 양방향을 모두 화면에 표시합니다.

```text
부족 측: 76% vs standard
        8 SKUs below standard
        124 units short

초과 측: 112% vs standard
        2 SKUs above standard
        240 units above standard
```

## 5. 상태 판정 기준

초기 표준 예시는 아래와 같습니다. **MVP 기본값**이며, **SKU별 / 카테고리별 운영 설정 조정은 Post-MVP**에서 도입합니다 (`pending §3.8`).

| 상태 | 조건 (MVP 기본값) | 의미 | 화면 색상 |
|---|---|---|---|
| Out of Stock | `currentQty = 0` | 재고 없음 | Red 강조 |
| Critical | `0 < capacityRate < 0.2` | 기준 대비 심각한 부족. 우선 조치 필요 | Red |
| Warning | `0.2 <= capacityRate < 0.95` | 기준 대비 부족. 보충 검토 필요 | Orange |
| Normal | `0.95 <= capacityRate <= 1.05` | 기준 수량 ±5% 이내 (운영 허용 범위, 최적) | Green |
| Overstock | `capacityRate > 1.05` | 기준 초과. 스페이스 비용 / 의약품 expiry risk 신호 | Purple |

### 임계값 근거 (`warning` / `normal` / `overstock` 구간)

- **`overstock` 임계값 1.05 (5%)** — Pharma WMS 도메인의 재고 정확도 KPI 표준 임계값. 의약품처럼 유통기한이 민감한 품목은 5% 초과부터 expiry risk를 동반하므로 조기 감지가 필요합니다. 일반 소매(FMCG)는 보통 10% (1.10)을 쓰지만, AURA 고객사 도메인이 의약품 중심이라 더 보수적인 5%를 채택합니다.
- **`normal` 구간 `0.95 ~ 1.05`** — 카메라 인식 오차 + 물류센터 운영 현실(정확히 baseline 100% 유지가 어려움)을 고려한 ±5% 허용 범위. capacityDelta = 0이 이상적이지만, 운영에서는 이 범위 내면 "정상"으로 봅니다.
- **`warning` 상한 0.95 (watch 통합)** — 기존에는 `watch (0.8~0.95)` + `warning (0.2~0.8)` 두 단계로 분리되어 있었으나, **MVP에서 `watch` 제거**하고 warning이 0.2~0.95 전체를 흡수합니다. 이유:
  - 운영자 관점에서 watch (관찰)는 행동 트리거 없는 noise. 재고 채우는 입장에서 warning부터가 행동 단계
  - Pharma WMS 통상 3-tier 체계(Green / Yellow / Red) 사용. watch 별도 분리 안 함
  - Stock Watchlist 제거 결정과 함께 watch의 표시 위치도 사라지므로 일관된 simplification
  - 80~95% 구간이 Orange(warning)로 표시되어 다소 강한 경고처럼 보일 수 있으나, **SKU List 기본 정렬을 `capacityRate` 작은순(= 위험도 높은 순)으로 두면 95%에 가까운 항목은 자연스럽게 뒤로 밀려 운영 부담이 분산됩니다**
  - **Post-MVP에서 운영 데이터 축적 후 `watch` 재도입 검토** (`pending §2.x`)
- **`Overstock Alert` 도입은 Post-MVP** — MVP에서는 시각 표시(badge / 색상)와 Request Refill 버튼 비활성화로 처리합니다 (§6 참고).

### Industry Standard 참고

| Buffer 폭 | 일반적 도메인 | AURA 채택 |
|---|---|---|
| ±2% | 제약, 고가품 (Cycle counting ISO) | (참고) |
| **±5% (1.05)** | **의약품, 식품 (Pharma WMS 표준)** | **✅ MVP 채택** |
| ±10% (1.10) | 일반 소매, FMCG | (참고) |
| ±15~20% | 비핵심 부자재, 안정 수요 저가품 | (해당 없음) |

자세한 비교는 `재고 관리 용어.md` §4의 "Industry Standard 표"를 참고합니다.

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
| Low Capacity | `capacityRate < 0.8` | 기준 대비 80% 미만 | MVP |
| Critical Capacity | `capacityRate < 0.2` | 기준 대비 20% 미만 | MVP |
| Out of Stock | `currentQty = 0` | 재고 없음 | MVP |
| Refill Candidate | 반복적으로 기준 미달 또는 빠른 소진 | Operational Stats에서 보충 후보로 표시 | MVP |
| **Overstock Alert** | `capacityRate > 1.05` 지속 | 기준 초과. 스페이스 비용 / expiry risk 신호 | **Post-MVP** |

### MVP에서의 Overstock 처리

MVP에서는 **별도 Alert를 생성하지 않고** 다음 두 가지로 처리합니다:

1. **시각 표시**: SKU List / SKU Detail / Dashboard Capacity Alert 카드에 `Above standard +N` 배지 + Purple 색상
2. **Request Refill 버튼 비활성화**: SKU의 `stockStatus = overstock`이면 Refill 요청을 막아 **운영자의 잘못된 보충 요청을 차단**

### Post-MVP 재고 검토 필요 항목

> ⚠️ Overstock Alert를 Post-MVP에 도입한다고 해도, 알림은 그 자체로 의미가 있는 것이 아니라 **알림 → 운영 액션** 흐름이 정의되어야 합니다. 현재 운영자가 overstock 상황에서 취할 수 있는 행동(반품, 폐기, 다른 매장 이송, 가격 조정 등)은 외부 시스템 연동 또는 별도 워크플로우가 필요하므로, **Post-MVP 시점에 알림 흐름과 운영 액션을 함께 재고**합니다.

### Dashboard `Capacity Alert` 카드 (MVP 진입점)

Dashboard (01)의 `Capacity Alert` 카드는 **결과성 알림 요약**입니다. SKU 재고 관련(`stock_shortage` + overstock)만 노출하고, 기기 이상 / 이상 행동 / 유통기한 위험은 각각 Alert List와 Validity Top List에서 확인합니다.

표시 권장 형식:

```text
Capacity Alert
├─ N SKUs need attention
│  ├─ Out of stock: a
│  ├─ Critical: b
│  └─ Warning: c
├─ M SKUs above standard (overstock)
└─ [View All →]   ← 클릭 시 05 Alert List로 이동 (alertType=stock_shortage 필터 자동 적용)
```

본질적으로 Stock Watchlist 역할이지만, 명확한 이름과 좁은 범위(SKU 재고만)로 재정의합니다.

Alert List(05)의 효과적 분류 / Watchlist 형태 통합은 **Post-MVP** (`pending §2.x`):

- MVP Alert List: list + filter 형식 (`alertType` 4종 필터로 테마별 확인)
- Post-MVP: Alert List에 Watchlist 카테고리 / 그룹핑 추가

## 7. 상태값과 조치 문구의 관계

`Critical`은 재고 상태와 Alert 우선순위 양쪽에서 쓰일 수 있으므로 필드명을 반드시 분리합니다. 재고 상태의 `critical`은 기준 수량 대비 20% 미만이라는 수량 상태이고, Alert 우선순위의 `priority=critical`은 운영자가 먼저 처리해야 하는 긴급도입니다.

즉, `Critical` 하나로 모든 의미를 통일하지 않습니다. 사용자가 화면에서 바로 이해해야 하는 조치 문구는 `Refill needed`로 통일하고, 긴급성은 `priority`, 색상, 정렬 순서로 표현합니다.

```text
stockStatus = normal | warning | critical | out_of_stock | overstock
              (※ MVP 5단계. watch는 Post-MVP에서 enum 재도입 검토 — pending §2.x)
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
| `0.2 <= capacityRate < 0.95` | `warning` | Low capacity | 보충 검토가 필요함 | Alert List에서 High 또는 Medium. SKU List 정렬은 capacityRate 작은순으로 (위험도 높은 순) |
| `0.95 <= capacityRate <= 1.05` | `normal` | Normal | 기준 수량 ±5% 이내 (운영 허용 범위) | 기본 알림 제외 |
| `capacityRate > 1.05` | `overstock` | Above standard | 기준 초과. 스페이스 비용 / expiry risk | **MVP**: Request Refill 비활성화 + Purple 배지. **Post-MVP**: Overstock Alert |

따라서 운영자는 Alert List에서 `priority = critical` 또는 재고 상태 `critical/out_of_stock`만 필터링하여 보충 또는 Post-MVP 발주 검토가 시급한 항목을 빠르게 확인할 수 있습니다. 재고 상태는 재고량 축이고, Alert 우선순위는 업무 처리 순서 축입니다.

Dashboard의 `Capacity Alert` 카드는 이 중 재고 기준과 직접 연결된 항목만 요약합니다. Validity Risk, Device Issue, Abnormal Access는 Alert List에는 포함되지만 `Capacity Alert` 카드에는 포함하지 않습니다 (Validity는 Validity Top List에서, 기기/이상행동은 Alert List에서 확인).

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
| true | false | 판독은 됐는데 마스터에 없음 | **검토 대기 큐** (신규 상품 후보, Post-MVP F-014와 연결) |
| false | false | 판독 자체 실패 | UNKNOWN, retry 후 계속 실패 시 보류 |
| false | true | 불가능 조합 | — |

### 화면 표시 정책

- SKU List / Validity Tracking 등 운영 화면은 기본적으로 `sku_identified=true` 항목만 노출
- `sku_identified=false` 항목은 기본 운영 목록에 섞지 않고 검토 대기 큐 / Grafana / 관리자 보조 화면에서 처리
- `read_method`는 기본 목록 컬럼이 아니라 row 상세/보조 정보로 표시
- AI Monitoring Console (Grafana)에서는 `read_success`, `read_method`, `items[]` raw 모두 노출

### 기존 confidence 기반 pendingReview 큐와의 관계

기존에는 분석 서버가 `confidence < 0.8` 항목을 pendingReview 큐로 분류하는 방식을 가정했습니다. 2026-05-06 PDF에서 `confidence` 필드가 명시되지 않아, 위 두 boolean 분리 관리로 대체합니다. pendingReview 큐 = `read_success=true & sku_identified=false` (의미: "분석 서버가 텍스트는 읽었지만 우리 DB에 매칭되는 상품이 없음").
