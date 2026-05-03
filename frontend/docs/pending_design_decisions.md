# Pending Design Decisions

## 1. 문서 목적

이 문서는 현재 IA, wireframe, layout, 데이터 명세를 만들면서 아직 확정되지 않은 기준을 모아두는 작업용 체크리스트입니다.

확정된 내용은 관련 기준 문서로 이동하고, 이 문서에서는 앞으로 해결해야 할 항목을 우선적으로 확인할 수 있도록 남은 항목을 먼저 둡니다.

관련 문서:

- `role_based_ia.md`: 권한, 메뉴, 접근 범위
- `page_feature_outline.md`: 페이지 역할, 주요 기능, drill-down 흐름
- `page_layout_outline.md`: 페이지별 1차 레이아웃과 UI 블록
- `metric_definitions.md`: Capacity, Target Qty, 상태 기준, 알림 기준
- `page_data_requirements.md`: 페이지별 데이터 그룹과 Mock/API 기준
- `wireframe_data_specification.md`: v2 페이지 번호 체계 기준 화면별 UI 블록과 drill-down 의미
- `data_specification.md`: v2 페이지 번호 체계 기준 백엔드 전달용 데이터 그룹/API 후보 명세
- `page_data_requirements_checklist.md`: 요구사항 F-ID 반영 위치 추적

## 2. 남은 해결 항목

### 2.1 추가 필요 페이지

기존 V1 wireframe에는 재고 업무 중심 화면만 있으며, 서비스 진입과 계정 관리 화면이 빠져 있습니다. v2 기준에서는 Auth, Account Profile, User Management, Company Management를 페이지 카탈로그에 추가합니다.

> v2 페이지 카탈로그(00–11)와 번호 체계 해석은 `README.md` 및 `wireframe_data_specification.md`를 단일 기준으로 봅니다. 이 문서에서는 카탈로그 자체를 다시 적지 않고, 미확정 항목과 결정 사항만 추적합니다.

문서 카탈로그 등재 / 데이터 명세 반영 (현재 문서 기준):

- [x] 00 Auth (Login / Password Reset Request / First Login Setup) 페이지 카탈로그 등재
- [x] 09 Account Profile 페이지 카탈로그 등재
- [x] 10 User Management (List / Invite / Detail / Permission Assignment) 페이지 카탈로그 등재
- [x] 11 Company Management (List / Scope Management / Operator Assignment) 페이지 카탈로그 등재
- [x] 카탈로그가 `page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md`, `role_based_ia.md`, `README.md` 모두에 동일 골격으로 반영됨

실제 와이어프레임 (Stitch / Figma) 생성:

- [ ] 00-1 Login 와이어프레임
- [ ] 00-2 Password Reset Request Modal 와이어프레임
- [ ] 09 Account Profile 와이어프레임 (좌측 하단 사용자 영역 진입)
- [ ] 10-1 User List, 10-2 Invite User, 10-3 User Detail, 10-4 Permission Assignment 와이어프레임
- [ ] 11-1 Company List, 11-2 Scope Management, 11-3 Operator Assignment 와이어프레임

확정된 결정 (재확인용):

- [x] 공개 회원가입 없음. Super Admin 또는 재고 운영 관리자가 초대/생성
- [x] 로그인 ID는 이메일 기준
- [x] 로그인 화면은 기존 `src-v1` 구조를 재사용하되 로고/서비스명은 `AURA`
- [x] MVP 최초 로그인: 운영자가 임시 비밀번호 전달 → 09 Account Profile에서 변경
- [x] MVP 비밀번호 찾기: 관리자에게 재설정 요청 팝업
- [x] MVP에서 초대 수락 후 별도 비밀번호 설정 페이지(`00-3 First Login Setup`)는 사용하지 않음 (Post-MVP)
- [x] Post-MVP: 이메일 기반 비밀번호 재설정 링크
- [x] 내 정보 / Account Profile 항목: 이름, 이메일, 역할, 접근 Scope, 비밀번호 변경, (Post-MVP) language/theme
- [x] 계정 초대/권한 부여: Super Admin + 재고 운영 관리자
- [x] 재고 운영 관리자: 본인 Scope 이하만 권한 부여 가능
- [x] Super Admin: 현장/운영 관리자 모두 권한 부여 가능
- [x] Super Admin의 운영 화면 직접 사용은 후순위, `View as Operator` 형태 검토

