# Frontend 구현 현황 점검 초안

## 1. 문서 목적

이 문서는 설계 문서에 정리된 IA, 페이지 기능, 레이아웃, 데이터 요구사항이 실제 프론트엔드 코드에 어느 정도 구현되었는지 추적하기 위한 문서입니다.

현재 단계에서는 와이어프레임과 설계 피드백이 우선이므로, 구현 상태는 아직 본격 점검하지 않습니다. 추후 프론트엔드 화면 구현이 진행되면 이 문서를 기준으로 실제 파일, Mock 데이터, API 연동 여부를 확인합니다.

## 2. 체크 기준

| 상태 | 의미 |
|---|---|
| 미확인 | 아직 코드 확인 전 |
| 미구현 | 설계는 있으나 구현 없음 |
| 부분 구현 | 일부 UI 또는 Mock 데이터만 구현 |
| 구현 | 화면과 주요 기능 구현 |
| API 연동 | 실제 API와 연결됨 |

## 3. 페이지별 구현 현황 (v2 페이지 번호 기준)

| v2 번호 | 페이지 | 관련 설계 문서 | 관련 코드 파일 | 설계 반영 | UI 구현 | Mock 데이터 | API 연동 | 남은 작업 |
|---|---|---|---|---|---|---|---|---|
| 00 | Auth (Login / Password Reset Request) | page_feature_outline, page_layout_outline, data_specification | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 01 | Dashboard | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 02 | Inventory - SKU (List / Detail / Refill Modal) | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 03 | Inventory - Zone (Overview / Detail / Section Detail) | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 04 | Validity Tracking | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 05 | Alert List | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 06 | Alert Settings | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 07 | Operational Stats | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 08 | AI Monitoring Console (단일 페이지 / 5 패널) | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 09 | Account Profile | page_feature_outline, page_layout_outline, page_data_requirements | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 10 | User Management (List / Invite / Detail / Permission Assignment) | role_based_ia, page_layout_outline, data_specification | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |
| 11 | Company Management (List / Scope Management / Operator Assignment) | role_based_ia, page_layout_outline, data_specification | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 추후 점검 |

## 4. 추후 점검 방식

1. 실제 프론트엔드 라우트와 페이지 파일을 확인한다.
2. 각 페이지가 `page_layout_outline.md`의 화면 블록을 포함하는지 확인한다.
3. 각 페이지가 `page_data_requirements.md`의 데이터 필드를 Mock으로라도 표현하는지 확인한다.
4. Mock 데이터가 실제 API 응답 형태로 교체 가능한 구조인지 확인한다.
5. API 연동이 시작되면 엔드포인트, 응답 필드, 에러 상태를 추가한다.

## 5. 주의

`page_data_requirements_checklist.md`는 요구사항명세서 F-ID가 설계 문서에 반영되었는지 확인하는 문서입니다.

이 문서는 실제 프론트엔드 코드 구현 여부를 확인하는 문서입니다. 두 문서는 목적이 다르므로 분리해서 관리합니다.

