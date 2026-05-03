# 페이지별 Layout Outline

## 1. 문서 목적

이 문서는 각 페이지를 와이어프레임으로 옮길 때 필요한 1차 화면 영역과 UI 블록을 정리합니다.

- 기능과 drill-down 흐름은 `page_feature_outline.md`에서 관리합니다.
- 권한별 메뉴와 접근 범위는 `role_based_ia.md`에서 관리합니다.
- 데이터 필드는 `page_data_requirements.md`에서 관리합니다.

## 2. 레이아웃 설계 원칙

- 페이지 레이아웃은 사용자 권한별로 구상합니다.
- 왼쪽 사이드바는 큰 업무 분류를 먼저 보여주고, 하위 메뉴로 실제 페이지를 둡니다.
- `Inventory > SKU List`는 SKU 재고 목록으로 연결합니다.
- `Inventory > Zone Detail`은 Zone / Section 기반 공간 상태 화면으로 연결합니다.
- `Alerts > Alert List`는 조치가 필요한 알림 리스트로 연결합니다.
- `Alerts > Alert Settings`는 재고 부족, 유통기한, 장비 이상, 이상 행동 기준 설정으로 연결합니다.
- Inventory는 SKU ID 순서의 재고 리스트가 1차 목표입니다.
- SKU row를 클릭하면 별도 상세 화면 또는 상세 창으로 이동하고, 그 안에서 trend chart를 확인합니다.
- Zone Detail은 Zone / Section 단위의 2D 공간 상태 중심입니다. Section이 현재 최소 공간 단위이며, Section 내부 하위 단위 단위는 1차 기준에서 제외합니다.
- 재고 이벤트는 Inventory 또는 Zone Detail에서 조회하고, 조치가 필요한 이벤트만 Alerts에서 처리합니다.
- 노란색 상단 영역에는 현재 페이지 Heading을 반복하지 않고, 데이터 Scope 선택 정보와 우측 유틸리티만 둡니다.
- 각 페이지의 실제 제목은 본문 첫 영역에 굵은 검은색 텍스트로 표시합니다.
  - 예: `Zone Status Overview`, `SKU List`, `Alert List`, `Operational Stats`
- 좌측 navbar의 active 상태는 현재 메뉴 위치를 나타내고, 상단 breadcrumb는 현재 데이터 접근 Scope를 나타냅니다.
- 리스트 페이지의 기본 pagination은 10개 row 기준으로 시작합니다. 전체 개수는 `Showing 1 to 10 of {totalCount} results`처럼 표시합니다.

## 3. 왼쪽 메뉴 구조

사이드바는 `frontend/docs/examples`의 대시보드처럼 왼쪽 고정 메뉴를 기준으로 봅니다. 사용자 권한에 따라 보이는 메뉴가 달라집니다.

```text
현장 재고 관리자 Sidebar
├─ Dashboard
├─ Inventory
│  ├─ SKU List
│  └─ Zone Detail
├─ Validity Tracking
└─ Alerts
   ├─ Alert List
   └─ Alert Settings

재고 운영 관리자 Sidebar
├─ Dashboard
├─ Inventory
│  ├─ SKU List
│  └─ Zone Detail
├─ Validity Tracking
├─ Operational Stats
├─ Alerts
   ├─ Alert List
   └─ Alert Settings
└─ User Management

Super Admin Sidebar
├─ User Management
└─ Company Management

AI / 시스템 모니터링 담당자 Sidebar
├─ AI / System Performance
└─ System Logs
```

`SKU List`와 `Zone Detail`은 Inventory 내부 탭이 아닙니다. 사이드바에서 같은 `Inventory` 그룹 아래에 묶이는 별도 메뉴입니다.

## 4. 사용자별 Layout Scope

### 현장 재고 관리자

```text
현장 재고 관리자
├─ Dashboard: 담당 창고 / 담당 Zone 기준 요약
├─ Inventory > SKU List: 담당 창고 안에서 접근 가능한 Zone의 SKU 리스트
├─ Inventory > Zone Detail: 담당 창고 안에서 접근 가능한 Zone / Section 2D 상태
├─ Validity Tracking: 담당 창고 안에서 접근 가능한 Zone의 유통기한 위험과 FEFO 기준
└─ Alerts
   ├─ Alert List: 담당 창고 안에서 접근 가능한 Zone의 조치 필요 알림
   └─ Alert Settings: 본인 Scope의 기준 확인 또는 제한적 수정
```

