# Pending Design Decisions

## 1. 문서 목적

이 문서는 IA / wireframe / layout / 데이터 명세를 정리하면서 아직 확정되지 않은 항목을 모은 **작업용 TODO 로드맵**입니다.

- §2 **미결정 항목**: 앞으로 결정해야 할 작업. 위에서 아래로 하나씩 합의해 나가는 체크리스트.
- §3 **확정된 결정 사항 (이력)**: 이미 결정되어 관련 명세 문서로 반영된 항목. §2와 같은 번호 체계.
- §4 **문서 반영 위치 표**: 어떤 결정이 어느 명세 문서에 들어갔는지 한눈에 보기 위한 인덱스.

관련 문서:

- `role_based_ia.md`: 권한, 메뉴, 접근 범위
- `page_feature_outline.md`: 페이지 역할, 주요 기능, drill-down 흐름
- `page_layout_outline.md`: 페이지별 1차 레이아웃과 UI 블록
- `metric_definitions.md`: Capacity, Standard Qty, 상태 기준, 알림 기준
- `page_data_requirements.md`: 페이지별 데이터 그룹과 Mock/API 기준
- `page_data_requirements_checklist.md`: 요구사항 F-ID 반영 위치 추적

> 2026-05-06: `wireframe_data_specification.md`는 `page_layout_outline.md`로, `data_specification.md`는 `page_data_requirements.md`로 통합됨. `implementation_status.md`는 코드 구현 진입 시점에 단계적으로 신규 작성. 본 문서의 이전 항목들이 통합 전 파일명을 참조할 수 있으니 새 위치로 매핑하여 읽으면 됨.

---

## 2. 미결정 항목 (TODO 로드맵)

### 2.1 추가 필요 페이지 — 와이어프레임 / 역할별 차이

> 페이지 카탈로그 등재와 인증 흐름은 §3.1로 이동. 남은 작업은 실제 와이어프레임 산출과 역할별 분기 결정.

실제 와이어프레임 (Stitch / Figma) 생성:

- [x] 00-1 Login 와이어프레임 — 중앙 카드형 로그인 패널 확정
- [x] 00-2 Password Reset Request Modal 와이어프레임 — 이메일 입력 request state + submitted state 확정
- [ ] 09 Account Profile 와이어프레임 (좌측 하단 사용자 영역 진입)
- [ ] 10-1 User List, 10-2 Invite User, 10-3 User Detail, 10-4 Permission Assignment 와이어프레임
- [ ] 11-1 Company List, 11-2 Scope Management, 11-3 Operator Assignment 와이어프레임

역할별 화면 분기:

- [ ] Account Profile을 모든 역할이 동일하게 쓸지, 역할별로 일부 정보 표시 차이를 둘지
- [ ] Dashboard 01-1 Field Manager / 01-2 Ops Manager를 별도 화면으로 분기할지, 같은 화면 + Scope만 차이로 처리할지 (현재 카탈로그상 분기되어 있음, 실 와이어프레임 시 결정)
- [ ] 슈퍼 어드민의 `View as Operator` 도입 시점과 진입점 (Post-MVP 후보)

### 2.2 Heading / 현재 위치 표시

- [ ] 좌측 navbar의 active 상태만으로 현재 위치를 충분히 알 수 있는지 확인
- [ ] 화면 제목과 메뉴 active 표시가 중복되는 페이지 정리

권장 방향:

- 메뉴 위치는 좌측 navbar active 상태로 표시합니다.
- 상단 노란색 영역에는 서비스/페이지 Heading을 반복하지 않고, `DHL > Singapore > Warehouse 1 > Zone A` 같은 Scope 선택 정보와 우측 유틸리티만 둡니다.
- 본문에는 `Zone Status Overview`, `SKU List`, `Alert List`처럼 해당 화면의 업무 목적을 나타내는 굵은 검은색 페이지명을 둡니다.
- 화면 제목은 메뉴명을 그대로 반복하기보다 사용자가 현재 수행하는 작업을 구체적으로 설명합니다.

### 2.3 메뉴 표기명 잔여

- [ ] `Operational Stats`의 한국어/영어 표기 확정 (현재 영어 유지 후보)

### 2.4 SKU / Batch / Slot — 잔여

> 도메인 정의 / UI 결정 / 백엔드 연결 / OCR 입력 협의는 모두 §3.4 (2026-05-06 SSAFY 연동 PDF 기준)로 이동. 본 항목에는 잔여 미결정만 남김.

> 기존에 있던 "AI Monitoring Console 분석 서버 원본 응답 패널 설계"는 §2.20 Grafana 위임 결정으로 폐기되었습니다.

- (현재 잔여 항목 없음 — Lot/Batch 번호 생성 흐름은 §2.18 F-014 MVP 입고 등록과 연결)

권장 방향:

- SKU Detail에는 "nearest expiry" 또는 "validity summary"를 표시합니다.
- 상세 유통기한 목록은 Validity Tracking으로 drill-down합니다.
- 백엔드 데이터는 SKU 단일 필드가 아니라 `expiryLots[]`, `validityItems[]`, `batchItems[]` 형태를 고려합니다.

### 2.5 SKU List 페이지네이션 잔여

- [x] MVP page size는 10 고정. 사용자가 20/50으로 변경하는 page size selector는 Post-MVP에서 재검토
- [x] 정렬 옵션 최종 확정. 기본 정렬은 `capacityRate asc`. MVP 보조 정렬은 `skuId`, `currentQty`를 노출. `zone` 정렬과 `productName` 정렬은 Post-MVP에서 재검토

### 2.6 List 필터링 / 정렬 / 검색 기준

- [x] SKU List 필터 기준 확정 — MVP toolbar는 `searchQuery`, `stockStatus`만 둔다. `stockStatus`는 dropdown. Zone/Section은 TopBar Scope와 Location 컬럼에서 확인하고, SKU List 내부 Zone 필터는 두지 않는다. `section`, `category` 필터는 MVP에서 제외
- [x] Validity List 필터 기준 확정 — D-7, D-30, expired, zone, SKU. 필요 시 row 상세에서 section 확인
- [x] Alert List 필터 기준 확정 — type, alertStatus, priority, location, createdAt
- [x] 정렬 기준 확정 — **SKU List 기본 정렬 = `capacityRate` 작은순(asc)** (위험도 높은 순: out_of_stock → critical → warning → watch → normal, overstock은 별도/후순위). Sort UI의 MVP 옵션은 `capacityRate`, `skuId`, `currentQty`. `zone`, `productName`은 Post-MVP, `updatedAt`은 목록 컬럼에서 제거되어 제외. Alert List: `priority` + createdAt 우선
- [x] SKU List 컬럼 1차 확정 — `checkbox`, `SKU ID`, `Product Name`, `Qty`, `Capacity Rate`, `Location`, `Status`. `Qty`는 현재 수량 숫자만 표시하고, `Status`는 badge만 표시. `Last Updated`와 row별 `Actions` 컬럼은 목록에서 제외하고 Detail에서 확인
- [x] SKU List row interaction 1차 확정 — 전체 row click은 오클릭 가능성이 있어 사용하지 않음. `SKU ID` 또는 `Product Name`만 상세 링크로 사용하고 checkbox는 선택 전용
- [x] SKU List 최근 변화 판단 위치 확정 — 목록에서는 `Last Updated`를 제거하고, SKU Detail의 `Stock Trend`와 `Recent Stock Events`에서 최근 입고/출고/스캔/수동 보정을 구분해 확인
- [x] 검색 자동완성 범위 1차 확정 — SKU ID, product name, display name, location. MVP는 일반 API 검색으로 시작
- [x] Elastic Search 도입 범위 / MVP 포함 여부 결정 — MVP 제외, Post-MVP 검색 품질 고도화 후보

권장 방향:

- MVP에서는 일반 API 검색과 필터를 먼저 정의합니다.
- Elasticsearch는 요구사항 명세의 로그/키워드 검색 고도화 후보와 연결됩니다. MVP에서는 MongoDB 텍스트 인덱스 또는 일반 API 검색으로 충분히 시작하고, Post-MVP에서 검색 품질, 자동완성, 로그 검색 범위가 커질 때 도입합니다.

### 2.7 선택박스 / Bulk Action 용도

- [x] Inventory SKU List 선택박스 동작 확정
  - SKU List 왼쪽에 checkbox를 둔다
  - 선택한 SKU가 있을 때만 `Request Refill` 활성화
  - 다중 SKU `Request Refill` 허용
  - 서로 다른 zone / section의 SKU도 하나의 요청으로 묶을 수 있음
  - `overstock` SKU는 선택 불가. checkbox는 disabled로만 표시하고, 화면에 별도 설명 문구/tooltip을 노출하지 않음. 규칙은 metric/page rule 문서에만 둔다
  - 요청 제출 성공 시 toast가 아니라 확인형 overlay/dialog로 request success 상태를 표시하고 사용자가 OK를 눌러 닫음
- [x] Validity List 선택박스 제거
  - MVP에는 Validity List bulk action이 없음
  - 일괄 확인 / 일괄 폐기·출고 요청 / FEFO 대상 다중 선택을 제공하지 않으므로 checkbox를 두지 않음
  - row click 또는 SKU/Lot 링크로 개별 상세 확인
- [x] Alert List 선택박스 제거 / 개별 처리 확정
  - MVP에서는 Alert를 checkbox로 다중 선택하지 않음
  - 각 Alert는 row click 후 상세에서 개별 처리
  - 완료 / 취소 / 처리중 전환은 근거 확인 후 alert 단위로 수행
  - 제한적 bulk(`assign to me`, `mark as in_process`)는 Post-MVP 검토 후보일 뿐, 구현 예정으로 확정하지 않음
- [x] 각 리스트의 선택박스 제거 화면 확정
  - Inventory SKU List: checkbox 유지, multi-SKU Request Refill 용도
  - Validity List: checkbox 제거
  - Alert List: checkbox 제거

권장 방향:

- 선택박스는 반드시 bulk action과 연결된 경우에만 유지합니다.
- 단순 상세보기 목적이면 row click 또는 detail button을 사용합니다.

### 2.8 Status 값 통일 잔여

- [x] Zone/Section 상태값이 SKU 상태값을 어떻게 집계하는지 정의 — 포함 SKU 중 가장 높은 위험 상태를 대표 상태로 사용 (`out_of_stock` > `critical` > `warning` > `watch` > `normal`). Overstock은 별도 축으로 분리해서 카운트
- [x] Alert status와 stock status를 분리해서 정의
  - Alert status: `pending`, `in_process`, `completed`, `cancelled`
  - Stock status: `normal`, `watch`, `warning`, `critical`, `out_of_stock`, `overstock` (MVP 6단계, 2026-05-07 갱신)
- [x] **Overstock 도입 결정 (2026-05-06)** — 클라이언트 PoC 협의 인용("스페이스가 돈", "넘친다라는 걸 알려줘야지", "0이 되는 게 제일 좋잖아요") 기반. Pharma WMS 표준 ±5% (`capacityRate > 1.05`)를 MVP 기본값으로 채택. `normal` 구간은 `0.95 ~ 1.05`로 좁아짐
- [x] **MVP overstock 처리 = 시각 + 액션 차단**: SKU List / Detail에 Orange 배지 + `Above standard +N` 텍스트, Request Refill 버튼·checkbox 비활성화로 잘못된 보충 요청 차단. 별도 Alert 생성 안 함. Dashboard에서는 Capacity 카드 / SKU List `stockStatus=overstock` 필터로 확인하고 Stock Watchlist에는 포함하지 않음
- [x] **Overstock Alert 도입은 Post-MVP**: 알림은 그 자체로 의미가 아니라 "알림 → 운영 액션" 흐름이 필요. 운영자가 overstock 상황에서 취할 수 있는 행동(반품 / 폐기 / 이송 / 가격 조정 등)은 외부 시스템 연동 또는 별도 워크플로우 필요 → Post-MVP 시점에 알림 흐름과 운영 액션을 함께 재고
- [x] **임계값 운영 설정 조정도 Post-MVP**: SKU별 / 카테고리별 임계값(±2% ~ ±15%) 조정 UI는 Alert Settings 확장으로 Post-MVP 도입
- [x] **`watch` 재도입 결정 (2026-05-07)** — MVP에서 `watch`를 `0.7 <= capacityRate < 0.95` 구간으로 사용. `warning`이 0.2~0.95 전체를 흡수하면 범위가 너무 넓어지므로, `watch`는 즉시 보충보다 관찰 / 추이 확인 단계로 분리
- [x] **Dashboard Stock Watchlist 유지, API는 `/dashboard/capacity`로 통합 (2026-05-07, 2026-05-08 레이아웃/필터 재확정)** — UI 카드명은 `Stock Watchlist`로 두고, 별도 `/dashboard/watchlist` endpoint는 폐기. `/dashboard/capacity`의 `alertSummary` + `topAttentionList`로 구성. 본 카드는 SKU 재고 부족 후보(`out_of_stock`, `critical`, `warning`)를 긴급도순으로 제한 노출한다. `watch`는 관찰 단계로 Dashboard 첫 화면 Stock Watchlist에는 표시하지 않고 SKU List / Alert List 상세 필터에서 확인. 기기 이상 / 이상 행동은 05 Alert List에서, 유통기한 위험은 Validity Top List에서 확인. Dashboard 첫 화면의 본문 카드는 Inbound/Outbound Top 5, Validity Top List, Stock Watchlist 3개로 고정하고 `Recent Alerts` 별도 카드는 두지 않음. 카드 클릭 시 05 Alert List(`alertType=stock_shortage` + stockStatus 필터/정렬 자동 적용)로 이동
- [x] **watch는 MVP enum으로 확정** — Post-MVP에서는 watch 도입 여부가 아니라 Alert List 안에서 watch 항목을 Watchlist 형태로 그룹핑할지 검토
- [x] Alert List 표시/보관 정책 1차 확정
  - Dashboard / Stock Watchlist / SKU Detail의 `Refill needed` 문구는 조치가 필요한 현재 항목을 보여주는 표시 문구
  - 사용자가 확인하거나 처리하면 해당 화면의 현재 조치 목록에서는 사라지거나 상태가 변경될 수 있음
  - 단, Alert List에는 이력이 남아야 하며 `alertStatus`가 `completed` 또는 `cancelled`로 변경되어 조회 가능해야 함
  - 즉 "화면에서 사라짐"은 삭제가 아니라 현재 미처리 목록에서 제외되는 의미
