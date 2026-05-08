# 페이지 데이터 요구사항 체크리스트 (신규 명세 기준)

## 0. 문서 목적

이 문서는 **`docs/01_요구사항_명세.md`**(외부 공유용)와 **`docs/03_기능_명세.md`**(내부 개발용)의 F-ID·NF-ID 요구사항이 현재 frontend 설계 문서(v2 페이지 카탈로그 00–11)와 코드/Mock 어디에 흡수됐는지 추적하는 매핑 문서입니다.

- **단일 진실 원본 (SoT)**: `docs/03_기능_명세.md` (기능 상세) + `docs/01_요구사항_명세.md` (범위·NF) + `docs/02_시스템_아키텍처.md` (인프라·통신)
- **v2 페이지 카탈로그 (UI)**: `frontend/docs/page_layout_outline.md` (이전 `wireframe_data_specification.md`는 통합되어 본 문서로 흡수)
- **운영 지표·상태값 단일 기준**: `frontend/docs/metric_definitions.md`
- **결정 대기 항목**: `frontend/docs/pending_design_decisions.md`

요구사항이 변경되면 이 문서를 먼저 갱신하고, 거기서 도출된 작업은 `pending_design_decisions.md` §2.x로, 반영 완료된 항목은 `pending_design_decisions.md` §3과 본 문서의 상태 컬럼을 함께 갱신합니다.

## 0.1 핵심 도메인 용어 (신규 명세 반영)

| 용어 | 정의 | 축 | 가시성 |
|---|---|---|---|
| Zone | 창고 내 물리적으로 구분된 구역 (예: Zone A) | 물리 — 큰 공간 | 화면 |
| **Section** | Zone 내 선반 구획. **화면에 보이는 최소 공간 단위** | 물리 — Zone 하위 | **화면 가시 (최소)** |
| **Slot** | Section 내 개별 칸. **OCR / 재고 파악을 위한 관찰 최소 단위** | 물리 — 가장 작은 단위 | **백엔드 / 데이터 모델 전용** (화면에 직접 노출 X) |
| SKU | 재고 관리 상품 식별 단위 | 논리 — 상품 정체성 | 화면 |
| **Batch** | 동일 SKU 내 **유통기한이 다른 입고 단위** (`SKU + 유통기한` 묶음). FEFO 계산용 | 논리 — 유통기한 그룹 | **백엔드 FEFO 로직 + 화면 일부** (SKU Detail Validity Summary, Validity Tracking row, FEFO 위반 표시) |
| **Standard Qty / Capacity Standard (내부 `baselineQty`)** | SKU별 **적정 보유 수량 기준**. 관리자 설정. JIT 철학상 "이 정도 갖고 있어야 정상" | 운영 지표 — 정상 기준선 | 화면 (F-009 컬럼) |
| **Safety Stock (안전 재고)** | **재고 부족 알림 임계값**. Capacity와 별개의 알림 트리거 | 운영 지표 — 알림 임계값 | 화면 (F-009 / 06 Alert Settings) |
| FEFO | First Expired, First Out — 임박한 Batch부터 출고 | 정책 | — |
| JIT | Just In Time — Capacity 설정의 철학적 근거 | 정책 | — |

**물리 ↔ 논리 계층과 가시성**:

```
물리:  Zone > Section [화면 최소] > Slot [백엔드 관찰용]
논리:  SKU > Batch [백엔드 FEFO + 일부 화면 노출]

데이터 저장 구조 (03번 §F-001):
  slot_id: A-3 / sku_id: SKU-001
    ├── batch_id: B001, expiry: 2026-06-01, qty: 5
    ├── batch_id: B002, expiry: 2026-07-15, qty: 8
    └── batch_id: B003, expiry: 2026-08-30, qty: 3
```

**규칙**:

- 한 Slot에는 같은 SKU의 여러 Batch가 유통기한 순서로 적재됨 (앞=임박, 뒤=늦음)
- 한 Batch가 여러 Slot에 분산될 수도 있음 (대량 입고 시)
- Slot은 분석 서버 응답(`items[]` 단위 `item_id`/`slot_id`) 매핑 / 수량 산출(item 단위 `quantity` 직접 반환, 2026-05-06 SSAFY 연동 PDF 기준) / SKU 매핑 실패 항목 분류에만 사용. 화면에는 직접 보이지 않음. AI Monitoring Console (08)도 Grafana 위임이므로 frontend 화면 노출 없음
- Batch는 FEFO 차감/생성(F-029) / FEFO 위반 판정(F-030) 로직에 사용되며, 화면에는 SKU Detail Validity Summary와 Validity Tracking row 단위(`SKU + Batch + expiryDate`)로 일부 노출됨
- 화면 시각화는 **Section 카드까지** (03-2 Zone Detail). Section 내부는 03-3 Section Detail에서 `Quantity visualization only`로 표시되며 실제 Slot 위치는 의미하지 않음

**Capacity ↔ Safety Stock**:

```
Standard Qty / Capacity Standard ─ 정상 운영 기준선 (관리자 설정, 내부 baselineQty)
Safety Stock (안전 재고) ── 알림 트리거 임계값 (관리자 설정, 보통 Capacity보다 낮음)

부족 수량 = MAX(0, Safety Stock - 현재 재고)            → F-013 알림 트리거
Capacity 현황 = 현재 재고 - Standard Qty                → F-009 컬럼 (양수: 초과 / 음수: 부족)
```

## 0.2 MVP 운영 가정 (Baseline 보유 전제)

MVP는 **3개월 단위 전수조사로 baseline 수량이 이미 확보된 상태**에서 시작한다고 가정합니다. 이 가정 위에서 시스템은 baseline에서의 **변화량(입고/출고)** 파악을 우선 목표로 합니다.