현장 재고 관리자는 담당 창고가 1개 있으며, 그 창고 안의 Zone 권한은 전체일 수도 있고 일부일 수도 있습니다.

### 재고 운영 관리자

```text
재고 운영 관리자
├─ Dashboard: 고객사 / 지점 / 창고 / Zone Scope 요약
├─ Inventory > SKU List: 여러 창고 또는 선택 창고의 SKU 리스트
├─ Inventory > Zone Detail: 창고 전체 또는 특정 Zone의 공간 상태
├─ Validity Tracking: 여러 창고 또는 선택 Scope의 유통기한 위험과 FEFO 기준
├─ Operational Stats: 운영 판단과 요청 검토
├─ Alerts
   ├─ Alert List: 현장 알림과 미처리/조치 지연 감독
   └─ Alert Settings: 창고/Zone/SKU별 알림 기준 관리
└─ User Management: 본인 Scope 이하의 현장 관리자 초대와 권한 부여
```

재고 운영 관리자는 할당된 고객사 안에서 여러 창고를 볼 수 있습니다. 창고 기준 전체 현황을 볼 수도 있고, 특정 창고의 특정 Zone까지 내려가서 확인할 수도 있습니다.

## 5. Dashboard

현재 Dashboard 와이어프레임 기준:

- 왼쪽 사이드바 상단은 AURA 로고와 서비스명을 유지합니다.
- 상단 노란 헤더의 Scope breadcrumb는 `DHL > Singapore > Warehouse 1 > Zone A` 형태로 표시하고, `Zone A`에는 dropdown chevron을 둡니다.
- Scope breadcrumb는 고객사 > 지역 > 창고 > Zone의 데이터 접근 범위를 의미합니다.
- 우측 상단 상태 문구는 `Last full scan 08:00 · Updated 14:23`처럼 마지막 정기 스캔 시각과 화면 데이터 갱신 시각만 표시합니다.
- 기간 선택은 `Today / 1 Week / 1 Month / Custom`이며, 기본 선택은 Today입니다.
- Date filter의 선택 상태는 검정색 강조가 아니라 부드러운 회색 배경을 사용합니다.

```text
Dashboard
├─ 상단: Scope / 기간 선택
│  ├─ 고객사 / 지점 / 창고 / Zone
│  └─ Today / 1 Week / 1 Month / Custom Range
├─ 주요 지표 카드
│  ├─ Inbound
│  ├─ Outbound
│  ├─ Validity
│  └─ Capacity
├─ 하단 좌측: Inbound / Outbound Top SKU
│  └─ Inventory > SKU List로 이동
├─ 하단 중앙: Validity Top List
│  └─ Validity Tracking / FEFO로 이동
├─ 하단 우측: Stock Watchlist
│  └─ 기준 재고 미달 SKU와 Capacity 위험 항목 확인
└─ 보조 영역: Zone Summary / 반복 위험 요약
   ├─ Inventory > Zone Detail로 이동
   └─ Operational Stats로 이동
```

### 데이터 표시 / 비교 기준

Dashboard의 기본 화면은 `Today` 상태를 보여줍니다. 단, 실시간으로 숫자가 계속 바뀌는 화면이 아니라 하루 1회 전체 스캔 또는 최신 배치 결과를 반영한 상태 화면으로 봅니다.

이벤트 발생 시 스캔 데이터는 Dashboard 수치를 실시간으로 바꾸기 위한 목적보다, 재고 변화가 발생했을 때 원인을 추적하기 위한 이벤트/감사 로그 성격이 강합니다.

| 선택 기간 | 현재 기준 | 비교 기준 |
|---|---|---|
| Today | 오늘 최신 배치/스캔 상태 | 어제 마감 상태 |
| 1 Week | 최근 7일 | 그 이전 7일 또는 같은 요일 4주 평균 |
| 1 Month | 최근 1개월 | 그 이전 1개월 |
| Custom 10 days | 선택된 10일 | 바로 이전 10일 |

Dashboard의 증감률은 기본적으로 선택 기간의 값을 직전 동일 길이 기간과 비교합니다. Today 기본 뷰에서는 `오늘 최신 상태 vs 어제 마감 상태`를 우선 비교합니다.

### Capacity 지표

> Capacity, Target Qty, 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 Dashboard에서 Capacity 카드와 Stock Watchlist를 어떻게 배치하는지만 정의합니다.
### Stock Watchlist

