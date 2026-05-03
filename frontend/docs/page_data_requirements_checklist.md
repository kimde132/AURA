# 페이지 데이터 요구사항 체크리스트

## 0. 페이지/권한 분류 핵심 기준

페이지는 역할별로 따로 만들지 않고, 동일한 페이지를 사용하되 **권한별로 선택 가능한 Scope 드롭다운과 데이터 범위를 제한**합니다.

| 항목 | 정리 |
|---|---|
| 페이지 분리 여부 | 페이지는 역할별로 따로 만들지 않음 |
| 구현 방향 | 동일 페이지를 사용하되, 권한별로 선택 가능한 Scope 드롭다운을 제한 |
| 운영 관리자 | 할당된 고객사 내부에서 지점/창고/Zone 선택 |
| 현장 재고 관리자 | 배정된 창고 또는 Zone 범위만 선택 |
| 슈퍼어드민 | 고객사부터 선택 가능 |

기준 문장:

> 같은 페이지를 사용하되, 사용자의 역할과 할당 Scope에 따라 선택 가능한 고객사/지점/창고/Zone 범위를 제한한다.

> 운영자 화면은 전체 로그나 AI 성능 수치보다, 운영자가 확인하거나 조치해야 하는 결과 알림 중심으로 구성한다.

## 0.1 운영자용 알림 분류 기준

운영/현장 관리자에게 보여줄 알림은 개발자용 시스템 로그 전체가 아니라, 실제 현장 조치나 운영 판단에 영향을 주는 이벤트만 대상으로 합니다.

### 운영자에게 숨기는 로그 예시

```text
INFO camera frame received
DEBUG mqtt message parsed
INFO model inference completed
WARN latency 130ms
```

### 운영자에게 보여줄 알림 예시

| 유형 | 운영자에게 보이는 알림 예시 | 이유 |
|---|---|---|
| 재고 문제 | 재고 부족 경고: A-1 선반 아스피린 5개 미만 | 바로 보충/확인 필요 |
| 유통기한 | 유통기한 임박: 타이레놀 D-3 | 폐기/우선 출고 판단 필요 |
| OCR 문제 | OCR 확인 필요: 소독솜 유통기한 인식 실패 | 관리자가 직접 값 확인/수정 필요 |
| 카메라 장애 | A Zone 카메라 연결 끊김 | 해당 Zone 재고 인식 신뢰도 저하 |
| 데이터 수집 실패 | 최근 10분간 A Zone 재고 데이터 미수집 | 대시보드 수치가 최신이 아닐 수 있음 |
| 비정상 접근 | B Zone 야간 미등록 접근 감지 | 보안/재고 이상 확인 필요 |
| 장비 장애 | 플로터 스캔 중단: C Zone 스캔 실패 | 자동 재고조사 누락 가능 |
| 동기화 실패 | 재고 변경 이력 서버 반영 실패 | 실제 재고와 시스템 재고 불일치 가능 |

### 운영자 알림과 시스템 로그의 차이

| 대상 | 표시 방식 |
|---|---|
| 운영 관리자 | `A Zone 카메라 연결 끊김 - 최근 재고 인식 불가` |
| 시스템 로그 | `camera_id=oakd-a-01, status=DISCONNECTED, last_heartbeat=..., mqtt_timeout=true` |

### 운영자용 Alert 포함 기준

| 기준 | 설명 |
|---|---|
| 재고 판단 영향 | 재고 수량 판단에 영향을 주는가? |
| 유통기한/FEFO 영향 | 유통기한 또는 FEFO 판단에 영향을 주는가? |
| 현장 조치 필요 | 현장 작업자나 관리자가 직접 확인/조치해야 하는가? |
| 데이터 신뢰도 영향 | 특정 Zone/창고의 데이터 신뢰도를 떨어뜨리는가? |
| 보안/비정상 접근 | 무단 접근, 비정상 접근, 도난 의심과 관련 있는가? |

핵심 기준:

```text
운영/현장 관리자 화면:
"그래서 내가 뭘 확인하거나 조치해야 하지?" 중심

AI/시스템 담당자 화면:
"왜 실패했지? 어떤 장비/모델/로그가 문제지?" 중심
```