> **2026-05-08 정합성 갱신**: `docs/03_기능_명세.md` 최신 본문 기준으로 F-014의 **입고 등록은 MVP 직접 입력 기능**입니다. 기존 frontend 문서의 "MVP placeholder / Post-MVP 실 구현" 가정은 최신 03번 명세와 불일치하므로 본 문서와 page data requirements에 MVP 입력 흐름으로 반영합니다.

| 항목 | MVP 가정 / 처리 방식 |
|---|---|
| 초기 재고 (baseline) | **이미 보유** (운영 시작 시점에 전수조사로 확정된 SKU별 수량 입력 또는 가상 데이터) |
| 변화량 파악 | **MVP의 핵심 목표** — 카메라 + 분석 서버로 입출고 자동 감지하여 baseline 대비 변화 추적 |
| Capacity (적정 보유 수량) | 관리자가 SKU별 설정 (가상 데이터 가능) |
| 안전 재고 | 관리자가 SKU별 설정 |
| 신규 입고 등록 (F-014 입고 등록 부분) | **MVP**. 후면 입고 자동 인식이 불가하므로 입고 담당자가 SKU·유통기한·수량·슬롯/위치 정보를 직접 입력. 신규 배치 생성 또는 동일 유통기한 배치 수량 합산, F-019 로그, F-009 즉시 갱신 |
| 수동 재고 보정 (F-014 보정 부분) | **MVP**. AI 오인식 / baseline 차이 발생 시 SKU 수량을 직접 수정. 이력은 F-019에 기록 |
| 전수조사 주기 | 3개월(시스템 도입 환경 기준 6개월에서 단축 효과 측정) |

> 따라서 v2 화면 카탈로그(00–11)는 12개를 유지합니다. 별도 02-4 Inbound Registration 페이지는 **현재 만들지 않고**, F-014의 입고 등록 기능은 02-2 SKU Detail의 "신규 입고" 버튼에서 MVP 입력 모달/패널로 진입하는 방식으로 우선 반영합니다.

## 0.3 원본 명세 정합성 주의

`docs/03_기능_명세.md`에는 2026-05-08 현재 병합 충돌 표식(`<<<<<<<`, `=======`, `>>>>>>>`)이 남아 있습니다. 특히 F-028 분석 서버 세부 schema와 F-033~F-040 AI 모니터링 번호 체계는 원본 자체가 중복/충돌되어 최종 SoT로 보기 어렵습니다.

본 문서의 반영 원칙:

- 충돌이 없는 F-014 본문은 최신 03번 명세 기준으로 반영합니다 (입고 등록 = MVP 직접 입력).
- F-033~F-040은 `pending_design_decisions.md` §3.20의 Grafana 위임 결정과 기존 frontend v2 구조를 기준으로 임시 매핑을 유지합니다.
- 원본 03번 명세의 충돌 해소 후 F-033~F-040 번호와 MVP/Post-MVP 범위를 재검수해야 합니다.

## 0.4 사용자별 화면 권한 기준

페이지는 역할별로 따로 만들지 않고, 동일 페이지를 사용하되 **권한별 Scope 드롭다운과 데이터 범위를 제한**합니다.

| 역할 | Scope | 주요 사용 v2 페이지 |
|---|---|---|
| 슈퍼어드민 | 고객사 전체 → 지점 → 창고 → Zone | 10 User Management, 11 Company Management, 09 Account Profile, 01 Dashboard(View as Operator 후순위) |
| 운영 관리자 | 할당된 고객사 내 지점 → 창고 → Zone | 01 Dashboard, 02 Inventory, 03 Zone, 04 Validity, 05/06 Alerts, 07 Operational Stats, 10 User Management(본인 Scope 이하), 09 Account Profile |
| 현장 재고 관리자 | 배정 창고 내 Zone → Section | 01 Dashboard, 02 Inventory, 03 Zone, 04 Validity, 05/06 Alerts, 09 Account Profile |
| AI 모니터링 담당자 | 장비·모델·로그 단위 (운영 데이터와 분리) | 08 AI Monitoring Console, 09 Account Profile |

운영자 화면은 **"내가 무엇을 확인/조치해야 하는가"** 중심, AI 모니터링 화면은 **"왜 실패했고 어떤 장비/모델이 문제인가"** 중심으로 분리합니다.

## 1. 체크 상태 기준

| 상태 | 의미 |
|---|---|
| 반영 | 현재 문서에 명확히 반영됨 |
| 부분 반영 | 방향은 반영됐지만 데이터 / UI 세부 기준 보완 필요 |
| 신규 추가 | 이번 명세에서 새로 등장하여 검토 필요 |
| 구조 변경 | 기존 요구사항이 v2 IA에서 다른 페이지/기능으로 흡수됨 |
| 보류 | Post-MVP 또는 정책 결정 대기 |
| 추가 필요 | 현재 frontend 문서에 별도 항목 부족 |

## 2. v2 페이지 ↔ F-ID 역방향 인덱스

각 v2 페이지에 어떤 F-ID가 흡수됐는지를 빠르게 찾기 위한 역방향 매핑입니다.

