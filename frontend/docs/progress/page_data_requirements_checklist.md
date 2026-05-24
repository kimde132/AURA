# 페이지 데이터 요구사항 체크리스트 (신규 명세 기준)

> 최신 갱신: 2026-05-16 — `docs/project/06_pending_tasks.md`, `docs/project/07_decisions.md`, `docs/adr/021~036` 반영. ADR-020 slot 제거 / ADR-028 section_id int / ADR-033 event_type / ADR-035 refill items 등 backend 측 확정 사항을 frontend 체크리스트에 동기화. SSAFY 연동 최종 문서(`frontend/docs/SSAFY 연동용 최종 정리 문서.md`) 기준 frontend 누락 기능 §6 신설.

## 0. 문서 목적

이 문서는 **`docs/01_요구사항_명세.md`**(외부 공유용)와 **`docs/03_기능_명세.md`**(내부 개발용)의 F-ID·NF-ID 요구사항이 현재 frontend 설계 문서(v2 페이지 카탈로그 00–11)와 코드/Mock 어디에 흡수됐는지 추적하는 매핑 문서입니다.

- **단일 진실 원본 (SoT)**: `docs/03_기능_명세.md` (기능 상세) + `docs/01_요구사항_명세.md` (범위·NF) + `docs/02_시스템_아키텍처.md` (인프라·통신)
- **백엔드 진척·결정 단일 기준**: `docs/project/06_pending_tasks.md` (진행 상태) + `docs/project/07_decisions.md` (ADR 오버뷰) + `docs/adr/` (개별 ADR)
- **SSAFY ↔ 기업 연동 최종 정리**: `frontend/docs/SSAFY 연동용 최종 정리 문서.md` (2026-05-04, 김보경 작성, 기업 측 분석 서버 연동 양식 확정본)
- **v2 페이지 카탈로그 (UI)**: `frontend/docs/page_layout_outline.md`
- **운영 지표·상태값 단일 기준**: `frontend/docs/metric_definitions.md`
- **결정 대기 항목**: `frontend/docs/pending_design_decisions.md`

요구사항이 변경되면 본 문서를 먼저 갱신하고, 거기서 도출된 작업은 `pending_design_decisions.md` §2.x로, 반영 완료된 항목은 `pending_design_decisions.md` §3과 본 문서의 상태 컬럼을 함께 갱신합니다.

## 0.1 핵심 도메인 용어 (ADR-020 / ADR-028 / ADR-030 반영)

| 용어 | 정의 | 축 | 가시성 |
|---|---|---|---|
| Zone | 창고 내 물리적으로 구분된 구역 (예: Zone A) | 물리 — 큰 공간 | 화면 |
| **Section** | Zone 내 선반 구획. **재고 관리 최소 단위 (ADR-020)**. PK는 `section_id INT AUTO_INCREMENT` (ADR-028) | 물리 — Zone 하위 | **화면 가시 (최소)** |
| **section_code** | section의 표시·통신용 외부 식별자 (`S-1`, `S-2`). ADR-030 도입 | 식별자 — 외부 표기 | 화면 표시·임베디드 통신 |
| **section_no** | 임베디드 `goto_sec.num` 매핑용 정수 번호 | 식별자 — 임베디드 매핑 | 백엔드 / 임베디드 전용 |
| ~~Slot~~ | **ADR-020으로 제거**. slots 테이블 폐기, section이 재고 최소 단위 | — | — |
| **item_id** | 분석 서버 응답에서 감지된 개별 item의 임시 ID (구 `slot_id`에서 ADR-020으로 rename) | 분석 서버 — 임시 ID | **백엔드 / 분석 서버 전용** |
| SKU | 재고 관리 상품 식별 단위. SSAFY가 `products` 마스터로 매핑 결정 (분석 서버는 SKU 미확정) | 논리 — 상품 정체성 | 화면 |
| **Batch** | 동일 SKU 내 **유통기한이 다른 입고 단위** (`SKU + 유통기한` 묶음). FEFO 계산용 | 논리 — 유통기한 그룹 | **백엔드 FEFO 로직 + 화면 일부** |
| **Standard Qty / Capacity Standard (내부 `baselineQty`)** | SKU별 **적정 보유 수량 기준**. 관리자 설정. JIT 철학상 "이 정도 갖고 있어야 정상" | 운영 지표 — 정상 기준선 | 화면 (F-009 컬럼) |
| **Safety Stock (안전 재고)** | **재고 부족 알림 임계값**. Capacity와 별개의 알림 트리거 | 운영 지표 — 알림 임계값 | 화면 (F-009 / 06 Alert Settings) |
| **UNKNOWN 수량** | 감지는 됐지만 SKU 식별에 실패한 item 수. SSAFY 측 DB에서 집계 (SSAFY 연동 §2-3, §3-6) | 분석 결과 — 식별 실패 | **반영 (2026-05-18, §3.46)** — Last Scan 패널 인라인 마커 |
| FEFO | First Expired, First Out — 임박한 Batch부터 출고 | 정책 | — |
| JIT | Just In Time — Capacity 설정의 철학적 근거 | 정책 | — |

**물리 ↔ 논리 계층과 가시성 (ADR-020 반영)**:

```
물리:  Zone > Section [화면 최소 단위 / 재고 관리 최소 단위]
       (Slot은 ADR-020으로 폐기 — 더 이상 존재하지 않음)
논리:  SKU > Batch [백엔드 FEFO + 일부 화면 노출]

데이터 저장 구조:
  section_id: 1 / sku_id: SKU-001
    ├── batch_id: B001, expiry: 2026-06-01, qty: 5
    ├── batch_id: B002, expiry: 2026-07-15, qty: 8
    └── batch_id: B003, expiry: 2026-08-30, qty: 3
```

**규칙**:

- 한 Section에는 최대 3개 SKU의 여러 Batch가 적재 (2026-05-11 재고 적재 정책 확정)
- 한 Batch가 여러 Section에 분산될 수도 있음 (대량 입고 시)
- ~~Slot은 분석 서버 응답 매핑용~~ → `item_id`로 통일 (ADR-020). 분석 서버 응답의 `items[]` 단위 임시 ID로만 존재. 화면 노출 없음
- Batch는 FEFO 차감/생성(F-029) / FEFO 위반 판정(F-030) 로직에 사용되며, 화면에는 SKU Detail Validity Summary와 Validity Tracking row 단위(`SKU + Batch + expiryDate`)로 일부 노출됨
- 화면 시각화는 **Section 카드까지** (03-2 Zone Detail). Section 내부는 03-3 Section Detail에서 `Quantity visualization only`로 표시되며 실제 슬롯 좌표는 의미하지 않음

**Capacity ↔ Safety Stock**:

```
Standard Qty / Capacity Standard ─ 정상 운영 기준선 (관리자 설정, 내부 baselineQty)
Safety Stock (안전 재고) ── 알림 트리거 임계값 (관리자 설정, 보통 Capacity보다 낮음)

부족 수량 = MAX(0, Safety Stock - 현재 재고)            → F-013 알림 트리거
Capacity 현황 = 현재 재고 - Standard Qty                → F-009 컬럼 (양수: 초과 / 음수: 부족)
```

**Section worst-case 승격 (ADR-021)**:

```
Section.stock_status = worst(child SKU stock_status)
심각도 순위: out_of_stock(0) > critical(1) > warning(2) > watch(3) > normal(4)
overstock 제외 (normal과 동급 취급)

Section.capacity_rate = sum(current_qty) / sum(standard_qty)
  → SKU별 평균 아님 (전체 공간 활용률 직관)
```

## 0.2 MVP 운영 가정 (Baseline 보유 전제)

MVP는 **3개월 단위 전수조사로 baseline 수량이 이미 확보된 상태**에서 시작한다고 가정합니다. 이 가정 위에서 시스템은 baseline에서의 **변화량(입고/출고)** 파악을 우선 목표로 합니다.