Stock Watchlist는 일반 Alert 로그가 아니라, 현장 재고 관리자가 확인해야 할 재고/Capacity 중심의 업무 리스트입니다. Validity 위험은 중앙의 Validity Top List에서 이미 다루므로, Stock Watchlist에는 기본적으로 포함하지 않습니다.

```text
Stock Watchlist
├─ Target Qty보다 부족한 SKU
├─ 기준 대비 부족 수량이 큰 SKU
├─ 반복적으로 기준 미달이 발생한 SKU
└─ 보충 검토가 필요한 SKU
```

예시 표시 항목:

```text
Stock Watchlist
├─ Aspirin 500mg
│  └─ 32 below target
├─ Tylenol ER
│  └─ 18 below target
├─ Cefixime 100mg
│  └─ 38 below target
└─ Metformin 500mg
   └─ 14 below target
```

## 6. Inventory: SKU List

Inventory는 SKU 리스트 화면입니다. 1차 와이어프레임은 SKU ID 순서의 목록을 우선으로 하며, 상단 요약 카드는 기본 구성에서 제외합니다.

Inventory 화면은 Dashboard에서 확정한 AURA 프레임을 그대로 사용합니다. 왼쪽 사이드바, 노란 상단 헤더, Scope breadcrumb, 우측 상태 문구는 유지하고, 활성 메뉴만 `Inventory > SKU`로 변경합니다.

```text
Inventory
├─ 상단: Scope / 검색 / 필터 / 정렬
│  ├─ 현장 재고 관리자: 담당 창고 + 접근 가능한 Zone으로 Scope 제한
│  └─ 재고 운영 관리자: 여러 창고 / 특정 창고 / 특정 Zone 선택 가능
├─ 중앙: SKU 재고 리스트
│  ├─ checkbox
│  ├─ SKU ID
│  ├─ 상품명
│  ├─ 현재 수량
│  ├─ 위치 요약
│  └─ 상태
└─ 선택 액션 박스
   └─ 보충/발주 요청 작성
```

### Inventory Drill-down

```text
SKU row 클릭
└─ SKU 상세 화면 또는 상세 창
   ├─ 수량 변화 trend chart
   ├─ 최근 입고 / 출고 / 수량 변경 이력
   ├─ Last Updated
   └─ 관련 Alert 후보

SKU checkbox 선택
└─ 요청 액션 박스 표시
   └─ 현장 재고 관리자 → 재고 운영 관리자에게 보충/발주 요청
```

`위치 보기 → Zone Detail` 연결은 1차 구현에서 필수로 두지 않습니다. 나중에 SKU의 실제 배치 위치 확인이 중요해지면 상세 화면 안에 도입할 수 있는 확장 포인트로 둡니다.

## 7. Inventory: Zone Detail

Zone Detail은 특정 창고 또는 Zone 안의 공간 기반 재고 상태를 보는 화면입니다. 1차 화면에서는 2D Layout 자체에 최소 정보만 보여주고, Section을 클릭했을 때 상세 화면 또는 상세 창으로 들어가는 방식이 우선입니다.

```text
Zone Detail
├─ 상단: Scope / 창고 / Zone / 마지막 업데이트
│  ├─ 현장 재고 관리자: 담당 창고 안의 접근 가능한 Zone
│  └─ 재고 운영 관리자: 여러 창고 / 창고 전체 / 특정 Zone 선택 가능
├─ 중앙: 2D Zone Layout
│  ├─ Section 단위 박스
│  ├─ Section별 재고 상태 색상
│  ├─ Section별 SKU ID 또는 SKU 개수
│  ├─ 유통기한 위험 색상
│  └─ 최근 조치 필요 이벤트 표시
└─ Section 클릭
   └─ Section 상세 화면 또는 상세 창
      ├─ 배치 SKU 목록
      ├─ SKU 이름 / 현재 수량 / 상태
      ├─ 최근 재고 이벤트 리스트
      ├─ 관련 Alert
      └─ 이벤트 row 클릭 → snapshot 상세
```

2D Layout에는 모든 상세 정보를 한 번에 넣지 않습니다. Section 박스에는 `SKU ID`, `SKU 개수`, `상태 색상` 정도의 최소 정보만 표시하고, 이름/수량/최근 이벤트/snapshot은 Section 선택 후 상세 화면에서 확인합니다.

### 2D Layout 기준

