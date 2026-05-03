# Frontend Docs

이 폴더는 AURA 재고 확인 및 자동화 시스템의 IA, 페이지 구성, 화면 레이아웃, 운영 지표, 데이터 요구사항, 요구사항 반영 상태를 정리하는 문서 모음입니다.

## 문서 역할

| 문서 | 역할 | 주로 확인할 내용 |
|---|---|---|
| [role_based_ia.md](./role_based_ia.md) | 권한 / 메뉴 / 접근 범위 | 사용자 권한별 메뉴 트리, 데이터 Scope, 역할별 화면 차이 |
| [page_feature_outline.md](./page_feature_outline.md) | 페이지 역할 / 주요 기능 / drill-down 흐름 | 각 페이지가 왜 필요한지, 어떤 기능을 담당하는지, Dashboard에서 어디로 이동하는지 |
| [page_layout_outline.md](./page_layout_outline.md) | 페이지별 1차 레이아웃 / 화면 영역 / UI 블록 | 상단 필터, 요약 카드, 테이블, 상세 패널, Timeline 등 화면 구성 |
| [metric_definitions.md](./metric_definitions.md) | 지표 / 상태 판정 / 운영 기준 | Capacity, Target Qty, 상태 색상, 알림 기준, 재고 데이터와 모니터링 데이터 분리 기준 |
| [page_data_requirements.md](./page_data_requirements.md) | 페이지별 데이터 필드 / API 또는 Mock 기준 | 각 페이지 구현에 필요한 데이터 그룹, 필드, 데이터 출처 |
| [wireframe_data_specification.md](./wireframe_data_specification.md) | v2 페이지 기반 화면/흐름 설명 | v2 페이지 번호 체계 기준으로 화면 목적, UI 블록, drill-down 흐름을 정리 |
| [data_specification.md](./data_specification.md) | 백엔드 전달용 v2 데이터 명세 | v2 페이지 번호 체계 기준으로 프론트가 필요로 하는 데이터 그룹과 API 후보를 정리 |
| [page_data_requirements_checklist.md](./page_data_requirements_checklist.md) | 요구사항명세서 F-ID 반영 위치 추적 | 기존 요구사항이 현재 어떤 페이지/문서에 흡수됐는지 |
| [pending_design_decisions.md](./pending_design_decisions.md) | 임시 설계 기준 확인 문서 | 아직 팀/멘토링에서 확정해야 하는 기준 |
| [implementation_status.md](./implementation_status.md) | 프론트엔드 구현 현황 점검 | 실제 코드 구현, Mock 데이터, API 연동 상태 |

## 버전 보관 기준

```text
frontend/docs/V0
└─ 초기 요구사항/기술 명세 보관

frontend/docs/V1
├─ 기존 11장 wireframe 이미지와 공유 산출물 보관
├─ data_specification_v1_wireframe.md
├─ wireframe_data_specification_v1.md
├─ page_feature_outline_v1.md
├─ page_layout_outline_v1.md
└─ page_data_requirements_v1.md

frontend/docs/*.md
└─ 현재 v2 기준 문서
```

루트의 문서는 v2 기준으로 유지합니다. 기존 11장 이미지 기준 문서가 필요하면 `V1/`의 보관본을 확인합니다.

## v2 페이지 번호 체계

v2 번호 체계는 모든 권한의 화면을 합친 전체 페이지 카탈로그입니다. 실제 사용자가 열람할 수 있는 페이지는 `role_based_ia.md`의 역할과 Scope 기준에 따라 달라집니다.

```text
00_auth
├─ 00-1_login
├─ 00-2_password_reset
└─ 00-3_first_login_setup (Post-MVP 후보 / MVP 제외)

01_dashboard
├─ 01-1_dashboard_field_manager
└─ 01-2_dashboard_ops_manager

02_inventory_sku
├─ 02-1_sku_list
├─ 02-2_sku_detail
└─ 02-3_refill_request_modal

03_zone
├─ 03-1_zone_overview_all_zones
├─ 03-2_zone_detail_selected_zone
└─ 03-3_section_detail

04_validity_tracking
05_alert_list
06_alert_settings
07_operational_stats
08_ai_monitoring_console
09_account_profile

10_user_management
├─ 10-1_user_list
├─ 10-2_invite_user
├─ 10-3_user_detail
└─ 10-4_permission_assignment

11_company_management
├─ 11-1_company_list
├─ 11-2_company_scope_management
└─ 11-3_operator_assignment
```

현장 재고 관리자, 재고 운영 관리자, Super Admin, AI/시스템 모니터링 담당자는 같은 전체 카탈로그 안에서도 서로 다른 메뉴와 페이지를 봅니다. 번호는 Figma/wireframe 정리용 기준이고, 실제 노출 범위는 IA 문서를 우선합니다.

## 문서 읽는 순서

1. `role_based_ia.md`에서 권한별 메뉴와 접근 범위를 먼저 확인합니다.
2. `page_feature_outline.md`에서 각 페이지의 역할과 이동 흐름을 확인합니다.
3. `page_layout_outline.md`에서 화면에 어떤 영역이 들어가는지 확인합니다.
4. `metric_definitions.md`에서 Capacity, Target Qty, 상태 판정, 알림 기준처럼 여러 화면에서 반복되는 운영 지표 기준을 확인합니다.
5. `page_data_requirements.md`에서 필요한 데이터 필드를 확인합니다.
6. `wireframe_data_specification.md`에서 v2 페이지 번호 체계 기준의 화면별 설명을 확인합니다.
7. `page_data_requirements_checklist.md`에서 요구사항명세서의 F-ID가 빠지지 않았는지 대조합니다.
8. 구현이 진행되면 `implementation_status.md`에서 실제 코드 반영 상태를 점검합니다.

## 작성 원칙

- IA 문서에는 권한과 메뉴 구조를 적고, 페이지 내부 레이아웃을 상세히 적지 않습니다.
- Feature 문서에는 페이지 역할과 기능 경계를 적고, API 필드 목록을 길게 적지 않습니다.
- Layout 문서에는 화면 영역과 UI 블록을 적고, 요구사항 F-ID 추적은 하지 않습니다.
- Metric 문서에는 여러 화면에서 반복 사용되는 지표 공식, 상태 판정 기준, 화면 표시 용어를 모읍니다.
- Data 문서에는 데이터 그룹과 필드를 적고, 화면 설명은 최소화합니다.
- Wireframe data specification 문서에는 v2 페이지 번호 체계를 기준으로 백엔드 담당자가 이해해야 하는 화면 요소와 drill-down 흐름을 설명합니다.
- `page_data_requirements.md`는 내부 설계용 필드 카탈로그입니다. 필드 후보와 페이지별 필요한 데이터 그룹을 넓게 관리합니다.
- `data_specification.md`는 백엔드 전달용 명세입니다. v2 페이지를 구현하기 위해 우선 필요한 데이터 그룹, 화면 이동 식별자, API 후보를 더 직접적으로 정리합니다.
- Checklist 문서에는 요구사항 반영 여부와 반영 위치를 추적합니다.
