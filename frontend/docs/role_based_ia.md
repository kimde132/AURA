# 권한별 IA 및 데이터 접근 구조

## 1. 문서 목적

이 문서는 재고 확인 및 자동화 시스템의 사용자 권한별 IA, 메뉴 노출 범위, 데이터 접근 범위를 한 번에 파악하기 위한 기준 문서입니다.

핵심은 같은 데이터 계층을 사용하더라도 사용자 역할에 따라 보는 화면, 해석 방식, 알림의 성격이 달라진다는 점입니다. 재고 운영 관리자와 현장 재고 관리자는 운영 결과와 조치 대상을 중심으로 보고, AI/시스템 모니터링 담당자는 모델, 장비, 로그 상태를 중심으로 별도 콘솔에서 확인합니다.

문서의 페이지 번호 체계는 모든 권한을 합친 전체 화면 카탈로그입니다. 실제 메뉴 노출과 접근 가능 페이지는 아래 IA와 Scope 기준에 따라 달라지며, 현장 재고 관리자, 재고 운영 관리자, Super Admin, AI/시스템 모니터링 담당자가 모두 같은 00-11번 페이지를 보는 것은 아닙니다.

## 2. 공통 데이터 계층

```text
고객사 / 조직
└─ 지점
   └─ 창고
      └─ Zone
         └─ Section
```

| 계층 | 의미 | 권한 적용 방식 |
|---|---|---|
| 고객사 / 조직 | 서비스를 사용하는 최상위 고객 단위 | 재고 운영 관리자는 한 고객사 내부만 조회 |
| 지점 | 고객사 내부 운영 거점 | 운영 관리자 권한에 따라 특정 지점 또는 전체 지점 조회 |
| 창고 | 재고가 실제 보관되는 단위 | 현장 재고 관리자는 담당 창고 1개 기준 |
| Zone | 현장 재고 관리자의 기본 접근 단위 | 담당 창고 안에서 일부 또는 전체 Zone 배정 가능 |
| Section | 선반, 구역, 세부 위치 | 상세 조회, 실사, 이벤트 확인에 사용 |

현장 재고 관리자는 담당 창고가 1개 있으며, 그 창고 안의 Zone 권한은 전체일 수도 있고 일부일 수도 있습니다. 예를 들어 창고 A 전체 Zone을 볼 수도 있고, 창고 A의 Zone 1, 2만 볼 수도 있습니다.

재고 운영 관리자는 한 고객사에 할당된 관리자입니다. 고객사 안에서 여러 창고를 볼 수 있으며, 창고 기준 전체 현황을 볼 수도 있고 특정 창고의 특정 Zone까지 drill-down할 수도 있습니다. 여러 고객사를 넘나드는 권한은 기본 재고 운영 관리자 권한으로 보지 않습니다.

슈퍼 어드민은 계정과 권한 정책을 관리하는 별도 권한입니다. 운영 관리자에게 슈퍼 어드민 성격의 권한을 일부 부여할 수 있는지는 추후 정책으로 검토할 수 있습니다.

### 권한 부여 규칙

```text
Super Admin
├─ 모든 고객사 / 지점 / 창고 / Zone / Section 접근 범위를 관리할 수 있음
├─ 재고 운영 관리자와 현장 재고 관리자를 모두 초대하거나 권한을 부여할 수 있음
├─ 특정 운영 관리자에게 사용자 초대 권한을 부여할 수 있음
├─ 기본 메뉴는 User Management와 Company Management 중심
└─ 운영 화면 접근은 후순위 기능으로 두고, 필요 시 View as Operator 방식으로 검토

재고 운영 관리자
├─ 본인에게 할당된 고객사 내부 Scope 이하만 관리할 수 있음
├─ 예: Warehouse 1 담당이면 Warehouse 1 내부 Zone만 현장 관리자에게 부여 가능
├─ 현장 재고 관리자를 초대하거나 권한을 부여할 수 있음
├─ User Management 메뉴에 접근할 수 있음
├─ 본인보다 상위 Scope 또는 다른 고객사 Scope는 부여할 수 없음
└─ 다른 재고 운영 관리자에게 권한을 부여할 수 있는지는 별도 정책으로 결정

현장 재고 관리자
├─ 사용자 초대 권한 없음
├─ 본인에게 할당된 창고 1개 안의 전체 또는 일부 Zone만 조회 가능
├─ 창고 이상의 Scope 권한을 가질 수 없음
└─ 권한 부여 또는 사용자 관리 메뉴에 접근하지 않음
```