미결정 항목:

- [ ] Account Profile을 모든 역할이 동일하게 쓸지, 역할별로 일부 정보 표시 차이를 둘지
- [ ] Dashboard 01-1 Field Manager / 01-2 Ops Manager를 별도 화면으로 분기할지, 같은 화면 + Scope만 차이로 처리할지 (현재 카탈로그상 분기되어 있음, 실 와이어프레임 시 결정)
- [ ] 슈퍼 어드민의 `View as Operator` 도입 시점과 진입점 (Post-MVP 후보)

### 2.2 Heading / 현재 위치 표시 방식

일부 화면에는 상단 Heading 또는 breadcrumb가 현재 위치를 반복해서 표시합니다. 좌측 navbar에서 이미 현재 메뉴가 색상으로 표시되므로, 중복 표기가 될 수 있습니다.

- [x] 노란색 상단 영역의 Heading은 제거
- [ ] 좌측 navbar의 active 상태만으로 현재 위치를 충분히 알 수 있는지 확인
- [x] breadcrumb는 데이터 Scope 표시와 선택용으로만 사용
  - 예: `DHL > Singapore > Warehouse 1 > Zone A`
- [x] 화면 제목은 노란색 상단 영역 아래 본문 첫 영역에서 굵은 검은색 텍스트로 표시
- [ ] 화면 제목과 메뉴 active 표시가 중복되는 페이지 정리

권장 방향:

- 메뉴 위치는 좌측 navbar active 상태로 표시합니다.
- 상단 노란색 영역에는 서비스/페이지 Heading을 반복하지 않고, `DHL > Singapore > Warehouse 1 > Zone A` 같은 Scope 선택 정보와 우측 유틸리티만 둡니다.
- 본문에는 `Zone Status Overview`, `SKU List`, `Alert List`처럼 해당 화면의 업무 목적을 나타내는 굵은 검은색 페이지명을 둡니다.
- 화면 제목은 메뉴명을 그대로 반복하기보다 사용자가 현재 수행하는 작업을 구체적으로 설명합니다.

### 2.3 메뉴 표기명 재정리

현재 메뉴명은 wireframe 생성 과정에서 `Inventory`, `Zone`, `Expiry Tracking`, `Validity`, `Operational Stats` 등이 섞여 있습니다.

- [x] 최종 메뉴명 목록 확정 — `Dashboard / Inventory(SKU List, Zone Detail) / Validity Tracking / Operational Stats / Alerts(Alert List, Alert Settings) / AI Monitoring Console / Account Profile / User Management / Company Management` (bk_agent_working.md §4)
- [x] 좌측 메뉴명과 상단 화면 제목의 관계 확정 — 메뉴명은 사이드바 active로, 본문 첫 영역에 굵은 페이지 제목 표시
- [x] `Inventory > SKU List`, `Inventory > Zone Detail` 구조로 확정
- [x] `Expiry Tracking` 대신 `Validity Tracking`으로 최종 명칭 확정
- [ ] `Operational Stats`의 한국어/영어 표기 확정 (현재 영어 유지 후보)
- [x] 메뉴명은 `Alerts`로 통일하고, 하위 화면은 `Alert List`, `Alert Settings`로 구분
- [x] V1의 `AI / System Performance` + `System Logs` + `Hardware Telemetry` + `Motion / Detection Monitoring` + `Failure Review`는 v2의 단일 페이지 `AI Monitoring Console`(5 패널 통합)로 합침

권장 방향:

- 좌측 메뉴는 업무 단위 중심으로 유지합니다.
- 화면 제목은 사용자가 현재 수행하는 작업을 더 구체적으로 나타냅니다.
- `baseline`이라는 단어는 화면에 노출하지 않고, 화면에서는 `Target Qty`, `Capacity`, `Below target`, `Refill needed`를 사용합니다.
- 재고 하위 메뉴는 `SKU List`와 `Zone Detail`로 표기합니다.
- 유통기한/FEFO 메뉴는 `Validity Tracking`으로 표기합니다.
- 알림 메뉴는 `Alerts`로 표기합니다.

### 2.4 SKU Detail의 유통기한 데이터 구조

SKU 상세 페이지에서 유통기한은 단일 값으로 볼 수 없습니다. 같은 SKU라도 입고 배치, lot, section에 따라 유통기한이 다를 수 있습니다.