| v2 페이지 | 흡수된 F-ID |
|---|---|
| 00 Auth | F-043 |
| 01 Dashboard | F-009, F-013, F-018, F-020 (요약 진입), F-002~F-004 (Validity 카드 진입) |
| 02 Inventory - SKU | F-009, F-010, F-011, F-012, F-013, F-014 (수동 보정 + **입고 등록**) |
| 03 Inventory - Zone / Section | F-010, F-011, F-017 (Zone 접근 빈도 시각화), F-019 (Section 이벤트 일부) |
| 04 Validity Tracking | F-001, F-002, F-003, F-004, F-005, F-006, F-008 |
| 05 Alert List | F-003, F-004, F-007, F-013, F-022 (Post-MVP), F-039 (장비 이상 운영자 알림) |
| 06 Alert Settings | F-002 임계값, F-013 안전 재고 기준, F-038 FPS/Latency 기준 (운영자 노출 여부 결정 필요) |
| 07 Operational Stats | F-015, F-016, F-017, F-018, F-020, F-021 (Post-MVP), F-023~F-024 (Post-MVP) |
| 08 AI Monitoring Console | F-031, F-033, F-036, F-037, F-038, F-039, F-040, F-034~F-035 (Post-MVP) |
| 09 Account Profile | F-043 |
| 10 User Management | F-041, F-042 |
| 11 Company Management | F-041 (계정 생성), F-042 (구역 권한), Company/Region/Warehouse/Zone 트리 관리 |
| 시스템 내부 (UI 없음) | F-025, F-026, F-027, F-028, F-029, F-030, F-032 |

## 3. 도메인별 F-ID 반영 매핑

### 3.1 배치·유통기한 관리 (F-001 ~ F-008) — MVP

> 도메인 설명: 배치 단위 재고 관리, 유통기한 인식·분류·FEFO 검증·알림. "지금 이 선반의 유통기한 상태와 FEFO 준수 여부"에 답하는 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-001 | 유통기한 결과 조회 (배치 단위) | 운영, 현장 | MVP | 04 Validity Tracking, 02-2 SKU Detail Validity Summary | wireframe_data_spec §9, page_data_req §6, data_spec §8 | 부분 반영 | 화면에는 Batch 단위만 노출 (`SKU + Batch + expiryDate` row, 임박 순 정렬, 최선순위 강조). Slot은 백엔드 매핑용으로만 |
| F-002 | 위험 품목 분류 (정상/경고/위험 3단계) | 운영, 현장 | MVP | 04 Validity Tracking row 색상, 06 Alert Settings 기준일 | metric_definitions §5, wireframe_data_spec §9 | 부분 반영 | 3단계 색상 (초록/노랑/빨강) 기준일 설정 UI |
| F-003 | 유통기한 임박 알림 | 운영, 현장 | MVP | 05 Alert List (`validity_risk`), 01 Dashboard Validity 카드 | wireframe_data_spec §10, data_spec §9 | 반영 | Alert 임박 기준값과 위험 기준값 분리 표시 |
| F-004 | 유통기한 만료 경고 알림 + 출고 차단 | 운영, 현장 | MVP | 05 Alert List, 04 Validity Tracking 격리 표시 | wireframe_data_spec §10 | 부분 반영 | **격리 표시 / 출고 차단 플래그** UI 미반영 |
| F-005 | FEFO 준수율 시각화 (도넛 차트) | 운영 | MVP | 07 Operational Stats KPI | wireframe_data_spec §12, data_spec §11 | 부분 반영 | 도넛 차트 + 기간 필터 (일/주/월) |
| F-006 | FEFO 위반 현황 조회 (Bar 차트) | 운영 | MVP | 07 Operational Stats, 04 Validity Tracking | wireframe_data_spec §12 | 부분 반영 | 구역별/SKU별 위반 Bar 차트, 클릭 시 상세 |
| F-007 | FEFO 위반 알림 | 운영, 현장 | MVP | 05 Alert List | data_spec §9 | 반영 | F-030 위반 판정 → 알림 전달 흐름 명시 |
| F-008 | 구역별(ROI) FEFO 준수율 조회 | 운영, 현장 | MVP | 03 Zone Detail, 07 Operational Stats | wireframe_data_spec §8 | 부분 반영 | ROI 선택 시 Zone Detail에서 FEFO 위반 이력 시간순 표시 |

### 3.2 재고 관리 (F-009 ~ F-014) — MVP

> 도메인 설명: SKU별 현재 재고 조회, 변화 이력, 수동 보정, 입고 등록. "지금 재고가 어떤 상태인가"에 답하는 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-009 | 재고 현황 대시보드 | 운영, 현장 | MVP | 02-1 SKU List + 01 Dashboard Capacity 카드 | page_layout §6, page_data_req §4, data_spec §6 | 부분 반영 | **신규 명세 컬럼 정렬**: 약품 품목 / 현재 재고 / 금월 소모량 / Standard Qty / Capacity 현황 / 안전 재고 기준 / 부족 수량 — 02-1 SKU List 컬럼 보강 필요 |
| F-010 | 구역별 배치 현황 조회 + 시각화 | 운영, 현장 | MVP | 03-2 Zone Detail (Section 카드), 02-1 SKU List Location | wireframe_data_spec §8 | 부분 반영 | `Ctrl+F` 품목 검색 단축키, Zone/Section 필터 |
| F-011 | 재고 변화 시각화 (전후 수량) | 운영, 현장 | MVP | 02-1 SKU List 변화량 컬럼, 03-3 Section Detail | wireframe_data_spec §7-8 | 부분 반영 | "3 → 2" 형태 표기, 변화 없는 섹션 생략 표시 |
| F-012 | 재고 변화 이력 조회 (최대 3개월) | 운영, 현장 | MVP | 02-2 SKU Detail Stock Trend chart | data_spec §6 | 반영 | 일/주/월 단위 필터, 발주 비교 평가 지표 |
| F-013 | 재고 부족 경고 알림 (안전 재고 기준) | 운영, 현장 | MVP | 05 Alert List (`stock_shortage`), 01 Dashboard Stock Watchlist | metric_definitions §6, wireframe_data_spec §10 | 반영 | 재고 상태 임계값은 `metric_definitions.md` 기준(`warning` 20~70%, `watch` 70~95%, `critical` 20% 미만). `priority=critical`은 업무 긴급도 |
| F-014 (보정) | 수동 재고 보정 | 운영, 현장 | **MVP** | 02-2 SKU Detail 수동 보정 입력 | wireframe_data_spec §7 | 부분 반영 | 보정 UI 입력란 + 감사 이력 표기 (`eventType: manual_correction`, F-019 연계) |
| F-014 (입고) | 신규 입고 등록 | 운영, 현장 | **MVP** | 02-2 SKU Detail "신규 입고" 버튼 → 입고 등록 모달/패널 | docs/03_기능_명세.md F-014, page_data_req §5 | **구조 변경 / 추가 필요** | 최신 03번 기준 MVP 직접 입력. 입력 필드(SKU·유통기한·입고 수량·슬롯/위치), 신규 배치 생성 또는 동일 유통기한 배치 합산, F-019 로그, F-009 즉시 갱신 필요. 수동 입력 직후 즉시 재촬영은 하지 않고 H-003 정기 순찰(Post-MVP)로 정합성 검증 |