권한 부여 화면은 같은 구조를 사용하더라도 역할에 따라 선택 가능한 Scope가 달라집니다. 슈퍼 어드민은 전체 Scope를 선택할 수 있고, 재고 운영 관리자는 본인에게 할당된 Scope 이하만 선택할 수 있습니다.

## 3. 공유용 핵심 메뉴 트리

```text
현장 재고 관리자
├─ Dashboard
├─ 재고
│  ├─ SKU List
│  └─ Zone Detail
├─ Validity Tracking
└─ Alerts
   ├─ Alerts
   └─ Alert Settings

재고 운영 관리자
├─ Dashboard
├─ 재고
│  ├─ SKU List
│  └─ Zone Detail
├─ Validity Tracking
├─ Operational Stats
├─ Alerts
   ├─ Alerts
   └─ Alert Settings
└─ User Management
   ├─ 사용자 목록
   ├─ 사용자 초대
   └─ 권한 부여
```

왼쪽 사이드바에서는 `Inventory`라는 큰 분류 아래 `SKU List`와 `Zone Detail`을 둡니다. 단, 문서상 페이지 역할은 분리합니다. `SKU List`는 SKU 리스트 중심 화면이고, `Zone Detail`은 공간 기반 2D 구조도 화면입니다.

같은 메뉴를 사용하더라도 현장 재고 관리자는 담당 창고 안의 접근 가능한 Zone 중심으로 보고, 재고 운영 관리자는 여러 창고와 Zone을 오가며 더 넓은 Scope와 관리 액션을 가집니다.

## 4. 상세 IA 트리