현재 도입 기준:

- SKU ID는 상품 식별자입니다. 같은 상품명/규격이면 생산일이나 입고일이 달라도 같은 SKU ID를 가집니다.
- Lot 번호 또는 Batch ID는 동일 생산/입고 묶음을 구분하는 단위입니다.
- 유통기한은 SKU 단독 속성이 아니라 특정 Lot/Batch에 귀속되는 속성입니다.
- 따라서 `[SKU ID] + [Lot/Batch ID]`가 결정되면 해당 묶음의 유통기한이 하나로 확정됩니다.
- 같은 SKU라도 여러 Lot/Batch가 존재하면 서로 다른 유통기한을 가질 수 있습니다.
- FEFO는 SKU ID로 출고 대상 상품을 찾은 뒤, 해당 SKU의 Lot/Batch 목록을 유통기한이 빠른 순서로 정렬하여 가장 먼저 만료되는 묶음부터 출고하는 방식입니다.

현재 반영 방향:

- [x] SKU Detail에서 단일 `expiryDate`를 확정값처럼 표시하지 않음
- [x] SKU별 유통기한은 Lot/Batch 단위 목록 또는 Validity Tracking drill-down에서 확인하는 방향으로 정의
- [x] SKU Detail에는 `nearest expiry`, `D-30 이내 수량`, `D-7 이내 수량`, `lot별 유통기한 목록` 중 요약값을 표시할 수 있음
- [x] Validity Tracking은 SKU 단일 row가 아니라 SKU + Lot/Batch 기준의 유통기한 위험 목록으로 해석

남은 확인:

- [ ] Lot 번호를 입고 시점에 직접 생성할지, 외부 시스템/바코드에서 받을지 결정
- [ ] Lot/Batch 단위 수량을 Section과 어떻게 연결할지 결정
- [ ] OCR 또는 분석 서버가 SKU ID, Lot 번호, 유통기한 텍스트를 직접 내려줄 수 있는지 확인
- [ ] FEFO 위반 이벤트의 저장 필드 확정
  - expectedLotId
  - pickedLotId
  - expectedExpiryDate
  - pickedExpiryDate
  - violationAt

권장 방향:

- SKU Detail에는 “nearest expiry” 또는 “validity summary”를 표시합니다.
- 상세 유통기한 목록은 Validity Tracking으로 drill-down합니다.
- 백엔드 데이터는 SKU 단일 필드가 아니라 `expiryLots[]`, `validityItems[]`, `batchItems[]` 형태를 고려합니다.

### 2.5 SKU List 페이지네이션 기준

SKU List 하단 pagination의 기준이 명확하지 않습니다.

- [x] 한 페이지당 기본 row 수는 10개로 시작
- [x] `Showing {start} to {end} of {totalCount} results` 표시 방식 (page_layout_outline.md §1)
- [x] backend API 요청 파라미터 후보 정의 (`page`, `pageSize`, `totalCount`, `sortKey`, `searchQuery`, `statusFilter`) — data_specification.md §6
- [ ] 사용자가 page size를 20/50으로 변경할 수 있는지 결정 (현재 10 고정 가정)
- [ ] 정렬 기본값 / 정렬 옵션 (SKU ID 순, 상태값 순, 수량 순, 최신 업데이트 순 후보)

권장 방향:

- 기본 page size는 10개로 시작합니다.
- 전체 개수는 backend에서 `totalCount`로 내려줍니다.
- 프론트는 `Showing {start} to {end} of {totalCount} results` 형태로 표시합니다.
- 정렬은 SKU ID 순, 상태값 순, 수량 기준, 최신 업데이트 순을 우선 후보로 둡니다.

### 2.6 List 필터링 / 정렬 / 검색 기준

List 페이지의 필터링 기준과 검색 동작을 더 명확히 해야 합니다.

- [ ] SKU List 필터 기준 확정
  - status
  - zone
  - section
  - category
  - capacity 상태
- [ ] Validity List 필터 기준 확정
  - D-7
  - D-30
  - expired
  - zone
  - SKU
- [ ] Alert List 필터 기준 확정
  - type
  - status
  - priority
  - location
  - createdAt
- [ ] 정렬 기준 확정
  - SKU ID
  - product name
  - qty
  - status
  - createdAt
  - priority
- [ ] 검색 자동완성 범위 확정
  - SKU ID
  - product name
  - display name
  - location
