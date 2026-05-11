# AURA 와이어프레임 기반 화면/데이터 설명서 (V1 / 11장 와이어프레임 기준)

> 이 문서는 `frontend/docs/screens_wireframe`의 11장 와이어프레임 이미지를 기준으로 작성된 V1 보존본입니다. v2 페이지 카탈로그(00 Auth, 09 Account Profile, 10 User Management, 11 Company Management 포함)와 4-role IA에 맞춘 화면/데이터 설명은 `frontend/docs/wireframe_data_specification.md`에서 관리합니다.

## 1. 문서 목적

이 문서는 `frontend/docs/screens_wireframe`에 있는 현재 와이어프레임 이미지를 기준으로, 각 화면이 어떤 목적을 가지고 있고 어떤 화면 요소와 데이터가 필요한지 설명합니다.

백엔드 담당자가 화면을 보고 “이 페이지에 어떤 데이터가 필요하고, 어떤 단위로 조회되어야 하는지” 이해할 수 있도록 정리한 전달용 문서입니다. API 엔드포인트나 JSON 응답 형식 확정 문서가 아니라, 화면별 데이터 요구사항과 기능 맥락을 설명하는 문서입니다.

## 2. 사용자별 화면 범위

현재 와이어프레임은 사용자 역할에 따라 접근 화면이 다릅니다.

### 현장 재고 관리자

현장 재고 관리자는 본인에게 배정된 창고와 Zone 범위 안에서 재고 현황을 확인하고, 필요한 경우 보충/확인 요청을 생성합니다.

사용 화면:

- Dashboard
- SKU Inventory List
- SKU Detail
- Zone Overview / Zone Detail
- Section Detail
- Validity Tracking
- Alert List
- Alert Settings

### 재고 운영 관리자

재고 운영 관리자는 현장 재고 관리자가 보는 화면을 더 넓은 Scope로 조회할 수 있습니다. 또한 운영 판단을 위한 Operational Stats 화면을 추가로 사용합니다.

사용 화면:

- 현장 재고 관리자 화면 전체
- Operational Stats

### AI / 시스템 모니터링 담당자

AI / 시스템 모니터링 담당자는 재고 관리 화면과 분리된 별도 콘솔을 사용합니다. 이 사용자는 재고 수량 자체보다 카메라, 분석 서버, 장비 상태, 스캔 진행률, 오류 로그를 확인합니다.

사용 화면:

- AI Monitoring Console

## 3. 공통 화면 기준

### 상단 Scope Header

대부분의 재고 업무 화면은 상단에 현재 조회 범위를 표시합니다.

표시 예시:

```text
DHL > Singapore > Warehouse 1 > Zone A
```

필요한 데이터:

- 고객사명
- 지역명
- 창고명
- Zone명
- 선택 가능한 Zone 목록
- 현재 사용자의 접근 가능 Scope

기능:

- 사용자가 현재 어떤 범위의 데이터를 보고 있는지 명확히 보여줍니다.
- 현장 재고 관리자는 본인에게 배정된 창고/Zone 범위만 볼 수 있습니다.
- 재고 운영 관리자는 여러 창고 또는 전체 Zone 범위를 선택할 수 있습니다.

### 데이터 갱신 정보

상단 우측에는 전체 스캔 기준 시각과 화면 데이터 갱신 시각을 표시합니다.

표시 예시:

```text
Last full scan 08:00 · Updated 14:23
```

필요한 데이터:

- 마지막 전체 스캔 시각
- 현재 화면 데이터 갱신 시각
- 데이터 기준 시각

기능:

- 대시보드와 재고 수량이 실시간 숫자처럼 계속 바뀌는 것이 아니라, 정기 스캔과 이후 갱신 기준을 가진 데이터라는 점을 보여줍니다.
- 사용자는 현재 보는 수치가 언제 기준인지 알 수 있습니다.

### 좌측 메뉴

현장 재고 관리자 기준 메뉴:

```text
Dashboard
Inventory
  - SKU
  - Zone
Validity Tracking
Alerts
  - Alert List
  - Alert Settings
```

재고 운영 관리자 기준 메뉴:

```text
Dashboard
Inventory
  - SKU
  - Zone
Validity Tracking
Operational Stats
Alerts
  - Alert List
  - Alert Settings
```

기능:

- Inventory 하위의 SKU와 Zone은 탭이 아니라 별도 메뉴입니다.
- SKU는 상품 기준 재고 목록입니다.
- Zone은 공간/Section 기준 재고 현황입니다.

## 4. Dashboard

대상 이미지:

- `01_dashboard.png`

### 화면 목적

Dashboard는 사용자가 가장 먼저 보는 요약 허브입니다. 현재 Scope의 재고 흐름, 유통기한 위험, 기준 재고 미달 품목을 빠르게 확인하고 상세 업무 화면으로 이동할 수 있어야 합니다.

### 주요 화면 요소

#### 기간 선택

화면 상단에는 Today, 1 Week, 1 Month, Custom 기간 선택이 있습니다.

필요한 데이터:

- 현재 선택 기간
- 비교 기간
- 기간별 입고/출고/위험 수치

기능:

- Today는 오늘 최신 상태를 보여줍니다.
- Today의 비교 기준은 어제 마감 상태입니다.
- 1 Week, 1 Month, Custom은 선택 기간과 직전 동일 길이 기간을 비교합니다.

#### Inbound 카드

선택 기간의 입고 건수와 입고 수량을 보여줍니다.

필요한 데이터:

- 입고 건수
- 입고 수량
- 이전 기간 대비 증감률

기능:

- 상세 클릭 시 SKU Inventory List로 이동하여 입고 관련 SKU를 확인할 수 있습니다.

#### Outbound 카드

선택 기간의 출고 건수와 출고 수량을 보여줍니다.

필요한 데이터:

- 출고 건수
- 출고 수량
- 이전 기간 대비 증감률

기능:

- 상세 클릭 시 SKU Inventory List로 이동하여 출고 관련 SKU를 확인할 수 있습니다.

#### Validity 카드

유통기한 또는 사용 가능 기간이 임박한 품목 수를 보여줍니다.

필요한 데이터:

- 임박 품목 수
- 기준 일수
- 이전 기준 대비 증가/감소 수

기능:

- 클릭 시 Validity Tracking 화면으로 이동합니다.

#### Capacity 카드

현재 와이어프레임에는 Capacity로 표시되어 있으나, 실제 데이터 기준으로는 물리적 공간 사용률보다 기준 재고 미달 상태에 가깝습니다.

필요한 데이터:

- 기준 재고 미달 SKU 수
- 기준 대비 부족 수량
- 보충 검토가 필요한 SKU 수

기능:

- 현재는 물리적 `capacity utilization`이 아니라 `Target Qty 대비 현재 재고 상태`를 보여주는 지표로 보는 것이 적절합니다.
- 화면 명칭은 `Capacity`를 유지하고, 내부 기준은 Target Qty 대비 재고 상태로 해석합니다.

#### Inbound / Outbound Top 5

입고 또는 출고 수량이 큰 SKU 목록을 보여줍니다.

필요한 데이터:

- SKU명
- 입고/출고 수량
- 순위

기능:

- 특정 SKU 클릭 시 SKU Detail로 이동할 수 있습니다.

#### Validity Top List

유통기한 임박 품목을 D-day 기준으로 보여줍니다.

필요한 데이터:

- SKU명
- Zone / Section 위치
- D-day

기능:

- View more 클릭 시 Validity Tracking 화면으로 이동합니다.

#### Stock Watchlist

현장 관리자가 확인해야 할 재고 관련 품목을 보여줍니다.

필요한 데이터:

- SKU명
- 기준 대비 부족 수량
- 기준 재고 미달 사유
- 최근 갱신 시각

기능:

- 유통기한 위험은 Validity Top List에서 다루므로 Stock Watchlist에서는 제외하는 방향입니다.
- 기준 재고 미달, 반복 부족, 보충 검토가 필요한 SKU 중심으로 표시합니다.

## 5. SKU Inventory List

대상 이미지:

- `02_inventory_sku_list.png`

### 화면 목적

SKU 기준으로 현재 재고 목록을 확인하는 화면입니다. 현장 재고 관리자는 담당 창고/Zone 안의 SKU를 보고, 재고 운영 관리자는 더 넓은 Scope의 SKU를 조회할 수 있습니다.

### 주요 화면 요소

#### 검색 / 필터 / 정렬 영역

필요한 데이터:

- 검색어
- 상태 필터
- 정렬 기준
- 현재 페이지

기능:

- SKU명 또는 SKU ID로 검색합니다.
- 상태별로 필터링합니다.
- SKU ID 기준 정렬을 기본으로 둡니다.

#### SKU 목록 테이블

표시 컬럼:

- 선택 체크박스
- SKU ID
- Product Name
- Qty
- Location
- Status

필요한 데이터:

- SKU ID
- 상품명
- 현재 수량
- 위치 요약
- 재고 상태

기능:

- SKU row를 클릭하면 SKU Detail 화면으로 이동합니다.
- 체크박스 선택 후 Request Refill 액션을 사용할 수 있습니다.

#### Request Refill 버튼

필요한 데이터:

- 선택된 SKU 목록
- 요청자 정보
- 요청 사유

기능:

- 현장 재고 관리자가 운영 관리자에게 보충 또는 발주 검토 요청을 보내기 위한 진입점입니다.
- 실제 발주 API 호출과는 분리합니다.

## 6. SKU Detail

대상 이미지:

- `03_inventory_sku_detail.png`

### 화면 목적

SKU 목록에서 선택한 특정 SKU의 현재 상태와 변화 추이를 자세히 확인합니다.

### 주요 화면 요소

#### 상단 SKU 정보

필요한 데이터:

- SKU ID
- 상품명
- 현재 위치
- 재고 상태

기능:

- 사용자가 어떤 SKU를 보고 있는지 명확히 보여줍니다.

#### 요약 카드

표시 항목:

- Current Qty
- Capacity
- Location
- Last Updated

필요한 데이터:

- 현재 수량
- 기준 재고량
- 기준 대비 부족 수량
- Zone / Section 위치
- 마지막 갱신 시각

기능:

- 해당 SKU가 기준 재고보다 얼마나 부족한지 확인합니다.

#### Stock Trend

필요한 데이터:

- 날짜별 재고 수량
- 기간 선택값

기능:

- SKU의 수량 변화 흐름을 그래프로 확인합니다.

#### SKU Information

필요한 데이터:

- 카테고리
- 공급사
- 단위
- 배치 번호
- 유통기한

기능:

- 재고 수량 외의 상품 상세 정보를 제공합니다.

#### Recent Stock Events

필요한 데이터:

- 이벤트 발생 시각
- 이벤트 유형
- 수량 변화
- 결과 수량

기능:

- 해당 SKU의 입고, 출고, 피킹, 수량 변경 이력을 확인합니다.

## 7. Zone Overview - All Zones

대상 이미지:

- `04_zone_overview_all_zones.png`

### 화면 목적

상단 Scope에서 `All Zones`를 선택했을 때 여러 Zone의 상태를 비교하는 화면입니다. 실제 창고 평면도라기보다 Zone별 재고 위험 상태를 한눈에 보는 요약 화면입니다.

### 주요 화면 요소

#### Zone Overview

필요한 데이터:

- Zone ID
- Zone명
- Section 수
- Zone 상태
- 기준 재고 미달 SKU 수
- Low stock Section 수

기능:

- 각 Zone의 상태를 카드 형태로 비교합니다.
- Zone 카드를 클릭하면 해당 Zone Detail 화면으로 이동합니다.

#### Cross-Zone Stock Watchlist

필요한 데이터:

- Zone명
- Section명
- SKU명
- 이슈 유형
- 현재 수량
- 상태

기능:

- 여러 Zone에 걸친 재고 부족 또는 확인 필요 항목을 한 목록에서 확인합니다.

## 8. Zone Detail - Selected Zone

대상 이미지:

- `05_zone_detail_zone_a.png`

### 화면 목적

특정 Zone 안의 Section별 재고 상태를 확인하는 화면입니다. Section이 현재 최소 공간 단위입니다.

### 주요 화면 요소

#### Zone Layout

필요한 데이터:

- Zone ID
- Zone명
- Section ID
- Section명
- Section 화면 좌표
- Section 상태
- Section 대표 SKU
- Section 현재 수량
- Section 기준 재고량

기능:

- Section을 카드 형태로 배치하여 Zone 안의 상태를 보여줍니다.
- 상태는 Normal, Below Target, Low Stock 등으로 구분합니다.
- Section 카드를 클릭하면 Section Detail 화면으로 이동합니다.