### 3.3 운영 인텔리전스 (F-015 ~ F-024) — MVP 6 + Post-MVP 4

> 도메인 설명: 재고 데이터 집계·분석으로 운영 판단 근거 제공. KPI·통계·예측·발주. "데이터로 무엇을 판단할 수 있는가"에 답하는 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-015 | 재고 소모량 집계 (월간 SKU별) | 운영, 현장 | MVP | 07 Operational Stats Trend, 02-2 SKU Detail | wireframe_data_spec §12 | 부분 반영 | 꺾은선 + Bar 차트, F-009 금월 소모량 컬럼 연결 |
| F-016 | 출고 빈도 분석 | 운영, 현장 | MVP | 07 Operational Stats | wireframe_data_spec §12 | 부분 반영 | F-028 결과 수신, 빈도 상위 정렬 |
| F-017 | Zone별 접근 빈도 시각화 (Bar + 히트맵) | 운영 | MVP | 07 Operational Stats, 03-1 Zone Overview | wireframe_data_spec §8, §12 | 부분 반영 | **히트맵 색상 (빨강 진하기)** v2 docs에 미반영. Chart.js로 구현 가능 여부 architecture/chart_strategy.md에서 검토 필요 |
| F-018 | 종합 운영 통계 (유통기한/FEFO/재고/이상행동) | 운영 | MVP | 07 Operational Stats | wireframe_data_spec §12 | 부분 반영 | 이상행동 항목은 F-022 Post-MVP 연동 후 활성화 |
| F-019 | 운영 이벤트 로그 조회 | 운영, AI 모니터링 | MVP | 03-3 Section Detail Events, 05 Alert List, 08 AI Console System Logs | wireframe_data_spec §13 | 부분 반영 | **5개 카테고리 분리** (재고변동/행동/AI성능/시스템·HW/사용자관리) — 운영자는 1·2·5번, AI 모니터링은 3·4번 |
| F-020 | KPI 대시보드 (재고정확도/FEFO/AI탐지정확도) | 운영, 슈퍼어드민 | MVP | 07 Operational Stats KPI 카드 | wireframe_data_spec §12 | **변경**: 이전 checklist 기준 "보류"였으나 신규 명세에서 **MVP 확정**. v2 docs 카드 영역 상세 확정 필요 | 일/주/월 단위 통계 그래프 |
| F-021 | 소비 패턴 예측 + 사전 알림 (PyTorch 시계열) | 운영 | Post-MVP | 07 Operational Stats Decision Candidates, 05 Alert List | wireframe_data_spec §12 | 보류 | F-009 금월 예상 소모량 컬럼 활성화 트리거 |
| F-022 | 이상행동 감지 + 알림 (무단접근/반복방문/체류초과) | 운영, 현장 | Post-MVP | 05 Alert List (`abnormal_access`), 08 AI Console Detection 패널 | wireframe_data_spec §10, §13 | 보류 | F-032 MediaPipe 연동 후 정확도 향상 |
| F-023 | 자동 발주 문서 생성 | 운영 | Post-MVP | 07 Operational Stats Refill Candidates | wireframe_data_spec §12 | 보류 | F-021 트리거, PurchaseOrder 자동 생성 |
| F-024 | 발주 승인 워크플로 | 운영, 슈퍼어드민 | Post-MVP | 07 Operational Stats Request List | wireframe_data_spec §12 | 보류 | 검토 → 승인/거부/부분 수정 승인 |

### 3.4 AI 추론 엔진 (F-025 ~ F-032) — 시스템 내부

> 도메인 설명: 사용자가 직접 조작하지 않는 시스템 내부 로직. UI 화면이 없는 항목 위주이며, 결과만 다른 도메인에 원천 데이터로 공급한다.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-025 | 사람 객체 탐지 (YOLO) | 시스템 | MVP | 시스템 내부 (08 AI Console Detection 결과만 노출) | docs/03_기능_명세.md F-025 | 반영 (UI 없음) | confidence는 F-031 원천 |
| F-026 | Zone 진입 감지 + 이탈 확정 | 시스템 | MVP | 시스템 내부 (08 AI Console Motion 결과만 노출) | docs/03_기능_명세.md F-026 | 반영 (UI 없음) | F-017 Zone 접근 빈도 원천 |
| F-027 | ROI 접근 확정 판별 (겹침 30%, 2초, 모션) | 시스템 | MVP | 시스템 내부 | docs/03_기능_명세.md F-027 | 반영 (UI 없음) | F-028 트리거 조건 |
| F-028 | 이탈 후 재고 변화 산출 (Plotter Before/After) | 시스템 | MVP | 시스템 내부, 결과는 02-1 SKU List + 03-3 Section Events에 반영 | docs/03_기능_명세.md F-028 | 반영 | **분석 서버 응답 schema 2026-05-06 SSAFY 연동 PDF로 확정** — `items[]` 단일 배열, item 단위 `quantity` 직접 반환. SKU는 SSAFY가 `products` 마스터로 매핑 (`pending §3.10`) |
| F-029 | 보충/피킹 행동 판단 + 배치 반영 | 시스템 | MVP | 시스템 내부, 결과는 02 Inventory + 04 Validity에 반영 | docs/03_기능_명세.md F-029 | 부분 반영 | FEFO 가정 차감 / 신규 배치 생성 로직 |
| F-030 | FEFO 준수 여부 판별 | 시스템 | MVP | 시스템 내부, 결과는 F-007 알림 / F-005 시각화에 공급 | docs/03_기능_명세.md F-030 | 반영 (UI 없음) | After OCR 비교 로직 |
| F-031 | 탐지 정확도 수치화 | 시스템 | MVP | 08 AI Console Performance 패널, F-020 KPI 원천 | docs/03_기능_명세.md F-031 | 반영 | confidence 평균 + 임계값 기반 유효 탐지율 |
| F-032 | MediaPipe Pose 모션 감지 | 시스템 | MVP | 시스템 내부 (08 AI Console Motion 결과 노출) | docs/03_기능_명세.md F-032 | 반영 (UI 없음) | F-027/F-029/F-022 정확도 향상 공통 입력 |