- [ ] Elastic Search 도입 범위 확인
- [ ] Elastic Search가 MVP에 들어가는지, 추후 고도화인지 결정

권장 방향:

- MVP에서는 일반 API 검색과 필터를 먼저 정의합니다.
- Elastic Search는 검색 품질 고도화 항목으로 분리하되, 백엔드가 미리 인덱싱 가능성을 고려할 수 있도록 검색 대상 필드는 명시합니다.

### 2.7 선택박스 / Bulk Action 용도

Inventory List의 선택박스는 `Request Refill` 버튼 활성화 용도로 이해됩니다. Validity List의 선택박스는 아직 용도가 불명확합니다.

- [ ] Inventory SKU List 선택박스 동작 확정
  - 선택한 SKU가 있을 때만 `Request Refill` 활성화
  - 다중 SKU 발주 요청 가능 여부
- [ ] Validity List 선택박스 용도 확정
  - 일괄 확인 처리
  - 일괄 폐기/출고 요청
  - FEFO 대상 선택
  - 단순 선택 제거
- [ ] Alert List 선택박스 용도 확정
  - 일괄 상태 변경
  - 일괄 담당자 지정
  - 일괄 완료 처리
- [ ] 각 리스트의 선택박스가 없다면 제거할 화면 확정

권장 방향:

- 선택박스는 반드시 bulk action과 연결된 경우에만 유지합니다.
- 단순 상세보기 목적이면 row click 또는 detail button을 사용합니다.

### 2.8 Status 값 통일

현재 페이지별 status 표현이 섞여 있습니다. 특히 SKU, Zone, Section, Alert에서 상태값이 서로 다른 표현으로 나타납니다.

- [ ] SKU 재고 상태값 확정
  - `normal`
  - `watch`
  - `warning`
  - `critical`
  - `out_of_stock`
- [ ] 화면 표시 문구 확정
  - Normal
  - Below target
  - Needs review
  - Refill needed
  - Urgent refill
- [ ] Zone/Section 상태값이 SKU 상태값을 어떻게 집계하는지 정의
- [ ] Alert status와 stock status를 분리해서 정의
  - Alert status: `pending`, `in_process`, `completed`, `cancelled`
  - Stock status: `normal`, `watch`, `warning`, `critical`, `out_of_stock`
- [ ] 색상 기준 통일
- [ ] 필터에서 사용하는 값과 화면 표시 문구 매핑 표 작성

권장 방향:

- 상태값의 기준은 `metric_definitions.md`에서 관리합니다.
- 페이지별 문서에는 해당 상태값을 어디에 보여주는지만 적습니다.

### 2.9 Capacity / Target Qty 표시 기준

메인 Dashboard의 Capacity 카드에서 적정 재고량 또는 목표 재고량을 어떻게 보여줄지 추가 정리가 필요합니다.

- [ ] `Capacity`의 최종 의미를 화면 기준으로 다시 점검
- [ ] `Target Qty`와 `Capacity`의 관계를 사용자에게 어떻게 설명할지 결정
- [ ] `baseline` 단어가 wireframe, layout 문서, 데이터 명세에 남아 있는지 재점검
- [ ] 화면에서는 `baseline` 대신 아래 표현 사용
  - Target Qty
  - Below target
  - Capacity
  - Refill needed
  - Urgent refill
- [ ] Dashboard Capacity 카드 표시값 확정
  - `76% vs target`
  - `8 SKUs below target`
  - `124 units short`
- [ ] Capacity가 낮을 때 Alert 또는 Stock Watchlist에 어떻게 노출되는지 정의
- [ ] `critical` 상태와 `Refill needed` 조치 문구의 관계를 실제 화면에 반영

권장 방향:

- `Capacity`는 “Target Qty 대비 현재 재고 상태”로 유지합니다.
- `Critical`은 내부 상태값/필터값입니다.
- `Refill needed`는 사용자에게 보여주는 조치 문구입니다.

### 2.10 OCR / 분석 서버 판독 결과

현재 업체 측에서 공유된 분석 서버 응답은 이미지 업로드 후 현재 분석 단계와 다음 이동 지시값을 반환하는 형태입니다.

```json
{
  "scan_id": 101,
  "mode": "overview",
  "next_action": "MOVE_LEFT",
  "next_action_mm": 80,
  "reason": "retry_target_is_on_left_side",
  "target_slot_id": 2,
  "read_success_count": 7,
  "read_fail_count": 1
}
```