#### Selected Section 패널

필요한 데이터:

- 선택된 Section명
- 현재 수량
- 기준 재고량
- Section SKU 목록

기능:

- 사용자가 클릭한 Section의 기본 정보를 우측에서 빠르게 확인합니다.
- 상세 정보는 Section Detail에서 확인합니다.

#### Recent Section Events

필요한 데이터:

- 이벤트 시각
- 이벤트 유형
- SKU명
- 수량 변화
- Snapshot URL

기능:

- 해당 Zone 또는 선택 Section에서 최근 발생한 재고 이벤트를 확인합니다.
- View snapshot 클릭 시 이벤트 근거 이미지를 확인합니다.

## 9. Section Detail

대상 이미지:

- `06_section_detail_sec1.png`

### 화면 목적

선택한 Section의 상세 재고 상태를 확인합니다. Section 내부의 실제 상품 좌표는 제공되지 않으므로, 내부 시각화는 실제 위치가 아니라 수량 표현용으로만 사용합니다.

### 주요 화면 요소

#### 상단 Section 정보

필요한 데이터:

- Section명
- Zone명
- 대표 SKU명
- Section 상태

기능:

- 현재 상세 조회 중인 Section을 명확히 표시합니다.

#### 요약 카드

표시 항목:

- Current Qty
- Capacity
- Main SKU
- Last Updated

필요한 데이터:

- 현재 수량
- 기준 재고량
- 기준 대비 부족 수량
- 대표 SKU
- 마지막 갱신 시각

#### Section Stock Overview

필요한 데이터:

- Section 현재 수량
- 기준 재고량
- 상태

기능:

- 현재 화면에서 보이는 시각화는 실제 내부 칸 위치가 아니라 수량 시각화입니다.
- 문구로 `Quantity visualization only`를 표시하는 방향입니다.

#### Section Information

필요한 데이터:

- 창고명
- Zone명
- Section명
- 대표 SKU
- 상태
- 마지막 전체 스캔 시각
- 마지막 갱신 시각

#### Section SKU List

필요한 데이터:

- SKU ID
- 상품명
- 현재 수량
- 상태

기능:

- Section에 포함된 SKU 목록을 확인합니다.

#### Related Alerts

필요한 데이터:

- Alert ID
- Alert 유형
- 설명
- 상태
- 우선순위

기능:

- Section과 연결된 조치 필요 알림을 확인합니다.

## 10. Validity Tracking

대상 이미지:

- `07_validity_tracking.png`

### 화면 목적

유통기한 또는 사용 가능 기간이 임박한 재고 묶음을 확인하는 화면입니다. 같은 SKU라도 Lot/Batch가 다르면 유통기한이 다를 수 있으므로, 이 화면의 목록은 장기적으로 `SKU + Lot/Batch + expiryDate` 단위로 해석합니다.

### 주요 화면 요소

#### 필터 영역

필요한 데이터:

- 검색어
- Zone 필터
- 상태 필터
- D-day 기준

기능:

- 특정 SKU 또는 특정 Zone의 유통기한 위험 항목을 찾습니다.

#### Validity 목록

필요한 데이터:

- SKU ID
- Lot ID 또는 Batch ID
- 상품명
- 유통기한
- D-day
- 현재 수량
- 위치
- 상태

기능:

- 유통기한이 임박한 Lot/Batch를 D-day 기준으로 확인합니다.
- 같은 SKU가 서로 다른 Lot/Batch와 유통기한을 가지면 목록에 여러 row로 표시될 수 있습니다.
- SKU Detail에서 단일 유통기한을 보여주기보다, 가장 임박한 유통기한 또는 Lot/Batch별 상세 목록으로 drill-down하는 기준 화면입니다.

#### OCR / 분석 결과 후보

현재 장비/분석 서버 기준으로 확정된 값은 이미지 업로드 후 스캔 진행 상태와 다음 이동 지시값입니다.

필요한 데이터 후보:

- 원본 이미지
- 스캔 ID
- 분석 단계
- 다음 이동 방향
- 판독 성공 개수
- 판독 실패 개수

주의:

- SKU ID, 유통기한 텍스트, 수량 판독값이 분석 서버에서 직접 내려오는지는 아직 확정되지 않았습니다.
- 해당 값이 확정되기 전까지는 화면에서 OCR 상세 기능을 강하게 전제하지 않습니다.

