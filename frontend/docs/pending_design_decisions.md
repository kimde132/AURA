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
- `wireframe_data_specification.md`: wireframe 기준 화면별 데이터 의미
- `data_specification.md`: 현재 wireframe 기준 백엔드 전달용 데이터 명세
- `page_data_requirements_checklist.md`: 요구사항 F-ID 반영 위치 추적

## 2. 남은 해결 항목

### 2.1 추가 필요 페이지

현재 wireframe에는 재고 업무 중심 화면만 있으며, 서비스 진입과 계정 관리 화면이 빠져 있습니다.

- [ ] 로그인 페이지 설계
- [ ] 비밀번호 찾기 또는 계정 복구가 필요한지 확인
- [ ] 계정 초대 페이지 설계
- [ ] 사용자 권한 부여 페이지 설계
- [ ] 좌측 하단 사용자 영역 클릭 시 이동할 개인정보 설정 페이지 설계
- [ ] 개인정보 설정 페이지에 들어갈 항목 정의
  - 이름
  - 이메일
  - 역할
  - 접근 Scope
  - 언어/테마 설정
  - 비밀번호 변경 여부

결정 필요:

- 계정 초대/권한 부여를 Super Admin 전용으로 둘지
- 재고 운영 관리자가 일부 사용자 초대 권한을 가질 수 있는지
- 개인정보 설정 페이지를 공통 페이지로 둘지, 역할별로 일부 정보만 다르게 보여줄지

### 2.2 Heading / 현재 위치 표시 방식

일부 화면에는 상단 Heading 또는 breadcrumb가 현재 위치를 반복해서 표시합니다. 좌측 navbar에서 이미 현재 메뉴가 색상으로 표시되므로, 중복 표기가 될 수 있습니다.

- [ ] 각 페이지에서 상단 Heading을 유지할지 제거할지 결정
- [ ] 좌측 navbar의 active 상태만으로 현재 위치를 충분히 알 수 있는지 확인
- [ ] breadcrumb는 데이터 Scope 표시용으로만 사용할지 결정
  - 예: `DHL > Singapore > Warehouse 1 > Zone A`
- [ ] 화면 제목과 메뉴 active 표시가 중복되는 페이지 정리

권장 방향:

- 메뉴 위치는 좌측 navbar active 상태로 표시합니다.
- 상단 breadcrumb는 “현재 데이터 접근 범위”를 보여주는 용도로 유지합니다.
- 화면 제목은 필요한 페이지에서만 사용하고, 메뉴명과 완전히 중복되는 제목은 축소하거나 제거합니다.

### 2.3 메뉴 표기명 재정리

현재 메뉴명은 wireframe 생성 과정에서 `Inventory`, `Zone`, `Expiry Tracking`, `Validity`, `Operational Stats` 등이 섞여 있습니다.

- [ ] 최종 메뉴명 목록 확정
- [ ] 좌측 메뉴명과 상단 화면 제목의 관계 확정
- [ ] `Inventory > SKU`, `Inventory > Zone` 구조 유지 여부 확정
- [ ] `Expiry Tracking`과 `Validity Tracking` 중 최종 명칭 확정
- [ ] `Operational Stats`의 한국어/영어 표기 확정
- [ ] `Alerts`, `Alert List`, `Alert Settings` 표기 통일

권장 방향:

- 좌측 메뉴는 업무 단위 중심으로 유지합니다.
- 화면 제목은 사용자가 현재 수행하는 작업을 더 구체적으로 나타냅니다.
- `baseline`이라는 단어는 화면에 노출하지 않고, 화면에서는 `Target Qty`, `Capacity`, `Below target`, `Refill needed`를 사용합니다.

### 2.4 SKU Detail의 유통기한 데이터 구조

SKU 상세 페이지에서 유통기한은 단일 값으로 볼 수 없습니다. 같은 SKU라도 입고 배치, lot, section에 따라 유통기한이 다를 수 있습니다.

- [ ] SKU Detail에서 단일 `expiryDate` 표시 제거 또는 의미 변경
- [ ] SKU별 유통기한을 lot/batch 단위 목록으로 표시할지 결정
- [ ] SKU Detail에서 보여줄 유통기한 요약 기준 확정
  - 가장 임박한 유통기한
  - D-30 이내 수량
  - D-7 이내 수량
  - lot별 유통기한 목록
- [ ] Validity Tracking 페이지와 SKU Detail의 유통기한 데이터 관계 정의

권장 방향:

- SKU Detail에는 “nearest expiry” 또는 “validity summary”를 표시합니다.
- 상세 유통기한 목록은 Validity Tracking으로 drill-down합니다.
- 백엔드 데이터는 SKU 단일 필드가 아니라 `expiryLots[]` 또는 `validityItems[]` 형태를 고려합니다.

### 2.5 SKU List 페이지네이션 기준

SKU List 하단 pagination의 기준이 명확하지 않습니다.

- [ ] 한 페이지당 기본 row 수 확정
  - 예: 10개, 20개, 50개
- [ ] 사용자가 page size를 변경할 수 있는지 결정
- [ ] 현재 페이지, 전체 페이지 수, 전체 SKU 수 표시 방식 확정
- [ ] `Showing 1 to 10 of 128 results`의 기준 데이터 확정
- [ ] backend API 요청 파라미터 확정
  - `page`
  - `pageSize`
  - `totalCount`
  - `sort`
  - `filters`