남은 확인:

- 슬롯별 `sku_id`를 받을 수 있는지
- OCR로 읽은 유통기한 텍스트를 받을 수 있는지
- 판독된 수량을 받을 수 있는지
- 각 slot과 실제 Section의 매핑 기준
- crop image, confidence, requiresReview 제공 여부
- `target_slot_id`가 프론트의 Section/시각화 단위와 어떻게 연결되는지

추후 가능한 확장 응답 예:

```json
{
  "scan_id": 101,
  "slot_results": [
    {
      "slot_id": 1,
      "sku_id": "SKU-001",
      "expiry_text": "2026-08-31",
      "qty": 12,
      "read_status": "success",
      "fail_reason": null
    }
  ]
}
```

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
- [ ] Section Detail의 “Quantity visualization only” 표현 방식 확정

### 2.13 재고 이벤트와 Alert 승격 기준

재고 이벤트는 조회용 이력이고, 사용자의 확인이나 조치가 필요한 이벤트만 Alert로 승격합니다.

현재 방향:

- picking / placing / count change는 Section Detail의 이벤트 이력으로 표시
- abnormal access / abnormal motion은 Alerts에 표시
- stock shortage / validity risk / device issue는 Alerts에 표시

남은 확인:

- [ ] picking/placing 같은 일반 이벤트가 Alert로 승격되는 예외 조건
- [ ] 재고 이벤트의 정확도와 신뢰도 표시 여부
- [ ] Inventory Detail 또는 Section Detail에서 이벤트 타임라인을 어디까지 보여줄지

### 2.14 Alert 상세 정책

현재 Alert List는 type, description, location, status, priority, createdAt 중심으로 구성되어 있습니다.

- [ ] 현장 재고 관리자와 재고 운영 관리자의 Alert 처리 권한을 동일하게 둘지
- [ ] `pending`, `in_process`, `completed`, `cancelled` 상태 전환 규칙
- [ ] `cancelled` 사용 기준
- [ ] Alert 상세에서 snapshot을 필수로 보여줄지
- [ ] 처리 메모, 담당자, 처리 시간 필드가 필요한지

### 2.15 Refill / Request MVP 범위

현재 발주 API 연동은 MVP에 포함하지 않고, 버튼과 placeholder 흐름만 둡니다.

- [ ] `Request Refill`, `Generate Restock Ticket` 버튼 클릭 시 MVP에서 저장할 데이터가 있는지
- [ ] 운영 관리자의 Field Requests를 1차 구현에서 실제 데이터로 둘지, 화면 placeholder로 둘지
- [ ] 추후 발주 API 연동 시 필요한 요청 필드
- [ ] 선택박스 기반 다중 요청과 단일 SKU 요청을 모두 지원할지

### 2.16 v2 문서 동기화 잔여 점검

v2 기준 문서들이 서로 같은 골격을 보고 있는지 확인하기 위한 문서 동기화 항목입니다.

- [x] 화면 표시 용어에서 `baseline` 검수 — 화면 노출 위치는 모두 `Target Qty`, `Below target`, `Capacity`, `Refill needed`로 정리. 내부 계산은 `baselineQty` 유지 (`metric_definitions.md`)
- [x] 구버전 메뉴명 정리 — `Motion Analysis`, `AI / System Performance`, `System Logs`, `Hardware Telemetry`, `Motion / Detection Monitoring`, `Failure Review`는 v2에서 모두 `08 AI Monitoring Console`(5 패널)로 흡수. 운영자 행동 이벤트는 Alerts / Section Detail로 분리
- [x] 요구사항 체크리스트의 구버전 명칭 매핑 검토 — `page_data_requirements_checklist.md` §6에 `Comprehensive Stats → Operational Stats`, `KPI Stats → Operational Stats / AI Monitoring Console`, `Area Detail → Zone Detail` 매핑 정리됨
- [x] `wireframe_data_specification.md`의 "확정 필요 항목"은 이번 v2 리팩터에서 §18 화면 표시 가이드로 압축, 미확정 항목은 본 pending 문서로 이동
- [x] `implementation_status.md`를 v2 페이지 번호 기준(00–11)으로 갱신
- [x] `role_based_ia.md`의 메뉴 트리 / IA를 v2 카탈로그(00–11)와 동기화 (Account Profile 추가, AI Monitoring Console 단일 페이지)
- [ ] `page_data_requirements.md`와 `wireframe_data_specification.md`의 필드명 정렬 — 1차 정렬 완료. 백엔드 합의 후 최종 고정 필요
- [ ] wireframe overview 산출물 (`AURA_wireframe_flow.pdf`, `aura_wireframe_overview_updated.docx`) v2 기준 재생성 필요 여부 결정
- [ ] `pending_design_decisions.md` §2.x 자체에서 추가로 [x]된 항목을 §3 반영 표에 다시 한 번 정리