## 11. Alert List

대상 이미지:

- `08_alert_list.png`

### 화면 목적

사용자가 확인하거나 조치해야 하는 Alert를 모아 보는 화면입니다.

### 주요 화면 요소

#### Alert Summary

필요한 데이터:

- Pending 수
- In Process 수
- Completed 수
- Critical 수

기능:

- 현재 처리 상태를 빠르게 파악합니다.

#### 검색 / 필터 영역

필요한 데이터:

- 검색어
- Alert 유형
- 처리 상태
- 우선순위
- 정렬 기준

기능:

- 조치가 필요한 Alert를 필터링합니다.

#### Alert 목록

표시 컬럼:

- Type
- Description
- Location
- Status
- Priority
- Created At

필요한 데이터:

- Alert 유형
- 설명
- 발생 위치
- 처리 상태
- 우선순위
- 생성 시각

Alert 유형:

- 재고 부족
- 유통기한 위험
- 장비 이상
- 비정상 접근 / 이상 행동

기능:

- Alert row 클릭 시 상세 정보 또는 관련 화면으로 이동합니다.
- 관련 SKU, Section, Snapshot을 연결할 수 있어야 합니다.

## 12. Alert Settings

대상 이미지:

- `09_alert_settings.png`

### 화면 목적

SKU별 기준 재고와 주요 Alert Rule을 설정하는 화면입니다.

### 주요 화면 요소

#### Stock Thresholds

필요한 데이터:

- SKU ID
- 상품명
- 현재 수량
- 기준 재고량
- Alert 발생 조건

기능:

- SKU마다 부족 기준이 다르기 때문에 SKU별 Target Qty를 설정합니다.
- Target Qty는 화면에 표시되는 목표/기준 재고입니다. 내부 계산 필드로 `baselineQty`를 유지할 수 있습니다.
- 이 값은 물리적 최대 적재량이나 공간 Capacity가 아닙니다.

#### Alert Rules

표시 항목:

- Validity Risk
- Device Issue
- Abnormal Access

필요한 데이터:

- Rule 활성화 여부
- Rule별 기준값
- 마지막 수정 시각

기능:

- Alert 유형별로 알림을 켜거나 끌 수 있습니다.
- Device Issue는 heartbeat, stream, collection delay 기준을 가질 수 있습니다.
- Abnormal Access는 비정상 접근 감지 규칙과 조치 필요 여부를 가질 수 있습니다.

## 13. Operational Stats

대상 이미지:

- `10_operational_stats.png`

### 화면 목적

재고 운영 관리자가 여러 Scope의 재고 흐름과 현장 요청을 보고 운영 판단을 내리는 화면입니다.

### 주요 화면 요소

#### Scope / Period 선택

필요한 데이터:

- 선택 Scope
- 선택 기간
- 비교 기준

기능:

- 전체 Zone 또는 특정 창고/Zone 기준으로 운영 지표를 조회합니다.

#### 상단 KPI 카드

표시 항목:

- Inbound Top
- Outbound Top
- Shortage Candidates
- Field Requests

필요한 데이터:

- 입고 상위 품목
- 출고 상위 품목
- 부족 후보 SKU 수
- 현장 요청 수
- 긴급 요청 수

기능:

- 운영자가 어느 품목이나 요청을 먼저 봐야 하는지 판단합니다.

#### Inbound / Outbound Trend

필요한 데이터:

- 기간별 입고 수량
- 기간별 출고 수량

기능:

- 입출고 흐름을 비교합니다.

#### Shortage Top 3

필요한 데이터:

- SKU명
- 부족 수량
- 심각도

기능:

- 가장 먼저 검토해야 할 부족 품목을 보여줍니다.

#### Field Requests

필요한 데이터:

- 요청 ID
- 요청 제목
- 요청자
- 상태
- 우선순위

기능:

- 현장 재고 관리자가 보낸 요청을 운영 관리자가 검토합니다.

#### Operational Decision Candidates

필요한 데이터:

- SKU명
- 판단 신호
- 판단 근거
- 추천 액션
- 처리 상태

기능:

- 반복 부족, 빠른 소진, 기준 미달 등의 rule-based 신호를 기반으로 운영 판단 후보를 제공합니다.
- 예측 기반 자동 발주는 1차 구현 범위가 아닙니다.
- 발주 API 호출은 추후 연동 후보입니다.

## 14. AI Monitoring Console

대상 이미지:

- `11_ai_monitoring_console.png`

### 화면 목적

AI / 시스템 모니터링 담당자가 카메라, 분석 서버, 장비 상태, 로그를 확인하는 독립 콘솔입니다. 재고 관리자 화면과 분리됩니다.

### 주요 화면 요소

#### Camera / Device Status

필요한 데이터:

- Camera ID
- 카메라명
- 연결 상태
- 스트림 상태
- 마지막 heartbeat
- 담당 Zone / Section

기능:

- OAK-D 카메라 또는 관련 장비가 정상 연결되어 있는지 확인합니다.

#### Scan Progress

필요한 데이터:

- 스캔 ID
- 현재 모드
- 스캔 상태
- target slot 또는 target section
- 판독 성공 개수
- 판독 실패 개수

기능:

- 현재 스캔 작업이 진행 중인지, 실패했는지, 재시도 중인지 확인합니다.

#### Plotter Position

필요한 데이터:

- 현재 X/Y/Z 위치
- 현재 Section
- 기준 위치 타입
- 다음 이동 방향
- 다음 이동 거리
- 이동 이유

기능:

- 플로터 장비가 어느 위치에 있고 다음에 어디로 이동해야 하는지 확인합니다.

#### Performance

필요한 데이터:

- FPS
- Latency
- 측정 시각

기능:

- 분석 처리 성능을 모니터링합니다.

#### System Logs

필요한 데이터:

- 로그 ID
- 발생 시각
- 로그 유형
- 메시지
- 심각도
- 관련 장비 ID

기능:

- 시스템 오류, 장비 연결 문제, 분석 실패 원인을 확인합니다.

#### Motion / Detection Event 후보

필요한 데이터:

- 이벤트 ID
- 이벤트 유형
- 발생 시각
- 카메라 ID
- Zone / Section
- 감지 행동
- 신뢰도
- Snapshot
- 조치 필요 여부

기능:

- picking, placing, abnormal 행동을 감지합니다.
- 일반 picking/placing은 Zone Detail의 이벤트 이력으로 조회합니다.
- abnormal 또는 조치가 필요한 이벤트는 Alert로 승격될 수 있습니다.

## 15. 현재 확정 필요 항목

### Capacity 명칭과 의미

현재 화면의 Capacity는 물리적 공간 사용률로 보기 어렵습니다. 현재 가지고 있는 값은 SKU별 Target Qty이므로, 실제 의미는 Target Qty 대비 현재 재고 충족 여부에 가깝습니다.

정리 방향:

- `targetQty`는 화면 표시용 목표/기준 재고
- 내부 계산 필드로 `baselineQty`를 유지할 경우 `currentQty < baselineQty`이면 기준 미달
- 실제 공간 Capacity를 계산하려면 최대 적재량 또는 SKU 부피 데이터가 별도로 필요

권장:

- 화면 명칭은 `Capacity`를 유지하고, 내부 기준은 Target Qty 대비 재고 상태로 해석합니다.

### OCR 결과

현재 확정된 분석 서버 응답은 스캔 진행 상태와 다음 이동 지시값 중심입니다.

확정된 값:

- scan ID
- mode
- next action
- next action distance
- reason
- target slot
- read success count
- read fail count

추가 확인 필요:

- SKU ID 판독 결과
- 유통기한 텍스트
- 수량 판독값
- confidence
- crop image

### Section 내부 위치

현재 최소 공간 단위는 Section입니다. Section 내부의 실제 좌표나 내부 칸 단위 위치는 확정되지 않았습니다.

정리 방향:

- Section 내부 시각화는 실제 위치가 아니라 수량 시각화로만 사용
- 실제 위치처럼 표현하지 않음

### Motion Event 반환값

모션 인식 팀과 협의가 필요한 값:

- event ID
- 발생 시각
- camera ID
- zone ID
- section ID
- detected action
- confidence
- snapshot URL
- action required 여부

이 값들이 있으면 Zone Detail 이벤트 이력과 Alert List에 연결할 수 있습니다.

## 16. 최신 보완 기준

### 16.1 Capacity / Target Qty 기준

