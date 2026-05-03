# 페이지 기능 및 Drill-down Outline

## 1. 문서 목적

이 문서는 IA에서 정의한 메뉴를 기준으로 각 페이지의 역할, 주요 기능, 사용자 행동, drill-down 흐름을 정리합니다.

- 권한별 메뉴 구조와 접근 범위는 `role_based_ia.md`에서 관리합니다.
- 화면 영역과 레이아웃 블록은 `page_layout_outline.md`에서 관리합니다.
- API 또는 Mock 데이터 필드는 `page_data_requirements.md`에서 관리합니다.

## 2. 기본 원칙

- Dashboard는 각 업무 페이지로 진입하는 요약 허브입니다.
- Inventory는 SKU 재고 목록을 담당합니다.
- SKU의 trend chart는 Inventory 리스트에서 SKU row를 클릭한 뒤 이동하는 상세 화면 또는 상세 창에서 확인합니다.
- Zone Detail은 Zone / Section 단위의 공간 기반 재고 상태와 현장 이벤트 확인을 담당합니다. Section이 현재 최소 공간 단위이며, Section 내부 하위 단위 단위는 1차 기준에서 제외합니다.
- Zone Detail의 이벤트 리스트는 Section을 선택한 뒤 열리는 상세 화면 또는 상세 창 안에서 확인합니다.
- 모든 재고 이벤트를 Alerts로 올리지 않습니다. 단순 입고, 출고, 수량 변경, picking, placing은 이력으로 조회하고, 사용자의 확인이나 조치가 필요한 경우만 Alerts로 승격합니다.
- 같은 페이지라도 사용자 권한에 따라 보이는 데이터 범위와 선택 가능한 Scope가 달라집니다.
- v2 페이지 번호 체계는 전체 권한의 페이지 카탈로그입니다. 실제 노출 메뉴는 역할과 Scope에 따라 달라집니다.
- B2B 계정 구조이므로 공개 회원가입은 두지 않고, Super Admin 또는 재고 운영 관리자가 계정을 초대/생성합니다.
- 로그인 ID는 이메일을 기준으로 합니다.

## 2.1 Auth / Account 기본 흐름

```text
00_auth
├─ Login
│  └─ 이메일 / 비밀번호 로그인
├─ Password Reset
│  └─ MVP에서는 관리자 재설정 요청 팝업
└─ First Login Setup
   └─ Post-MVP 후보 / MVP에서는 사용하지 않음

09_account_profile
└─ 좌측 하단 사용자 영역 클릭
   ├─ 이름 / 이메일 / 역할 / 접근 Scope 확인
   ├─ 비밀번호 변경
   └─ 언어 / 테마 후보 설정
```

공개 회원가입은 제공하지 않습니다. 계정 생성과 권한 부여는 `User Management`에서 처리하고, 사용자는 이메일 기반 계정으로 로그인합니다.

MVP의 비밀번호 찾기는 이메일 기반 재설정 링크가 아니라 관리자 재설정 요청으로 처리합니다. 사용자가 로그인 화면에서 `관리자에게 재설정 요청`을 누르면 이메일 입력 팝업이 열리고, 요청 이후 임시 비밀번호 발급 또는 초기화는 관리자가 처리합니다. 사용자는 임시 비밀번호로 로그인한 뒤 `09_account_profile`에서 비밀번호를 변경합니다. 이메일 기반 비밀번호 재설정 링크는 Post-MVP 확장으로 둡니다.

## 3. 권한별 업무 메뉴 기준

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

Super Admin
├─ User Management
└─ Company Management

AI / 시스템 모니터링 담당자
├─ AI / System Performance
└─ System Logs
```

현장 재고 관리자는 담당 창고가 1개 있고, 그 창고 안에서 접근 가능한 Zone을 봅니다. 접근 가능한 Zone은 전체일 수도 있고 일부일 수도 있습니다. 재고 운영 관리자는 할당된 고객사 안에서 여러 창고를 볼 수 있으며, 창고 전체 또는 특정 Zone 기준으로 내려가서 확인할 수 있습니다.

사이드바 표시명은 `Inventory > SKU List`, `Inventory > Zone Detail`로 둡니다. `SKU List`는 SKU 재고 목록 중심 화면이고, `Zone Detail`은 Zone/Section 기반 공간 상태 화면입니다. 즉 Inventory 안에 Zone 탭을 넣는 구조가 아니라, 같은 Inventory 그룹 아래 두 개의 메뉴를 두는 방식입니다.

## 4. Dashboard Drill-down

```text
Dashboard
├─ Validity 카드 / 리스트의 자세히 보기
│  └─ Validity Tracking / FEFO
├─ Inbound Top SKU / Outbound Top SKU 자세히 보기
│  └─ Inventory
├─ Capacity 카드 / 기준 대비 부족 항목 클릭
│  └─ Inventory 또는 Stock Watchlist
├─ Stock Watchlist 항목 클릭
│  └─ Inventory 또는 SKU 상세
├─ 특정 Zone 클릭
│  └─ Zone Detail
└─ 반복 위험 / 운영 흐름 카드
   └─ Operational Stats