> **2026-05-16 갱신**: F-014 입고 등록은 02-1 SKU List 상단 `신규 입고` 버튼에서 [02-4 New Inbound Modal](../src/components/inventory/NewInboundModal.js) 로 진입하는 MVP 형태로 구현 완료. backend `POST /inventory/inbound` ([backend/app/api/v1/inventory.py:222](../../backend/app/api/v1/inventory.py#L222)) 정합. 단, 기존 SKU·Section 매핑이 있는 경우만 허용 (최초 입고는 backend batch 초기화 필요 — `pending §2.41` 참조).
>
> **2026-05-24 v2 narrative 갱신**: 위 modal entry/API는 fallback 경로로 유지하되, v2 정상 흐름의 입고 등록은 SSS scan 응답 (`ScanItem.expiry_date` 포함) 으로 backend `process_scan_result` 가 자동 처리 (수동 modal 호출 없음). modal은 SSS 다운/미등록 SKU/인식 실패 보정용. 자세한 흐름: [demo_scenario_v2.md](../../../docs/demo/demo_scenario_v2.md), [ADR-044 갱신 노트](../../../docs/adr/adr_044_batch_by_expiry_date.md).

| 항목 | MVP 가정 / 처리 방식 |
|---|---|
| 초기 재고 (baseline) | **이미 보유** (운영 시작 시점에 전수조사로 확정된 SKU별 수량 입력 또는 가상 데이터) |
| 변화량 파악 | **MVP의 핵심 목표** — 카메라 + 분석 서버로 입출고 자동 감지하여 baseline 대비 변화 추적 |
| Capacity (적정 보유 수량) | 관리자가 SKU별 설정 (가상 데이터 가능) |
| 안전 재고 | 관리자가 SKU별 설정 |
| 신규 입고 등록 (F-014 입고 부분) | **MVP 완료 (2026-05-16)** — NewInboundModal 단일 SKU 입고. payload: `{sku_id, section_id, expiry_date, qty}`. mock + 실 API 양방향 연결. 기존 (site_id, section_id, sku_id) batch 문서 없으면 400 (`pending §2.41`) |
| 수동 재고 보정 (F-014 보정 부분) | **MVP**. AI 오인식 / baseline 차이 발생 시 SKU 수량을 직접 수정. 이력은 F-019에 기록 |
| 전수조사 주기 | 3개월(시스템 도입 환경 기준 6개월에서 단축 효과 측정) |

## 0.3 원본 명세 정합성 주의

`docs/03_기능_명세.md`에는 2026-05-08 시점에 병합 충돌 표식(`<<<<<<<`, `=======`, `>>>>>>>`)이 남아 있었습니다. **2026-05-16 시점 — backend 측 `docs/result.md`(audit) CRITICAL 5개 / WARNING 9개 모두 해소 보고**(`06_pending_tasks.md`:413-418) 되었으나 frontend는 충돌 해소 후 본문을 직접 확인하지 않았습니다.

본 문서의 반영 원칙:

- F-014 입고는 **MVP 완료 처리**. NewInboundModal 단일 SKU 입력. 다중 SKU 일괄 입고는 Post-MVP.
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
| 반영 | 현재 문서·코드에 명확히 반영됨 |
| 부분 반영 | 방향은 반영됐지만 데이터 / UI 세부 기준 보완 필요 |
| 신규 추가 | 이번 명세에서 새로 등장하여 검토 필요 |
| 구조 변경 | 기존 요구사항이 v2 IA에서 다른 페이지/기능으로 흡수됨 |
| 보류 | Post-MVP 또는 정책 결정 대기 |
| 추가 필요 | 현재 frontend 문서에 별도 항목 부족 |
| **누락 (SSAFY)** | SSAFY 연동 최종 정리 문서에는 명시되어 있으나 frontend 카탈로그에 부재 |

## 2. v2 페이지 ↔ F-ID 역방향 인덱스

각 v2 페이지에 어떤 F-ID가 흡수됐는지를 빠르게 찾기 위한 역방향 매핑입니다.

| v2 페이지 | 흡수된 F-ID |
|---|---|
| 00 Auth | F-043 |
| 01 Dashboard | F-009, F-013, F-018, F-020 (요약 진입), F-002~F-004 (Validity 카드 진입) |
| 02 Inventory - SKU | F-009, F-010, F-011, F-012, F-013, F-014 (수동 보정 + **입고 등록 MVP 완료**) |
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
| **(미배치) — §6 SSAFY 누락** | Section 드래그 설정 UI / Scan 시작·종료 컨트롤 / Retry·실패 항목 관리 |

## 3. 도메인별 F-ID 반영 매핑

### 3.1 배치·유통기한 관리 (F-001 ~ F-008) — MVP

> 도메인 설명: 배치 단위 재고 관리, 유통기한 인식·분류·FEFO 검증·알림. "지금 이 선반의 유통기한 상태와 FEFO 준수 여부"에 답하는 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-001 | 유통기한 결과 조회 (배치 단위) | 운영, 현장 | MVP | 04 Validity Tracking, 02-2 SKU Detail Validity Summary | page_layout §9, page_data_req §6 | **반영** | 화면에는 Batch 단위만 노출. ~~Slot은 백엔드 매핑용으로만~~ → ADR-020으로 slot 폐기, `item_id` 임시 ID로만 백엔드 잔존. **2026-05-17 정밀검증: ValidityListPage batch row + 상태색상 + 필터 구현 확인 (구 "부분 반영" 라벨 stale 해소, work_plan §10.3)** |
| F-002 | 위험 품목 분류 (정상/경고/위험 3단계) | 운영, 현장 | MVP | 04 Validity Tracking row 색상, 06 Alert Settings 기준일 | metric_definitions §5, ADR-019 | 부분 반영 | 3단계 색상 (초록/노랑/빨강) 기준일 설정 UI |
| F-003 | 유통기한 임박 알림 | 운영, 현장 | MVP | 05 Alert List (`expiry_warning`), 01 Dashboard Validity 카드 | ADR-019, socket_io_guide §alert | 반영 | Alert 임박 기준값과 위험 기준값 분리 표시 |
| F-004 | 유통기한 만료 경고 알림 + 출고 차단 | 운영, 현장 | MVP | 05 Alert List, 04 Validity Tracking 격리 표시 | ADR-019 | **반영 (2026-05-18)** | 04 Validity: `status==='expired'` row 옅은빨강 배경 + `출고 차단/Hold` 뱃지. 파생 표시(새 backend 필드 없음), 동작·데이터 무변경. (05 Alert List 경고는 기존 alert 흐름) |
| F-005 | FEFO 준수율 시각화 (도넛 차트) | 운영 | MVP | 07 Operational Stats KPI | wireframe §12 | 부분 반영 | 도넛 차트 + 기간 필터 (일/주/월) |
| F-006 | FEFO 위반 현황 조회 (Bar 차트) | 운영 | MVP | 07 Operational Stats, 04 Validity Tracking | wireframe §12 | 부분 반영 | 구역별/SKU별 위반 Bar 차트, 클릭 시 상세 |
| F-007 | FEFO 위반 알림 | 운영, 현장 | MVP | 05 Alert List (`fefo_violation`) | ADR-013, internal_service.py:427 | 반영 | F-030 위반 판정 → 알림 전달 흐름 명시. **backend 구현 완료** |
| F-008 | 구역별(ROI) FEFO 준수율 조회 | 운영, 현장 | MVP | 03 Zone Detail, 07 Operational Stats | page_layout §8 | **반영 (2026-05-18)** | 03-2 Zone Detail `Zone FEFO Compliance` 카드 — 준수율% + 위반건수 + 위반 이력 top5. `zoneStore.fefo` + mock/실API `GET /expiry/fefo/by-zone` 정합. **[2026-05-19] R-1 Recent Zone Events 동반 → FEFO 카드와 반응형 2열 split(≤1100px 스택). FEFO 위반 SKU = `skuName ?? sku_id 링크 ?? '—'` 방어(실 API sku_id-only 대비, `followup Q-10`)**. (07 Op Stats 측 F-005/006 도넛/Bar는 별도) |

### 3.2 재고 관리 (F-009 ~ F-014) — MVP

> 도메인 설명: SKU별 현재 재고 조회, 변화 이력, 수동 보정, 입고 등록. "지금 재고가 어떤 상태인가"에 답하는 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-009 | 재고 현황 대시보드 | 운영, 현장 | MVP | 02-1 SKU List + 01 Dashboard Capacity 카드 | page_layout §6, ADR-018, **backend_inventory_agreements §3.2** | 부분 반영 | **§3.2 합의 기준 (2026-05-17 교정, 구 "7컬럼 정렬" 폐기)** — 02-1 표시: `current/standard_qty` 동반표기 + `target_shortage_qty` 부족문구 (capacity_rate 정렬·stock_status 뱃지·location 은 기 반영). 02-1 **미표시 합의**: 금월소모량(→02-2 F-015), Capacity현황(`capacity_rate`로 대체·`capacity_status` 선택/제거가능), 안전재고 raw(→06 Alert Settings 이연), fefo_status(→02-2). 부족수량 standard↔safety 기준은 별도 논의(잠정) |
| F-010 | 구역별 배치 현황 조회 + 시각화 | 운영, 현장 | MVP | 03-2 Zone Detail (Section 카드), 02-1 SKU List Location | page_layout §8, ADR-021 | 부분 반영 | Section worst-case 승격 (ADR-021) frontend mock에 반영 점검. `Ctrl+F` 품목 검색 단축키 |
| F-011 | 재고 변화 시각화 (전후 수량) | 운영, 현장 | MVP | 03-3 Section Detail (02-1 행별 보류 §2.50) | page_layout §7-8, pending §2.50 | 부분 반영 | 02-1 행별 변화량 컬럼 **보류 (pending §2.50, 2026-05-17)** — 고객 SSAFY §22-2 엔 변화량 없음(§22-1 은 section 요약). 고객 요구는 03-3 충족: 이벤트별 ±N (Recent Events Change ✅) + scan 요약 (§6.5 KPI, `scan_sessions.delta_qty` 백엔드 존재). "page_layout §7-8" 출처표기는 02-1 영역에 변화량 명세 없음(정정) |
| F-012 | 재고 변화 이력 조회 (최대 3개월) | 운영, 현장 | MVP | 02-2 SKU Detail Stock Trend chart | backend `/inventory/stock/{sku_id}/trend` (`06_pending_tasks` ✅) | 반영 | 일/주/월 단위 필터, 발주 비교 평가 지표. Phase 5.4 frontend 진입 완료 (2026-05-15) |
| F-013 | 재고 부족 경고 알림 (안전 재고 기준) | 운영, 현장 | MVP | 05 Alert List (`stock_warning`/`stock_critical`/`out_of_stock`/`stock_overstock`), 01 Dashboard Stock Watchlist | metric_definitions §6, ADR-019 | 반영 | backend alert_jobs.py가 6단계 stockStatus → 4종 alert_type 매핑 (`alert_jobs.py:281-285`) |
| F-014 (보정) | 수동 재고 보정 | 운영, 현장 | **MVP** | 02-2 SKU Detail 헤더 `[✎ 재고 보정]` → AdjustStockModal | backend `POST /inventory/manual` (`inventory.py:203`) | **반영 (2026-05-18, §3.52)** | AdjustStockModal (절대값·감소 전용·사유 필수·감소분 FEFO 자동차감). 이력 = `event_type:picking`+`detected_by=user`(JWT)+`reason` (F-019 연계). 증가 정정은 New Inbound 경로 |
| F-014 (입고) | 신규 입고 등록 | 운영, 현장 | **MVP 완료** | 02-1 SKU List 상단 `New Inbound` 버튼 → 02-4 New Inbound Modal | NewInboundModal.js, layout §02-4, pending §2.41 | **반영 (2026-05-16)** | 단일 SKU 입력 form (SKU/Zone/Section/Expiry/Qty + 3-카드 preview). backend `POST /inventory/inbound` 정합. 기존 (site_id, section_id, sku_id) batch 문서 없으면 400 분기 메시지 (`pending §2.41`). 다중 SKU 일괄 입고는 Post-MVP |

### 3.3 운영 인텔리전스 (F-015 ~ F-024) — MVP 6 + Post-MVP 4

> 도메인 설명: 재고 데이터 집계·분석으로 운영 판단 근거 제공. KPI·통계·예측·발주. "데이터로 무엇을 판단할 수 있는가"에 답하는 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-015 | 재고 소모량 집계 (월간 SKU별) | 운영, 현장 | MVP | 07 Operational Stats Trend, 02-2 SKU Detail | wireframe §12, backend_inventory_agreements §3.2 | 부분 반영 | 07 OpStats SKU Consumption (`/analytics/consumption`) Phase 5.6 완료. 금월소모량 (`/inventory/stock` `monthly_consumption`) = **02-2 SKU Detail 보조 (§3.2 line195 합의) 방향, frontend 02-2 미구현** — 구체 위치/형태는 F-021 시계열 예측 논의 시 확정. 구 "F-009 02-1 컬럼 연결"은 §3.2 List 미표시 합의로 폐기 (2026-05-17) |
| F-016 | 출고 빈도 분석 | 운영, 현장 | MVP | 07 Operational Stats | wireframe §12 | 부분 반영 | F-028 결과 수신, 빈도 상위 정렬 |
| F-017 | Zone별 접근 빈도 시각화 (Bar + 히트맵) | 운영 | MVP | 07 Operational Stats | wireframe §8, §12 | **반영 (2026-05-18)** | 07 Op Stats Zone Activity = A+ 비율폭 색타일 히트맵(폭·색강도 ∝ accessCount, `/analytics/zone-access` 정합). 하단 4카드 고정 2×2(reflow 0). 단일 zone: KPI `전체 기준` 태그·Zone Activity 안내(숨김 X). **Zone Overview 복제 안 함**(중복 회피, BK 결정 — checklist의 03-1 병기는 후보 나열이었음). 트리맵/2D 시간매트릭스·dwell(B-3)·Op Stats 분할 = Post-MVP `pending §2.56/§2.57` |
| F-018 | 종합 운영 통계 (유통기한/FEFO/재고/이상행동) | 운영 | MVP | 07 Operational Stats | wireframe §12 | 부분 반영 | 이상행동 항목은 F-022 Post-MVP 연동 후 활성화 |
| F-019 | 운영 이벤트 로그 조회 | 운영, AI 모니터링 | MVP | 03-3 Section Detail Events, 05 Alert List, 08 AI Console System Logs | ADR-033, wireframe §13 | **반영** | **5개 카테고리 분리** (재고변동/행동/AI성능/시스템·HW/사용자관리) — 운영자는 1·2·5번, AI 모니터링은 3·4번. **event_type 재정의 (ADR-033)**: `PLOTTER_ENTER` / `PLOTTER_EXIT` / `ZONE_EXIT` (`ZONE_ENTER` 제거). **2026-05-17 정밀검증: SectionDetailPage `getEventLabel()` + snapshot 버튼 구현 확인 → "반영". ADR-033 신규 event_type(PLOTTER_*) 라벨 커버 여부만 미세 점검 잔여 (work_plan §10.3)** |
| F-020 | KPI 대시보드 (재고정확도/FEFO/AI탐지정확도) | 운영, 슈퍼어드민 | MVP | 07 Operational Stats KPI 카드 | wireframe §12 | 반영 | 일/주/월 단위 통계 그래프. Phase 5.5 frontend 진입 완료 (2026-05-15) |
| F-021 | 소비 패턴 예측 + 사전 알림 (PyTorch 시계열) | 운영 | Post-MVP | 07 Operational Stats Decision Candidates, 05 Alert List | wireframe §12 | 보류 | F-009 금월 예상 소모량 컬럼 활성화 트리거 |
| F-022 | 이상행동 감지 + 알림 (무단접근/반복방문/체류초과) | 운영, 현장 | Post-MVP (FE 시연 ✅) | 05 Alert List (`abnormal_access`), 08 AI Console Detection 패널 | wireframe §10, §13 | **FE mock-first 시연 반영 (C-5, 2026-05-19)** | alertsMock `abnormal_access` 2건 + AlertDetailModal 스냅샷 블록 + `alertConstants` Type 매핑 채움(구 "비어 있음" 해소) + 전역 alert i18n. **실 연결 = Post-MVP**: backend ML 이상행동 감지 + 고정카메라 S3 이미지 (`post_mvp_backlog #2/#15`·`followup Q-10`). F-032 MediaPipe 후 정확도 향상 |
| F-023 | 자동 발주 문서 생성 | 운영 | Post-MVP | 07 Operational Stats Refill Candidates | wireframe §12 | 보류 | F-021 트리거, PurchaseOrder 자동 생성 |
| F-024 | 발주 승인 워크플로 | 운영, 슈퍼어드민 | Post-MVP | 07 Operational Stats Request List | wireframe §12 | 보류 | 검토 → 승인/거부/부분 수정 승인 |

### 3.4 AI 추론 엔진 (F-025 ~ F-032) — 시스템 내부

> 도메인 설명: 사용자가 직접 조작하지 않는 시스템 내부 로직. UI 화면이 없는 항목 위주이며, 결과만 다른 도메인에 원천 데이터로 공급한다.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-025 | 사람 객체 탐지 (YOLO) | 시스템 | MVP | 시스템 내부 (08 AI Console Detection 결과만 노출) | docs/03_기능_명세.md F-025 | 반영 (UI 없음) | confidence는 F-031 원천 |
| F-026 | Zone 진입 감지 + 이탈 확정 | 시스템 | MVP | 시스템 내부 (08 AI Console Motion 결과만 노출) | ADR-026, ADR-029 | 반영 (UI 없음) | F-017 Zone 접근 빈도 원천. AI 서버 단일 창구 = DCA (ADR-026) |
| F-027 | ROI 접근 확정 판별 (겹침 30%, 2초, 모션) | 시스템 | MVP | 시스템 내부 | ADR-027 | 반영 (UI 없음) | F-028 트리거 조건. `camera_id + roi_id → zone_id` 매핑 (ADR-027) |
| F-028 | 이탈 후 재고 변화 산출 (Plotter Before/After) | 시스템 | MVP | 시스템 내부, 결과는 02-1 SKU List + 03-3 Section Events에 반영 | ADR-024, ADR-029, SSAFY 연동 §11 | 반영 | **분석 서버 응답 schema 확정 (SSAFY 연동 §11)** — `items[]` 단일 배열 (`item_id, sku, barcode, expiry_date, read_success, read_method, quantity, reason`). SKU는 SSAFY가 `products` 마스터로 매핑 (분석 서버는 `sku=null` 가능). retry 응답은 단건 `item` (§11-3) |
| F-029 | 보충/피킹 행동 판단 + 배치 반영 | 시스템 | MVP | 시스템 내부, 결과는 02 Inventory + 04 Validity에 반영 | internal_service.py:255-405 | 반영 | FEFO 가정 차감 / 신규 배치 생성 로직. **backend 구현 완료** (`_handle_picking`, `_handle_replenishment`) |
| F-030 | FEFO 준수 여부 판별 | 시스템 | MVP | 시스템 내부, 결과는 F-007 알림 / F-005 시각화에 공급 | internal_service.py:283-307, ADR-013 | 반영 | After OCR 비교 로직. **backend 구현 완료** (batch_1 depleted + OCR 잔존 → 위반) |
| F-031 | 탐지 정확도 수치화 | 시스템 | MVP | 08 AI Console Performance 패널, F-020 KPI 원천 | monitoring.py | 반영 | confidence 평균 + 임계값 기반 유효 탐지율. 80% 미만 scan_logs 기록 (ADR-017) |
| F-032 | MediaPipe Pose 모션 감지 | 시스템 | MVP | 시스템 내부 (08 AI Console Motion 결과 노출) | docs/03_기능_명세.md F-032 | 반영 (UI 없음) | F-027/F-029/F-022 정확도 향상 공통 입력 |

### 3.5 AI 모니터링 (F-033 ~ F-040) — MVP 6 + Post-MVP 2

> 도메인 설명: AI 추론 엔진과 하드웨어 장비의 성능·상태 추적, 저신뢰 인식 결과 보정, 시스템 기술 로그 관리. 운영자와 완전히 분리된 기술 콘솔 도메인.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-033 | 저신뢰 OCR 결과 관리 (pendingReview 큐) | AI 모니터링 | MVP | 08 AI Console (Grafana) | ADR-017, SSAFY 연동 §3-6 | 변경 반영 | **ADR-017**: confidence 80% 미만은 scan_logs 기록 후 스킵 (pendingReview 미사용). **SSAFY 연동 §3-6**: `read_success` (판독)와 `sku_identified` (마스터 매칭) 분리 관리. `read_success=true & sku_identified=false`는 `reason: barcode_or_ocr_read_but_sku_mapping_failed` 처리 |
| F-034 | 자동화 전후 효율 비교 | AI 모니터링 | Post-MVP | 08 AI Console (Post-MVP 패널) | wireframe §13 | 보류 | 재고 소진율 / 보충 누락율 비교 |
| F-035 | AI 시스템 성능 비교 (CPU/Traffic/Precision/Latency) | AI 모니터링 | Post-MVP | 08 AI Console (Post-MVP 패널) | wireframe §13 | 보류 | 행동 분석 도입 전후 4개 지표 |
| F-036 | OCR 정확도 시각화 (분포 히스토그램) | AI 모니터링 | MVP | 08 AI Console (Grafana) | wireframe §13 | Grafana 위임 (`pending §3.20`) | confidence 미명시이므로 `read_success` / `read_method` 분포로 대체 |
| F-037 | Detection 정확도 시각화 + 임계값 알림 | AI 모니터링 | MVP | 08 AI Console Detection Performance | wireframe §13 | 부분 반영 | 임계값 이하 장면 동영상 저장 |
| F-038 | FPS / Latency 실시간 모니터링 + 로그 | AI 모니터링 | MVP | 08 AI Console Performance & Telemetry | wireframe §13 | 반영 | 일/주/월 필터, 임계값 이하 시점 로그 진입 |
| F-039 | 장비 상태 (Telemetry) 실시간 모니터링 + 로그 | AI 모니터링 | MVP | 08 AI Console Camera/Device Status | wireframe §13 | 반영 | 카메라 / GPU 온도 / 메모리 / 정상 범위 이탈 알림 |
| F-040 | 시스템 로그 조회 (AI/HW 카테고리) | AI 모니터링 | MVP | 08 AI Console System Logs | wireframe §13 | 반영 | deviceId / requestId / stackTrace 상세, 다운로드 |

### 3.6 계정 관리 (F-041 ~ F-043) — MVP

> 도메인 설명: 사용자 계정 생성·수정·비활성화, 구역 권한 설정, 로그인 및 인증.

| F-ID | 기능명 | 사용자 | 범위 | v2 페이지 매핑 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|---|---|
| F-041 | 계정 생성 + 수정/비활성화 | 슈퍼어드민, 운영 | MVP | 10-1 User List, 10-2 Invite User, 10-3 User Detail | role_based_ia §3, ADR-004 | 반영 | 비활성화 후 이력 보존 정책 |
| F-042 | 구역 권한 설정 | 슈퍼어드민, 운영 | MVP | 10-4 Permission Assignment, 11-3 Operator Assignment | wireframe §15-16 | 반영 | 운영 관리자는 본인 Scope 이하만, 권한 변경 audit 로그 |
| F-043 | 로그인 + 비밀번호 관리 (JWT) | 전체 | MVP | 00-1 Login, 00-2 Password Reset Request, 09 Account Profile 비밀번호 변경 | ADR-004 | 반영 | JWT logout Redis blacklist 구현 완료 (`06_pending_tasks` ✅). Password reset request API + admin 처리 큐 구현 완료 |

## 4. 비기능 요구사항 매핑 (NF-001 ~ NF-018)

| NF-ID | 요구사항 | 현재 반영 위치 | 상태 | 보완 필요 |
|---|---|---|---|---|
| NF-001 | 재고 정확도 98% 이상 | 08 AI Console F-031, 07 Operational Stats F-020 | 부분 반영 | F-020에서 `(시스템 / 실제 전수조사) × 100` 산출 공식 표시 |
| NF-002 | 수동 점검 시간 50% 이상 단축 | 07 Operational Stats (Post-MVP) | 보류 | F-034 자동화 전후 비교에서 측정 |
| NF-003 | FEFO 준수율 측정 | 04 Validity Tracking, 07 Operational Stats F-005 | 반영 | 실시간 산출 — MongoDB Change Stream 연동 |
| NF-004 | 재고 변화 실시간 반영 | 01 Dashboard, 02-2 SKU Detail, 03-3 Section Detail | **반영 (backend) / 진입 대기 (frontend)** | **backend: MongoDB Change Stream + Socket.io 구현 완료** (`changestream.py`, `socketio.py`). **frontend: Phase 6 진입 예정** — `inventory_update` / `alert` 두 채널 subscribe 필요. enum 정합 확인 완료 (frontend `alertConstants.js` = backend `alert_jobs.py` 7종 일치) |
| NF-005 | AI 탐지 신뢰도 85% 이상 유효 | 08 AI Console F-031 | 반영 | confidence threshold 필드 명시 |
| NF-006 | OCR 신뢰도 80% 미만 수동 확인 큐 | 08 AI Console F-033 | 반영 | ADR-017: 80% 미만 scan_logs 기록 후 스킵 |
| NF-007 | 다중 현장 지원 | 11 Company Management, role_based_ia | 반영 | `site_id` room 자동 join (Socket.io) |
| NF-008 | 하드웨어 교체 대응 | 08 AI Console deviceId | 부분 반영 | 인터페이스 추상화 — 프론트는 deviceId/cameraId 표시 |
| NF-009 | 이벤트 유실 방지 | data_spec, 03_기능_명세 F-028 흐름 | 부분 반영 | resume token 기반 — 프론트 reconnect 정책 검토 |
| NF-010 | 중복 이벤트 방지 | data_spec | 부분 반영 | Redis 이전 상태 저장으로 중복 알림 방지 (`07_decisions §알림 중복 방지`) |
| NF-011 | 장비 이상 감지 | 05 Alert List (`device_issue`), 08 AI Console F-039 | 부분 반영 | **현재 backend는 `device_issue` alert_type 미발사** (alertConstants 매핑 비어 있음). 운영자 Alert와 원본 System Log 분리 유지 |
| NF-012 | JWT 토큰 인증 | 00-1 Login, F-043 | 부분 반영 | 토큰 만료 → 재로그인 흐름 UI. Redis blacklist 구현 완료 |
| NF-013 | Role 기반 기능 접근 제어 | role_based_ia, 10 User Management | 반영 | 메뉴 표시 + API 권한 동기화 |
| NF-014 | 구역 권한 제한 | role_based_ia, 10-4 Permission Assignment | 반영 | 현장 관리자 1개 창고 이하 제한 |
| NF-015 | 비밀번호 최초 강제 변경 | 09 Account Profile | 제외 | MVP에서는 임시 비밀번호 로그인 후 강제 변경 화면으로 이동하지 않음. 사용자가 필요 시 09 Account Profile에서 직접 변경 |
| NF-016 | AI 오인식 수동 보정 가능 | 02-2 SKU Detail F-014 | **반영 (2026-05-18)** | AdjustStockModal (감소 전용·사유 필수) |
| NF-017 | 수동 보정 이력 자동 인식과 구분 | 03-3 Section Events, F-019 | **반영 (2026-05-18)** | 수동 = `detected_by=user`(JWT)+`reason`, 자동 = `detected_by=system` |
| NF-018 | 이벤트 로그 검색 (카테고리/기간/키워드) | 05 Alert List, 08 AI Console System Logs | 부분 반영 | MongoDB 텍스트 인덱스 기반. Elasticsearch는 Post-MVP |

## 5. 신규/확장 항목 (이번 명세에서 새로 등장한 사항)

### 5.1 Slot 제거 (ADR-020) + Section이 재고 최소 단위

이전 checklist는 Slot(Section 관찰용 물리 단위)을 백엔드 전용 개념으로 명시했으나, **ADR-020 (2026-05-13 부근 확정)** 에서 `slots` 테이블 자체가 폐기됐습니다.

| 개념 | 변경 전 | 변경 후 (ADR-020) | 화면 가시성 |
|---|---|---|---|
| Slot | section 관찰용 물리 단위 | **폐기** | — |
| section_id | 화면 최소 + slot 상위 | **재고 관리 최소 단위 PK (INT, ADR-028)** | 백엔드 + 화면 |
| item_id | 미존재 | **분석 서버 응답의 감지 item 임시 ID** (구 target_slot_id 대체) | 백엔드 / 분석 서버 전용 |
| Batch | SKU + 유통기한 묶음 | 유지 (변경 없음) | 백엔드 + **화면 일부 노출** |

| 영향 받는 v2 페이지 | 보완 필요 |
|---|---|
| 02-2 SKU Detail | Validity Summary에 Batch 단위 목록 (이미 반영). Slot은 노출하지 않음 — 변경 없음 |
| 03-2 Zone Detail | Section 카드까지만 표시. Slot 단위 미니 그리드는 도입하지 않음 — 변경 없음 |
| 03-3 Section Detail | `Quantity visualization only` 유지. Section 내부 칸은 실제 Slot 좌표를 의미하지 않음. SKU List에는 batch_id 표시 가능 (FEFO 위반 추적용) |
| 04 Validity Tracking | row 단위 = `SKU + Batch + expiryDate`. **`slotId` 필드 자체 제거** (page_data_req §6에서 deprecation 표기 필요) |
| 05 Alert List | FEFO 위반 알림(F-007) 상세에 expectedBatch/pickedBatch 노출. Slot 미표기 |
| 06 Alert Settings | F-002 위험 분류 기준이 SKU 단일이 아니라 가장 임박한 Batch 기준 |
| 데이터 모델 | `slotId` 모든 frontend 모델·mock에서 제거. `item_id`는 백엔드 / Grafana 전용. 분석 서버 응답의 `items[]` raw는 화면에 노출하지 않음 |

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

### 5.3 입고 등록 (F-014 입고 부분) — **MVP 완료 (2026-05-16)**

플로터는 선반 정면만 촬영 가능하므로 후면 입고 자동 인식은 어렵습니다. 따라서 frontend가 직접 입고 등록 UI를 제공:

| 단계 | 처리 |
|---|---|
| **MVP 완료** | 02-1 SKU List 상단 `New Inbound` 버튼 → 02-4 New Inbound Modal. 단일 SKU 입력 (SKU/Zone/Section/Expiry/Qty + 3-카드 preview) |
| API 정합 | backend `POST /inventory/inbound` ([inventory.py:222](../../backend/app/api/v1/inventory.py#L222)). request body: `{sku_id, section_id, expiry_date, qty}` |
| Backend 제약 | 기존 `(site_id, section_id, sku_id)` batch 문서 없으면 400. frontend가 한국어 시그니처 메시지 감지 → i18n `newInbound.error.noBatchDoc` 분기 |
| Post-MVP | 다중 SKU 일괄 입고, barcode 스캐너 / 모바일 연동, 승인 흐름, 별도 페이지 vs 모달 패턴 재결정 |

| 잔여 결정 (`pending §2.41`) |
|---|
| 실 API 검증 — DB seed 완료 후 `VITE_USE_MOCK=false` 검증 turn 진입 |
| 400 분기 메시지 backend 변경 시 frontend 시그니처 동기화 (또는 backend error code 필드 추가 협의) |
| section_id 타입 — backend INT (ADR-028), mock string (`sec-A1`). frontend `parseSectionId` helper로 양쪽 호환 중 |

### 5.4 분석 서버 응답 schema (F-028) — SSAFY 연동 §11로 확정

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
  "item": { ... 위와 동일한 item 필드 (단건) ... }
}
```

핵심 결정:

- 분석 서버는 `sku`를 확정하지 않음 — `barcode + ocr_text + expiry_date` raw만 반환. SSAFY가 `products` 마스터로 매핑 (SSAFY 연동 §3-2 ~ §3-7)
- 매핑 우선순위: barcode → ocr_text → 매칭 실패 시 `UNKNOWN` (SSAFY 연동 §3-4)
- `read_success` (판독)와 `sku_identified` (마스터 매칭) 분리 관리
- 수량은 item 단위 `quantity` 직접 반환 (기본 1). 기존 `slot_depth` 기반 부피 delta 계산은 폐기 (ADR-025)
- `target_slot_id` → `target_item_id`로 표기 통일 (ADR-020)
- **next_action 9종 확정 (SSAFY 연동 §12)**: `RETRY`, `MOVE_FRONT/BACK/LEFT/RIGHT/UP/DOWN`, `NEXT_AREA`, `SECTION_FINISH`

| 보완 필요 |
|---|
| `page_data_requirements.md` §7 분석 서버 응답 예시 → 신규 schema 정합 (이미 1차 반영) |
| `pending_design_decisions.md` §3.10 schema 갱신 + §2.10에 화면 표시 정책 잔여만 (이미 반영) |
| 분석 서버 outer envelope과 `items[]` raw는 **08 AI Monitoring Console (Grafana)** 에서만 노출. 04 Validity Tracking row 상세는 Cloud FastAPI가 Batch 단위로 가공한 결과만 표시 |

### 5.5 MongoDB Change Stream → Socket.io Push (실시간 갱신) — **backend 완료, frontend Phase 6 진입 예정**

`docs/02_시스템_아키텍처.md` §3 + `06_pending_tasks ✅ Socket.io + Change Stream` 완료 보고. 구현 위치:

- [backend/app/core/changestream.py](../../backend/app/core/changestream.py): 3개 컬렉션 (inventory_events / batches / alerts) Change Stream 구독 → `sio.emit`
- [backend/app/core/socketio.py](../../backend/app/core/socketio.py): site_id 기반 room auto-join
- 이벤트 채널 (`socket_io_guide.md` 정의): `inventory_update` (type: inventory_event | batches), `alert` (type: alert)

| 영향 받는 v2 페이지 |
|---|
| 01 Dashboard 모든 카드 / 02-1 SKU List Qty / 03-2 Zone Detail / 03-3 Section Detail Events / 05 Alert List Summary chips |
| `architecture/architecture_plan.md` §16 Phase 6 (실시간 push) — frontend Socket.io 활성화 진행 예정 |

**Phase 6 enum 정합 확인 완료 (2026-05-16)**:

- backend `alert_jobs.py` + `internal_service.py` 가 발사하는 alert_type 7종 = frontend `alertConstants.js` ALERT_TYPE_CATEGORY 7종 **완전 일치** (rename 0)
- `socket_io_guide.md` 의 6종 (stock_low / stock_shortage / stock_empty)은 stale — backend 가이드 갱신 요청
- `device_issue` / `abnormal_access` 는 backend 미발사 (Settings rule UI만 존재)

### 5.6 차트 라이브러리 — Chart.js 단일 (확정)

| 출처 | 차트 라이브러리 |
|---|---|
| `docs/02_시스템_아키텍처.md` §4 | D3.js "고객사 요구사항" (참고용) |
| `frontend/docs/architecture/chart_strategy.md` | **Chart.js 4.5 단일** (Phase 5 진입 완료, 2026-05-15) |

Phase 5.1 ChartCanvas wrapper, 5.2 Top Movement bar, 5.4 SKU Detail Stock Trend, 5.5 Op Stats KPI Trend, 5.6 SKU Consumption 모두 Chart.js 기반 구현 완료. D3.js는 Post-MVP 재검토.

### 5.7 Out-Scope 항목 (01번 §4.2)

신규 명세에서 명시된 시스템 미포함 범위 (frontend 문서에서 다루지 않아야 할 항목):

- 자동 발주 실행 — 발주 문서 생성/승인까지 (F-023/F-024 Post-MVP), 실제 발주 시스템 연동 ❌
- 선반 후면 입고 자동 인식 — MVP는 F-014 직접 입력 (NewInboundModal로 해결)
- Elasticsearch — MVP 제외. MongoDB 텍스트 인덱스/일반 API 검색으로 시작하고 Post-MVP 검색 품질 고도화 시 검토
- 생산·제조 공정 관리 ❌
- 배송·운송 추적 ❌

### 5.8 신규 ADR 반영 (021 ~ 036) — backend 측 결정사항

| ADR | 결정 | Frontend 영향 |
|---|---|---|
| 021 | Section Capacity/Status 집계 (worst-case 승격, 합산 capacity_rate, overstock 제외) | mock SECTION 응답 산출 기준 점검 필요 (현재 zoneMock에서 임의값 사용 중) |
| 022 | MQTT Real 연동 구조 | Frontend 무관 (DCA ↔ Jetson) |
| 023 | Frontend 빌드 구조 전환 (multi-stage Dockerfile, Jenkins) | **frontend 직접 영향** — Jenkinsfile + Dockerfile 변경 완료 |
| 024 | 분석 서버 응답 파이프라인 | F-028 §5.4 반영 |
| 025 | 선반 한 층 진열 + 바코드/OCR 역할 재정의 | depth_mm 컬럼 폐기 — frontend 이미 depth 미사용이므로 영향 없음 |
| 026 | 온프레미스 통신 (AI 서버 단일 창구 = DCA) | Frontend 무관 (백엔드/임베디드 간) |
| 027 | AI 서버 ↔ DCA 연동 (`camera_id + roi_id → zone_id`) | Frontend 무관 |
| 028 | `section_id INT AUTO_INCREMENT` PK | **frontend 직접 영향** — NewInboundModal `parseSectionId` 헬퍼 도입 완료. mock string vs 실 INT 양쪽 호환 |
| 029 | 스캔 루프 주체 = 기업 분석 서버 (DCA는 큐+캐시) | Frontend 무관 |
| 030 | `section_id INT` + `section_code VARCHAR` 추가 | **frontend 잠재 영향** — section 표시 라벨을 section_no/section_name/section_code 중 무엇으로 할지 합의 필요 (`pending §2.43` 후보) |
| 031 | `/set-position` (SSS용) vs `/scan-queue` (AI 서버용) 분리 | Frontend 무관 |
| 032 | 식별자 명명 규칙 (site-001, plotter-001, zone-A, section_code S-1) | **frontend 표시 라벨 정합 점검 필요** |
| 033 | event_type = `PLOTTER_ENTER` / `PLOTTER_EXIT` / `ZONE_EXIT` (`ZONE_ENTER` 제거) | **frontend 직접 영향** — Recent Section Events 표의 event_type i18n 라벨 매핑 점검 |
| 034 | Calibration B안 (AI 서버 → MongoDB upsert, pixel 컬럼 폐기) | Frontend 무관 (calibration 화면 노출 X) |
| 035 | refill-requests `items: [{sku_id, requested_qty}]` 배열 | **frontend 정합 완료** — RefillRequestModal 이미 이 형식 사용 중 |
| 036 | bbox 중심 동적 이동량 + Z축 정책 (overview 30mm / close-up 0mm) | Frontend 무관 (이동 로직) |

## 6. SSAFY 연동 최종 정리 문서 기준 — frontend 누락 기능

> 본 섹션은 `frontend/docs/SSAFY 연동용 최종 정리 문서.md` (2026-05-04, 김보경) 의 6번 시스템 구조 + 22번 대시보드 권장 표시값 + 23번 구현 우선순위를 frontend 현재 카탈로그(00–11)와 cross-check한 결과 누락된 기능을 정리합니다. 본 문서는 SSAFY 측 → 기업 측에 보내는 연동 양식 확정본이므로 **frontend가 직접 화면을 제공해야 하는 기능** 중심으로 검토합니다.

### 6.1 Section 드래그 설정 UI (SSAFY §8 / §21.1) — 🟡 누락

**왜 필요한가**: SSAFY 연동 §8-1에 명시된 section 등록 권장 흐름은 다음과 같습니다:

```
1. 장비를 원하는 선반 위치로 이동
2. shot-image 호출
3. 현재 카메라 이미지를 프론트 화면에 표시
4. 사용자가 section 영역을 드래그
5. get-position 호출
6. 현재 장비 x/y/z 좌표 획득
7. section_id, section_name, image_roi, x/y/z 좌표 저장
```

**현재 상태**:

- ❌ **누락** — frontend 카탈로그(00–11)에 section 설정 페이지 부재
- backend는 Section CRUD API + DDL 이미 구현 완료 (`06_pending_tasks ✅ Section 관리 CRUD API + DDL 구현 완료 S14P31S302-558`)
- 단 `image_roi_x1/y1/x2/y2` 컬럼은 **Deprecated** (`06_pending_tasks ❌ sections 테이블 image_roi 컬럼 추가 — Deprecated`) — 이미지 좌표 기반 영역 드래그는 backend가 폐기. 좌표는 `x_mm/y_mm/z_mm/camera_id` 4개만 저장

**상태**: 🟡 **누락 / 정책 결정 필요**

**보완 필요**:

- backend가 image_roi 컬럼을 폐기한 이유 확인 후, frontend에서 어떤 형태로 section 등록 UI를 둘지 결정
- 후보 A: 별도 관리자 페이지 (12 Section Management) 신설 — `x_mm/y_mm/z_mm` 직접 입력 (드래그 UI 없이)
- 후보 B: 11 Company Management 하위에 section 관리 탭 추가
- 후보 C: SSAFY 권장 드래그 UI는 image_roi 컬럼 부재로 MVP 불가능 — Post-MVP 이연
- **추천**: 후보 C (Post-MVP 이연) + `pending §2.44` 등록. MVP 시점에는 backend Section CRUD API가 admin seed 또는 직접 SQL로 채워지는 것을 가정

### 6.2 Scan 시작 / 종료 컨트롤 UI (SSAFY §6 / §21.2) — 🔵 누락 (운영자 화면 vs 자동 흐름)

**왜 필요한가**: SSAFY 연동 §6 최종 시스템 구조에 "SSAFY 프론트"가 "scan 시작 / 종료 화면"을 제공한다고 명시. §21.2는 사용자가 scan할 section을 선택 → 스캔 시작하는 흐름을 설명.

**현재 상태**:

- ❌ **누락** — frontend 어디에도 scan 시작/종료 컨트롤 UI 부재
- 단 ADR-029에서 **스캔 루프 주체는 기업 분석 서버**로 확정. SSAFY는 큐(`/scan-queue`)에 요청을 등록만 하고, 실제 실행은 인원 캐시 0 시점에 자동 진행
- 즉 사용자가 직접 scan을 트리거하지 않을 수도 있음 (자동 흐름)

**상태**: 🔵 **누락 / MVP 범위 결정 필요**

**보완 필요**:

- ADR-029 자동 흐름과 SSAFY §21.2 사용자 트리거 흐름이 충돌. backend `/scan-queue` 엔드포인트가 사용자 의도 입력을 받는지 확인 필요
- 운영자가 "지금 이 section을 다시 스캔하라"는 수동 트리거 요구가 있는지 BK 결정 사안
- **추천**: 운영 흐름 분석 결과 자동만 충분하다면 MVP 제외. 수동 트리거 필요 시 03-3 Section Detail 상단에 `Rescan Now` 버튼 추가 — `pending §2.45` 후보

### 6.3 UNKNOWN 수량 표시 (SSAFY §2-3, §22.2, §15.2) — ✅ 반영 (2026-05-18)

**왜 필요한가**: SSAFY 연동 §2-3 재고 계산 단계:

```
section_total_quantity = identified_quantity + unknown_quantity
SKU-A + SKU-B + SKU-C + UNKNOWN = section_total_quantity
```

§22.2 대시보드 SKU 표 예시:

| SKU | Barcode | 유통기한 | 수량 |
|---|---|---|---|
| SKU-A | 8801234567890 | 2026-08-30 | 12 |
| UNKNOWN | - | - | 2 |

backend는 `inventory_snapshots.unknown_quantity` 집계 완료 (SSAFY §14-4, internal_service.py `unknown` 카운트).

**반영 (2026-05-18, 결정 이력 = pending §3.46)**:

- 후보 A(03-3 SKU 표 `UNKNOWN` row) / B(재촬영 권장 banner) / C(Dashboard `total_unknown_qty` 카드) **모두 비채택**
- 채택: **03-3 §6.5 Last Scan 패널 `Unidentified` 값 좌측 인라인 `▲ recheck needed` 마커** (`unknownQuantity>0`일 때만, 작은 회색끼 글씨, 숫자 우측정렬 컬럼 유지)
- 근거: §6.5 Last Scan 패널이 이미 `Unidentified` 수치 노출 → 고객 SSAFY §2-3 "역산되게 표기만" 요구 충족. A=숫자 중복+비-SKU 행 오염 / B=고객 미요청 행동지침 over-interpret / C=다른 페이지(범위 밖)
- 별도 row/banner 없음, 행동 트리거·재스캔 큐 약속 없음 (재스캔 큐 = pending §2.45/ADR-029 미해결·Post-MVP). 파생 표시만·동작 무변경. build✓

### 6.4 Retry / 실패 항목 관리 표시 (SSAFY §11-4, §17, §23 5순위) — 🔵 누락 (Post-MVP 후보)

**왜 필요한가**: SSAFY §17 FRONT/BACK 재촬영, §23 우선순위 5번 "실패 항목 및 retry 관리". `read_success=false` 또는 retry_count 누적 항목을 운영자가 확인하고 수동 조치할 수 있어야 함.

**현재 상태**:

- ❌ **누락** — frontend에 retry 큐 / 실패 item 목록 UI 부재
- backend `scan_logs` 컬렉션에 confidence < 80% 또는 sku_identified=false 항목 적재 (`internal_service.py _log_failure`)
- 08 AI Monitoring Console (Grafana)에서 일부 확인 가능 (`pending §3.20` Grafana 위임)

**상태**: 🔵 **누락 / Grafana 위임으로 충분한지 확인**

**보완 필요**:

- 운영자(non-AI-monitoring) 권한이 retry / 실패 항목을 봐야 하는지 결정
- 봐야 한다면 03-3 Section Detail에 "Failed Reads" 패널 추가 또는 별도 페이지
- Grafana 위임으로 충분하다면 MVP 제외 + `pending §2.47` 등록

### 6.5 Section 전체 감지 item 개수 표시 (SSAFY §22.1) — 🟡 부분 반영 (검산 표시 미반영)

**왜 필요한가**: SSAFY §22.1 section 요약 표시:

```
Section A-1
전체 감지 item 개수: 36개
SKU 식별 성공: 34개
SKU 식별 실패: 2개
이전 scan 대비 전체 변화량: -3개
마지막 scan 시각: 2026-05-04 10:30
```

**현재 상태**:

- ✅ 03-3 Section Detail에 "Current Qty / Standard Gap / Last Updated" 표시
- ⚠️ **부분 누락** — `section_total_quantity = identified + unknown` 검산식, "이전 scan 대비 변화량" delta, "마지막 scan 시각" (last_updated와 별개의 scan timestamp) 미반영

**상태**: 🟡 **부분 반영**

**보완 필요**:

- 03-3 Section Detail 상단 KPI 카드에 다음 4개 추가:
  - 전체 감지 item 개수 (`section_total_quantity`)
  - SKU 식별 성공 수 (`identified_quantity`)
  - SKU 식별 실패 수 (`unknown_quantity`)
  - 이전 scan 대비 변화량 (`delta_qty`)
- backend `scan_sessions` 응답에 위 4개 필드 이미 존재 (`06_pending_tasks ✅ scan_sessions / inventory_snapshots 집계 로직 구현`)
- frontend API 추가: `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답에 위 필드 포함 여부 확인 후, 없으면 backend에 추가 요청 또는 별도 `GET /scan-sessions?section_id=X&latest=true` 호출

### 6.6 이전 scan 대비 변화량 표현 (SSAFY §16) — 🟡 표현 단순화 필요

**왜 필요한가**: SSAFY §16에 따르면 외부 WMS 연동 전까지는 "입고/출고"라고 단정하지 말고 "증가량 / 감소량 / 재고 변화량"으로 표현 권장.

**현재 상태**:

- ⚠️ 02-2 SKU Detail Recent Events 표에 "Refill requested / Inbound received / Outbound picked / Manual correction" 등 5종 event_type 표시
- 03-3 Section Detail Events도 동일 패턴

**상태**: 🟡 **부분 정합 / 표기 결정 필요**

**보완 필요**:

- "Inbound received" / "Outbound picked" 라벨이 입고/출고를 단정하는 표현인지 SSAFY §16 권장과 충돌 확인
- backend event_type은 `picking` (delta < 0) / `replenishment` (delta > 0) 로 분리 (internal_service.py) — 명확한 입고/출고 분류임. SSAFY §16의 "단정 회피" 권장은 외부 WMS 미연동 상태 추정 기준
- 본 시스템은 카메라 + 분석 서버로 직접 감지하므로 picking / replenishment 단정해도 무방 — backend 결정 그대로 사용 권장
- 다만 03-3 Section Detail Events 표의 "Change" 컬럼은 `±N` 형태(현재 그대로) 유지

### 6.7 SKU별 재고 + Barcode + 유통기한 + 수량 테이블 (SSAFY §22.2) — ✅ 반영 (검토 완료)

**왜 필요한가**: SSAFY §22.2 표 예시는 `SKU / Barcode / 유통기한 / 수량` 4컬럼.

**현재 상태**:

- ✅ 02-2 SKU Detail Validity Summary에 Batch별 `lot_id / expiry / qty / d-day` 표시 — barcode를 제외하면 정합
- ⚠️ barcode 컬럼은 frontend 화면 어디에도 노출 안 함 (SKU 마스터에 있지만 화면 가시화 안 됨)

**상태**: ✅ **반영 (barcode 화면 노출은 SKU 메타로 충분, MVP 추가 작업 불요)**

### 6.8 장비/카메라 보정값 표시 (SSAFY §18 ~ §20 Calibration) — ❌ 제외 (MVP 무관)

**왜 필요한가**: §18 ~ §20는 SSAFY 측이 측정해서 기업에 공유해야 하는 값. 운영자 화면에 노출할 필요 없음.

**상태**: ❌ **MVP 화면 제외** — calibration은 backend `/internal/ai/settings-sync` 로 자동 동기화 (ADR-034). 08 AI Monitoring Console (Grafana)에서만 일부 노출

## 7. 현재 기준 주요 갭 (요약)

| 영역 | 현재 상황 | 다음 보완 |
|---|---|---|
| F-ID 동기화 | 03번 기준 F-001~F-043 + NF-001~NF-018 매핑 완료 (이번 갱신: F-014 입고 MVP 완료, F-028 SSAFY schema 정합, F-019 event_type ADR-033) | 명세 변경 시 본 문서 우선 갱신 |
| Slot 제거 (ADR-020) | frontend 모든 모델·mock에서 slot 개념 부재 (정합 OK) | `page_data_requirements.md` §6 Validity Row의 `slotId` 필드 명시적 제거 표기 |
| Capacity ↔ Safety Stock 분리 | `Standard Qty` / `Capacity Standard` 기준으로 1차 정리 | 06 Alert Settings 입력 필드와 Mock 필드 최종 구현 시 재검수 |
| F-014 입고 등록 화면 | **MVP 완료 (NewInboundModal, 2026-05-16)** | 다중 SKU 일괄 입고 / barcode 스캐너 / 모바일 연동은 Post-MVP |
| MongoDB Change Stream + Socket.io | **backend 완료**, frontend Phase 6 진입 예정 (alert + inventory_update 채널) | Step B 인프라 코딩 (socket.io-client, toast, 종형 벨, 드롭다운) |
| 차트 라이브러리 | Chart.js 4.5 단일 확정. Phase 5.1~5.7 진입 완료 | F-017 히트맵 Chart.js 호환 여부 점검 |
| F-004 격리/출고 차단 UI | **반영 (2026-05-18)** | 04 Validity expired row 옅은빨강 + `출고 차단/Hold` 뱃지 (파생 표시, 동작 무변경) |
| F-017 Zone 히트맵 | **반영 (2026-05-18 — 본문 §3.3 F-017 참조)** | Zone Activity = `accessCount` 비율폭 색타일(backend 추가 불필요). `dwell_time_sec` 는 별도 = B-3 backend-side 결정 대기(Post-MVP·FE 무관) |
| NF-015 최초 비밀번호 강제 변경 | MVP 제외 | 09 Account Profile에서 선택 변경 |
| **SSAFY §8 Section 등록** | ✅ **C-2 RESOLVED (2026-05-19)** — 드래그 전제 고객 철회·image_roi MVP제외 → 좌표·식별자 폼 mock-first 풀구현 | 실 endpoint·계약 = `followup Q-6`(후속 device 회차). `pending §2.44` RESOLVED |
| **SSAFY §6 Scan 수동 트리거** | ✅ **C-3 완료 (2026-05-19)** — ADR-029→ADR-039 충돌 해소·backend 계약 확정(`POST /api/v1/scans`+`scan_state`) → FE mock-first 구현(Rescan Now+가드) | ship 시 2줄 플립. `followup Q-7/Q-8`. `pending §2.45` RESOLVED |
| **SSAFY §2-3 UNKNOWN 수량 표시** | **반영 (2026-05-18)** | 03-3 Last Scan 패널 `Unidentified` 옆 인라인 `▲ recheck needed` (unknown>0 시). row/banner 비채택 — §3.46 |
| **SSAFY §17 Retry / 실패 항목** | 누락 / Grafana 위임 가능 여부 미확정 | 운영자 권한이 봐야 하는지 결정 (`pending §2.47`) |
| **SSAFY §22.1 section_total/identified/unknown 검산** | 03-3 Section Detail KPI에 4 필드 미반영 | backend `/sections/{section_id}` 응답 필드 확인 → frontend 추가 |
| MVP/Post-MVP 데드라인 | 명세에 없음 | bk_agent_working.md Track 2 추정치 유지 |

## 8. 다음 작업

1. **Phase 6 socket fan-out 진입** (현재 진행 중) — backend Change Stream + Socket.io 완료, frontend Step B 인프라 코딩 진입 대기 (toast UX 강도 P1/P2/P3 결정 후)
2. `pending_design_decisions.md` 신규 §2.41·§2.43 ~ §2.47 등록:
   - §2.41 New Inbound Modal 실 API 연결 검증 (이미 등록)
   - §2.43 section_no / section_name / section_code 화면 표시 라벨 정책 (ADR-030 후속)
   - §2.44 SSAFY §8 Section 드래그 설정 UI — Post-MVP 이연
   - §2.45 SSAFY §6 Scan 수동 트리거 — 필요성 확인 후 결정
   - §2.46 SSAFY §2-3 UNKNOWN 수량 표시 — 03-3 Section Detail row/banner 패턴 결정
   - §2.47 SSAFY §17 Retry / 실패 항목 운영자 표시 — Grafana 위임 가능 여부 확인
3. `metric_definitions.md`에 Capacity / Safety Stock 분리 + Batch 정의 섹션 추가 (Slot은 ADR-020으로 폐기되어 metric 문서 제거)
4. 데이터 필드 추가:
   - `page_data_requirements.md` — `batchId`, `capacityQty`, `safetyStockQty`, `unknownQuantity`, `sectionTotalQuantity`, `identifiedQuantity` 명시. `slotId`는 제거 (ADR-020). `item_id`는 분석 서버 응답 섹션(§7)에만 남김
   - `page_layout_outline.md` 06 Alert Settings: Stock Thresholds 컬럼을 Capacity 입력 + Safety Stock 입력으로 분리
5. F-004 격리/출고 차단, F-017 히트맵 후속 점검
6. ~~08 AI Monitoring Console에 분석 서버 원본 응답 패널 추가~~ → **Grafana 위임으로 폐기** (`pending §3.20`)
7. Recent Section Events `event_type` i18n 라벨 매핑 — ADR-033 변경(PLOTTER_ENTER/PLOTTER_EXIT/ZONE_EXIT, ZONE_ENTER 제거)을 i18n 키에 반영