```text
공통
├─ 로그인 / 관리자 비밀번호 재설정 요청
└─ 내 정보 관리

현장 재고 관리자
├─ Dashboard
│  ├─ 각 업무 페이지로 진입하는 요약 허브
│  ├─ Inbound
│  ├─ Outbound
│  ├─ Validity
│  └─ Capacity
├─ 재고
│  ├─ SKU List
│  │  ├─ 담당 창고 안에서 접근 가능한 Zone의 SKU 리스트
│  │  ├─ SKU row 선택 후 상세 확인
│  │  └─ 보충 / 발주 요청
│  └─ Zone Detail
│     ├─ 담당 창고 안에서 접근 가능한 Zone의 공간 기반 재고 현황
│     ├─ Zone / Section 구조
│     ├─ Section 상세의 재고 이벤트 리스트
│     └─ 이벤트 상세 Snapshot
├─ Validity Tracking
│  ├─ 담당 창고 안에서 접근 가능한 Zone의 유통기한 임박 품목
│  ├─ OCR 판독 확인 후보
│  └─ FEFO 관련 알림
└─ Alerts
   ├─ Alerts
   │  ├─ 재고 부족
   │  ├─ 유통기한 임박
   │  ├─ 장비 이상
   │  └─ 이상 행동
   └─ Alert Settings
      └─ 재고 부족 기준 / 유통기한 기준 / 우선순위 기준

재고 운영 관리자
├─ Dashboard
│  ├─ 각 업무 페이지로 진입하는 요약 허브
│  ├─ 고객사 / 지점 / 창고 / Zone 범위 필터
│  ├─ Inbound
│  ├─ Outbound
│  ├─ Validity
│  └─ Capacity
├─ 재고
│  ├─ SKU List
│  │  ├─ 여러 창고 또는 선택 창고의 SKU 리스트
│  │  ├─ SKU row 선택 후 상세 확인
│  │  ├─ 현장 보충 / 발주 요청 확인
│  │  └─ 운영 판단 참고
│  └─ Zone Detail
│     ├─ 창고 전체 또는 특정 Zone의 공간 기반 상태 확인
│     ├─ Zone / Section 구조
│     ├─ Section 상세의 재고 이벤트 확인
│     └─ 관련 Alert 확인
├─ Validity Tracking
│  ├─ 여러 창고 또는 선택 Scope의 유통기한 임박 목록
│  ├─ FEFO 위반 / 준수 현황
│  └─ OCR 판독 결과 검토
├─ Operational Stats
│  ├─ 입출고 추이
│  ├─ 재고 부족 / 소진 추이
│  ├─ Zone별 운영 현황
│  ├─ 현장 조치 현황
│  ├─ 현장 요청 사항
│  ├─ 발주 신청
│  ├─ 발주 품목
│  └─ 보고서 생성
└─ Alerts
   ├─ Alerts
   │  ├─ 현장 재고 관리자 알림 포함
   │  ├─ 담당자 확인 / 조치 상태
   │  ├─ 미처리 위험 이벤트
   │  ├─ 비정상 접근 / 도난 의심 / 이상 행동
   │  └─ 운영 영향이 있는 시스템 알림
   └─ Alert Settings
      └─ 재고 부족 기준 / 유통기한 기준 / 우선순위 기준
└─ User Management
   ├─ 사용자 목록
   ├─ 현장 재고 관리자 초대
   ├─ 사용자 상세
   └─ 본인 Scope 이하의 권한 부여

AI / 시스템 모니터링 담당자
└─ 관리자 콘솔
   ├─ AI / System Performance
   │  ├─ AI 모델 성능
   │  ├─ OCR 신뢰도
   │  └─ Detection 성능
   ├─ Hardware Telemetry
   │  ├─ OAK-D 카메라 연결 상태
   │  ├─ Raspberry Pi / Edge 장비 상태
   │  ├─ FPS / Latency
   │  └─ MQTT / 네트워크 상태
   ├─ Motion / Detection Monitoring
   │  ├─ 비정상 접근 탐지 품질
   │  ├─ 도난 의심 / 이상 행동 탐지 결과
   │  └─ 오탐 / 미탐 검토
   ├─ System Logs
   │  ├─ AI / HW / 서버 로그
   │  ├─ 에러 원인 추적
   │  └─ 원본 로그 검색
   └─ Failure Review
      ├─ OCR 실패 이미지
      ├─ 저신뢰도 판독 결과
      └─ 장애 재현용 원본 데이터

슈퍼 어드민
├─ User Management
│  ├─ 전체 사용자 목록
│  ├─ 재고 운영 관리자 초대
│  ├─ 현장 재고 관리자 초대
│  └─ 사용자별 권한 부여
└─ Company Management
   ├─ 고객사 목록
   ├─ 지점 / 창고 / Zone 구조 관리
   └─ 고객사별 운영 관리자 배정
```

## 5. 같은 페이지 이름이라도 달라지는 데이터 의미

| 페이지 / 메뉴 | 현장 재고 관리자 | 재고 운영 관리자 | AI / 시스템 모니터링 담당자 |
|---|---|---|---|
| Dashboard | 담당 창고/Zone의 입고, 출고, 유통기한, 조치 필요 알림 | 여러 창고 또는 선택 Scope의 운영 현황과 미처리 위험 요약 | 사용하지 않음. 별도 관리자 콘솔로 분리 |
| Inventory | 담당 창고 안에서 접근 가능한 Zone의 SKU 리스트 | 여러 창고 또는 선택 창고/Zone의 SKU 리스트와 현장 요청 검토 | 장애 분석 시 참조 가능 |
| Validity Tracking / FEFO | 담당 창고 안에서 접근 가능한 Zone의 임박 품목과 OCR 확인 필요 항목 | 여러 창고 또는 선택 Scope의 임박 품목, FEFO 위반/준수 현황, OCR 검토 | OCR 실패, 저신뢰도 판독 원인 분석 |
| Zone Detail | 담당 창고 안에서 접근 가능한 Zone의 공간 기반 재고 확인 | 창고 전체 또는 특정 Zone을 drill-down해 현장 상태 확인 | 카메라/장비/데이터 수집 상태 확인 시 참조 |
| Motion / Detection | Alert로 조치 대상만 확인 | Alerts와 Operational Stats에 흡수해 조치/감독 지표로 확인 | 모델 탐지 성능과 원본 이벤트 품질 확인 |
| Operational Stats | 사용하지 않음 | 입출고, 재고 부족, Zone별 운영 흐름, 보충/발주 판단 근거 | 사용하지 않음 |
| Alerts | 본인 담당 창고/Zone에서 조치해야 하는 알림과 현장 장비 이상 | 현장 알림 전체와 담당자 조치 상태, 미처리 이벤트 감독 | 장애, 로그, 모델 실패 알림 중심 |
| System Logs | 사용하지 않음 | 운영 영향이 있는 시스템 알림만 Alerts로 요약 | 원본 로그, 장비 로그, AI/HW 오류 추적 |