```

| Dashboard 요소 | 이동 대상 | 목적 |
|---|---|---|
| Validity | Validity Tracking / FEFO | 유통기한/사용 가능 기간 위험 품목과 FEFO 우선순위 확인 |
| Inbound Top SKU | Inventory | 선택 기간 내 입고량 상위 SKU 확인 |
| Outbound Top SKU | Inventory | 선택 기간 내 출고량 상위 SKU 확인 |
| Capacity | Inventory 또는 Stock Watchlist | SKU별 기준 재고 대비 부족 SKU와 부족 수량 확인 |
| Stock Watchlist | Inventory 또는 SKU 상세 | 기준 재고 미달, 부족 수량, 반복 부족처럼 재고 운영자가 확인해야 하는 재고 중심 항목 확인 |
| Zone Summary | Zone Detail | 특정 Zone의 배치, 수량 상태, 최근 이벤트 확인 |
| 반복 위험 / 운영 흐름 | Operational Stats | 반복 부족, 빠른 소진, 발주 검토 근거 확인 |

## 5. Inventory

Inventory는 SKU 기준 재고 목록 화면입니다. Zone별 공간 구조를 보여주는 화면이 아니며, Zone/Section 단위 확인은 Zone Detail 메뉴에서 처리합니다.

### 주요 기능

- SKU ID 순서의 재고 리스트를 확인합니다.
- SKU별 현재 수량, 위치 요약, 상태를 목록으로 확인합니다.
- 검색, 필터, 정렬을 통해 특정 SKU를 찾습니다.
- SKU row를 클릭하면 SKU 상세 화면 또는 상세 창으로 이동합니다.
- SKU 상세에는 선택 SKU의 수량 변화 trend chart와 최근 입출고/수량 변경 이력이 표시됩니다.
- SKU checkbox를 선택하면 요청 액션 박스가 열리고, 현장 재고 관리자는 재고 운영 관리자에게 보충/발주 요청을 보낼 수 있습니다.
- SKU에서 Zone Detail로 바로 이동하는 연결은 1차 필수 범위가 아니라 추후 도입 포인트로 둡니다.

### Drill-down

```text
Inventory
├─ SKU row 클릭
│  └─ SKU 상세 화면 또는 상세 창
│     ├─ 수량 변화 trend chart
│     ├─ 최근 재고 이벤트
│     └─ 관련 Alert 후보
└─ SKU checkbox 선택
   └─ 보충/발주 요청 액션 박스
      └─ 재고 운영 관리자에게 요청 전송
```

### 권한별 차이

| 사용자 | Inventory 데이터 범위 | 주요 행동 |
|---|---|---|
| 현장 재고 관리자 | 담당 창고 안에서 접근 가능한 Zone의 SKU | SKU 확인, 수량 추이 확인, 보충/발주 요청 |
| 재고 운영 관리자 | 여러 창고 또는 선택 창고/Zone의 SKU | 전체 SKU 확인, 요청 검토, 운영 판단 |

SKU 소진 속도나 반복 부족 판단은 Inventory에서 직접 결론을 내기보다 Operational Stats에서 다룹니다. Inventory는 SKU 목록과 개별 SKU의 확인 화면에 가깝습니다.

## 6. Validity Tracking / FEFO

### 주요 기능

- 유통기한 임박/만료 재고를 D-day 기준 리스트로 확인합니다.
- FEFO 기준으로 먼저 처리해야 할 Lot/Batch를 정렬합니다.
- OCR 결과가 확정되지 않은 항목은 확인 필요 상태로 표시할 수 있습니다.
- 현재 장비 FastAPI는 촬영 이미지 JPEG를 제공하고, 업체 공유 분석 서버 응답은 이미지 업로드 후 `scan_id`, `mode`, `next_action`, `target_slot_id`, `read_success_count`, `read_fail_count` 같은 스캔 진행 상태와 다음 이동 지시값을 반환합니다.
- SKU ID, 날짜 텍스트, 수량은 화면상 필요한 판독 후보이지만, 실제 응답 필드로 내려오는지는 추가 확인이 필요합니다. confidence나 crop image도 별도 분석 서버 응답이 확정된 뒤 반영합니다.
- 요약 카드는 1차 필수 구성에서 제외하고, 리스트와 row 상세를 우선합니다.

### SKU / Lot / Batch 기준

- SKU ID는 “어떤 상품인가”를 식별하는 값입니다.
- Lot 번호 또는 Batch ID는 같은 SKU 안에서 생산/입고 묶음을 구분하는 값입니다.
- 유통기한은 SKU 단독 값이 아니라 Lot/Batch에 귀속되는 값입니다.
- 따라서 같은 SKU라도 여러 Lot/Batch가 있으면 유통기한이 여러 개 존재할 수 있습니다.
- Validity Tracking의 row는 장기적으로 `SKU + Lot/Batch + expiryDate` 단위로 보는 것이 맞습니다.
- FEFO는 SKU 기준으로 출고 대상 상품을 찾고, 해당 SKU의 Lot/Batch 목록 중 유통기한이 가장 빠른 묶음부터 우선 처리하도록 판단합니다.
- SKU Detail에서는 단일 유통기한을 확정값처럼 보여주기보다 nearest expiry, D-30/D-7 수량, Lot/Batch별 유통기한 목록으로 요약합니다.

### Drill-down

```text
Validity Tracking / FEFO
└─ 임박 Lot/Batch row 클릭
   └─ 유통기한 상세 화면 또는 상세 창
      ├─ SKU ID / Lot 또는 Batch ID
      ├─ 유통기한 / D-day
      ├─ 위치 요약
      ├─ 관련 이미지 후보
      └─ 수동 보정