> Capacity, Target Qty, 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 와이어프레임 화면에서 해당 값이 어떤 의미로 보이는지만 설명합니다.

현재 와이어프레임에서는 `Capacity` 카드가 남아 있더라도, 백엔드 전달 기준으로는 `Capacity / Target Qty 대비 재고 상태`로 설명합니다.

### 16.2 Zone Overview와 Zone Detail 구분

Zone 관련 화면은 3단계로 분리합니다.

```text
Zone Overview - All Zones
└─ Zone Detail - Selected Zone
   └─ Section Detail - Selected Section
```

#### Zone Overview - All Zones

`All Zones`가 선택된 상태에서 여러 Zone을 비교하는 통합 화면입니다. 실제 창고 평면도를 정밀하게 그리는 화면이 아니라, Zone별 재고 상태와 위험도를 빠르게 비교하는 화면입니다.

주요 요소:

- Zone 카드 목록
- Zone별 Section 수
- Zone별 기준 미달 SKU 수
- Zone별 Low Stock / Attention 상태
- Cross-Zone Stock Watchlist

클릭 흐름:

- Zone 카드를 클릭하면 해당 Zone Detail로 이동합니다.
- Watchlist row를 클릭하면 관련 Section Detail 또는 SKU Detail로 이동할 수 있습니다.

#### Zone Detail - Selected Zone

특정 Zone을 선택했을 때 Section 단위로 재고 상태를 확인하는 화면입니다. Section이 현재 최소 공간 단위입니다.

주요 요소:

- Zone A Layout
- Section 카드
- Section 상태: Normal / Below Target / Low Stock
- 선택 Section 요약 패널
- Recent Section Events

클릭 흐름:

- Section 카드를 클릭하면 Section Detail로 이동합니다.
- 이벤트 row의 `View snapshot`을 클릭하면 해당 시점의 근거 이미지를 확인합니다.

#### Section Detail - Selected Section

Zone Detail에서 Section을 클릭한 결과로 진입하는 drill-down 화면이면서, 문서상으로는 독립 페이지 레이아웃으로 분리합니다. Section 단위에서 수량, 대표 SKU, 관련 Alert, 최근 이벤트를 자세히 확인하는 화면입니다.

주요 요소:

- Section 요약 카드
- Section Stock Overview
- Section SKU List
- Related Alerts
- Recent Section Events / Snapshot

### 16.3 Section 내부 시각화 기준

현재 최소 단위는 Section입니다. Section 내부의 하위 위치 좌표는 확정되어 있지 않습니다.

따라서 Section Detail에서 보이는 내부 칸은 실제 위치가 아니라 수량 시각화입니다.

화면 문구:

```text
Quantity visualization only
```

의미:

- Section 안의 칸은 실제 위치, 선반, 하위 구획을 의미하지 않습니다.
- 현재 수량을 사용자가 직관적으로 보기 위해 나누어 보여주는 도식입니다.
- 실제 위치 기반 배치를 구현하려면 Section 내부 좌표, SKU별 크기, 적재 규칙이 추가로 필요합니다.

### 16.4 Alert Settings 최신 화면 기준

Alert Settings는 두 영역으로 구성합니다.

#### Stock Thresholds

SKU별 최소 기준 재고량을 설정하는 영역입니다.

필요 요소:

- SKU ID
- Product Name
- Current Qty
- Target Qty
- Alert When

기능:

- SKU별 Target Qty를 수정합니다.
- 내부 계산 기준상 `currentQty < baselineQty`이면 Below Target 상태로 판단합니다.
- critical 기준은 추후 `criticalQty` 또는 `criticalRate`로 확장할 수 있습니다.

#### Alert Rules

알림 유형별로 켜고 끌 수 있는 간단한 설정 영역입니다.

포함 Rule:

- Validity Risk
- Device Issue
- Abnormal Access

기능:

- 각 Alert 유형의 활성화 여부를 토글합니다.
- Validity Risk는 D-30, D-7 같은 기준일을 가질 수 있습니다.
- Device Issue는 heartbeat timeout, stream timeout, collection delay 기준을 가질 수 있습니다.
- Abnormal Access는 비정상 접근 감지 시 action required 여부를 설정합니다.

### 16.5 Operational Stats 최신 화면 기준