- [x] 색상 기준 통일 — `normal` green, `watch` muted orange/yellow, `warning` orange, `critical/out_of_stock` red, `overstock` orange. Alert `priority=critical`도 red 계열 강조
- [x] 필터에서 사용하는 값과 화면 표시 문구 매핑 표 작성

권장 방향:

- 상태값의 기준은 `metric_definitions.md`에서 관리합니다.
- 페이지별 문서에는 해당 상태값을 어디에 보여주는지만 적습니다.
- 재고 상태, 유통기한 상태, Alert 처리 상태, Alert 우선순위는 서로 다른 필드로 분리합니다.
- Alert List에서 `critical`은 우선순위/필터 값이고, 재고의 `critical`은 수량 상태입니다. UI에서는 혼선을 줄이기 위해 조치 문구를 `Refill needed`로 통일합니다.

| 구분 | 내부값 | 화면 문구 | 의미 |
|---|---|---|---|
| 재고 상태 | `out_of_stock` | Refill needed | 현재 수량 0 |
| 재고 상태 | `critical` | Refill needed | 기준 대비 20% 미만 |
| 재고 상태 | `warning` | Low capacity | 기준 대비 20% 이상 70% 미만 |
| 재고 상태 | `watch` | Watch | 기준 대비 70% 이상 95% 미만. 관찰 / 추이 확인 |
| 재고 상태 | `normal` | Normal | 기준 수량 ±5% 이내 (95%~105%) |
| 재고 상태 | `overstock` | Above standard | 기준 초과 (105% 초과). MVP는 Refill 비활성화, Alert는 Post-MVP |
| Alert 처리 상태 | `pending`, `in_process`, `completed`, `cancelled` | Pending / In process / Completed / Cancelled | 알림 처리 흐름 |
| Alert 우선순위 | `low`, `medium`, `high`, `critical` | Low / Medium / High / Critical | 업무 처리 긴급도 |

> 2026-05-07 기준 `watch`는 MVP enum입니다. Post-MVP에서는 Alert List에서 watch 항목을 별도 Watchlist 그룹으로 보여줄지 여부만 재검토합니다.

### 2.9 Capacity / Standard Qty 표시 기준

- [x] `Capacity`의 최종 의미를 화면 기준으로 다시 점검 — 물리적 적재율이 아니라 기준 수량 대비 현재 재고 상태
- [x] `Standard Qty`와 `Capacity`의 관계를 사용자에게 어떻게 설명할지 결정 — `Standard Qty`는 기준 수량, `Capacity`는 그 기준 대비 현재 상태
- [x] `baseline` 단어가 wireframe / layout 문서 / 데이터 명세에 남아 있는지 재점검 — 내부 계산 필드 `baselineQty`만 허용
- [x] 화면에서는 `baseline` 대신 `Standard Qty / Capacity Standard / Below standard / Low capacity / Refill needed` 사용 검수
- [x] Dashboard Capacity 카드 표시값 확정 — `76% vs standard`, `8 SKUs below standard`. `8 below standard`는 `warning + critical + out_of_stock`, `3 urgent`는 `critical + out_of_stock`. `watch`는 첫 화면 요약에서 제외. `totalShortageQty`는 첫 화면 KPI에서는 제외
- [x] Capacity가 낮을 때 Stock Watchlist에 어떻게 노출되는지 정의 — Dashboard `Stock Watchlist` 카드에 `urgentCount` + `topAttentionList`로 노출. row 후보는 `out_of_stock → critical → warning` 순이며 SKU명 + 부족량 문구(예: `Aspirin 500mg` / `450 short` 또는 `below standard`)를 기본으로 둠. `critical/out_of_stock`은 Alert priority `critical`로 승격. 카드 클릭 시 05 Alert List로 이동
- [ ] **`inventory_snapshots` 기반 "이전 scan 대비 SKU별 변화량" Dashboard 표시 위치** — SSAFY 연동 PDF Section 22 권장 표시값(전체 변화량, SKU별 증가/감소량) 참고. Capacity 카드 / Stock Watchlist / Inbound·Outbound 카드 / 별도 영역 중 어디에 둘지 결정

권장 방향:

- `Capacity`는 "Standard Qty 대비 현재 재고 상태"로 유지합니다.
- `critical`은 재고 상태값일 때 기준 수량의 20% 미만, Alert 우선순위일 때 가장 높은 긴급도입니다.
- `Refill needed`는 사용자에게 보여주는 조치 문구입니다.

### 2.10 OCR / 분석 서버 응답 — UI 노출 정책 잔여

> 응답 schema 자체와 SKU 매핑 책임 분리는 2026-05-06 SSAFY 연동 PDF로 확정 (§3.10 참고). 본 항목에는 화면 노출/표시 정책 잔여만 남김.

- [x] **`read_method` (barcode / ocr) Validity Tracking row 노출 여부** — 기본 목록 컬럼에는 노출하지 않고 row 상세/보조 정보로 표시. `read_method`는 "이 Batch/Lot이 barcode로 읽혔는지 OCR로 읽혔는지"를 나타내는 추적 정보이며, 운영자가 매번 봐야 하는 기본 재고 컬럼은 아님
- [x] **`UNKNOWN` (`sku_identified=false`) 항목 표시 정책**:
  - SKU List 기본 목록에는 노출하지 않음
  - Validity Tracking 기본 목록에는 SKU가 확정된 Batch/Lot만 노출
  - `read_success=true & sku_identified=false`는 검토 대기 큐 후보로 관리하고, F-014 입고 등록 / 관리자 보조 흐름과 연결
  - `read_success=false & sku_identified=false`는 UNKNOWN retry/보류 대상으로 보고 Grafana/관리자 보조 화면에서 확인
- (보류) `confidence` 별도 도입 여부 — `read_success` + `sku_identified` 분리 관리로 §3.10에서 결정. 운영 중 추가 신뢰도 신호가 필요해지면 재검토
- (보류) `slot_depth` — 백엔드 내부 처리 (Jetson에서 Cloud FastAPI로 직접 전송 가능성). frontend 화면 노출 없음
- (보류) crop image, requiresReview — 분석 서버 응답에 명시되지 않음. frontend에서 우선 사용 안 함

### 2.20 AI Monitoring Console = Grafana 위임 후속 작업

> AI / 시스템 모니터링 담당자 콘솔 (08)은 frontend가 직접 패널을 설계하지 않고 **Grafana로 위임**하기로 결정 (§3.20). 본 항목은 위임 결정에 따른 후속 작업.

- [ ] frontend 08 페이지 형태 결정 — **외부 링크**(별도 탭 새 창)로 둘지, **iframe 임베딩**으로 둘지, **권한 게이트만 거는 redirect**로 둘지
- [ ] AI / 시스템 모니터링 담당자 외 다른 역할의 접근 차단 방식 — Grafana 자체 인증 / SSO / frontend 라우터 가드 중 어디서 처리할지
- [ ] Grafana 데이터 소스 매핑 — Cloud FastAPI / MongoDB / 분석 서버 telemetry 중 무엇을 어떻게 노출할지 (백엔드 협업 항목, frontend는 진입점만 책임)

### 2.21 카테고리 enum 인라인 정의 정리 (로그 형식)

> `status` enum은 metric §5에서 단일 기준으로 정의되었지만, **그 외 카테고리 enum 필드들은 enum 값 목록이 명시되지 않은 채로 화면 곳곳에 등장**합니다. `eventType`/`alertType`처럼 **각 enum이 처음 등장하는 곳에 인라인 정의를 두는 패턴을 일관되게 적용**해야 합니다.
>
> 본 항목은 한 번에 정리하지 않고, **로그 형식으로 각 enum을 시점에 맞게 하나씩 정의**해 갑니다 (`status` 처리 흐름과 분리). 결정된 항목은 `[x]`로 표시하고 `metric_definitions.md` 또는 해당 페이지 섹션에 인라인 enum을 기록합니다.

대상 enum 목록 (현재 추적):

- [x] `status` (재고) — metric §5 단일 정의 (✅ 완료)
- [x] `alertType` — data_req §8 line 311에 인라인 정의 (`stock_shortage / validity_risk / device_issue / abnormal_access`) (✅ 기존 반영)
- [x] `alertStatus` (`pending / in_process / completed / cancelled`) — pending §3.8 매핑 표 + data_req §1 (✅ 기존 반영)
- [x] `priority` (`low / medium / high / critical`) — pending §3.8 (✅ 기존 반영)
- [x] `eventType` — data_req §6 line 223에 인라인 정의 (`inbound / outbound / count_change / picking / placing / abnormal`) (✅ 기존 반영)
- [x] `read_success` / `sku_identified` — metric §9 + pending §3.10 (✅ 2026-05-06 결정)
- [ ] **`reason` / `reasonCode` (Stock Watchlist)** — 1차 정의 (`below_standard / repeated_shortage / near_critical`) data_req §4에 인라인 추가됨. 추후 overstock 도입 시점에 별도 reason 필요 여부 재검토
- [ ] **`issueType` (Cross-Zone Stock Watchlist)** — 후보 미정. data_req §6 Cross-Zone Watchlist에 인라인 정의 필요
- [ ] **`signal` / `reasonCode` (Operational Stats Decision Candidate)** — 후보: `repeated_shortage / persistent_overstock / fefo_violation` 등. data_req §10에 인라인 정의 필요
- [ ] **`violationType` (FEFO)** — 후보: `picked_later_expiry / expired_picked` 등. data_req §7에 인라인 정의 필요
- [ ] **`detectedAction`** — 후보: `picking / placing / abnormal` (이미 §1 행동 enum과 겹침. 통합 여부 결정)
- [ ] **`anomalyType`** (abnormal_access Alert 상세) — 후보 미정
- [ ] **`scanStatus`** (Scan Result) — 후보 미정. AI Monitoring Console (Grafana) 영역
- [ ] **`source`** (Section Events) — 후보: `analyzer / manual / external_api` 등
- [ ] **`mode`** (분석 서버 응답) — 이미 SSAFY PDF에서 `overview / retry`로 확정. 인라인 명시 필요

원칙:

- 새 enum이 등장할 때마다 본 §2.21 항목에 추가하고 후보값 명시
- 정의되면 `[x]`로 표시하고 인라인 정의 위치를 함께 기록
- metric에 들어갈지 (도메인 공통) data_req에 들어갈지 (페이지 specific)는 enum의 사용 범위에 따라 결정. metric 후보: 여러 페이지에서 공통 사용. data_req 후보: 특정 페이지·필드에서만 사용

### 2.22 Post-MVP Alert List Watchlist 통합 + Overstock 후속

> 2026-05-07 결정: MVP Dashboard의 UI 카드명은 `Stock Watchlist`로 유지하되, 별도 `/dashboard/watchlist` API는 폐기하고 `/dashboard/capacity` 응답에 통합합니다. `watch` enum은 MVP 6단계로 재도입하되, Alert List 안에서 별도 Watchlist 그룹핑을 둘지는 Post-MVP 시점에 다시 결정합니다.

- [ ] **Alert List(05)에 Watchlist 형태 통합** — 현재 MVP는 list+filter 형식. Post-MVP에서 `alertType` 필터 외에 "Watchlist 카테고리" 또는 "그룹핑" 도입 검토. Dashboard Stock Watchlist 진입과 자연스럽게 연결되는 UX 설계
- [ ] **watch 항목의 Watchlist 그룹핑 검토** — MVP에서는 `watch`를 상태값으로만 사용. Post-MVP에서 Alert List에 "관찰 대상" 그룹 또는 Watchlist 카테고리로 묶을지 검토
- [ ] **Overstock Alert 흐름 + 운영 액션 정의** — 알림은 그 자체로 의미가 아니라 "알림 → 운영 액션" 흐름이 필요. overstock 상황에서 운영자가 취할 수 있는 행동(반품 / 폐기 / 다른 매장 이송 / 가격 조정 등)은 외부 시스템 연동 또는 별도 워크플로우 필요. Alert List에 `overstock` alertType 추가는 이 흐름 정의 후 진행. Post-MVP에서는 `overstockReviewStatus`, `overstockReasonCode`, `operatorComment`, `reviewedBy`, `reviewedAt` 같은 코멘트 / 검토 필드로 원인을 축적하는 방식도 함께 검토
- [ ] **임계값 운영 설정 UI** — SKU별 / 카테고리별 capacityRate 임계값(±2% ~ ±15%) 조정 UI를 06 Alert Settings 확장으로 도입. Pharma WMS 표준은 ±5%지만 SKU 특성에 따라 조정 필요
- [ ] **Stock Watchlist 카드 강화** — MVP는 단순 카운트 + Alert List 진입. Post-MVP에서 Top N SKU 리스트, 클릭 시 SKU Detail 직접 진입, 추세 정보 등 추가 검토