```

## 7. Zone Detail

Zone Detail은 SKU 수량 목록이 아니라 특정 Zone 안에서 재고가 어느 Section에 배치되어 있는지 확인하는 공간 기반 화면입니다.

### 주요 기능

- 2D Zone Layout으로 Zone, Section 단위의 재고 상태를 확인합니다.
- 1차 구현은 3D가 아니라 2D 렌더링을 기준으로 합니다.
- 1차 구현의 가장 작은 클릭 단위는 Section입니다. Zone 안에 여러 Section을 보여주고, Section을 선택해 상세로 들어갑니다.
- 2D Layout에는 Section별 상태 색상, SKU ID 또는 SKU 개수처럼 최소 정보만 표시합니다.
- Section을 클릭하면 해당 Section의 SKU 목록, SKU 이름, 수량 상태, 유통기한 위험, 최근 재고 이벤트 리스트가 표시되는 상세 화면 또는 상세 창으로 이동합니다.
- Section 상세의 이벤트 row를 클릭하면 해당 시점의 CCTV 또는 촬영 snapshot을 확인합니다.
- 단순 입고/출고/수량 변경, picking, placing은 Section 상세의 이벤트 이력으로 조회합니다.
- 이상 행동, 비정상 접근, 도난 의심, 장비 이상처럼 확인이나 조치가 필요한 이벤트는 Alerts로 연결합니다.

### Drill-down

```text
Zone Detail
├─ Zone / Section 선택
│  └─ Section 상세 화면 또는 상세 창
│     ├─ 배치 SKU 목록
│     ├─ SKU 이름 / 현재 수량 / 상태
│     ├─ 유통기한 위험
│     ├─ 최근 재고 이벤트 리스트
│     └─ 관련 Alert
└─ Section 상세의 이벤트 row 클릭
   └─ 이벤트 상세
      ├─ eventType: inbound / outbound / count_change / picking / placing / abnormal
      ├─ beforeQty / afterQty / qtyDelta
      └─ snapshot
```

### 권한별 차이

| 사용자 | Zone Detail 데이터 범위 | 화면 해석 |
|---|---|---|
| 현장 재고 관리자 | 담당 창고 안에서 접근 가능한 Zone / Section | 현장 배치와 조치 필요 여부 확인 |
| 재고 운영 관리자 | 여러 창고, 창고 전체, 특정 Zone | 여러 창고/Zone의 상태를 비교하고 현장 대응을 감독 |
| AI / 시스템 모니터링 담당자 | 장비/카메라 상태 확인 맥락에서 참조 가능 | 재고 판단이 아니라 수집 위치와 장애 맥락 확인 |

## 8. Alerts

Alerts는 사용자가 확인하거나 조치해야 하는 이벤트를 모아 보는 페이지입니다.

### Alert 대상

```text
현장 재고 관리자 Alerts
├─ 재고 부족
├─ 유통기한 임박
├─ 장비 이상
└─ 이상 행동

재고 운영 관리자 Alerts
├─ 재고 부족
├─ 유통기한 임박
├─ 장비 이상
└─ 이상 행동
```

OCR 확인 필요는 분석 서버 응답과 운영 플로우가 확정된 뒤 별도 Alert 유형으로 승격할 수 있는 후보로 둡니다. 1차 Alert 유형은 위 4가지를 기준으로 합니다.

### 상태 / 우선순위

```text
Alert status
├─ pending
├─ in_process
├─ completed
└─ cancelled