Operational Stats는 재고 운영 관리자 전용 화면입니다. 현장 관리자가 처리하는 개별 재고 확인 화면이 아니라, 여러 Zone 또는 창고 범위에서 운영 판단을 내리는 화면입니다.

주요 요소:

- Scope / Period 선택
- Inbound Top
- Outbound Top
- Shortage Candidates
- Field Requests
- Inbound / Outbound Trend
- Shortage Top 3
- Field Requests 목록
- Operational Decision Candidates
- Generate Report

기능 방향:

- 반복 부족 SKU를 찾습니다.
- 빠른 소진 SKU를 찾습니다.
- 현장 재고 관리자의 요청을 검토합니다.
- 발주 API는 MVP에서 직접 호출하지 않고, 버튼 또는 후보 액션으로만 둡니다.
- 보고서 생성은 운영 판단 자료를 만드는 기능으로 둡니다.

### 16.6 AI Monitoring Console 최신 화면 기준

AI Monitoring Console은 재고 관리자 화면과 분리된 독립 콘솔입니다. 이 화면은 재고 수량을 관리하는 목적이 아니라 장비, 카메라, 분석 서버, 스캔 상태를 확인하는 목적입니다.

필수 데이터:

- cameraId
- streamStatus
- lastHeartbeatAt
- fps
- latencyMs
- scanId
- scanMode
- scanStatus
- readSuccessCount
- readFailCount
- xMm / yMm / zMm
- currentSectionId
- nextAction
- nextActionMm
- reason
- errorLog

개선 필요:

- 재고 관리자용 Alert와 시스템 로그를 직접 연결하지 않습니다.
- 모니터링 담당자는 원시 시스템 로그와 장비 상태를 봅니다.
- 재고 관리자는 조치가 필요한 Alert만 봅니다.
- OCR 결과는 현재 확정 응답에 SKU ID, 유통기한 텍스트, 수량 판독값이 없으므로 보류 항목으로 유지합니다.

### 16.7 OAK-D / Plotter 필수 데이터 명세 분리 의미

`OAK-D/Plotter 필수 데이터 명세 분리`는 재고 화면에서 필요한 데이터와 장비 모니터링 콘솔에서 필요한 원시 장비 데이터를 분리한다는 뜻입니다.

재고 화면에서 필요한 값:

- SKU 수량
- Zone / Section
- Alert 상태
- Snapshot URL
- 이벤트 유형
- 처리 상태

AI Monitoring Console에서 필요한 값:

- 카메라 연결 상태
- 스트림 상태
- heartbeat
- FPS / latency
- Plotter 현재 좌표
- 다음 이동 방향
- 스캔 성공/실패 개수
- 시스템 에러 로그

이 분리를 해두면 백엔드에 요청할 때 “운영 화면 API”와 “장비/모니터링 API”의 책임을 나누기 쉽습니다.

### 16.8 현재 보완 필요 항목

| 항목 | 현재 상태 | 보완 방향 |
|---|---|---|
| Capacity | Target Qty 대비 재고 상태로 재정의됨 | `metric_definitions.md` 기준 유지 |
| Critical 기준 | 아직 기준 미정 | SKU별 `criticalQty` 또는 Target Qty 대비 비율로 정의 필요 |
| Zone Overview | 통합 보기로 정의됨 | 여러 Zone 카드와 Cross-Zone Watchlist 중심 유지 |
| Zone Detail | 특정 Zone의 Section 보기 | Section 클릭 시 Section Detail로 이동하는 drill-down 명확화 |
| Section Detail | 독립 화면으로 분리 필요 | 수량 시각화, SKU 목록, 관련 Alert, 이벤트/Snapshot 중심으로 정리 |
| Section 내부 위치 | 실제 좌표 없음 | `Quantity visualization only`로 명확히 표시 |
| Alert Settings | 최신 화면 구조 반영 필요 | Stock Thresholds + Alert Rules 구조 유지 |
| Operational Stats | 최신 화면 반영 필요 | 운영 관리자 전용 분석/요청/판단 화면으로 정리 |
| AI Monitoring | 최신 화면 반영 필요 | 장비 원시 상태와 시스템 로그 중심으로 정리 |
| OCR 결과 | SKU/수량/유통기한 판독값 미확정 | 분석 서버 응답 확정 전까지 보류 |