### 2.23 Validity 시간 단위 표현 (Post-MVP)

> 2026-05-07 결정: MVP는 **day 단위만** (`days_remaining: 5`, `expiry_date: "2026-06-01"`). 식품 / 의약 batch 도메인 본격화 시점에 시간 단위 도입 검토.

- [ ] **시간 단위 도입 시점 결정** — 식품 / 의약품에서 유통기한이 시(時) 단위까지 의미 있는 batch 도입 시점 (예: 냉장 의약품 `2026-06-01T18:00:00`까지 유효). MVP는 day 단위 정밀도로 충분하다고 판단
- [ ] **시간 단위 도입 시 영향 범위 정리** — `expiry_date` 필드 ISO8601 시간 표현, `days_remaining` → `time_remaining` 또는 `hours_remaining` 별도 필드 필요 여부, 04 Validity Tracking row의 D-day 표기 → "D-3 / 18h" 같은 hybrid 표현 검토
- [ ] **status enum 영향** — §2.22 / metric_definitions §7 (validity status) 결정과 연동. 시간 단위 도입 시 `urgent` 임계값을 시간 기반으로 조정 가능 (예: ≤24h)

### 2.26 ScopeSelector 정식 구현 — scopeStore + 계층 의존성 (Phase 3+)

> 2026-05-08 결정: Phase 2.C에서는 TopBar Scope breadcrumb 시각 + 각 레벨 독립 드롭다운 + "All XXX" 옵션 추가까지만. 정식 scopeStore + 계층 의존성은 Phase 3 (Dashboard end-to-end) 진입 시 도입.
> 2026-05-08 Track 1 추가 결정: TopBar Scope는 전역 필터입니다. Dashboard, SKU List, Validity, Alert List, Zone 화면은 모두 동일한 selected scope를 적용합니다. Zone 화면은 선택된 Zone 값에 따라 라우팅됩니다. `Zone = All Zones`이면 03-1 Zone Overview를 표시하고, 특정 Zone이 선택되어 있으면 03-2 Zone Detail을 바로 표시합니다.

**Phase 2.C 현재 구현**:
- 모든 레벨 (customer / region / warehouse / zone)에서 옵션 2개 이상이면 chevron + 드롭다운 활성
- 드롭다운 첫 줄에 "All XXX" 옵션 자동 추가 (선택 시 `currentSelection[level] = null`)
- `currentSelection` 상태는 TopBar 모듈 local state (페이지 컴포넌트와 공유 X)

**Phase 3+ 정식 구현 항목**:

- [ ] **`store/scopeStore.js` 신설** — `selectedCustomer / selectedRegion / selectedWarehouse / selectedZone` 상태 전역 관리. `subscribe`로 페이지 컴포넌트가 자동 리렌더 (Dashboard / SKU List 등이 선택된 scope 기반으로 데이터 fetch)
- [ ] **계층 의존성** — warehouse 변경 시 zone 옵션 동적 갱신. `mocks/scopeMock.js`의 `WAREHOUSE_ZONES` 매핑 활용 → 실제 backend `/scope/zones` 응답에서 동일 의존성 반환 (warehouse_id별 zones 배열)
- [ ] **region → warehouse 의존성** — region 선택 시 그 region 안의 warehouse만 옵션에 노출. 현재 mock은 region 1개라 영향 없으나 정식 구현 시 region별 warehouse 매핑 mock 필요
- [ ] **"All XXX" 선택 시 sub-레벨 동작** — 예: warehouse "All warehouses" 선택 시 zone 드롭다운 비활성 (또는 "All zones" 강제), 데이터 쿼리는 warehouse_id 파라미터 없이
- [ ] **scope 변경 → URL 반영** — `?customer=C-1&warehouse=W-1` 같은 쿼리로 공유 가능한 URL. 새로고침 후에도 같은 scope 유지
- [ ] **localStorage 마지막 scope 저장** — 사용자 재로그인 시 마지막 작업 scope 복원
- [ ] **TopBar 모듈 local state → scopeStore 마이그레이션** — `currentSelection` 변수 제거, `scopeStore.subscribe`로 교체
- [ ] **Zone route guard** — TopBar selected zone이 `All Zones`이면 03-1 Zone Overview, 특정 Zone이면 03-2 Zone Detail로 이동. Section 선택 시 03-3 Section Detail

→ Phase 3 Dashboard mock 구현 시 scopeStore가 첫 시점 사용처. 그때 정식 도입.

### 2.25 V1 잔재 정리 (capture.cjs / test_theme.cjs / src-v1) — Post-MVP 클린업

> 2026-05-07 결정: Phase 0 의존성 정리 시점에 V1 도구의 의존성(`puppeteer`, `express`, `dotenv`, `@types/express`)은 제거했지만, **파일 자체는 보존**. src-v1/ 폴더도 동결 상태 유지.

**현재 상태**:

| 파일 | 상태 | 영향 |
|---|---|---|
| `frontend/capture.cjs` | 보존 (실행 안 함) | V1 11페이지 자동 스크린샷 도구. v2 22 라우트 + RBAC 가드와 호환 안 됨 → 실행 시 깨짐 |
| `frontend/test_theme.cjs` | 보존 | V1 시점 테마 토글 테스트. 동일 이유로 실행 시 깨짐 |
| `frontend/src-v1/` | 보존 | V1 동결 코드. router.js / i18n.js / V1 컴포넌트 구조 참고용 |
| `frontend/docs/V1/` | 보존 | V1 와이어프레임 11장 + 보존 문서 |

**고민 항목 (Post-MVP 클린업 시 결정)**:

- [ ] **`capture.cjs` / `test_theme.cjs` 파일 제거 또는 v2로 갱신 결정** — v2 22 라우트 + `?role=` 쿼리 + RBAC 가드 반영해서 살릴지, 아예 제거할지. 캡처 도구 필요 시점(데모/제출)에 결정
- [ ] **`src-v1/` 폐기 시점** — Phase 4~5 단계에서 22 페이지 컴포넌트 모두 v2로 작성 완료된 후 src-v1 통째 제거 검토. 단 i18n 사전 / 라우터 패턴 등 참고 필요한 동안은 보존
- [ ] **`V1/screens_v1/` 11장 PNG 이미지** — V0 디자인 자료. v2 와이어프레임 / 디자인 작업 시 색상/레이아웃 참고 후 폐기 검토 (또는 보존본으로 V1 README에 정리)
- [ ] **`V1/page_*_v1.md` 5종** — V1 시점 명세 보존본. v2 docs 안정화 후 README에서 V1 참조 링크 제거 검토

**정리 기준**: **Phase 4 종료 시점에 일괄 점검** ([architecture_plan §8](architecture/architecture_plan.md) 로드맵 Phase 4 행 끝에 체크리스트 박힘). Phase 4가 끝나면 v2 22 페이지가 모두 자체 컴포넌트로 mock 동작 → src-v1 / V1 도구는 참고할 이유 사라짐.

**Phase 4 종료 시 체크리스트 (트리거 작업)**:

- [ ] `frontend/src-v1/` 통째 폐기 검토 — i18n 사전 / 라우터 패턴이 v2에서 모두 재구현됐는지 확인 후 삭제
- [ ] `frontend/capture.cjs` / `frontend/test_theme.cjs` 폐기 — V1 라우트 기반이라 v2 환경에서 동작 안 함. 의존성은 이미 Phase 0에 제거됨
- [ ] `frontend/docs/V1/screens_v1/*.png` (11장) 정리 — 디자인 참고 끝났으면 폐기 또는 별도 보존 위치로 이동
- [ ] `frontend/docs/V1/page_*_v1.md` (5종) 정리 — README v2 참조에서 제거
- [ ] `frontend/docs/V1/` 폴더 자체 폐기 검토

→ Phase 4 진입 시 architecture_plan §8 로드맵에 명시된 체크리스트 다시 확인.

### 2.24 F-002 stock_low 처리 — 의약품 도메인 사전 경고 의미

> 2026-05-07 결정 이력: 백엔드 협의로 응답 필드 `is_stock_low` boolean은 제거 ([backend_dashboard_agreements.md §3.2](architecture/backend_dashboard_agreements.md)). 그러나 socket.io alert_type에는 `stock_low`가 살아있음 ([socket_io_guide.md](architecture/socket_io_guide.md) "재고 1~2개 이하"). 즉 **응답 필드는 빠지고 alert로만 처리**되는 형태.

**기능명세 출처**: [03_기능_명세.md F-002 line 63, F-013 line 250-252](../../docs/03_기능_명세.md):
> "잔여 수량이 1~2개 이하인 SKU는 유통기한과 무관하게 `stock_low` 경고 뱃지를 별도 표시한다"
> "잔여 수량 2개: stock_low warning / 잔여 수량 1개: stock_low critical"

**의약품 도메인에서 의미 있는 시나리오**:

| 시나리오 | 일반 retail | 의약품 도메인 |
|---|---|---|
| `standard_qty=1, current_qty=1` (capacityRate=1.0) | 정상 (100% 충족) → 6단계로는 `normal` 분류 | "다음 1번 처방 / 출고 시 0" — 사전 경고 필요 |
| `standard_qty=2, current_qty=1` (capacityRate=0.5) | warning | "다음 1번이면 0이 됨" — 처방 우선순위 영향 가능 |
| `standard_qty=20, current_qty=1` (capacityRate=0.05) | critical (자동) | 동일 |

→ 의약품 도메인은 **환자에게 약 못 줌 = 의료 사고**. 절대량 1~2개 임계는 capacityRate 비율과 별개로 의미 있는 사전 경고.

**고민 항목 (추후 결정 필요)**:

- [ ] **경고 뱃지 명명** — 6단계 stockStatus의 `critical`과 단어 충돌. 가능 옵션:
  - `Stock Low` (기능명세 그대로) — 6단계와 별개 축으로 명시
  - `Reserve Low` (예비 부족) — 단어 충돌 zero
  - `Low Quantity` 또는 `Critical Reserve` — 의약품 도메인 정합
- [ ] **표시 위치** — SKU List row 보조 뱃지 / SKU Detail 헤더 / Dashboard Stock Watchlist row 중 어디에?
- [ ] **alert로 받는 vs frontend derive** — socket alert(`stock_low`)가 들어왔을 때 즉시 alert 표시 vs 응답 데이터로 frontend가 직접 derive — 둘 다 동작하면 중복? 충돌 회피 정책 필요
- [ ] **임계값 의약품별 운영 조정 가능성** — 1~2개 fixed가 아니라 SKU별 안전 마진 조정 (예: 처방 빈도가 높은 SKU는 5개 이하)
- [ ] **Post-MVP 정식 도입 검토** — MVP에는 응답 필드만 폐기, alert는 유지. 정식 UI 뱃지 도입은 의약품 PoC 협의 후 결정

→ 의약품 도메인 정합 측면에서 **F-002는 의미 있음**. 단 metric_definitions의 6단계 stockStatus와 별개 축으로 명확히 분리해야 사용자 혼란 방지.

### 2.11 이미지 / Snapshot 저장 방식

장비 FastAPI의 `shot-image`는 JPEG 바이너리를 반환합니다. 분석 서버로 전달하는 이미지와, 프론트에서 Alert / Event 근거로 보여줄 snapshot을 내부 서버에 어떻게 저장할지 결정해야 합니다.

- [ ] 원본 JPEG 저장 위치와 저장 주체
- [ ] 저장 후 프론트가 접근할 `originalImageUrl` 제공 방식
- [ ] Alert / Zone Event / Expiry OCR에 연결할 snapshot URL 정책
- [ ] before/after 이미지가 필요한지
- [ ] snapshot 보관 기간

### 2.12 Zone Layout 데이터 소스

v2 Zone 화면은 Zone 안의 Section을 최소 단위로 두고 2D Layout을 보여줍니다. 실제 좌표 데이터가 API로 제공될지, 프론트 Mock/config로 관리할지 결정해야 합니다.

- [ ] Zone별 Section 개수와 배치 순서
- [ ] `x`, `y`, `width`, `height`를 API로 받을지
- [ ] 1차 구현에서는 고정 레이아웃 config를 사용할지
- [ ] Section 단위로 표시할 SKU ID, SKU 이름, 현재 수량, 상태 필드
- [ ] Section Detail의 "Quantity visualization only" 표현 방식 확정
- [ ] **Post-MVP: CCTV/고정 카메라 사진 기반 Zone / Section 영역 할당 UI** — 창고 사진 또는 CCTV snapshot 위에 polygon/rectangle 영역을 그려 Zone과 Section을 매핑하는 설정 도구. Super Admin 또는 운영 관리자 설정 화면 후보. 저장 데이터 후보: `imageId`, `warehouseId`, `zoneId`, `sectionId`, `shapeType`, `points[]`, `x/y/width/height`, `version`, `createdBy`, `updatedAt`. MVP의 2D Section layout은 고정 config/API 좌표로 시작하고, 사진 기반 영역 보정/재할당은 Post-MVP에서 도입 검토.