Alert priority
├─ low
├─ medium
├─ high
└─ critical
```

표시 문구는 화면에서 `미확인`, `처리중`, `해결완료`, `취소됨`처럼 한국어로 보여줄 수 있습니다.

### Alert Settings

```text
Alert Settings
├─ 재고 부족 기준
│  ├─ SKU별 기준
│  ├─ Section별 점유율 기준
│  └─ 기본 임계값
├─ 유통기한 임박 기준
│  └─ D-day 기준
├─ 장비 이상 기준
│  ├─ heartbeat 지연
│  ├─ stream 끊김
│  └─ 데이터 수집 지연
└─ 이상 행동 기준
   └─ abnormal confidence / 처리 필요 여부
```

부족 재고 기준은 단순히 `0개 도달`만으로 보지 않습니다. SKU마다 보관 방식과 필요 재고가 다르므로, 1차 기준은 SKU별 안전 재고 / 위험 재고 기준을 우선합니다. Section 점유율은 부족 판단의 주 기준이 아니라 Zone Detail에서 공간 상태를 보조적으로 이해하기 위한 표시값으로 둡니다.

### 하드웨어 알림 예시

```text
현장 장비 이상
   ├─ 담당 Zone 카메라 꺼짐
   ├─ 카메라 스트림 끊김
   ├─ 스캔 장비 연결 끊김
   └─ 데이터 수집 지연

운영 관리자는 위 알림에 더해 현장 조치 지연 / 미처리 알림을 감독 관점으로 확인합니다.
```

### Drill-down

```text
Alerts
└─ Alert row 클릭
   └─ Alert 상세 화면 또는 상세 창
      ├─ 발생 위치
      ├─ 관련 SKU
      ├─ before / after 수량
      ├─ detectedAction
      ├─ snapshot
      └─ 처리 상태
```

Motion Detection은 별도 업무 페이지로 분리하지 않고 Alerts의 근거 정보로 사용합니다. picking, placing은 일반 이벤트로 Zone Detail의 Section 상세에 남기고, abnormal 행동은 Alerts에 노출합니다.

## 9. Operational Stats

Operational Stats는 재고 운영 관리자가 반복 부족, 빠른 소진, 출고 흐름, 현장 요청을 보고 발주 또는 보충 판단을 하는 운영 분석 페이지입니다.

### 주요 기능

- 입고 Top 3, 출고 Top 3을 확인합니다.
- 부족 재고 Top 3을 확인합니다.
- 유통기한이 짧은 품목 Top 3 또는 유통기한이 얼마 남지 않은 품목 Top 3을 확인합니다.
- 반복 부족 SKU와 빠르게 소진되는 SKU를 확인합니다.
- 현장 재고 관리자가 보낸 최근 요청 사항을 확인합니다.
- 현장 요청 사항의 자세히 보기 버튼을 통해 요청 사항 리스트로 이동합니다.
- 발주 신청 버튼을 통해 발주 품목 화면으로 이동합니다.
- MVP에서 발주 신청 버튼은 실제 발주 API를 호출하지 않는 placeholder입니다. 추후 외부 발주 API가 준비되면 같은 화면에서 연동합니다.
- AI 보고서 생성 버튼을 통해 보고서 생성 플로우로 연결합니다.
- 1차 구현에서는 시계열 예측을 제외하고, rule-based 기준과 수치 기반 판단을 우선합니다.
- 추후 예측 모델이 준비되면 재고 변화 예측과 발주 추천으로 확장할 수 있습니다.

### Drill-down

```text
Operational Stats
├─ in top 3 / out top 3 / 부족 재고 top 3 클릭
│  └─ SKU별 비교 차트 또는 품목 상세
├─ 현장 관리자 최근 요청사항 자세히 보기
│  └─ 요청 사항 리스트
├─ 발주 신청
│  └─ 발주 품목
└─ AI 보고서 생성
   └─ 보고서 생성 / 다운로드 후보
```

## 10. AI / System Performance

AI / System Performance는 AI / 시스템 모니터링 담당자의 독립 콘솔 화면입니다.

```text
AI / System Performance
├─ camera_id
├─ stream_status
├─ last_heartbeat
├─ fps
├─ latency_ms
├─ mqtt_timeout
└─ error_log
```

재고 관리자 화면의 Alerts와 같은 원천 이벤트를 참조할 수 있지만, 이 화면은 조치 업무보다 장비, 모델, 수집 품질 확인에 초점을 둡니다.

## 11. System Logs

System Logs는 AI / 시스템 모니터링 담당자가 서버, 장비, 모델, 연동 오류를 확인하는 기술 로그 화면입니다.

운영 관리자의 Alerts와 같은 사건에서 파생될 수 있으나, 사용자 목적이 다르므로 직접 연결을 필수로 두지 않습니다. 운영 관리자는 조치할 Alert를 보고, 모니터링 담당자는 원인 분석용 System Logs를 봅니다.