## 0.2 현재 Dashboard 기준 추후 수정 대상

현재 Dashboard의 운영 지표 방향을 기준으로, 아래 항목을 다른 페이지의 데이터/권한/화면 구성과 계속 동기화합니다.

| 구분 | 현재 차이점/주의점 | 추후 수정 방향 | 영향 페이지 |
|---|---|---|---|
| Dashboard 신규 지표 | Inbound / Outbound는 현재 요구사항 ID에 명확히 매핑되어 있지 않음 | 입고/출고 이벤트, 수량, 건수, Top Items에 대한 요구사항 ID 또는 데이터 명세 추가 | Dashboard, Inventory, Operational Stats |
| 기존 Dashboard KPI 이동 | 기존 Dashboard의 F-021 KPI는 재고 정확도, FEFO 준수율, AI 정확도, 운영 효율 중심이었음 | 메인에서는 제외하고 운영 판단 지표는 Operational Stats, AI/장비 성능은 AI Monitoring Console로 분리 | Dashboard, Operational Stats, AI Monitoring Console |
| AI 지표 중복 | Detection accuracy, OCR accuracy, FPS/Latency가 운영 지표와 AI 성능 지표에 중복될 수 있음 | 운영 효율 지표는 Operational Stats, 모델/장비 성능 지표는 AI Monitoring Console로 분리 | Operational Stats, AI Monitoring Console |
| AI 담당자 역할 | 현재 상황에서는 AI 모니터링 담당자가 재고 운영 사용자와 별도 역할임 | 재고 화면과 분리된 독립 콘솔 기준으로 유지 | AI Monitoring Console, System Logs |
| Detection 정확도 번호 | F-034와 F-037이 모두 Detection 정확도 성격으로 보임 | 요구사항 명세 원문에서 번호/명칭 중복 여부 확인 | AI Monitoring Console |
| 권한 범위 | 페이지 접근 가능 여부뿐 아니라 데이터 조회 범위 정의가 필요함 | 역할 + 고객사/지점/창고/Zone/Section 범위 기반으로 확장 | 전체 페이지 |
| 페이지 분리 여부 | 역할별로 별도 페이지를 만들면 중복 구현이 커짐 | 동일 페이지를 유지하고 권한별로 선택 가능한 Scope 드롭다운만 제한 | 전체 페이지 |
| 고객사 선택 권한 | 운영 관리자와 슈퍼어드민의 고객사 선택 권한 구분 필요 | 운영 관리자는 할당 고객사 내부 조회, 슈퍼어드민은 고객사 선택 가능 구조로 검토 | Dashboard, Account, Permission |
| 사진/영상 데이터 | OCR, Zone Detail, 행동 이벤트, AI Monitoring은 이미지/영상 데이터 의존도가 높음 | 원본 이미지, 분석 서버 스캔 응답, before/after, stream 여부를 페이지별로 명시. crop은 제공 여부 확인 후 반영 | Validity, Zone Detail, Alerts, AI Monitoring |
| Alert 기준 | Dashboard에서 Alert/Watchlist를 보여주지만 어떤 이벤트를 Alert로 볼지 지속 확인 필요 | 재고 부족, 유통기한, FEFO 위반, OCR 실패, 비정상 접근, 시스템 장애 중 메인 노출 기준 확정 | Dashboard, Alerts, System Logs, Validity |
| 기간/비교 기준 | Dashboard의 기간 필터와 비교 문구 기준 유지 필요 | Today/1 Week/1 Month/Custom 선택 시 비교 기준을 직전 동일 기간 또는 어제 마감 기준으로 관리 | Dashboard, Operational Stats |
| 생산성 지표 제외 | 목표 입출고량, 평균 처리량, 최대 처리량, PPM/PPH는 창고 재고조사 관점과 맞지 않음 | 메인 대시보드에서 제외하고 현재 재고 상태/입출고 흐름/알림 중심으로 구성 | Dashboard |

## 1. 문서 목적

이 문서는 요구사항명세서의 F-ID 요구사항이 현재 IA, 페이지 기능, 레이아웃, 데이터 요구사항 문서에 어떻게 흡수되었는지 추적하기 위한 체크리스트입니다.