### 2.13 재고 이벤트와 Alert 승격 기준

> 현재 방향: picking / placing / count change는 Section Detail 이벤트 이력으로, abnormal access / abnormal motion / stock shortage / validity risk / device issue는 Alerts로 표시.

- [ ] picking/placing 같은 일반 이벤트가 Alert로 승격되는 예외 조건
- [ ] 재고 이벤트의 정확도와 신뢰도 표시 여부
- [ ] Inventory Detail 또는 Section Detail에서 이벤트 타임라인을 어디까지 보여줄지

### 2.14 Alert 상세 정책

- [ ] 현장 재고 관리자와 재고 운영 관리자의 Alert 처리 권한을 동일하게 둘지
- [x] `pending`, `in_process`, `completed`, `cancelled` 상태 전환 규칙 1차 확정 — `pending` → `in_process` → `completed`, 잘못 생성되었거나 처리 불필요로 판단된 경우 `cancelled`
- [x] `cancelled` 사용 기준 1차 확정 — 오탐, 중복 Alert, 이미 다른 요청으로 처리 중인 항목, 운영자가 조치 불필요로 판정한 항목
- [ ] Alert 상세에서 snapshot을 필수로 보여줄지
- [ ] 처리 메모, 담당자, 처리 시간 필드가 필요한지

### 2.15 Refill / Request MVP 범위

> 현재 발주 API 연동은 MVP에 포함하지 않고, 버튼과 placeholder 흐름만 둡니다.

- [x] `Request Refill`, `Generate Restock Ticket` 버튼 클릭 시 MVP에서 저장할 데이터가 있는지 1차 확정 — `Request Refill`은 현장 요청 큐/Field Request 후보로 저장 가능, `Generate Restock Ticket` 또는 Operational Stats의 `발주하기`는 Post-MVP placeholder
- [ ] 운영 관리자의 Field Requests를 1차 구현에서 실제 데이터로 둘지, 화면 placeholder로 둘지
- [x] 추후 발주 API 연동 시 필요한 요청 필드 1차 메모 — `orderRequestId`, `skuId`, `requestedQty`, `reason`, `requestedBy`, `requestedAt`, `approvalStatus`, `externalOrderId`, `apiStatus`
- [ ] 선택박스 기반 다중 요청과 단일 SKU 요청을 모두 지원할지

### 2.16 v2 문서 동기화 잔여

- [ ] `page_data_requirements.md` 필드명 백엔드 합의 후 최종 고정
- [ ] wireframe overview 산출물 (`AURA_wireframe_flow.pdf`, `aura_wireframe_overview_updated.docx`) v2 기준 재생성 필요 여부 결정
- [ ] §4 반영 위치 표의 통합 전 파일명(`wireframe_data_specification.md`, `data_specification.md`) 행 단위 갱신은 일괄로 미루고, 신규 항목 추가 시점부터 새 파일명으로 기록

### 2.17 문서 상호보완성 — 잔여 정합성 점검

- [x] `metric_definitions.md` §3 "화면 표시 용어 추천"을 `Standard Qty / Capacity / Below standard / Low capacity / Refill needed` 중심으로 단순화
- [x] `metric_definitions.md` 상태값(`normal/watch/warning/critical/out_of_stock`)과 `page_data_requirements.md` 상태값 정렬 — `page_data_requirements.md`의 `below_target/low_stock/empty` 제거
- [x] Stock status 화면 노출용 vs 내부 판정값 매핑 표 단일화

#### 2.17.1 Pending 문서 자체 정합성 검증 결과 (2026-05-07)

> 2026-05-07: pending 문서 ↔ 다른 v2 문서(metric / data_req / page_layout / page_feature / 재고용어) 정합성 전수 점검을 수행했습니다. 데이터 / 결정 자체는 모두 정확하게 동기화되어 있으며, 아래는 cosmetic 수준의 잔재 정리 항목입니다.

**검증된 동기화 (4개 영역, 모두 일치):**

- [x] stockStatus enum 5단계: metric §5 ↔ data_req §1 line 21 ↔ pending §3.8 매핑 표 — 3곳 동일
- [x] Dashboard Stock Watchlist 카드: page_layout 01 Dashboard ↔ data_req §4 ↔ page_feature 01 ↔ api_connection_plan §1.2 — 4곳 동일 (`/dashboard/capacity` 통합)
- [x] SKU List 정렬(`capacityRate` asc): pending §3.5 ↔ page_layout 02-1 ↔ data_req §5 ↔ metric §7 — 4곳 동일
- [x] 분석 서버 응답 schema(`items[]`): data_req §7 ↔ pending §3.10 ↔ checklist §5.4 ↔ page_layout 04 — 4곳 동일

**남은 cosmetic 잔재 (3개, 처리 우선순위 낮음):**

- [ ] **§2.5 정렬 옵션 [ ] 항목** — "정렬 기본값 / 정렬 옵션 (SKU ID 순, 상태값 순, 수량 순, 최신 업데이트 순 후보)"가 §2.5에 미결정으로 남아 있으나 §2.6 line 84에서 `capacityRate` 작은순(asc)으로 이미 결정됨. 해당 항목 [x] 처리 또는 §3.5로 이력 이동 필요 (중복 결정 정리)
- [ ] **§2.8 / §2.9의 [x]만 남은 잔여 섹션** — 모든 항목이 [x] 완료 상태인데 `잔여` 섹션 제목 아래에 위치. 일관성을 위해 §3.8 / §3.9로 이력 이동 권장. 단 user 의도가 "원래 미결정이었던 영역의 결과를 함께 표시"라면 그대로 둠
- [ ] **§2.4 "현재 잔여 항목 없음" 표기** — SKU/Batch/Slot 잔여 섹션에 미결정 항목 0개. 섹션 자체를 제거하고 §3.4만 유지하거나, 안내문 1줄 + 권장 방향만 두는 형태로 단순화 가능

처리 시점: P0/P1 작업 사이 여유 시간 또는 다음 doc 동기화 사이클에서 일괄 처리 (외부 의존성 없음, 5분 내 처리 가능).

### 2.18 F-014 입고 등록 — MVP 버튼 위치 / Post-MVP 입력 UI

> 2026-05-08 Track 1 재결정: F-014 입고 등록은 MVP에서 실제 입력 폼을 확정하지 않고, **SKU List 상단 액션 버튼 위치만** 둡니다. 입고는 사용자가 직접 입력해 DB에 저장하는 성격이고 일괄 입력 가능성이 높으므로, SKU Detail에서 SKU별로 하나씩 입력하기보다 SKU List에서 진입하는 흐름을 우선합니다. 구체 입력 방식은 Post-MVP에서 별도 설계합니다.

- [x] MVP 버튼 위치: `02-1 SKU List` 상단 액션 영역에 `신규 입고` 버튼 배치
- [x] 별도 02-4 페이지는 MVP에 추가하지 않음. 별도 페이지는 Post-MVP 후보
- [ ] Post-MVP 입력 방식 결정: 바코드만 입력할지, batchId + expiryDate + qty를 입력할지, CSV/일괄 입력을 둘지
- [ ] Post-MVP 신규 배치 생성 또는 동일 유통기한 배치 합산 처리 흐름
- [ ] 저장 후 F-019 이벤트 로그와 F-009 재고 현황 즉시 갱신 방식
- [ ] 수동 입력값 검증 방식: 즉시 재촬영은 하지 않고 H-003 정기 순찰(Post-MVP)과 연결
- [ ] Post-MVP 바코드 스캐너 / 모바일 연동 (03번 명세 F-014 Post-MVP 아이디어)
- [ ] 후면 입고 vs 수동 보정 시각적 구분 (`eventType: inbound_manual` vs `manual_correction`)

### 2.29 11 Company Management — Post-MVP 이연 결정 (2026-05-11)

11 Company Management 페이지(11-1 Company List / 11-2 Scope Mgmt / 11-3 Operator Assignment)를 **Post-MVP로 이연**.

**결정 사유**:

| 관점 | 평가 |
|---|---|
| Backend 도메인 상태 | ❌ `/companies/*` endpoint 전무. DDL / 모델 / repo / service / endpoint 모두 신설 필요 |
| MVP 운영 환경 | site-001 단일 운영. company 개념 자체가 운영 가치 ↓ |
| 데모 가치 | "Multi-tenant 시연" 불가 (DHL 어필 포인트 ↓), 다만 Track 1 일정 압박 ↑↑ |
| 모델 복잡도 | company / region / warehouse / zone / section 4-level 트리 + Section 좌표 등록 도입 → 큰 작업 |

**MVP 포함 장점**: 데모 시 Multi-tenant 시연 / 슈퍼 어드민 메뉴 풍부 / DHL 인계 어필
**MVP 포함 단점**: backend 도메인 신설 + frontend 3 sub-page 신설 + v1 단일 site에서 실 사용 X
**Post-MVP 이연 장점**: MVP 일정 압박 ↓ / v1 안정화 후 multi-tenant 확장 시점에 자연스럽게 진입
**Post-MVP 이연 단점**: 슈퍼 어드민 메뉴 단순화 (User Mgmt만) / Multi-tenant 시연 불가

**영향 범위 (반영 완료)**:
- `page_layout_outline §4` 카탈로그 11 행 → 🔵 Post-MVP
- `page_layout_outline §16` 11 섹션 → Post-MVP 라벨 + 보존 (향후 설계 참고용)
- `page_layout_outline §3` 슈퍼 어드민 사이드바 → Company Management 제거
- `api_connection_plan §7` 매트릭스 → 11 행 🔵
- 추후 `backend_users_request.md`에선 11 제외하고 10 User Management만 다룸

**Post-MVP 진입 트리거**:
- multi-tenant 필요 (예: DHL이 여러 회사 동시 운영)
- Site 추가 등록 흐름 필요
- 운영자가 admin tool로 zone/section 직접 등록하는 흐름 필요 (현재는 backend seed 데이터)

### 2.28 Password Reset Request 정책 — 임시 비밀번호 발급 / 전달 흐름 (Post-MVP)

00-2 Password Reset Request Modal에서 사용자가 이메일 입력 → 운영자에게 전달 → 임시 비밀번호 발급 흐름. 다음 정책 미정 상태로 **Post-MVP 후순위**:

| 결정 항목 | 옵션 | 비고 |
|---|---|---|
| 임시 비밀번호 발급 방식 | (1) 시스템 자동 생성 + 이메일 발송 / (2) 운영자 수동 생성 + 운영자가 직접 전달 | 보안 / 운영 부담 trade-off |
| 발급된 임시 비밀번호 유효 기간 | 1시간 / 24시간 / 만료 없음 | 보안 정책 |
| 임시 비밀번호로 로그인 후 강제 변경 여부 | (1) 강제 / (2) 권장만 / (3) 무관 | layout §5: MVP는 강제 안 함 명시 |
| 운영자에게 알림 방식 | 알림 시스템 / 관리자 페이지 큐 / 이메일 | backend 알림 시스템 활용 검토 |
| `POST /auth/password-reset-requests` endpoint | backend 신설 / frontend mock으로 우회 | MVP 단계 frontend mock 권장 |

영향 범위:
- 00-2 Password Reset Request Modal 동작 (실 호출 vs mock submit)
- Phase 7 실 인증 연결 시점에 위 정책 모두 결정 필요

관련 요청서: [`api_feedback/backend_account_request.md §3.2`](architecture/api_feedback/backend_account_request.md)

### 2.27 Frontend 폴더 구조 — Phase 진입 시점별 추가 검토

현재 4-layer (`mocks/` / `api/` / `store/` / `components/`) + `core/` + `constants/`로 운영 중. Phase 진입할 때마다 다음 폴더 추가 필요성을 점검:

| 폴더 후보 | 용도 | 도입 trigger |
|---|---|---|
| `src/utils/` | 일반 유틸 (`formatDate`, `formatNumber`, `escapeHtml`, derive helper) | 컴포넌트 2개 이상에서 동일 helper 중복 발견 시 |
| `src/utils/statusDisplay.js` (신설 예정) | enum value → label / 색 / 아이콘 매핑 (`stockStatus`, `severity`, `validityStatus`) | **Phase 4 진입 시 신설** (다음 페이지 작업 전에 미리) |
| `src/types/` (jsdoc 전용) | `@typedef` 모음 — 도메인 타입 (`SkuRow`, `Alert` 등) | TS 없이 IDE 검증 강화 원할 때. Phase 4-5 진입 시 검토 |
| `src/services/` | 도메인 워크플로우 합성 (e.g., refill 요청 → alert 생성 + 알림 fan-out) | 단순 Phase엔 불필요. Phase 6 socket fan-out 또는 Phase 7 multi-store 합성 시 도입 |

**현재 단계 결정**:
- 🟢 Phase 4 진입 직전 `src/utils/statusDisplay.js` 신설 (enum 매핑 helper)
- 🟡 Phase 5 진입 시 `src/types/` 도입 검토 (도메인 typedef 정리)
- 🔵 Phase 6+ `src/services/` 도입 검토