1차 구현은 3D가 아니라 2D 렌더링을 기준으로 합니다. 가장 작은 클릭 단위는 Section이며, Zone 안에 여러 Section을 보여줍니다. 각 Section은 실제 배치와 화면 좌표를 연결하기 위해 `x`, `y`, `width`, `height`를 가질 수 있습니다. Section 내부 하위 단위 단위의 내부 좌표는 현재 제공 데이터가 아니므로 화면에서 실제 위치처럼 표현하지 않습니다.

## 8. Validity Tracking / FEFO

Validity Tracking / FEFO도 1차 와이어프레임에서는 요약 카드보다 리스트 중심으로 구성합니다. 유통기한은 SKU 단일 값이 아니라 Lot/Batch에 귀속되는 값으로 보며, 같은 SKU라도 Lot/Batch가 다르면 서로 다른 유통기한 row로 표시될 수 있습니다.

```text
Validity Tracking / FEFO
├─ 상단: Scope / 기간 / 위험 기준 필터
├─ 중앙: 유통기한 임박 리스트
│  ├─ SKU ID
│  ├─ Lot ID 또는 Batch ID
│  ├─ 상품명
│  ├─ 유통기한 / D-day
│  ├─ 현재 수량
│  ├─ 위치 요약
│  ├─ OCR 확인 상태 후보
│  └─ 처리 상태
└─ row 클릭
   └─ 유통기한 상세 화면 또는 상세 창
      ├─ 원본 이미지 후보
      ├─ crop 이미지 후보
      ├─ OCR 결과 후보
      ├─ scan_id / mode / read_success_count / read_fail_count
      ├─ next_action / next_action_mm / target_slot_id
      └─ 수동 보정
```

현재 장비 FastAPI 기준으로 확정된 것은 촬영 JPEG입니다. 업체 공유 분석 서버 응답 기준으로는 이미지 업로드 후 현재 스캔 상태와 다음 이동 지시값을 받을 수 있습니다. 1차 화면에서는 이 값을 판독 진행 상태로 활용할 수 있고, SKU ID, 날짜 텍스트, 수량, crop image, confidence는 실제 응답 확정 후 UI 반영 범위를 정합니다.

## 9. Alerts: Alert List

```text
Alerts
├─ 상단: 상태 / 유형 / 우선순위 / Scope 필터
├─ 중앙: Alert 리스트
│  ├─ alertType
│  ├─ description
│  ├─ createdAt
│  ├─ status
│  ├─ updatedAt
│  └─ priority
└─ Alert row 클릭
   └─ Alert 상세 화면 또는 상세 창
      ├─ 발생 위치
      ├─ 관련 SKU
      ├─ before / after 수량
      ├─ detectedAction
      ├─ snapshot
      └─ 처리 상태
```

### Alert 유형

```text
Alert Type
├─ 재고 부족
├─ 유통기한 임박
├─ 장비 이상
└─ 이상 행동
```

### Status / Priority

```text
Status
├─ pending: 미확인
├─ in_process: 처리중
├─ completed: 해결완료
└─ cancelled: 취소됨

Priority
├─ low
├─ medium
├─ high
└─ critical
```

## 10. Alerts: Alert Settings

Alert Settings는 Alerts와 같은 그룹 아래에 둡니다. 재고 부족 기준은 SKU마다 다르기 때문에 전체 공통값만 두지 않고, SKU별 안전 재고 / 위험 재고 기준을 우선 설정할 수 있어야 합니다.

```text
Alert Settings
├─ 상단: Scope / 창고 / Zone / SKU 검색
├─ 중앙: 알림 기준 리스트
│  ├─ SKU ID
│  ├─ 상품명
│  ├─ 기준 유형
│  ├─ 기준값
│  └─ 적용 상태
└─ 기준 설정 드롭다운
   ├─ 재고 부족 기준
   │  ├─ SKU별 안전 재고
   │  ├─ SKU별 위험 재고
   │  └─ 기본 기준값
   ├─ 유통기한 임박 기준
   │  └─ D-day
   ├─ 장비 이상 기준
   │  ├─ heartbeat 지연
   │  ├─ stream 끊김
   │  └─ 수집 지연
   └─ 이상 행동 기준
      └─ confidence / 조치 필요 여부
```

부족 재고의 1차 기준은 SKU별 기준입니다. Section 점유율은 Zone Detail에서 공간 상태를 보조적으로 보여주는 값으로 둘 수 있지만, 부족 Alert의 기본 판정 기준으로 두지 않습니다.