### 3.5 AI 모니터링 (F-033 ~ F-040) — MVP 6 + Post-MVP 2

> 도메인 설명: AI 추론 엔진과 하드웨어 장비의 성능·상태 추적, 저신뢰 인식 결과 보정, 시스템 기술 로그 관리. 운영자와 완전히 분리된 기술 콘솔 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-033 | 저신뢰 OCR 결과 관리 (pendingReview 큐) | AI 모니터링 | MVP | 08 AI Console (Grafana) | wireframe_data_spec §13 | 변경 반영 | 2026-05-06 PDF: confidence 필드 미명시 → `read_success=true & sku_identified=false` 조합으로 검토 대기 큐 정의 (`metric_definitions.md` §9, `pending §3.10`). 표시 정책은 `pending §2.10` |
| F-034 | 자동화 전후 효율 비교 | AI 모니터링 | Post-MVP | 08 AI Console (Post-MVP 패널) | wireframe_data_spec §13 | 보류 | 재고 소진율 / 보충 누락율 비교 |
| F-035 | AI 시스템 성능 비교 (CPU/Traffic/Precision/Latency) | AI 모니터링 | Post-MVP | 08 AI Console (Post-MVP 패널) | wireframe_data_spec §13 | 보류 | 행동 분석 도입 전후 4개 지표 |
| F-036 | OCR 정확도 시각화 (분포 히스토그램) | AI 모니터링 | MVP | 08 AI Console (Grafana) | wireframe_data_spec §13 | Grafana 위임 (`pending §3.20`) | 분포 히스토그램은 Grafana에서 노출. confidence 미명시이므로 `read_success` / `read_method` 분포로 대체 |
| F-037 | Detection 정확도 시각화 + 임계값 알림 | AI 모니터링 | MVP | 08 AI Console Detection Performance | wireframe_data_spec §13 | 부분 반영 | 임계값 이하 장면 동영상 저장 |
| F-038 | FPS / Latency 실시간 모니터링 + 로그 | AI 모니터링 | MVP | 08 AI Console Performance & Telemetry | wireframe_data_spec §13 | 반영 | 일/주/월 필터, 임계값 이하 시점 로그 진입 |
| F-039 | 장비 상태 (Telemetry) 실시간 모니터링 + 로그 | AI 모니터링 | MVP | 08 AI Console Camera/Device Status | wireframe_data_spec §13 | 반영 | 카메라 / GPU 온도 / 메모리 / 정상 범위 이탈 알림 |
| F-040 | 시스템 로그 조회 (AI/HW 카테고리) | AI 모니터링 | MVP | 08 AI Console System Logs | wireframe_data_spec §13 | 반영 | deviceId / requestId / stackTrace 상세, 다운로드 |

### 3.6 계정 관리 (F-041 ~ F-043) — MVP

> 도메인 설명: 사용자 계정 생성·수정·비활성화, 구역 권한 설정, 로그인 및 인증.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-041 | 계정 생성 + 수정/비활성화 | 슈퍼어드민, 운영 | MVP | 10-1 User List, 10-2 Invite User, 10-3 User Detail | wireframe_data_spec §15, role_based_ia §3 권한 부여 규칙 | 반영 | 비활성화 후 이력 보존 정책 |
| F-042 | 구역 권한 설정 | 슈퍼어드민, 운영 | MVP | 10-4 Permission Assignment, 11-3 Operator Assignment | wireframe_data_spec §15-16 | 반영 | 운영 관리자는 본인 Scope 이하만, 권한 변경 audit 로그 |
| F-043 | 로그인 + 비밀번호 관리 (JWT) | 전체 | MVP | 00-1 Login, 00-2 Password Reset Request, 09 Account Profile 비밀번호 변경 | wireframe_data_spec §5, §14 | 반영 | 00-1 중앙 로그인 패널 + 00-2 reset request 모달 확정. 이메일+비밀번호 입력 완료 전 Sign In disabled, 비밀번호 보기 토글, 실패 시 공통 에러. Reset은 이메일 입력 request state → submitted state. 최초 로그인 강제 비밀번호 변경 / 자동 로그인은 MVP 제외 |

## 4. 비기능 요구사항 매핑 (NF-001 ~ NF-018)