## 6. 주요 페이지 해석 기준

### Dashboard

Dashboard는 각 업무 페이지로 진입하는 요약 허브입니다. 재고 운영 관리자와 현장 재고 관리자는 Dashboard에서 입고, 출고, Validity, Capacity, 조치 필요 알림을 빠르게 확인하고, 자세히 보기가 필요한 항목은 Inventory, Validity Tracking / FEFO, Zone Detail, Alerts 같은 상세 페이지로 이동합니다.

### Inventory

Inventory는 SKU 리스트 중심 화면입니다. 1차 구현에서는 SKU ID 순서의 리스트를 우선하며, SKU row를 클릭했을 때 SKU 상세 화면 또는 상세 창에서 trend chart와 최근 이벤트를 확인합니다.

### Zone Detail

Zone Detail은 권한별로 접근 가능한 Zone 범위가 달라지는 공간 기반 재고 확인 화면입니다. 현장 재고 관리자는 담당 창고 안의 접근 가능한 Zone을 보고, 재고 운영 관리자는 여러 창고 또는 특정 창고 전체에서 특정 Zone까지 drill-down해 확인합니다.

### Motion / Detection

운영자 IA에서는 행동 분석 성격의 이벤트를 독립 메뉴로 두기보다 Alerts와 Operational Stats에 흡수합니다. 비정상 접근, 도난 의심, 이상 행동, Section 상호작용 같은 행동 기반 이벤트는 현장 담당자가 조치할 Alert가 되고, 재고 운영 관리자에게는 담당자 조치 현황과 반복 발생 경향을 보는 감독 지표가 됩니다.

AI/시스템 모니터링 담당자에게는 같은 이벤트가 모델 탐지 품질 확인 대상입니다. 이 경우에는 오탐/미탐, 원본 영상, keypoint 데이터가 중요하므로 별도 콘솔의 Motion / Detection Monitoring에서 다룹니다.

### Operational Stats

Operational Stats는 재고 운영 관리자 전용에 가까운 운영 분석 화면입니다. 현장 재고 관리자의 일상 작업 화면이 아니라, 할당 Scope 전체의 반복 부족, 소진 흐름, 조치 지연, 보충/발주 판단 근거를 감독하는 용도로 사용합니다.

### Alerts와 System Logs

운영 관리자의 Alerts는 현장 재고 관리자의 알림을 포함합니다. 현장 담당자는 본인 담당 창고/Zone의 조치 필요 항목을 처리하고, 재고 운영 관리자는 전체 처리 상태와 미처리 위험을 감독합니다.

System Logs는 AI/시스템 모니터링 담당자의 원인 분석 화면입니다. 운영자에게는 조치해야 하는 결과 알림이 필요하고, 모니터링 담당자에게는 왜 문제가 생겼는지 추적할 수 있는 원본 로그가 필요합니다.

```text
운영자 Alerts
└─ 재고 부족, 유통기한 임박, 장비 이상, 이상 행동, 조치 필요 이벤트

모니터링 담당자 System Logs
└─ camera_id, model_version, confidence, latency, mqtt_timeout, server_error, stack trace
```

## 7. 후속 문서 분리 방향

```text
role_based_ia.md
└─ 권한별 메뉴 구조, 데이터 접근 범위, 역할별 데이터 해석 차이

page_feature_outline.md
└─ 페이지별 주요 기능, 사용자 액션, Dashboard drill-down 흐름

page_layout_outline.md
└─ 페이지별 1차 레이아웃, 화면 영역, UI 블록

page_data_requirements.md
└─ 각 페이지에 필요한 데이터 필드, API/Mock 데이터 기준

page_data_requirements_checklist.md
└─ 요구사항명세서 F-ID가 현재 어느 문서/페이지로 흡수됐는지 추적
```