## 11. Operational Stats

Operational Stats는 재고 운영 관리자 중심 화면입니다. 반복 부족, 부족 재고, 유통기한 위험, 현장 요청, 발주 후보를 한 화면에서 운영 판단으로 연결합니다.

```text
Operational Stats
├─ 상단: Scope / 기간 선택
├─ 좌측: Top 3 요약
│  ├─ in top 3
│  ├─ out top 3
│  ├─ 부족 재고 top 3
│  └─ 유통기한 위험 top 3
├─ 중앙 또는 하단: SKU 비교 차트
│  ├─ SKU 001
│  ├─ SKU 002
│  └─ SKU 003
├─ 우측: 액션 버튼
│  ├─ 현장 관리자 최근 요청사항 자세히 보기
│  ├─ 발주 신청
│  └─ AI 보고서 생성
├─ 요청 사항 리스트
│  ├─ id
│  ├─ title
│  ├─ 담당자
│  └─ 날짜
└─ 발주 품목
   ├─ SKU ID
   ├─ 상품명
   └─ 발주하기 버튼
```

MVP에서 `발주 신청`과 `발주하기` 버튼은 실제 발주 API를 호출하지 않는 placeholder입니다. 추후 외부 발주 API가 준비되면 같은 화면에서 연동합니다.

### Operational Stats Drill-down

```text
in top 3 / out top 3 / 부족 재고 top 3 클릭
└─ SKU 비교 차트 또는 품목 상세

현장 관리자 최근 요청사항 자세히 보기
└─ 요청 사항 리스트

발주 신청
└─ 발주 품목

AI 보고서 생성
└─ 보고서 생성 / 다운로드 후보
```

1차 구현은 시계열 예측 기반 발주가 아니라 rule-based 판단 후보를 보여주는 구조입니다. 예측 UI는 후순위 확장으로 둡니다.

## 12. AI / System Performance

```text
AI / System Performance
├─ 상단: 장비 / 모델 / 기간 필터
├─ 중앙: 장비 상태 리스트
│  ├─ camera_id
│  ├─ stream_status
│  ├─ last_heartbeat
│  ├─ mqtt_timeout
│  └─ error_log
└─ row 클릭
   └─ 실패 상세 화면 또는 상세 창
      ├─ OCR 실패 이미지 후보
      ├─ Detection 실패 / 오탐
      └─ 원본 로그 연결
```

이 화면은 재고 관리자 업무 화면이 아니라 AI / 시스템 모니터링 담당자의 독립 콘솔입니다.

## 13. System Logs

```text
System Logs
├─ 상단: category / severity / 기간 / 검색
├─ 중앙: 로그 리스트
│  ├─ timestamp
│  ├─ category
│  ├─ eventName
│  ├─ message
│  └─ severity
└─ 로그 row 클릭
   └─ 로그 상세 화면 또는 상세 창
      ├─ requestId
      ├─ deviceId
      ├─ cameraId
      ├─ modelVersion
      └─ stackTrace
```

System Logs는 모니터링 담당자의 원인 분석 화면입니다. 운영 관리자의 Alerts와 같은 원천 사건을 공유할 수 있지만, 직접 연결을 필수로 두지 않습니다.

## 14. Auth / Account

Auth와 Account 화면은 재고 업무 화면과 별도로 서비스 진입과 계정 확인을 담당합니다.

### 00-1 Login

기존 `src-v1` 로그인 화면 구조를 재사용하되, 로고와 서비스명은 현재 버전의 `AURA` 기준으로 교체합니다.

```text
Login
├─ AURA 로고 / 서비스명
├─ 이메일 입력
├─ 비밀번호 입력
├─ 로그인 버튼
└─ 관리자에게 재설정 요청 버튼
```

- 공개 회원가입 버튼은 두지 않습니다.
- 로그인 ID는 이메일을 기준으로 합니다.
- 계정은 Super Admin 또는 재고 운영 관리자가 초대/생성합니다.

### 00-2 Password Reset Request

MVP의 비밀번호 찾기는 이메일 재설정 링크 발송이 아니라 관리자 재설정 요청 팝업으로 처리합니다. 로그인 화면에서 `관리자에게 재설정 요청` 버튼을 누르면 이메일 입력 팝업이 열립니다.

```text
Password Reset Request Modal
├─ 이메일 입력
├─ 관리자에게 재설정 요청 버튼
└─ 요청 후 관리자 처리 안내 문구
```