이 문서는 새로운 화면 설계 문서가 아니라, 기존 요구사항과 현재 설계 문서 사이의 매핑을 확인하는 기준 문서입니다.

## 2. 문서 매핑 기준

| 문서 | 역할 |
|---|---|
| `role_based_ia.md` | 권한 / 메뉴 / 접근 범위 |
| `page_feature_outline.md` | 페이지 역할 / 주요 기능 / drill-down 흐름 |
| `page_layout_outline.md` | 페이지별 1차 레이아웃 / 화면 영역 / UI 블록 |
| `page_data_requirements.md` | 페이지별 데이터 필드 / API 또는 Mock 기준 |
| `page_data_requirements_checklist.md` | 요구사항명세서 F-ID 반영 위치 추적 |

## 3. 체크 상태 기준

| 상태 | 의미 |
|---|---|
| 반영 | 현재 문서에 명확히 반영됨 |
| 부분 반영 | 방향은 반영됐지만 데이터나 세부 기준 보완 필요 |
| 구조 변경 | 기존 요구사항이 현재 IA에서 다른 페이지나 기능으로 흡수됨 |
| 보류 | Post-MVP 또는 정책 확인 후 반영 |
| 추가 필요 | 현재 문서에 아직 별도 항목이 부족함 |

## 4. 요구사항 반영 매핑

`현재 반영 위치`는 기능/페이지 기준이고, `주요 반영 문서`는 실제 설명이나 데이터가 들어간 문서 기준입니다.