권장 방향:

- 기본 page size는 10개로 시작합니다.
- 전체 개수는 backend에서 `totalCount`로 내려줍니다.
- 프론트는 `Showing {start} to {end} of {totalCount} results` 형태로 표시합니다.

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

현재 wireframe은 Zone 안의 Section을 최소 단위로 두고 2D Layout을 보여줍니다. 실제 좌표 데이터가 API로 제공될지, 프론트 Mock/config로 관리할지 결정해야 합니다.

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

### 2.16 v1.1 문서 동기화 잔여 점검

v1.1 중간 체크포인트 전, 현재 문서들이 서로 같은 기준을 보고 있는지 확인하기 위한 문서 동기화 항목입니다.

- [ ] 화면 표시 용어에서 `baseline`이 남아 있는지 최종 점검
  - 내부 계산 필드로 `baselineQty`를 쓰는 것은 허용
  - 화면/와이어프레임/백엔드 전달 설명에서는 `Target Qty`, `Below target`, `Capacity`, `Refill needed` 중심으로 정리
- [ ] 구버전 메뉴명 정리
  - `Motion Analysis`는 독립 메뉴가 아니라 행동 이벤트 / 이상 행동 감지로 정리
  - 운영자 화면에서는 Alerts / Operational Stats로 흡수
  - AI 담당자 화면에서는 AI Monitoring Console의 탐지 품질 확인 항목으로 분리
- [ ] 요구사항 체크리스트의 구버전 명칭 매핑 검토
  - `Comprehensive Stats`, `KPI Stats`, `AI Performance`, `Area Detail` 같은 기존 명칭이 현재 문서명과 어떻게 매핑되는지 유지 점검
  - 현재 기준: Operational Stats, AI Monitoring Console, Zone Detail
- [ ] `page_data_requirements.md`와 `wireframe_data_specification.md`의 필드명 정렬
  - 화면 표시용: `targetQty`
  - 내부 계산용: `baselineQty`
  - API/Mock 필드명은 백엔드 합의 후 최종 고정
- [ ] `wireframe_data_specification.md`의 확정 필요 항목 정리
  - 이미 `metric_definitions.md`, `page_layout_outline.md`, `page_data_requirements.md`로 이동한 기준은 중복 설명을 줄이기
  - 아직 결정되지 않은 항목은 이 pending 문서로 이동
- [ ] wireframe overview 문서 산출물 최신화 여부 결정
  - `.docx` / `.pdf`는 현재 화면 공유용 산출물
  - 문서 기준이 더 수정되면 v1.1 공유 전에 재생성 필요 여부 확인
- [ ] `implementation_status.md` 갱신 기준 분리
  - 현재는 구현 상태 초안 문서
  - 실제 프론트/백엔드 구현이 시작되면 docs 설계 반영 여부와 별도로 갱신

## 3. 현재 반영 완료된 항목

| 항목 | 반영된 기준 | 반영 위치 |
|---|---|---|
| 사용자별 접근 구조 | 현장 재고 관리자, 재고 운영 관리자, AI/시스템 모니터링 담당자를 분리 | `role_based_ia.md`, `page_layout_outline.md`, `wireframe_data_specification.md` |
| wireframe 화면 01-11 | `screens_wireframe` 기준으로 주요 화면 흐름 반영 | `page_layout_outline.md`, `wireframe_data_specification.md`, `data_specification.md` |
| Dashboard | Today 기준, 어제/이전 기간 대비 비교, Inbound/Outbound/Validity/Capacity/Stock Watchlist 반영 | `page_layout_outline.md`, `wireframe_data_specification.md`, `metric_definitions.md` |
| Inventory SKU List / SKU Detail | SKU 리스트, row 클릭 후 SKU 상세 페이지 이동, trend chart, 최근 이벤트 반영 | `page_layout_outline.md`, `wireframe_data_specification.md`, `page_data_requirements.md` |
| Zone 접근 구조 | All Zones overview, selected Zone detail, selected Section detail로 분리 | `page_layout_outline.md`, `wireframe_data_specification.md` |
| Section 최소 단위 | Shelf/Bin 표현 제거, Section을 최소 단위로 반영 | `page_layout_outline.md`, `page_data_requirements.md`, `wireframe_data_specification.md` |
| Section Detail 표시 기준 | 내부 위치 좌표가 아닌 수량 시각화 화면으로 정리 | `page_layout_outline.md`, `wireframe_data_specification.md` |
| Alerts | Alert type/status/priority, Alert List, Alert Settings 화면 반영 | `page_layout_outline.md`, `wireframe_data_specification.md`, `page_data_requirements.md` |
| Operational Stats | 재고 운영 관리자 전용 요청/후보/통계 화면으로 반영 | `page_layout_outline.md`, `wireframe_data_specification.md` |
| AI Monitoring Console | 재고 화면과 분리된 별도 모니터링 콘솔로 반영 | `page_layout_outline.md`, `wireframe_data_specification.md`, `page_data_requirements.md` |
| Capacity 개념 | 물리적 최대 적재량이 아니라 Target Qty 대비 현재 재고 상태로 정의 | `metric_definitions.md` |