| NF-ID | 요구사항 | 현재 반영 위치 | 상태 | 보완 필요 |
|---|---|---|---|---|
| NF-001 | 재고 정확도 98% 이상 | 08 AI Console F-031, 07 Operational Stats F-020 | 부분 반영 | F-020에서 `(시스템 / 실제 전수조사) × 100` 산출 공식 표시 |
| NF-002 | 수동 점검 시간 50% 이상 단축 | 07 Operational Stats (Post-MVP) | 보류 | F-034 자동화 전후 비교에서 측정 |
| NF-003 | FEFO 준수율 측정 | 04 Validity Tracking, 07 Operational Stats F-005 | 반영 | 실시간 산출 — MongoDB Change Stream 연동 |
| NF-004 | 재고 변화 실시간 반영 | 01 Dashboard, 02-2 SKU Detail, 03-3 Section Detail | 반영 | **MongoDB Change Stream + Socket.io Push** (02 §3 통신 구조) |
| NF-005 | AI 탐지 신뢰도 85% 이상 유효 | 08 AI Console F-031 | 반영 | confidence threshold 필드 명시 |
| NF-006 | OCR 신뢰도 80% 미만 수동 확인 큐 | 08 AI Console F-033 pendingReview | 반영 | 자동 등록 기준 80% 명시 (03번 명세) |
| NF-007 | 다중 현장 지원 | 11 Company Management, role_based_ia | 반영 | `{site_id}/topic` MQTT 토픽 (02 §3) — 프론트는 site 선택 UI |
| NF-008 | 하드웨어 교체 대응 | 08 AI Console deviceId | 부분 반영 | 인터페이스 추상화 (02 §4) — 프론트는 deviceId/cameraId 표시 |
| NF-009 | 이벤트 유실 방지 | data_spec, 03_기능_명세 F-028 흐름 | 부분 반영 | resume token 기반 — 프론트 reconnect 정책 검토 |
| NF-010 | 중복 이벤트 방지 | data_spec | 부분 반영 | dedupKey / sourceEventId — Redis 기반 (02 §4) |
| NF-011 | 장비 이상 감지 | 05 Alert List (`device_issue`), 08 AI Console F-039 | 반영 | 운영자 Alert와 원본 System Log 분리 유지 |
| NF-012 | JWT 토큰 인증 | 00-1 Login, F-043 | 부분 반영 | 토큰 만료 → 재로그인 흐름 UI |
| NF-013 | Role 기반 기능 접근 제어 | role_based_ia, 10 User Management | 반영 | 메뉴 표시 + API 권한 동기화 |
| NF-014 | 구역 권한 제한 | role_based_ia, 10-4 Permission Assignment | 반영 | 현장 관리자 1개 창고 이하 제한 |
| NF-015 | 비밀번호 최초 강제 변경 | 09 Account Profile | 제외 | MVP에서는 임시 비밀번호 로그인 후 강제 변경 화면으로 이동하지 않음. 사용자가 필요 시 09 Account Profile에서 직접 변경 |
| NF-016 | AI 오인식 수동 보정 가능 | 02-2 SKU Detail F-014 | 부분 반영 | 보정 UI + 감사 이력 표시 |
| NF-017 | 수동 보정 이력 자동 인식과 구분 | 03-3 Section Events, F-019 | 부분 반영 | `eventType: manual_correction` 추가 |
| NF-018 | 이벤트 로그 검색 (카테고리/기간/키워드) | 05 Alert List, 08 AI Console System Logs | 부분 반영 | MongoDB 텍스트 인덱스 기반 (02 §5 ADR), Elasticsearch는 Post-MVP |

## 5. 신규/확장 항목 (이번 명세에서 새로 등장한 사항)

### 5.1 Slot ↔ Batch 데이터 모델

신규 명세는 Slot(Section 관찰용 물리 단위)과 Batch(SKU + 유통기한 묶음 논리 단위)를 명시적으로 분리했습니다. 두 개념의 가시성과 사용 위치가 다르다는 점이 중요합니다.

| 개념 | 사용 계층 | 화면 가시성 |
|---|---|---|
| Slot | 분석 서버 응답 매핑 / Cloud FastAPI 수량 산출 / OCR pendingReview 큐 | **백엔드 전용** — 화면에 노출 X |
| Batch | 백엔드 FEFO 차감·생성(F-029) / FEFO 위반 판정(F-030) | 백엔드 + **화면 일부 노출** |

| 영향 받는 v2 페이지 | 보완 필요 |
|---|---|
| 02-2 SKU Detail | Validity Summary에 Batch 단위 목록 (이미 반영). Slot은 노출하지 않음 |
| 03-2 Zone Detail | Section 카드까지만 표시. Slot 단위 미니 그리드는 도입하지 않음 |
| 03-3 Section Detail | `Quantity visualization only` 유지. Section 내부 칸은 실제 Slot 좌표를 의미하지 않음. SKU List에는 batch_id 표시 가능 (FEFO 위반 추적용) |
| 04 Validity Tracking | row 단위 = `SKU + Batch + expiryDate`. Slot은 row 상세에서 위치 식별용으로만 활용 (`slotId`는 검색·필터 X) |
| 05 Alert List | FEFO 위반 알림(F-007) 상세에 expectedBatch/pickedBatch 노출. Slot은 표기하지 않음 |
| 06 Alert Settings | F-002 위험 분류 기준이 SKU 단일이 아니라 가장 임박한 Batch 기준 |
| 데이터 모델 | `slotId`는 OCR/재고 산출 추적용으로 백엔드 모델에 보유. 프론트는 백엔드 응답에서 받은 batchId만 화면 단위로 노출 |
| 분석 서버 응답 | 2026-05-06 SSAFY 연동 PDF로 schema 확정. `items[]` 단일 배열 (item_id, sku, barcode, expiry_date, read_success, read_method, quantity, reason). SKU는 SSAFY가 `products` 마스터로 매핑. Cloud FastAPI가 Batch 단위로 가공하여 04 row에 반영 |

**프론트 처리 원칙**:

- 화면 표시 단위: Section / SKU / Batch / Capacity / Safety Stock
- 백엔드 내부 단위 (프론트 미노출): Slot, scan_id, target_item_id, items[] raw, retry_target_ids
- AI Monitoring Console (08)은 Grafana 위임 — frontend 화면이 아니라 Grafana에서 분석 서버 outer envelope과 items[] raw 모두 노출