### 2.17 문서 상호보완성 점검 결과 (2026-05-03 audit)

5개 v2 root 문서(`page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md`)와 보조 문서(`role_based_ia.md`, `metric_definitions.md`, `README.md`, `pending_design_decisions.md`, `page_data_requirements_checklist.md`, `implementation_status.md`)를 상호 점검한 결과입니다.

해결된 불일치:

- [x] `role_based_ia.md`가 V1식 메뉴 트리(`AI / System Performance` + `System Logs` 분리, Account Profile 부재)를 유지하던 문제 → v2 카탈로그(00–11) 기준 메뉴 트리로 갱신, 4 role 모두 Account Profile을 좌측 하단 진입점으로 명시
- [x] `implementation_status.md`의 페이지 목록이 V1식 명칭(`AI / System Performance`, `System Logs`, `Account / Permission`)이던 문제 → v2 페이지 번호(00–11) 기준으로 12개 행 재구성
- [x] `pending_design_decisions.md` §2.1에 v2 페이지 번호 체계 코드 블록이 README와 중복 게재되던 문제 → README / wireframe_data_specification 단일 기준으로 references만 유지
- [x] §3 반영 표에 누락되어 있던 `page_feature_outline.md`, `data_specification.md` 위치를 모든 행에 추가, Auth/Account/User Mgmt/Company Mgmt 등 신규 카탈로그 등재 행 추가

문서 역할 재확인 (README §문서 역할 표 기준):

- [x] `role_based_ia.md` ↔ canonical 권한/메뉴 트리 (다른 문서는 이 문서를 참조해야 하며 자체 정의 금지)
- [x] `metric_definitions.md` ↔ canonical Capacity / Target Qty / 상태 / 알림 기준 (다른 문서는 reference만)
- [x] `page_feature_outline.md` ↔ 페이지 역할 / 기능 / drill-down (UI 블록 / 데이터 필드 깊이 X)
- [x] `page_layout_outline.md` ↔ 화면 영역 / UI 블록 (F-ID 추적 X, API 필드 표 X)
- [x] `page_data_requirements.md` ↔ 내부 설계용 데이터 그룹 / 필드 카탈로그 (UI 설명 X)
- [x] `wireframe_data_specification.md` ↔ Stitch/Figma 작업 기준 화면 목적 + UI 블록 + 화면 이동 파라미터 (백엔드 명세 X)
- [x] `data_specification.md` ↔ 백엔드 전달용 API 후보 + JSON 예시 (UI 설명 X)
- [x] `page_data_requirements_checklist.md` ↔ 요구사항명세서 F-ID 흡수 위치 추적 (새 화면 설계 X)
- [x] `implementation_status.md` ↔ 코드 구현 진척도 (설계 반영 여부와 별도)
- [x] `pending_design_decisions.md` ↔ 미확정 항목 추적 (catalog 자체 게재 X, 결정만)

남은 점검 / 후속 작업:

- [ ] `metric_definitions.md` §3 "화면 표시 용어 추천" 표에 6가지 후보가 나열되어 있음. 실제 화면에 사용할 단일 표현은 `Below target` 권장으로 굳어졌으므로, 후보 표를 정리하고 `Below target` 단일 권장으로 단순화할지 결정
- [ ] v2 페이지 카탈로그가 `README.md`, `wireframe_data_specification.md`, `pending_design_decisions.md`에 부분적으로 동시에 정의되어 있음. canonical을 README로 두고 다른 문서는 reference만으로 단순화할지 결정
- [ ] `metric_definitions.md`의 상태값(`normal/watch/warning/critical/out_of_stock`)과 `data_specification.md`의 상태값(`normal/below_target/low_stock/empty`)이 미세하게 다름. 어느 쪽을 단일 기준으로 둘지 결정 (현재는 metric_definitions가 canonical이므로 data_specification 정렬 필요)
- [ ] `page_data_requirements.md` §1 공통 데이터의 상태값과 `data_specification.md` §2 공통 상태값이 완전히 동일한지 정렬 점검
- [ ] Stock status (`normal / below_target / low_stock / empty`)는 화면 노출용이고 `metric_definitions.md` Stock status (`normal / watch / warning / critical / out_of_stock`)는 내부 판정값. 어느 쪽이 실제 표시되는지 / 어느 쪽이 내부값인지 매핑 표 단일화 필요