| F-ID / 항목 | 기존 요구사항 성격 | 현재 반영 위치 | 주요 반영 문서 | 반영 상태 | 보완 필요 |
|---|---|---|---|---|---|
| F-001 | 유통기한 결과 조회 | Validity Tracking / FEFO | data, layout | 부분 반영 | 원본 이미지, 분석 서버 스캔 응답 반영. 실제 유통기한 텍스트 결과 필드 확인 필요 |
| F-002 | 저신뢰 OCR 결과 조회 | Validity Tracking / FEFO, Alerts, AI Console | feature, data | 부분 반영 | read_success_count/read_fail_count는 반영. 저신뢰도 confidence 제공 여부 확인 필요 |
| F-003 | 위험 SKU 분류 | Validity Tracking / FEFO | data | 반영 | 위험 기준 확정 필요 |
| F-004 | 유통기한 임박 Alert | Alerts, Dashboard, Validity Tracking / FEFO | feature, data | 반영 | Alert 상태값 확정 필요 |
| F-005 | 만료 SKU 경고 | Alerts, Validity Tracking / FEFO | feature, data | 반영 | 폐기/격리 액션 여부 |
| F-006 | FEFO 준수율 | Validity Tracking / FEFO, Operational Stats | data | 부분 반영 | 기간별 FEFO 계산 기준 |
| F-007 | FEFO 위반 현황 | Validity Tracking / FEFO | data | 부분 반영 | 위반 상세 데이터 보강 |
| F-008 | FEFO 위반 감지/Alert | Alerts, Validity Tracking / FEFO | feature, data | 부분 반영 | Alert 승격 기준 |
| F-009 | ROI별 FEFO 준수율 | Validity Tracking / FEFO | data | 부분 반영 | ROI/Section 매핑 필요 |
| F-010 | SKU별 재고 현황 | Inventory, Dashboard | feature, data, layout | 반영 | Top SKU 리스트 보강 |
| F-011 | Section별 배치 현황 | Zone Detail, Inventory | feature, data, layout | 부분 반영 | 2D layout 좌표, Section 구조. Section이 최소 단위이며 Section 내부 하위 단위는 1차 기준에서 제외 |
| F-012 | 접근 이벤트 전/후 재고 변화 | Zone Detail, Alerts | feature, data, layout | 부분 반영 | snapshot, before/after 수량 연결 |
| F-013 | 재고 소모량/소진 추이 | Operational Stats | data, layout | 부분 반영 | depletionRate, expectedDepletionDays |
| F-014 | 최근 재고 변화 이력 | Inventory, Zone Detail, System Logs | feature, data | 부분 반영 | 운영 이력과 원본 로그 분리 |
| F-015 | 재고 부족 경고 | Dashboard, Inventory, Alerts | feature, data | 반영 | 부족/위험 기준 확정 필요 |
| F-016 | 접근 이벤트 전/후 재고 변화 기록 및 출고 빈도 분석 | Zone Detail, Dashboard, Operational Stats | feature, data, layout | 부분 반영 | 재고 변화 기록과 출고 빈도 분석의 표시 위치 구분 |
| F-017 | 수동 재고 보정 | Inventory | data, layout | 부분 반영 | 승인/검토 상태 |
| F-018 | Zone별 접근 빈도 | Zone Detail, Operational Stats | feature, layout | 구조 변경 | 독립 지표보다 Alert/운영 분석에 흡수 |
| F-019 | 일/주/月 종합 운영 통계 | Operational Stats | feature, data, layout | 반영 | 메뉴명 확정 필요 |
| F-020 | 이벤트 로그 | Zone Detail, Alerts, System Logs | feature, data | 부분 반영 | 조회 이벤트와 조치 Alert 분리 |
| F-021 | KPI 산출 | Operational Stats, KPI/Efficiency 후보 | ia, feature | 구조 변경 | Dashboard에서 제외, 운영 분석으로 이동 |
| F-022 | 자동화 전/후 비교 | Operational Stats | checklist | 보류 | Post-MVP |
| F-023 | AI 성능 비교 | AI / System Performance | ia, data, layout | 부분 반영 | 운영 KPI와 분리 |
| F-024 | 소비 패턴 분석/부족 예측 | Operational Stats | pending, data | 보류 | 1차는 소진 속도 수치 중심 |
| F-025 | 이상행동 감지 | Alerts, Zone Detail, AI Console | ia, feature, data | 구조 변경 | Motion Detection을 Alert 유형으로 흡수 |
| F-026 | 자동 발주 문서 생성 | Operational Stats 확장 | pending, data | 보류 | 발주 요청/승인 이후 확장 |
| F-027 | 발주 승인 워크플로 | Operational Stats 확장 | pending, data | 보류 | MVP 포함 여부 결정 필요 |
| F-028 | 사람 객체 탐지 | AI Console, Zone Detail | data | 부분 반영 | personId, boundingBox 등 세부 필드 |
| F-029 | Zone 진입/이탈 감지 | Zone Detail, Alerts | data | 부분 반영 | entryAt, exitAt, dwellTime |
| F-030 | ROI 접근 판별 | Zone Detail, Alerts, AI Console | data | 부분 반영 | roiId, sectionId 연결 |
| F-031 | 이탈 후 재고 변화 산출 | Zone Detail, Alerts | data | 부분 반영 | before/after snapshot |
| F-032 | 보충/피킹 판단 | Zone Detail, Operational Stats | pending, data | 부분 반영 | picking/placing/abnormal 기준 |
| F-032+ | 모션 패턴 기반 보충/피킹 판단 | AI Console, Zone Detail, Alerts | pending, data | 보류 | MediaPipe 기반 모션 패턴을 MVP에 포함할지 결정 필요 |
| F-033 | FEFO 준수 여부 판단 | Validity Tracking / FEFO, Alerts | feature, data | 부분 반영 | F-032 보충 행동 감지 후 FEFO 위반 Alert 연결 |
| F-034 | Detection 정확도 | AI / System Performance | data | 부분 반영 | F-037과 중복 여부 확인 |
| F-035 | MediaPipe Pose 모션 감지 | AI Console, Alerts | ia, feature | 구조 변경 | 운영자 메뉴에서는 Alert 유형으로 흡수 |
| F-036 | OCR 정확도 | AI / System Performance, Validity Tracking / FEFO | data | 부분 반영 | read_success_count/read_fail_count는 반영. confidence/crop 제공 여부 확인 필요 |
| F-037 | Detection 정확도 시각화 | AI / System Performance | data | 부분 반영 | F-034와 중복 여부 확인 |
| F-038 | FPS/Latency | AI / System Performance, System Logs | data | 반영 | 운영자에게는 Alert로 요약 |
| F-039 | 장비 Telemetry | AI Console, Zone Detail 요약, Alerts | feature, data | 부분 반영 | 원본 telemetry와 운영 Alert 분리 |
| F-040 | 계정 생성/수정/비활성화 | Account / Permission | ia, data | 부분 반영 | 별도 화면/권한 정책 필요 |
| F-041 | 구역 권한 설정 | Account / Permission, IA | ia, data | 부분 반영 | Zone 권한 배정 UI 필요 |
| F-042 | 로그인/비밀번호/JWT | Login / Account / System Logs | data | 부분 반영 | 인증 로그와 계정 관리 분리 |
| H-001 | OAK-D 데이터 수집 | AI Console, Zone Detail 요약 | data | 부분 반영 | camera_id, stream_status, heartbeat |
| H-002 | Plotter 이동 | AI Console, Zone Detail | data | 부분 반영 | 현재 위치, 목표 위치, scanStatus |
| H-003 | 스케줄 순찰 | Post-MVP | checklist | 보류 | 스케줄/실행/완료 상태 |