### 5.2 Capacity (Baseline) ↔ Safety Stock 분리

`metric_definitions.md`는 두 개념이 모호하게 섞여 있습니다. 신규 명세는 명확히 분리:

| 개념 | 정의 | F-009 컬럼 | 알림 |
|---|---|---|---|
| Standard Qty / Capacity Standard | SKU별 적정 보유 수량 (관리자 설정, JIT 기준, 내부 `baselineQty`) | "Standard Qty" + "Capacity 현황" (양수 초과 / 음수 부족) | F-013 임계값 아님 |
| Safety Stock | 재고 부족 알림 임계값 (관리자 설정) | "안전 재고 기준" + "부족 수량" | **F-013 알림 트리거** |

| 보완 필요 |
|---|
| `metric_definitions.md` 갱신: §3 화면 표시 용어를 `Standard Qty / Capacity / Below standard / Low capacity / Refill needed` 기준으로 단순화 |
| `page_layout_outline.md` 06 Alert Settings: Stock Thresholds 영역에 Capacity와 Safety Stock 두 입력 필드 분리 |
| `page_data_requirements.md` §1 공통 필드: `capacityQty`, `safetyStockQty`, `belowSafetyStock`, `aboveCapacity` 명시 |
| `page_data_requirements.md` SKU API에 두 필드 분리 추가 |

### 5.3 입고 등록 (F-014 입고 부분) — **MVP 직접 입력**

플로터는 선반 정면만 촬영 가능 → 후면 입고 자동 인식 불가 → 담당자 직접 입력이 필요. 최신 `docs/03_기능_명세.md` F-014는 이 직접 입력 흐름을 **MVP 기능**으로 정의한다.

| 단계 | 처리 |
|---|---|
| MVP | 02-2 SKU Detail "신규 입고" 버튼에서 입고 등록 모달/패널 진입. SKU·유통기한·입고 수량·슬롯/위치 입력. 저장 시 신규 배치 생성 또는 동일 유통기한 배치 수량 합산, F-019 이벤트 로그 기록, F-009 재고 현황 즉시 갱신 |
| MVP 검증 정책 | 수동 입력 직후 즉시 플로터 재촬영은 하지 않음. Backend API → Device Control API 역방향 호출과 후면 입고 특성 때문에 즉시 검증 효과가 제한적 |
| Post-MVP | 정기 순찰(H-003)로 수동 입력값 정합성 검증. 별도 페이지/탭/모달 확장, 승인 흐름, 스캐너/모바일 연동 여부 재결정 |
| Post-MVP 확장 | 바코드 스캐너 / 모바일 연동으로 배치 자동 등록 (`docs/03_기능_명세.md` F-014 Post-MVP 아이디어) |

| 잔여 결정 / 추적 (`pending §2.18`) |
|---|
| MVP 입력 UI 형태 — 02-2 SKU Detail 헤더 액션 영역의 "신규 입고" 버튼에서 모달/패널로 진입하는 안을 우선 반영 |
| 슬롯/위치 입력을 `slot_id`로 직접 받을지, Zone/Section + 위치 메모로 받을지 백엔드 모델과 합의 필요 |
| Post-MVP에서 별도 페이지 vs SKU Detail 탭 vs 모달 확장 여부 재결정 |

### 5.4 분석 서버 응답 schema (F-028) — 2026-05-06 SSAFY 연동 PDF로 확정

```json
// overview (확정)
{
  "scan_id", "mode", "section_id", "frame_id",
  "next_action", "next_action_mm", "reason",
  "target_item_id", "retry_target_ids",
  "detected_item_count", "read_success_count", "read_fail_count",
  "items": [
    { "item_id", "sku", "barcode", "expiry_date",
      "read_success", "read_method", "quantity", "reason" }
  ]
}

// retry (확정)
{
  "scan_id", "mode", "section_id", "target_item_id",
  "next_action", "next_action_mm", "reason", "read_success",
  "item": { ... 위와 동일한 item 필드 ... }
}
```

핵심 결정:

- 분석 서버는 `sku`를 확정하지 않음 — barcode + ocr_text + expiry_date raw만 반환. SSAFY가 `products` 마스터로 매핑
- 매핑 우선순위: barcode → ocr_text → 매칭 실패 시 `UNKNOWN`
- `read_success` (판독)와 `sku_identified` (마스터 매칭) 분리 관리. 자세한 분류는 `metric_definitions.md` §9
- 수량은 item 단위 `quantity` 직접 반환 (기본 1). 기존 `slot_depth` 기반 부피 delta 계산은 폐기
- `target_slot_id` → `target_item_id`로 표기 통일

| 보완 필요 |
|---|
| `page_data_requirements.md` §7 분석 서버 응답 예시 → 신규 schema로 갱신 (✅ 완료) |
| `pending_design_decisions.md` §3.10 schema 갱신 + §2.10에 화면 표시 정책 잔여만 남김 (✅ 완료) |
| 분석 서버 outer envelope과 `items[]` raw는 **08 AI Monitoring Console (Grafana)** 에서만 노출. 04 Validity Tracking row 상세는 Cloud FastAPI가 Batch 단위로 가공한 결과만 표시 |

### 5.5 MongoDB Change Stream → Socket.io Push (실시간 갱신)

02 아키텍처 §3 통신 구조에 명시: `MongoDB → Web Dashboard | Change Stream + Socket.io | 단방향 | 재고 변화 실시간 Push`

| 영향 받는 v2 페이지 |
|---|
| 01 Dashboard 모든 카드 / 02-1 SKU List Qty / 03-2 Zone Detail / 03-3 Section Detail Events / 05 Alert List Summary chips |
| `architecture/architecture_plan.md` §16 Phase 6 (실시간 push) — Socket.io 활성화 |