## 3. 현재 반영 완료된 항목

| 항목 | 반영된 기준 | 반영 위치 |
|---|---|---|
| 사용자별 접근 구조 (4-role) | 현장 재고 관리자, 재고 운영 관리자, AI/시스템 모니터링 담당자, 슈퍼 어드민으로 분리 | `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md`, `wireframe_data_specification.md` |
| v2 페이지 카탈로그 (00–11) | `00_auth`부터 `11_company_management`까지 전체 권한 화면 목록 반영 | `README.md`, `role_based_ia.md`, `page_feature_outline.md`, `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md`, `data_specification.md`, `implementation_status.md` |
| 00 Auth 페이지 카탈로그 등재 | Login / Password Reset Request / First Login Setup 정의, 관리자 재설정 요청 흐름 | `page_feature_outline.md` §4, `page_layout_outline.md` §4, `wireframe_data_specification.md` §5, `data_specification.md` §4 |
| 01 Dashboard | Today / 1W / 1M / Custom 기간, 어제 마감 / 직전 동일 기간 비교, Inbound / Outbound / Validity / Capacity / Stock Watchlist 카드 반영 | `page_feature_outline.md` §5, `page_layout_outline.md` §5, `wireframe_data_specification.md` §6, `metric_definitions.md` |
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
| Capacity 개념 | 물리적 최대 적재량이 아니라 Target Qty 대비 현재 재고 상태로 정의. UI에는 `Target Qty / Below target / Capacity / Refill needed` 사용, 내부에는 `baselineQty` | `metric_definitions.md` §1–7 |
| SKU + Lot/Batch + expiryDate 데이터 모델 | SKU 단일 만료일 표시 금지, Lot/Batch 단위 row, FEFO 정렬 기준, SKU Detail Validity Summary 요약 표시 | `page_feature_outline.md` §8, `page_data_requirements.md` §6, `data_specification.md` §8 |
| 메뉴 표기명 / 명칭 통일 | `Inventory > SKU List`, `Inventory > Zone Detail`, `Validity Tracking`(not Expiry), `Alerts > Alert List / Alert Settings`, `AI Monitoring Console` 단일 | `role_based_ia.md`, 모든 v2 root docs |
| 인증 / 비밀번호 재설정 MVP 흐름 | 공개 회원가입 없음, 이메일 ID, 관리자 재설정 요청 (이메일 링크는 Post-MVP), 임시 비밀번호 → 09 Account Profile 변경 | `page_feature_outline.md` §4, `page_layout_outline.md` §4, `bk_agent_working.md` §5 |
| 권한 부여 규칙 (Super Admin / Ops / Field) | Super Admin 전체, Ops 본인 Scope 이하, Field 권한 없음. 현장 재고 관리자는 창고 2개 이상 배정 금지 | `role_based_ia.md` §2.권한부여규칙, `page_feature_outline.md` §14 |
| List 페이지 공통 패턴 | 기본 pageSize 10, `Showing 1 to 10 of {totalCount} results` 표기, 본문 첫 영역에 굵은 페이지 제목 | `page_layout_outline.md` §1, `data_specification.md` |
| 화면 ↔ 데이터 분리 (재고 / AI 모니터링) | 운영 화면 데이터(skuId, currentQty, targetQty 등)와 장비 원시 상태 데이터(cameraId, fps, plotter 좌표 등)를 별도 영역으로 정리 | `metric_definitions.md` §8, `page_data_requirements.md` §15, `wireframe_data_specification.md` §18 |
| V1 / v2 문서 분리 | V1 폴더 5개 보존본(11장 와이어프레임 기준)과 v2 root 문서를 명확히 분리, 모든 V1 파일은 `*_v1.md`로 통일 | `bk_agent_working.md` §13, `frontend/docs/V1/` |