## 5. 부분 반영 항목 보완 방향

| 영역 | 현재 상태 | 추가 필요 데이터 |
|---|---|---|
| Dashboard | Inbound/Outbound/Expiring Soon/Alert 방향 반영 | comparisonRange, topInboundSkuList, topOutboundSkuList, selectedPeriodTotal |
| Inventory | SKU 수량/위치/안전 재고 반영 | changeHistory, reviewStatus, outboundFrequency |
| Validity / FEFO | 임박/OCR/FEFO 방향 반영 | originalImageUrl, scan_id, mode, next_action, target_slot_id, read_success_count, read_fail_count, fefoViolationId |
| Zone Detail | 공간 기반 재고 확인으로 재정의 | layoutId, sectionId, x, y, width, height, snapshotUrl |
| Alerts | 조치 필요 이벤트 중심으로 반영 | alertId, alertType, severity, status, assigneeId, resolvedAt |
| Motion Detection | 독립 메뉴 대신 Alert 유형으로 흡수 | detectedAction, confidence, eventId, beforeQty, afterQty, qtyDiff |
| Operational Stats | 운영 분석 방향 반영 | depletionRate, expectedDepletionDays, ruleId, threshold, reasonCode |
| AI / System | 별도 콘솔 방향 반영 | cameraId, modelVersion, rawImageUrl, falsePositive, falseNegative |
| System Logs | 원본 로그 추적 방향 반영 | linkedEventId, linkedAlertId, requestId, stackTrace |
| Account / Permission | IA에는 반영 | userId, role, assignedWarehouseId, assignedZoneIds, permissionLevel |
| 발주/승인 | 확장 기능으로 반영 | orderRequestId, requestedQty, approvalStatus, apiStatus |

## 6. 체크리스트 개선 방향

이 체크리스트는 기존 요구사항을 현재 IA에 맞춰 다시 쓰는 문서가 아니라, 기존 요구사항이 현재 어느 페이지와 데이터 구조에 반영됐는지 추적하는 문서로 유지합니다.

특히 아래 항목은 기존 요구사항명과 현재 메뉴명이 다를 수 있으므로 매핑이 필요합니다.

| 기존 명칭 | 현재 정리 방향 |
|---|---|
| 행동 이벤트 / 이상 행동 감지 | 운영자 화면에서는 Alerts / Operational Stats에 흡수, AI Console에서는 탐지 품질 확인 |
| Comprehensive Stats | Operational Stats |
| KPI Stats | 운영 KPI는 Operational Stats, AI 성능은 AI Monitoring Console |
| System Logs | 운영자는 Alerts 요약, 모니터링 담당자는 원본 System Logs |
| Area Detail | Zone Detail |

## 7. 다음 작업

- F-ID별 반영 상태를 실제 화면 설계 완료 후 다시 갱신한다.
- `page_layout_outline.md`의 화면 영역과 `page_data_requirements.md`의 데이터 필드를 서로 대조한다.
- `부분 반영` 항목은 데이터 필드 또는 레이아웃 블록이 추가되면 `반영`으로 변경한다.
- `보류` 항목은 MVP 포함 여부가 결정되면 별도 섹션으로 이동한다.