### 5.6 차트 라이브러리 충돌 (NEW — 결정 필요)

| 출처 | 차트 라이브러리 |
|---|---|
| `docs/02_시스템_아키텍처.md` §4 | **D3.js** "고객사 요구사항" |
| `frontend/docs/architecture/architecture_plan.md` + `frontend/docs/architecture/chart_strategy.md` | **Chart.js 단일** (멘토 권장, 70KB로 충분), D3.js Post-MVP 재검토 |

**`pending §2.19` 신규 등록 예정**: 02 명세에 D3.js 명시 vs 프론트 결정 Chart.js — 양측 합의 필요. Heatmap (F-017) 같은 비표준 시각화가 MVP에 들어가면 차트 라이브러리 결정에 영향.

### 5.7 Out-Scope 항목 (01번 §4.2)

신규 명세에서 명시된 시스템 미포함 범위 (frontend 문서에서 다루지 않아야 할 항목):

- 자동 발주 실행 — 발주 문서 생성/승인까지 (F-023/F-024 Post-MVP), 실제 발주 시스템 연동 ❌
- 선반 후면 입고 자동 인식 — MVP는 F-014 직접 입력
- Elasticsearch — MVP 제외. MongoDB 텍스트 인덱스/일반 API 검색으로 시작하고 Post-MVP 검색 품질 고도화 시 검토
- 생산·제조 공정 관리 ❌
- 배송·운송 추적 ❌

## 6. 현재 기준 주요 갭 (요약)

| 영역 | 현재 상황 | 다음 보완 |
|---|---|---|
| F-ID 동기화 | 03번 기준 F-001~F-043 + NF-001~NF-018 매핑 완료 (이번 갱신) | 명세 변경 시 본 문서 우선 갱신 |
| Slot ↔ Batch 데이터 모델 | 화면 시각화 단위 = Section (변경 없음). Slot은 백엔드 전용 / Batch는 화면 일부 노출 | `page_data_requirements.md` Validity Row와 SKU Detail에 `batchId` 추가. `slotId`는 백엔드 매핑용 필드로 `page_data_requirements.md` Section 데이터 그룹 또는 분석 서버 응답 섹션에만 추가. 화면에 Slot은 도입하지 않음 |
| Capacity ↔ Safety Stock 분리 | `Standard Qty` / `Capacity Standard` 기준으로 1차 정리 | 06 Alert Settings 입력 필드와 Mock 필드 최종 구현 시 재검수 |
| F-014 입고 등록 화면 | 기존 frontend 문서는 **MVP placeholder / Post-MVP 실 구현**으로 되어 있었으나, 최신 03번 명세는 **MVP 직접 입력** | 02-2 SKU Detail에 "신규 입고" 버튼 + 입고 등록 모달/패널. SKU·유통기한·수량·슬롯/위치 입력, F-019 로그, F-009 즉시 갱신. v2 카탈로그 12개 유지 (별도 페이지 추가 안 함) |
| 분석 서버 SSAFY 추가 필드 | 보류 상태 | 기업측 협의 결과 추적 (`pending §2.10` 갱신) |
| 차트 라이브러리 | 02 명세=D3.js, 프론트 결정=Chart.js | 양측 합의 (`pending §2.19`) |
| MongoDB Change Stream + Socket.io | 02 아키텍처 명시, 프론트 Phase 6 예정 | architecture_plan §16 Phase 6 실행 |
| F-004 격리/출고 차단 UI | 미반영 | 04 Validity Tracking row 격리 표시, 출고 차단 플래그 |
| F-017 Zone 히트맵 | 미반영 | Chart.js 호환 여부 architecture/chart_strategy.md 확인 |
| NF-015 최초 비밀번호 강제 변경 | MVP 제외 | 임시 비밀번호 로그인 후 강제 이동 없음. 09 Account Profile에서 선택 변경 |
| MVP/Post-MVP 데드라인 | 명세에 없음 | 01번 §0 또는 §7에 날짜 추가 (현재는 bk_agent_working.md Track 2에만 추정치) |

## 7. 다음 작업

1. `pending_design_decisions.md` §2.18 (MVP 입고 등록 입력 UI 세부 결정), §2.19 (차트 라이브러리 합의 — 사용자 결정 대기), §2.10 갱신 (SSAFY 요청 필드 추적)
2. `metric_definitions.md`에 Capacity / Safety Stock 분리 + Batch 정의 섹션 추가 (Slot은 백엔드 전용이라 metric 문서 노출은 최소)
3. 데이터 필드 추가:
   - `page_data_requirements.md` (통합 카탈로그 + 내부 + JSON 예시) — `batchId`, `capacityQty`, `safetyStockQty`. `slotId`는 분석 서버 매핑용으로 백엔드 명세 섹션(§7 Validity Tracking 분석 서버 응답, §11 AI Console)에만 추가. 화면 표시 섹션에는 노출 안 함
   - `page_layout_outline.md` (화면 UI 블록) — `batchId`, `capacityQty`, `safetyStockQty` 표기. slotId는 노출 안 함
4. `page_layout_outline.md` 06 Alert Settings에 Stock Thresholds 컬럼을 Capacity 입력 + Safety Stock 입력으로 분리
5. F-014 입고 등록 MVP 입력 모달/패널 세부 필드 확정. 별도 02-4 페이지 추가는 현재 보류하고 v2 카탈로그(00–11) 유지
6. F-004 격리/출고 차단, F-017 히트맵 후속 점검
7. ~~08 AI Monitoring Console에 분석 서버 원본 응답 패널 추가~~ → **Grafana 위임으로 폐기** (`pending §3.20`). frontend 진입점만 책임. 진입 형태/권한 게이트는 `pending §2.20`에서 추적