Post-MVP에서는 이메일 기반 비밀번호 재설정 링크 발송으로 확장할 수 있습니다.

### 00-3 First Login Setup

MVP에서는 사용하지 않습니다. 운영자가 임시 비밀번호를 전달하고, 사용자는 로그인 후 `09_account_profile`의 비밀번호 변경으로 처리합니다. 초대 링크에서 사용자가 직접 비밀번호를 설정하는 방식은 Post-MVP 후보로 둡니다.

### 09 Account Profile

좌측 하단 사용자 영역을 클릭하면 이동하는 공통 계정 설정 화면입니다.

```text
Account Profile
├─ 기본 정보
│  ├─ 이름
│  ├─ 이메일
│  ├─ 역할
│  └─ 접근 Scope
├─ 계정 보안
│  └─ 비밀번호 변경 버튼
└─ 개인 설정 후보
   ├─ 언어
   └─ 테마
```

역할과 접근 Scope는 사용자가 직접 수정하지 않고 읽기 전용으로 표시합니다. 권한 변경은 `User Management`에서 처리합니다.

## 최신 와이어프레임 반영 보완

### Capacity / Target Qty

> Capacity / Target Qty / 상태 판정 기준은 `metric_definitions.md`를 단일 기준으로 봅니다. 이 문서에서는 화면 표시 위치와 UI 블록만 관리합니다.
### Zone 화면 분리

Zone 관련 레이아웃은 3개 화면으로 분리합니다.

```text
Zone Overview - All Zones
├─ 여러 Zone 카드
├─ Zone별 상태 요약
└─ Cross-Zone Stock Watchlist

Zone Detail - Selected Zone
├─ Section 카드 기반 Zone Layout
├─ 선택 Section 요약 패널
└─ Recent Section Events

Section Detail - Selected Section
├─ Section 요약 카드
├─ Quantity visualization only
├─ Section SKU List
├─ Related Alerts
└─ Recent Section Events / Snapshot
```

`Section Detail`은 `Zone Detail`에서 Section을 클릭해 들어가는 drill-down 결과입니다. 동시에 화면 레이아웃 문서에서는 독립 페이지로 분리해서 다룹니다.

### Section 내부 시각화

Section이 현재 최소 공간 단위입니다. Section 내부 하위 위치나 실제 좌표는 확정하지 않습니다.

따라서 Section 상세의 내부 칸 표현은 실제 위치가 아니라 수량 시각화입니다. 화면에는 아래 문구를 사용합니다.

```text
Quantity visualization only
```

### Alert Settings

최신 화면 기준 Alert Settings는 두 영역으로 구성합니다.

```text
Alert Settings
├─ Stock Thresholds
│  ├─ SKU ID
│  ├─ Product Name
│  ├─ Current Qty
│  ├─ Target Qty
│  └─ Alert When
└─ Alert Rules
   ├─ Validity Risk toggle
   ├─ Device Issue toggle
   └─ Abnormal Access toggle
```

`Target Qty`는 SKU별 목표/기준 재고이며 물리적 capacity가 아닙니다. 내부 계산 필드로 `baselineQty`를 유지하더라도 화면에는 `Target Qty`로 표시합니다.

### Operational Stats

Operational Stats는 재고 운영 관리자 전용 화면입니다. 최신 와이어프레임 기준으로 상단 4개 지표만 강조하는 방식이 아니라, 운영 판단에 필요한 흐름과 후보 목록을 함께 보여줍니다.

```text
Operational Stats
├─ Scope / Period
├─ Inbound Top
├─ Outbound Top
├─ Shortage Candidates
├─ Field Requests
├─ Inbound / Outbound Trend
├─ Shortage Top 3
├─ Field Requests list
├─ Operational Decision Candidates
└─ Generate Report
```

발주 API 직접 호출은 MVP 범위에서 제외하고, 버튼 또는 후보 액션으로만 둡니다.

### AI Monitoring Console

AI Monitoring Console은 재고 관리자 화면과 분리된 독립 콘솔입니다.

```text
AI Monitoring Console
├─ Camera / Device Status
├─ Scan Progress
├─ Plotter Position
├─ Performance
├─ System Logs
└─ Detection / Motion Events
```

재고 관리자는 조치가 필요한 Alert만 보고, 모니터링 담당자는 원시 장비 상태와 시스템 로그를 봅니다.