**enum value 자체 정의 정책**: backend가 string으로 보내주는 enum (`stock_status`, `severity` 등)은 `constants/`에 또 박지 않음 — value → 표현 매핑(label / 색 / 아이콘)만 `utils/statusDisplay.js`에 모음. 99_api §9 정합 (backend 코드값, frontend i18n).

각 Phase 진입 시 [api_connection_plan §7](architecture/api_connection_plan.md) 페이지 매트릭스와 함께 본 §2.27 재검토.

### 2.19 차트 라이브러리 합의 (02 명세 ↔ frontend 결정 갈등)

`docs/02_시스템_아키텍처.md` §4와 frontend 결정이 일치하지 않습니다.

| 출처 | 차트 라이브러리 | 근거 |
|---|---|---|
| `docs/02_시스템_아키텍처.md` §4 | **D3.js** | "고객사 요구사항" |
| `frontend/docs/architecture/architecture_plan.md` §15, `frontend/docs/architecture/chart_strategy.md` §4 | **Chart.js 단일 (MVP)** | 멘토 권장, 70KB로 충분, MVP 일정 압박, D3.js는 Post-MVP에서 heatmap/Sunburst 같은 비표준 시각화 필요 시 재검토 |

- [ ] **02 명세를 Chart.js로 갱신**할지 (멘토 권장 + MVP 일정 우선 채택), 아니면 **02 명세 D3.js를 따라 frontend가 D3.js 도입**할지 — 양측 합의
- [ ] F-017 Zone별 접근 빈도 히트맵을 Chart.js의 matrix 차트 플러그인으로 구현 가능한지 검증
- [ ] Post-MVP에서 D3.js 또는 ECharts 재검토 시점 (`architecture/chart_strategy.md` §4와 동기화)
- [ ] 02 명세 검토자(고객사/멘토)에게 `architecture/chart_strategy.md` §6 "Blinking 뱃지 + scopeStatusStore" 패턴이 D3.js 트리 시각화의 MVP 대안임을 공유

영향 범위 (현재 Chart.js로 가능 가정):

- F-005 FEFO 준수율 도넛 / F-018 종합 운영 통계 (꺾은선·Bar·도넛) / F-036 OCR 분포 히스토그램 / F-037 Detection 정확도 — Chart.js로 가능
- F-017 히트맵 — Chart.js matrix 플러그인 검증 필요. 안 되면 D3.js 또는 ECharts 도입 결정

---

## 3. 확정된 결정 사항 (이력)

이미 결정되어 관련 명세 문서로 반영된 항목입니다. §2와 같은 번호 체계로 매칭됩니다 (해당 주제에 확정 사항이 없으면 번호 건너뜀).

### 3.1 추가 필요 페이지

> v2 페이지 카탈로그(00–11)와 번호 체계 해석은 `README.md`를 단일 기준으로 봅니다. 이 문서에서는 카탈로그 자체를 다시 적지 않습니다.

문서 카탈로그 등재:

- [x] 00 Auth (Login / Password Reset Request / First Login Setup) 페이지 카탈로그 등재
- [x] 09 Account Profile 페이지 카탈로그 등재
- [x] 10 User Management (List / Invite / Detail / Permission Assignment) 페이지 카탈로그 등재
- [x] 11 Company Management (List / Scope Management / Operator Assignment) 페이지 카탈로그 등재
- [x] 카탈로그가 `page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `role_based_ia.md`, `README.md` 모두에 동일 골격으로 반영됨 (통합 후 5개 문서. 통합 전에는 `wireframe_data_specification.md` / `data_specification.md` 포함 7개)

인증 / 권한 흐름:

- [x] 공개 회원가입 없음. Super Admin 또는 재고 운영 관리자가 초대/생성
- [x] 로그인 ID는 이메일 기준
- [x] 로그인 화면은 중앙 카드형 패널로 구성. AURA 서비스명, `Login to system`, 이메일 입력, 비밀번호 입력, 비밀번호 보기 토글, DHL yellow Sign In 버튼, `Request password reset` 링크를 배치
- [x] 로그인 버튼 활성화 기준 — 이메일과 비밀번호가 모두 입력되기 전까지 disabled. 자동 로그인 / remember me는 MVP 제외
- [x] 로그인 실패 에러 — 어떤 값이 틀렸는지 구분하지 않는 공통 메시지(`이메일 또는 비밀번호가 올바르지 않습니다.`)
- [x] MVP 최초 로그인: 운영자가 임시 비밀번호 전달. 최초 로그인 강제 변경은 하지 않고, 사용자가 필요 시 09 Account Profile에서 변경
- [x] MVP 비밀번호 찾기: `Request password reset` 클릭 → 이메일 입력 모달 → 요청 접수 완료 모달. 실제 임시 비밀번호 발급 / 전달은 관리자 처리
- [x] MVP에서 초대 수락 후 별도 비밀번호 설정 페이지(`00-3 First Login Setup`)는 사용하지 않음 (Post-MVP)
- [x] Post-MVP: 이메일 기반 비밀번호 재설정 링크
- [x] 내 정보 / Account Profile 항목: 이름, 이메일, 역할, 접근 Scope, 비밀번호 변경, (Post-MVP) language/theme
- [x] 계정 초대/권한 부여: Super Admin + 재고 운영 관리자
- [x] 재고 운영 관리자: 본인 Scope 이하만 권한 부여 가능
- [x] Super Admin: 현장/운영 관리자 모두 권한 부여 가능
- [x] Super Admin의 운영 화면 직접 사용은 후순위, `View as Operator` 형태 검토

### 3.2 Heading / 현재 위치

- [x] 노란색 상단 영역의 Heading은 제거
- [x] breadcrumb는 데이터 Scope 표시와 선택용으로만 사용 (예: `DHL > Singapore > Warehouse 1 > Zone A`)
- [x] 화면 제목은 노란색 상단 영역 아래 본문 첫 영역에서 굵은 검은색 텍스트로 표시

### 3.3 메뉴 표기명

- [x] 최종 메뉴명 목록 확정 — `Dashboard / Inventory(SKU List, Zone Detail) / Validity Tracking / Operational Stats / Alerts(Alert List, Alert Settings) / AI Monitoring Console / Account Profile / User Management / Company Management` (bk_agent_working.md §4)
- [x] 좌측 메뉴명과 상단 화면 제목의 관계 확정 — 메뉴명은 사이드바 active로, 본문 첫 영역에 굵은 페이지 제목 표시
- [x] `Inventory > SKU List`, `Inventory > Zone Detail` 구조로 확정
- [x] `Expiry Tracking` 대신 `Validity Tracking`으로 최종 명칭 확정
- [x] 메뉴명은 `Alerts`로 통일하고, 하위 화면은 `Alert List`, `Alert Settings`로 구분
- [x] V1의 `AI / System Performance` + `System Logs` + `Hardware Telemetry` + `Motion / Detection Monitoring` + `Failure Review`는 v2의 단일 페이지 `AI Monitoring Console`(5 패널 통합)로 합침

### 3.4 SKU / Batch / Slot 데이터 구조

도메인 정의 (`docs/01_요구사항_명세.md` §1, `docs/03_기능_명세.md` F-001):

```
물리 계층:  Zone > Section > Slot          (Slot = 배치 관리 최소 물리 단위)
논리 계층:  SKU > Batch                    (Batch = 같은 SKU 내 유통기한이 다른 입고 단위)
교차:      1 Slot = 1 SKU + N Batches     (예: slot A-3 / SKU-001 / B001 06-01 x5, B002 07-15 x8)
```

핵심 규칙:

- SKU ID는 상품 식별자. 같은 상품명/규격이면 입고일이 달라도 같은 SKU ID
- Batch ID는 동일 SKU 내 유통기한이 다른 입고 묶음
- 유통기한은 SKU 단독 속성이 아니라 Batch에 귀속
- `[SKU ID + Batch ID]`가 결정되면 유통기한이 하나로 확정
- FEFO는 SKU ID로 출고 대상을 찾고, 해당 SKU의 Batch 목록 중 임박한 유통기한부터 출고
- Slot은 Section 내 개별 칸. 한 슬롯에 같은 SKU의 여러 Batch가 유통기한 순서로 적재됨. 한 Batch가 여러 슬롯에 분산될 수도 있음

UI / 데이터 결정:

- [x] SKU Detail에서 단일 `expiryDate`를 확정값처럼 표시하지 않음
- [x] SKU별 유통기한은 Lot/Batch 단위 목록 또는 Validity Tracking drill-down에서 확인
- [x] SKU Detail에 `nearestExpiry`, `D-30 수량`, `D-7 수량`, Batch별 유통기한 목록 표시
- [x] Validity Tracking row 단위 = `SKU + Batch + expiryDate`
- [x] FEFO 위반 데이터: `expectedLotId`, `pickedLotId`, `expectedExpiryDate`, `pickedExpiryDate`, `violationAt`, `violationType` (data_specification.md §8)

Slot 가시성 정정 (2026-05-04):

> Slot은 Section 관찰을 위한 OCR/재고 파악 최소 단위로 **백엔드 데이터 모델에만 존재하며 프론트 화면에는 직접 노출하지 않는다**. Batch는 백엔드 FEFO 계산용이지만 SKU Detail Validity Summary, Validity Tracking row, FEFO 위반 알림 등에 일부 노출된다. 화면 시각화의 최소 공간 단위는 Section 그대로 유지.

- [x] Slot은 백엔드/데이터 모델 전용으로 확정 — 프론트 화면 시각화 단위 변경 없음
- [x] 화면 시각화 최소 단위는 Section, Section 내부는 `Quantity visualization only` 유지
- [x] Batch는 화면 일부 노출 위치 확정 (SKU Detail Validity Summary, Validity Tracking row, FEFO 위반 알림)

SSAFY 연동 PDF 기반 정정 (2026-05-06):

- [x] 백엔드 데이터 모델에 `slotId` 필드 추가 — `scan_items` 테이블의 `item_id 또는 slot_id`로 통일 (외부 공유는 `item_id` 우선, 내부는 `slot_id` 가능). PDF Section 10-5
- [x] 한 Batch가 여러 슬롯에 분산된 경우 화면 표시 — Batch row 단일(`SKU + Batch + expiryDate`)로 두고 slotId 정보는 백엔드 응답 안에만 유지
- [x] Lot/Batch 번호 생성 — 분석 서버는 Batch 번호를 별도로 내려주지 않음. SSAFY가 SKU + expiry_date로 자동 생성. 입고 시점 입력 흐름은 F-014 MVP 입고 등록에서 결정 (§2.18)
- [x] OCR / 분석 서버가 SKU ID, Batch 번호, 유통기한 텍스트를 직접 내려주는지 — **분석 서버는 barcode + ocr_text + expiry_date raw만 반환**. SKU는 SSAFY가 `products` 마스터로 매핑. Batch 번호는 미반환

### 3.5 SKU List 페이지네이션

- [x] 한 페이지당 기본 row 수는 10개로 시작
- [x] `Showing {start} to {end} of {totalCount} results` 표시 방식 (page_layout_outline.md §1)
- [x] backend API 요청 파라미터 후보 정의 (`page`, `pageSize`, `totalCount`, `sortKey`, `searchQuery`, `statusFilter`) — data_specification.md §6

### 3.7 선택박스 / Bulk Action

- [x] `02-3_refill_request_modal`은 Figma / Stitch 화면 캡처 및 프로토타입 연결 단위로 유지
  - 독립 메뉴 페이지가 아니라 `02-1_sku_list` 또는 `02-2_sku_detail`에서 `Request Refill` 클릭 시 뜨는 modal state
  - 프로토타입에서는 별도 화면 번호로 관리하되, IA / 실제 라우팅에서는 독립 페이지로 보지 않음
  - 선택된 SKU 목록, 요청 수량, 요청 사유, 요청자, 요청 시각, 제출/취소 액션을 포함

### 3.8 Status 값 통일

- [x] SKU 재고 상태값 권장안 확정 — `normal`, `watch`, `warning`, `critical`, `out_of_stock`, `overstock`
- [x] 화면 표시 문구 권장안 확정 — Normal, Below standard, Low capacity, Refill needed
- [x] `Urgent refill` 제거 — `critical`과 `out_of_stock` 모두 사용자 조치 문구는 `Refill needed`로 통일. 긴급성은 `priority = critical`, 색상, 정렬 우선순위로 표현

### 3.9 Capacity / Standard Qty

- [x] `critical` 상태와 `Refill needed` 조치 문구의 관계 권장안 반영
  - 재고 `critical`은 기준 수량의 20% 미만이라는 수량 상태
  - Alert `priority=critical`은 업무 처리 긴급도
  - `Refill needed`는 사용자에게 보여주는 조치 문구
  - `out_of_stock`도 별도 `Urgent refill` 문구를 쓰지 않고 `Refill needed` + `priority=critical`로 표현
  - `warning`은 기준 수량의 20% 이상 70% 미만, `watch`는 70% 이상 95% 미만
  - 화면 기준 수량 라벨은 `Target Qty` 대신 `Standard Qty` 또는 `Capacity Standard` 우선

### 3.10 OCR / 분석 서버 — 확정 응답 schema (2026-05-06 SSAFY 연동 PDF 기준)

> 2026-05-06: 기업측이 공유한 "SSAFY 연동용 최종 정리 문서" PDF로 schema가 최종 확정. 기존 `slot_results[]` + `slot_depth[]` 가정은 폐기되고 `items[]` 단일 배열로 통합됨.

**기업측 확정 응답 (overview):**

```json
{
  "scan_id": 101,
  "mode": "overview",
  "section_id": "A-1",
  "frame_id": 0,
  "next_action": "SECTION_FINISH",
  "next_action_mm": 0,
  "reason": "section_completed",
  "target_item_id": null,
  "retry_target_ids": [],
  "detected_item_count": 36,
  "read_success_count": 34,
  "read_fail_count": 2,
  "items": [
    {
      "item_id": 1,
      "sku": "SKU-A",
      "barcode": "8801234567890",
      "expiry_date": "2026-08-30",
      "read_success": true,
      "read_method": "barcode",
      "quantity": 1
    },
    {
      "item_id": 2,
      "sku": null,
      "barcode": null,
      "expiry_date": null,
      "read_success": false,
      "read_method": null,
      "quantity": 1,
      "reason": "read_failed"
    }
  ]
}
```

**retry 응답:**

```json
{
  "scan_id": 101,
  "mode": "retry",
  "section_id": "A-1",
  "target_item_id": 2,
  "next_action": "MOVE_BACK",
  "next_action_mm": 30,
  "reason": "retry_completed_return_to_overview",
  "read_success": true,
  "item": {
    "item_id": 2,
    "sku": "SKU-B",
    "barcode": "8809876543210",
    "expiry_date": "2026-09-10",
    "read_success": true,
    "read_method": "ocr",
    "quantity": 1
  }
}
```

확정 결정:

- [x] 응답 schema = `items[]` 단일 배열로 통합 — `slot_results[]` + `slot_depth[]` 분리 가정 폐기
- [x] item 단위 필드 = `item_id`, `sku`, `barcode`, `expiry_date`, `read_success`, `read_method`, `quantity`, `reason`
- [x] `target_slot_id` → **`target_item_id`** 표기 통일 (외부 공유용. 분석 서버 내부 `slot_id`는 허용)
- [x] **SKU 매핑 책임 분리** — 분석 서버는 barcode + ocr_text + expiry_date raw만 반환 (sku는 null 가능). SSAFY 측 백엔드가 `products` 마스터 테이블로 매핑하여 SKU 확정. 매핑 우선순위: barcode → ocr_text → UNKNOWN
- [x] **수량 산출 방식** — item 단위 `quantity` (기본 1) 직접 반환. 기존 `slot_depth` 기반 부피 delta 계산은 폐기
- [x] **`read_success` + `sku_identified` 분리 관리** (confidence 임계값 80% pendingReview 큐 대체):
  - `read_success`: 분석 서버가 barcode/OCR 판독에 성공했는지 (이미지 → 텍스트/숫자 추출)
  - `sku_identified`: SSAFY가 products 마스터 매칭에 성공했는지
  - 4가지 조합:
    - `read_success=true & sku_identified=true` → 정상 SKU (재고 집계 대상)
    - `read_success=true & sku_identified=false` → **검토 대기 큐** (신규 상품 후보, F-014 입고 등록 / 관리자 보조 흐름과 연결)
    - `read_success=false & sku_identified=false` → UNKNOWN (retry 대상, 계속 실패 시 보류)
    - `read_success=false & sku_identified=true` → 불가능 조합
- [x] **`next_action` 9종 확정** — RETRY, MOVE_FRONT, MOVE_BACK, MOVE_LEFT, MOVE_RIGHT, MOVE_UP, MOVE_DOWN, NEXT_AREA, SECTION_FINISH
- [x] **`next_action_mm` 단위/좌표계** — `/move`는 상대 이동(direction + distance_mm), `/set-position`은 절대 좌표(HOME/SECTION/CUSTOM). `next_action_mm`은 `/move` 상대 이동 거리
- [x] **장비 제어 API 4개 (SSAFY 측 구현)** — `/move`, `/set-position`, `/get-position`, `/shot-image` (JPEG 바이너리 반환, JSON/base64 아님)
- [x] **분석 서버 호출 API 2개 (기업측 제공)** — `/analyze/overview`, `/analyze/retry` (SSAFY는 호출만, 직접 구현 X)
- [x] `target_item_id`와 프론트 Section/Slot 시각화 연결 — Slot은 화면에 노출하지 않음(§3.4). retry 대상 ID는 백엔드/Grafana 영역에서만 사용
- [x] crop image, requiresReview — 분석 서버 응답에 명시 없음. frontend에서 우선 사용 안 함 (§2.10 보류 항목)
- [x] slot_depth — 백엔드 내부 처리(Jetson → Cloud FastAPI 직접 전송 가능성). frontend 노출 없음

### 3.20 AI Monitoring Console = Grafana 위임

- [x] **AI Monitoring Console (08)은 Grafana로 위임** — frontend가 직접 5 패널을 설계하지 않음. Camera Status / Scan Progress / Plotter Position / Performance & Telemetry / Detection·Motion Events / System Logs는 모두 Grafana 대시보드에서 노출
- [x] frontend 직접 구현 범위 축소 — 분석 서버 원본 응답(`scan_id`, `target_item_id`, `items[]`) 노출 패널, OCR 분포 히스토그램, Detection KPI 카드 등은 모두 Grafana
- [x] 영향 받는 다른 화면은 영향 없음 — 04 Validity Tracking row 상세는 Cloud FastAPI가 가공한 Batch 단위 결과만 노출 (기존 정책 유지)

진입 형태와 권한 게이트는 §2.20에서 추적.

### 3.16 v2 문서 동기화

- [x] 화면 표시 용어에서 `baseline` 검수 — 화면 노출 위치는 `Standard Qty`, `Capacity Standard`, `Below standard`, `Low capacity`, `Capacity`, `Refill needed`로 정리. 내부 계산은 `baselineQty` 유지 (`metric_definitions.md`)
- [x] 구버전 메뉴명 정리 — `Motion Analysis`, `AI / System Performance`, `System Logs`, `Hardware Telemetry`, `Motion / Detection Monitoring`, `Failure Review`는 v2에서 모두 `08 AI Monitoring Console`(5 패널)로 흡수. 운영자 행동 이벤트는 Alerts / Section Detail로 분리
- [x] 요구사항 체크리스트의 구버전 명칭 매핑 검토 — `page_data_requirements_checklist.md` §6에 `Comprehensive Stats → Operational Stats`, `KPI Stats → Operational Stats / AI Monitoring Console`, `Area Detail → Zone Detail` 매핑 정리됨
- [x] 화면 명세 정리 — `wireframe_data_specification.md`의 내용을 `page_layout_outline.md`로 통합 (2026-05-06)
- [x] 데이터 명세 정리 — `data_specification.md`의 내용을 `page_data_requirements.md`로 통합 (JSON 예시 + API 후보 + 백엔드 확인 항목 흡수, 2026-05-06)
- [x] `implementation_status.md` 삭제 — 코드 구현 진입 시점에 신규 문서 작성 (README 갱신본 §코드 구현 현황 추적 참고)
- [x] `role_based_ia.md`의 메뉴 트리 / IA를 v2 카탈로그(00–11)와 동기화 (Account Profile 추가, AI Monitoring Console 단일 페이지)

### 3.17 문서 상호보완성 — 해결분 (2026-05-03 audit)

명세 문서 (5개): `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md` (←wireframe_data_specification.md 흡수), `page_data_requirements.md` (←data_specification.md 흡수), `metric_definitions.md`
보조 문서: `README.md`, `pending_design_decisions.md`, `page_data_requirements_checklist.md`

- [x] `role_based_ia.md`가 V1식 메뉴 트리(`AI / System Performance` + `System Logs` 분리, Account Profile 부재)를 유지하던 문제 → v2 카탈로그(00–11) 기준 메뉴 트리로 갱신, 4 role 모두 Account Profile을 좌측 하단 진입점으로 명시
- [x] `implementation_status.md`의 페이지 목록이 V1식 명칭(`AI / System Performance`, `System Logs`, `Account / Permission`)이던 문제 → v2 페이지 번호(00–11) 기준으로 12개 행 재구성 (현재는 문서 자체가 삭제됨)
- [x] `pending_design_decisions.md` §2.1에 v2 페이지 번호 체계 코드 블록이 README와 중복 게재되던 문제 → README 단일 기준으로 references만 유지
- [x] §4 반영 표에 누락되어 있던 `page_feature_outline.md` / 통합 전 `data_specification.md` 위치를 모든 행에 추가, Auth/Account/User Mgmt/Company Mgmt 등 신규 카탈로그 등재 행 추가
- [x] **2026-05-06 문서 통합**: `wireframe_data_specification.md` → `page_layout_outline.md`, `data_specification.md` → `page_data_requirements.md`. `implementation_status.md` 삭제. v2 root 문서 14 → 11개

문서 역할 재확인 (README §문서 역할 표 기준):

- [x] `role_based_ia.md` ↔ canonical 권한/메뉴 트리 (다른 문서는 이 문서를 참조해야 하며 자체 정의 금지)
- [x] `metric_definitions.md` ↔ canonical Capacity / Standard Qty / 상태 / 알림 기준 (다른 문서는 reference만)
- [x] `page_feature_outline.md` ↔ 페이지 역할 / 기능 / drill-down (UI 블록 / 데이터 필드 깊이 X)
- [x] `page_layout_outline.md` ↔ 화면 영역 / UI 블록 + Stitch/Figma 작업 기준 화면 목적 + 화면 이동 파라미터 (이전 wireframe_data_specification.md 통합)
- [x] `page_data_requirements.md` ↔ 프론트 UI/UX 시선의 내부 카탈로그 + JSON 예시 + API 후보 (이전 data_specification.md 통합. 백엔드 전달용은 안정화 후 별도 분리 예정)
- [x] `page_data_requirements_checklist.md` ↔ 요구사항명세서 F-ID 흡수 위치 추적 (기능 명세 기반으로 어떻게 그려낼지 점검)
- [x] `pending_design_decisions.md` ↔ 미확정 항목 / TODO 추적 (catalog 자체 게재 X, 결정만)
- [x] v2 페이지 카탈로그를 README 단일 canonical로 정리 (2026-05-06 통합 후, 다른 문서는 reference만 둠)

### 3.18 F-014 입고 등록 — MVP 범위

> 2026-05-08 `docs/03_기능_명세.md` 최신 본문 반영. 플로터 카메라는 선반 정면만 촬영 가능하여 후면 입고를 자동 인식할 수 없으므로, MVP에서 입고 담당자가 직접 입력하는 방식으로 처리한다.

- [x] **MVP 범위: 버튼 위치만**. 실제 입고 입력 폼/필드/저장 흐름은 Post-MVP에서 결정
- [x] **MVP 진입 위치**: 02-1 SKU List 상단 액션 영역에 "신규 입고" 버튼 배치
- [x] **v2 카탈로그 12개 유지** — 별도 페이지(02-4 Inbound Registration) 추가는 Post-MVP 후보. MVP는 버튼만 배치
- [x] F-014 수동 보정도 MVP 범위로 유지 (02-2 SKU Detail 수동 보정 입력 + F-019 감사 이력)
- [x] 수동 입력 직후 즉시 플로터 재촬영은 하지 않음. 정합성 검증은 H-003 정기 순찰(Post-MVP)과 연결

참고: `docs/03_기능_명세.md`에는 F-014 직접 입력 취지가 남아 있으나, Track 1 프론트 레이아웃에서는 MVP에 실제 입력 폼을 확정하지 않습니다. 현재 결정은 **SKU List 상단 버튼 위치만 MVP에 반영**하고, 입력 필드/저장 방식/API 연동은 Post-MVP 또는 별도 백엔드 확인 요청으로 관리하는 것입니다.

### 3.19 재고 용어 / 상태 / 검색 기준 1차 정리 (2026-05-06)

- [x] 화면 기준 수량 라벨은 `Target Qty` 대신 `Standard Qty` 또는 `Capacity Standard`로 잡음. `Target Qty`는 목표 판매량/주문량처럼 오해될 수 있어 1차 화면에서는 사용하지 않음
- [x] `Capacity`는 물리적 적재율이 아니라 `baselineQty`/`Standard Qty` 대비 현재 재고 상태로 정의
- [x] 상태 임계값 1차 기준:
  - `watch`: `0.7 <= capacityRate < 0.95`
  - `warning`: `0.2 <= capacityRate < 0.7`
  - `critical`: `0 < capacityRate < 0.2`
  - `out_of_stock`: `currentQty = 0`
  - `normal`: `0.95 <= capacityRate <= 1.05`
  - `overstock`: `capacityRate > 1.05`
- [x] 재고 `critical`과 Alert `priority=critical`을 분리. 전자는 수량 상태, 후자는 업무 처리 긴급도
- [x] `Generate Restock Ticket` / Operational Stats의 `발주하기`는 Post-MVP 기능. MVP에서는 placeholder로 두고 실제 외부 발주 API는 호출하지 않음
- [x] SKU List 기본 필터에서 `section`은 제외. 기본 필터는 `stockStatus`, zone, category, 검색어 중심. Section은 Zone / Section drill-down과 위치 상세에서 사용
- [x] Elasticsearch는 MVP 제외, Post-MVP 검색 품질 고도화 후보. 요구사항명세서의 로그/키워드 검색 요구는 MVP에서 MongoDB 텍스트 인덱스 또는 일반 API 검색으로 시작
- [x] Validity Tracking row 기준은 `SKU + Batch/Lot + Expiry Date`
- [x] `read_method`는 목록 기본 컬럼이 아니라 row 상세/보조 정보. `UNKNOWN`은 SKU가 확정되지 않은 검토 대기/보류 항목으로 기본 운영 목록에 섞지 않음
- [x] 반영 문서: `metric_definitions.md`, `page_data_requirements.md`, `page_data_requirements_checklist.md`, `재고 관리 용어.md`

---

### 3.20 SKU Detail / Request Refill 정책 확정 (2026-05-09)

- [x] SKU Detail header는 Option B로 확정. `Status Badge`와 `Capacity Rate`를 가장 크게 강조하고, `Current Qty / Standard Qty`는 묶어서 표시한다.
- [x] `Location`은 동일 크기 KPI 카드가 아니라 hero header 안의 chip/metadata block으로 배치한다.
- [x] `Last Updated`는 DB 단일 `updatedAt`을 그대로 강조하지 않는다. API fetch/socket.io push 수신 시각 및 최근 scan/event 시각 기반 `Last Scan` indicator로 표시한다.
- [x] `Stock Trend`는 Chart.js line chart로 구현한다. MVP는 7일/30일 toggle만 제공하고, `Standard Qty` 기준선을 dotted threshold line으로 표시한다. MVP 구현은 annotation plugin보다 두 번째 dataset 방식 우선.
- [x] `Recent Stock Events`는 모든 로그 테이블이 아니라 최근 5~10건의 유의미한 inbound/outbound/manual correction/refill request row/list로 구성한다. 수량 변동 없는 정기 scan은 제외하고 Last Scan indicator로 처리한다.
- [x] SKU Detail 본문에는 Recent Stock Events 최근 5건만 기본 노출한다. 오래된 로그는 `View All Events` drawer/modal에서 기간 필터, event type 필터, pagination으로 조회한다.
- [x] 화면 전체 updated 시각과 SKU/Batch별 최신 이벤트 시각을 분리한다. 화면 전체 시각은 API/socket 수신 시각이고, SKU Detail의 Last Scan/Last Event는 해당 SKU 또는 Batch에 연결된 마지막 event/scan 시각이다.
- [x] 백엔드가 `skuLastEventAt`, `skuLastScanAt`, `batchUpdatedAt`, `batchLastEventAt`을 제공하면 우선 사용하되, MVP 필수 신규 필드로 확정하지는 않는다. 현재 문서상 `inventory.last_scanned_at`, `inventory.last_updated_at`, `inventory_events.created_at`, `scan_items.updated_at`은 확인되며, batch 개별 updated 시각은 명확하지 않아 API 비교 시 요청 여부를 판단한다.
- [x] Event row click 시 상세 modal/panel로 진입한다. 단, MVP에서는 정밀 motion 분석 검증 화면으로 키우지 않고 근거 사진 1장 + 간단한 motion label/description + before/after qty 요약만 제공한다. confidence / detected action 원시값 / 상세 motion log는 Post-MVP 또는 AI Monitoring/운영 로그 영역 후보로 둔다.
- [x] `Validity Summary`는 nearest expiry + 임박 Lot/Batch Top 3만 표시한다. `View All in Validity Tracking` 클릭 시 04 Validity Tracking으로 이동하며 `skuId` 필터를 자동 적용한다.
- [x] Validity Summary의 목적은 재고 판단 화면에서 만료 위험을 빠르게 경고하는 것이다. 전체 Lot/Batch 유통기한과 수량 분석은 04 Validity Tracking이 담당한다.
- [x] SKU Detail의 `Request Refill`은 02-3 공통 modal을 사용한다. `stockStatus === overstock`이면 disabled. disabled click feedback/toast는 Post-MVP 후보.
- [x] `02-3 Request Refill`은 스마트 제안 + 명시적 확인 방식으로 확정. `Suggested Request Qty = max(Standard Qty - Current Qty, 0)`를 기본값으로 제안하고 수정 가능하게 한다.
- [x] SKU List 다중 선택과 SKU Detail 단일 SKU 진입을 같은 modal이 처리한다.
- [x] Request Refill 제출 성공은 toast가 아니라 확인형 overlay/dialog로 표시하고 OK를 눌러 닫는다.

## 4. 문서 반영 위치 (요약 표)

| 항목 | 반영된 기준 | 반영 위치 |
|---|---|---|
| 사용자별 접근 구조 (4-role) | 현장 재고 관리자, 재고 운영 관리자, AI/시스템 모니터링 담당자, 슈퍼 어드민으로 분리 | `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md`, `wireframe_data_specification.md` |
| v2 페이지 카탈로그 (00–11) | `00_auth`부터 `11_company_management`까지 전체 권한 화면 목록 반영 | `README.md`, `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md`, `implementation_status.md` |
| 00 Auth 페이지 카탈로그 등재 | Login / Password Reset Request / First Login Setup 정의, 관리자 재설정 요청 흐름 | `page_feature_outline.md` §4, `page_layout_outline.md` §4, `wireframe_data_specification.md` §5, `data_specification.md` §4 |
| 01 Dashboard | Today / 1W / 1M / Custom 기간, Updated 시각(frontend 수신 시각), Inbound / Outbound / Validity / Capacity KPI와 본문 3개 카드(Inbound/Outbound Top 5, Validity Top List, Stock Watchlist) 반영. `Recent Alerts` 별도 카드는 제외. `/dashboard/watchlist` 폐기, `/dashboard/capacity` 통합 | `page_feature_outline.md` §5, `page_layout_outline.md` §6, `page_data_requirements.md` §4, `api_connection_plan.md` §1.2, `metric_definitions.md` |
| 02 Inventory SKU (List / Detail / Refill Modal) | SKU 리스트, row 클릭 후 SKU 상세, trend chart, Validity Summary, 최근 이벤트, 보충 요청 모달 | `page_feature_outline.md` §6, `page_layout_outline.md` §6, `page_data_requirements.md` §4, `wireframe_data_specification.md` §7, `data_specification.md` §6 |
| 03 Zone 접근 구조 (Overview / Zone Detail / Section Detail) | All Zones overview, selected Zone detail (2D Layout), selected Section detail 3단계 분리 | `page_feature_outline.md` §7, `page_layout_outline.md` §7, `wireframe_data_specification.md` §8, `data_specification.md` §7 |
| Section 최소 단위 | Shelf / Bin / shelfCode 제거, Section이 최소 공간 단위 | `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md` |
| Section Detail 표시 기준 | 내부 위치 좌표가 아닌 `Quantity visualization only` 수량 시각화 | `page_layout_outline.md`, `wireframe_data_specification.md`, `page_data_requirements.md`, `data_specification.md` |
| 04 Validity Tracking | `SKU + Lot/Batch + expiryDate` 기준 row, FEFO Signal, 분석 서버 응답 (scan_id 등), OCR 후보 보류 처리 | `page_feature_outline.md` §8, `page_layout_outline.md` §8, `wireframe_data_specification.md` §9, `data_specification.md` §8 |
| 05 Alert List / 06 Alert Settings | Alert type 4종 (`stock_shortage`, `validity_risk`, `device_issue`, `abnormal_access`), status / priority 정의, Stock Thresholds + Alert Rules 두 영역 구조 | `page_feature_outline.md` §9–10, `page_layout_outline.md` §9–10, `wireframe_data_specification.md` §10–11, `data_specification.md` §9–10 |
| 07 Operational Stats | 재고 운영 관리자 전용 KPI / Trend / Shortage Top 3 / Field Requests / Decision Candidates / Report 화면 | `page_feature_outline.md` §11, `page_layout_outline.md` §11, `wireframe_data_specification.md` §12, `data_specification.md` §11 |
| 08 AI Monitoring Console (단일 페이지 5 패널) | V1의 AI/System Performance + Hardware Telemetry + Motion/Detection Monitoring + System Logs + Failure Review를 단일 페이지에 통합 | `page_feature_outline.md` §12, `page_layout_outline.md` §12, `wireframe_data_specification.md` §13, `data_specification.md` §12, `role_based_ia.md` §3 |
| 09 Account Profile 페이지 카탈로그 등재 | name / email / role / accessScope (읽기 전용) + 비밀번호 변경 + (Post-MVP) language/theme | `page_feature_outline.md` §13, `page_layout_outline.md` §13, `wireframe_data_specification.md` §14, `data_specification.md` §13 |
| 10 User Management 페이지 카탈로그 등재 | User List / Invite / User Detail / Permission Assignment 4 sub-page, 본인 Scope 이하 권한 부여 규칙 | `page_feature_outline.md` §14, `page_layout_outline.md` §14, `wireframe_data_specification.md` §15, `data_specification.md` §14, `role_based_ia.md` §3.권한부여규칙 |
| 11 Company Management 페이지 카탈로그 등재 | Company List / Scope Management (Region/Warehouse/Zone/Section) / Operator Assignment 3 sub-page (슈퍼 어드민 전용) | `page_feature_outline.md` §15, `page_layout_outline.md` §15, `wireframe_data_specification.md` §16, `data_specification.md` §15 |
| Capacity 개념 | 물리적 최대 적재량이 아니라 Standard Qty 대비 현재 재고 상태로 정의. UI에는 `Standard Qty / Capacity Standard / Below standard / Low capacity / Capacity / Refill needed` 사용, 내부에는 `baselineQty` | `metric_definitions.md` §1–7 |
| SKU + Lot/Batch + expiryDate 데이터 모델 | SKU 단일 만료일 표시 금지, Lot/Batch 단위 row, FEFO 정렬 기준, SKU Detail Validity Summary 요약 표시 | `page_feature_outline.md` §8, `page_data_requirements.md` §6, `data_specification.md` §8 |
| 메뉴 표기명 / 명칭 통일 | `Inventory > SKU List`, `Inventory > Zone Detail`, `Validity Tracking`(not Expiry), `Alerts > Alert List / Alert Settings`, `AI Monitoring Console` 단일 | `role_based_ia.md`, 모든 v2 root docs |
| 인증 / 비밀번호 재설정 MVP 흐름 | 공개 회원가입 없음, 이메일 ID, 관리자 재설정 요청 (이메일 링크는 Post-MVP), 임시 비밀번호 → 09 Account Profile 변경 | `page_feature_outline.md` §4, `page_layout_outline.md` §4, `bk_agent_working.md` §5 |
| 권한 부여 규칙 (Super Admin / Ops / Field) | Super Admin 전체, Ops 본인 Scope 이하, Field 권한 없음. 현장 재고 관리자는 창고 2개 이상 배정 금지 | `role_based_ia.md` §2.권한부여규칙, `page_feature_outline.md` §14 |
| List 페이지 공통 패턴 | 기본 pageSize 10, `Showing 1 to 10 of {totalCount} results` 표기, 본문 첫 영역에 굵은 페이지 제목 | `page_layout_outline.md` §1, `data_specification.md` |
| 화면 ↔ 데이터 분리 (재고 / AI 모니터링) | 운영 화면 데이터(skuId, currentQty, standardQty 등)와 장비 원시 상태 데이터(cameraId, fps, plotter 좌표 등)를 별도 영역으로 정리 | `metric_definitions.md` §8, `page_data_requirements.md` §15, `wireframe_data_specification.md` §18 |
| V1 / v2 문서 분리 | V1 폴더 5개 보존본(11장 와이어프레임 기준)과 v2 root 문서를 명확히 분리, 모든 V1 파일은 `*_v1.md`로 통일 | `bk_agent_working.md` §13, `frontend/docs/V1/` |
### 3.21 Validity Tracking 정책 확정 (2026-05-10)

- [x] 04 Validity Tracking row 기준은 `SKU + Batch/Lot + Expiry Date`.
- [x] 같은 SKU가 여러 Batch/Lot 또는 expiry date를 가지면 같은 SKU ID / Product Name이 여러 row에 반복될 수 있다. 이는 도메인 특성으로 허용한다.
- [x] 중복처럼 보이는 문제는 grouping이 아니라 셀 구성으로 완화한다. `Product Name + SKU ID`를 한 셀에 2줄로 묶고, `Batch/Lot`, `Expiry Date`, `D-day`를 row identity로 명확히 노출한다.
- [x] Dashboard에서 04로 진입하면 현재 TopBar scope의 전체 Batch/Lot을 보여주고 기본 정렬은 `expiryDate asc` / `daysRemaining asc`.
- [x] SKU Detail에서 04로 진입하면 `skuId` 필터를 자동 적용하고, 해당 SKU의 Batch/Lot만 `expiryDate asc`로 보여준다.
- [x] `status`는 백엔드 응답값을 우선 사용한다. `/expiry/batches` 응답의 `status`(`normal | warning | critical | expired`)를 신뢰하고, 응답 누락 시에만 D-30 warning / D-7 critical / D-0 expired fallback을 검토한다.
- [x] 컬럼 순서는 만료 리스크 판단 우선. 권장: `Expiry / D-day`, `Product`, `Batch/Lot`, `Qty`, `Location`, `Status`.
- [x] Validity row 상세는 MVP에서 view-only modal. 유통기한/Batch 수정 기능은 MVP에 포함하지 않고 Post-MVP 후보로 둔다.
- [x] OCR/snapshot/read method는 목록 컬럼이 아니라 상세 모달에서만 표시한다.
- [x] FEFO는 04와 03에서 역할을 분리한다. 04는 Batch 만료 위험과 FEFO 우선 출고 대상/위반 신호를 보여주고, 03 Section Detail은 위치/행동 이벤트/snapshot 기반으로 실제 원인을 확인하는 화면으로 둔다.
## Track2/Post-MVP note - 10 vs 11 responsibility boundary

- [x] 10 User Management is user-centric: account creation, role, active/inactive state, and zone access assignment.
- [x] 11 Company Management is scope/facility-centric: company/site, warehouse, zone, and section structure management.
- [x] 11 is not just a "company assignment" page. Operator assignment shown there should be a scope-centric overview/shortcut only; the MVP source of truth for permission editing remains 10 User Management.
- [ ] 11 active create/edit/delete requires backend Company/Scope CRUD APIs. Current layout may reserve Post-MVP controls only:
  - `Add Company/Site`
  - `Add Warehouse`
  - `Add Zone`
  - `Add Section`
  - `Upload/Edit Layout Image`
  - `Section Area Mapping`

## Track2 API request note - Alert section filter

Clarification:
- Section Detail inline area should show only a small related-alert preview, e.g. max 3 rows.
- Full paginated alert fetching should happen only after the user opens `View all alerts` / 05 Alert List with the section filter applied.
- Server-side pagination should fetch page 1, page 2, etc. only on user pagination, not prefetch all pages.
- Without backend section filter support, frontend must over-fetch by zone and client-side filter. This is inefficient and can be inaccurate because matching alerts may exist outside the fetched page.
- Track2 request target: support `section_id` query on `/alerts` or include normalized `target.section_id` / `location.section_id` filtering.

- [ ] **Alert List section filter** — Section Detail `Related Alerts > View all alerts` requires `GET /alerts?section_id=...` or a normalized location filter. Without backend support, frontend must over-fetch by zone and client-side filter, which is inefficient and can be inaccurate with pagination.
# Track1 note - Operational Stats MVP thin layout

- [x] Operational Stats MVP uses the existing hand-drawn wireframe direction, but only with analytics-backed panels.
- [x] Active `Export Report` / `Generate Report` is removed from MVP. Report export/generation is Post-MVP because `POST /reports` is not available.
- [x] Top data controls are limited to Period selector + simple Filter button.
- [x] Keep `Request List` and `Create Refill Request` as visible admin action entry buttons in MVP; actual request queue/submission APIs remain Post-MVP or enterprise integration.
- [x] `SKU Consumption` is historical consumption/velocity based on `/analytics/consumption`, not time-series prediction or AI demand forecasting in MVP.
- [x] MVP panels: KPI cards, Outbound Frequency Top 10, KPI Trend, SKU Consumption, Zone Activity, Recent Operational Events.
- [ ] Post-MVP/API-needed: Field Request list content, refill/order request flow, decision candidates, report generation, inbound top aggregation.

# Track1 note - User Management create account scope

- [x] Account creation, role assignment, and access-scope assignment belong to 10 User Management in MVP.
- [x] 11 Company Management remains facility/scope master data management, not the primary permission-assignment flow.
- [x] Create Account should be a full-size modal/right drawer opened from 10-1 User List, not just a tiny modal, because initial role/scope assignment is required for real testing.
- [x] 10-1 User List table should not show Email as a primary column; email belongs in the selected-user detail panel.
- [x] 10-1 User List table should also omit Last Login / Created At / Updated At / Access Scope; these belong in the selected-user detail panel.
- [x] User Detail should be a fixed right-side selected-user panel on desktop, not a modal opened for every row click.
- [x] User status in MVP means backend `is_active` only. It is not attendance, workday presence, or online/offline state.
- [x] Edit User / Edit Zone Access / Disable are separate focused modal/drawer/confirmation flows launched from the right detail panel.
- [x] Remove Reset Password from 10 User Management MVP. `PATCH /auth/password` is self password change, not admin reset.
- [x] Create Account success dialog shows returned `temporary_password` once and includes a Copy button.
- [x] Field Manager and Ops Manager scope assignment uses hierarchical Company > Warehouse > Zone picker with All options, not a zone-only picker.
- [x] Row kebab (`...`) actions are removed from desktop User Management MVP because the fixed right detail panel already owns Edit / Permission / Disable actions. Kebab is only a mobile/collapsed-panel fallback.
- [x] Password flow distinction:
  1. `PATCH /auth/password` = logged-in user's own password change; requires current password and belongs to Account/Profile.
  2. `Request password reset` on Login = unauthenticated reset request flow; use existing auth endpoint if confirmed, otherwise Track2 should confirm/add `POST /auth/password-reset-requests`.
  3. Admin reset/reissue temporary password is separate from self password change; do not fake it with `PATCH /auth/password`.
- [x] Password reset API feedback is tracked separately in `frontend/docs/architecture/api_feedback/backend_password_reset_request.md`.
- [x] User Management MVP does not show password reset requested time. If reset requests are shown later, show only a simple pending indicator/action.
- [x] User Management TopBar scope is company-level only, e.g. `DHL`. Do not show `DHL > Singapore > Warehouse 1 > Zone A` on this page because user administration is company/account scoped.
- [x] Scope picker is company-oriented in UI (`Company > Warehouse > Zone`), but current MVP has a fixed company/site context. Frontend expands warehouse/all selections into final `zone_ids[]` for backend `zone_permissions`.
- [x] Do not show inline `Add Zone` inside the detail panel; zone chips are read-only and zone changes happen through Edit Zone Access.
- [x] No hard Delete User in MVP. Use Disable/Enable through `is_active` so account history is preserved.
- [ ] Track2 check: current `PATCH /admin/users/{user_id}` supports only `email` and `is_active`; role/display name/employee ID edits require backend expansion if needed.
- [x] MVP API policy: load `GET /admin/users/{user_id}/permissions` only for the selected user detail panel, not for every table row.
- [ ] Track2 check: if Access Scope must later appear in every User List row, request `access_scope_label` or `zone_permissions_summary` in `GET /admin/users`; otherwise frontend should only load permissions for the selected user detail panel.
- [x] User Management sub-pages: 10-1 User List, 10-2 Create Account, 10-3 User Detail, 10-4 Edit Permissions.
- [ ] Generate/review `10-1 User List` with the `Create Account` modal open in Stitch so account creation can be visually validated before implementation.
- [ ] 11 Company Management can be brought back from Post-MVP only for company/site/warehouse/zone/section CRUD or scope master data APIs.

---

### 2.33 02-1 SKU List Status 필터 — 6단계 vs 그룹화 (현재 6단계 유지, 결정 보류)

**현재 구현 (2026-05-11)**: 6단계 stockStatus enum을 그대로 dropdown으로 노출 (`All / Out of stock / Critical / Warning / Watch / Normal / Above standard`). layout_outline §02-1과 metric_definitions §5 정합.

**고민 배경**:

| 측면 | 6단계 그대로 | 그룹화 |
|---|---|---|
| **backend enum 정합** | ✅ 1:1 매핑, frontend 매핑 단계 0 | ❌ frontend에서 csv 매핑 필요 |
| **운영자 인지 부담** | ↑ 7개 옵션 (All 포함) | ↓ 3~5개 |
| **자주 쓰는 케이스** | "위험만 보기" → 3번 개별 필터 또는 csv 직접 입력 | 한 클릭 ("Needs attention") |
| **단독 필터 빈도 예측** | `watch` / `normal` 단독은 거의 안 쓸 가능성 高 | 그룹이라 단독 케이스 자체 사라짐 |
| **Dashboard Stock Watchlist와의 역할 분리** | SKU List가 정밀 진단 영역으로 차별화 가능 | Watchlist와 의도 중복 가능성 ↑ |
| **layout outline §02-1 정합** | ✅ outline 명시 그대로 | ❌ outline 수정 필요 |

**옵션**:

- **(A) 6단계 그대로** (현재) — backend enum 1:1, 정밀 표현
- **(B) 의미 그룹화** — 예시: `All / Needs attention(out_of_stock+critical+warning) / Watch / Normal / Overstock` → 5개
- **(C) 다중 선택 chip** — chip toggle로 자유 조합, "All" 처리 정책 필요

**참고 — Zone Detail 와이어프레임의 3색상 패턴**:

Zone Detail은 이미 `Critical / Warning / Normal` **3색상**으로 section 상태 표시. SKU List도 같은 시각 언어로 그룹화하면 일관성 ↑.

**결정 분기점**:

1. **운영자 실 사용 패턴 확인** (demo 피드백) — `watch` / `normal` 단독 필터 실제로 쓰이는지
2. **Dashboard Watchlist의 역할** — SKU List 필터가 그것과 중복인지, 보완인지
3. **SKU Detail 페이지** — 정밀 상태(6단계) 표시는 SKU Detail에서 충분한지

**현재 정책**: 6단계 그대로 유지. 결정 후 변경 가능.

**결정 시 영향 범위**:

- (B) 채택 시:
  - `frontend/src/components/inventory/SkuListPage.js` STATUS_OPTIONS 매핑 변경 (csv → backend)
  - `frontend/docs/page_layout_outline.md` §02-1 갱신
  - `frontend/src/index.css` `.bg-status-*` 그룹 색상 매핑 (Zone Detail 3색 정합 검토)
- (C) 채택 시:
  - SKU List UI 재설계 (chip group)
  - `frontend/src/components/inventory/SkuListPage.js` 다중 선택 상태 관리

**관련 항목**:
- `metric_definitions.md` §5 — 6단계 임계값 정의
- `backend_inventory_request.md` §3.2 — backend `stock_status` enum 6단계 확정 (ADR-018)
- Zone Detail 와이어프레임 (3색상 시각 언어)

---

### 2.34 super_admin 권한 정의 — IA 정의 (SaaS 시스템 관리자) 유지, 명명 변경 보류 (2026-05-12)

**배경**: Phase 4 진입 시 super_admin 권한 의미에 대한 인식 차이 발견.

| 관점 | 정의 |
|---|---|
| **자연어 해석** | super_admin = "최고 권한, 모든 접근 가능". dev/QA가 한 계정으로 모든 화면 확인 가능. 첫 직감. |
| **현재 IA / `layout_outline §3` 정의** | super_admin = "시스템 관리자 — 회사 / 사용자 / 권한 관리만". 운영 데이터(dashboard / inventory / alerts 등) 영역 아님. SaaS 표준 패턴 정합. |

→ **이름과 정의가 미스매치**. 자연어 해석은 "최고 권한"인데 IA 정의는 사실상 `system_admin` / `platform_admin` 의미.

**결정 (2026-05-12)**: **IA 정의 그대로 유지**. 명명 변경 X. 의미만 팀 내에서 "SaaS 시스템 관리자"로 인지하고 진행.

**결정 이유**:

| 측면 | 평가 |
|---|---|
| 명명 변경 영향 범위 | backend DDL / 모델 / API / IA / wireframe / layout_outline / pending 다수 docs — 큰 작업 |
| 운영 정의의 정합성 | SaaS 표준 패턴. 운영 환경에서 시스템 관리자가 운영 데이터에 접근 X = 보안/감사 측면 안전 |
| 개발 편의 해결책 | mock 계정 (`field` / `ops` / `admin` / `ai`) + URL 쿼리(`?role=`) 이미 활성. dev/QA가 다른 role로 전환해 확인 가능 |
| Demo 흐름 | 10·11 페이지 신설 후 super_admin이 user/scope 생성 → field/ops 계정 발급 → 그 계정으로 운영 영역 시연 |

**현재 demo 한정 예외 (revert 대상)**:

`feature/fe-layout-setup` master 머지본에 `DASHBOARD_ROLES_DEMO`(super_admin이 `/dashboard` 접근 임시 허용)가 들어가 있습니다 — commit `620b3ce`. 이는 backend field_manager 시드 계정이 없던 시점의 임시 조치. 10·11 페이지 신설 + field/ops 계정 발급 흐름 정착되면 revert 예정.

**revert 범위** (10·11 페이지 완성 후):
- `frontend/src/constants/routes.js` — `DASHBOARD_ROLES_DEMO` 제거, `/dashboard.requiresRoles: FIELD_OPS` 복귀
- `frontend/src/constants/menu.js` — `ROLE.SUPER_ADMIN` 항목에서 dashboard 행 제거

**후속 검토 (Post-MVP / 정책 분기점)**:

- (a) 명명 변경 — `super_admin` → `system_admin` 또는 `platform_admin`
- (b) `dev_admin` role 추가 — dev/QA 편의용 모든 권한 (4 → 5 role)
- (c) super_admin에 dashboard 영구 접근 허용 — IA 변경, 운영 정의 약화

**현재 상태 — 결정 분기점 트리거**:
- 명명 ambiguity로 인한 운영자 혼란 발생 시 → (a)
- dev/QA가 4 role mock 계정으로 부족 시 → (b)
- 운영자가 super_admin도 회사 dashboard 봐야 한다는 피드백 시 → (c)

**관련 항목**:
- `layout_outline.md §3` — 4 role 사이드바 정의
- `frontend/src/constants/routes.js` — `DASHBOARD_ROLES_DEMO` 임시 변경
- `frontend/src/constants/menu.js` — super_admin 메뉴 임시 변경
- `frontend/src/store/authStore.js` — mock 계정 정의 (4 role 모두 가능)
