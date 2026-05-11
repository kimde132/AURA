# Frontend Docs

이 폴더는 AURA 재고 확인 및 자동화 시스템의 IA, 페이지 구성, 화면 레이아웃, 운영 지표, 데이터 요구사항, 요구사항 반영 상태를 정리하는 문서 모음입니다.

## 문서 역할

| 문서 | 역할 | 주로 확인할 내용 |
|---|---|---|
| [role_based_ia.md](./role_based_ia.md) | 권한 / 메뉴 / 접근 범위 (canonical IA) | 사용자 권한별 메뉴 트리, 데이터 Scope, 역할별 화면 차이 |
| [page_feature_outline.md](./page_feature_outline.md) | 페이지 역할 / 주요 기능 / drill-down 흐름 | 각 페이지가 왜 필요한지, 어떤 기능을 담당하는지, 페이지 간 이동 흐름 |
| [page_layout_outline.md](./page_layout_outline.md) | 페이지별 레이아웃 + UI 블록 + 화면 이동 파라미터 (Stitch / Figma + 백엔드 공유 기준) | 사이드바 / 페이지별 UI 블록 / 화면 이동(drill-down) 시 전달 파라미터 |
| [metric_definitions.md](./metric_definitions.md) | 지표 / 상태 판정 / 운영 기준 (canonical metric) | Capacity, Standard Qty, Safety Stock, 상태 색상, 알림 기준, 재고 데이터 ↔ 모니터링 데이터 분리 기준 |
| [page_data_requirements.md](./page_data_requirements.md) | 페이지별 데이터 필드 + API 후보 + JSON 예시 (프론트 UI/UX 시선의 내부 카탈로그) | 각 페이지에 필요한 데이터 그룹, 필드, API 엔드포인트 후보, JSON 응답 예시 |
| [page_data_requirements_checklist.md](./page_data_requirements_checklist.md) | 요구사항명세서(F-ID / NF-ID) 반영 위치 추적 (`docs/01_요구사항_명세.md`, `docs/03_기능_명세.md` 기준) | 기능 명세 기반으로 각 F-ID를 어느 v2 페이지/문서에 어떻게 그려낼지 점검 |
| [pending_design_decisions.md](./pending_design_decisions.md) | 결정 대기 / TODO 추적 | 아직 확정되지 않은 항목, 동기화 필요 항목, 신규로 떠오른 갭 |

### 코드 아키텍처 (Track 2 — `architecture/` 폴더로 분리)

IA / 페이지 기능 확정 단계와 코드 아키텍처 설계 단계는 산출물 성격이 달라 폴더로 분리합니다.

| 문서 | 역할 |
|---|---|
| [architecture/architecture_plan.md](./architecture/architecture_plan.md) | 4계층 분리 + Mock-First 아키텍처 / 폴더 구조 / 도메인 보일러플레이트 / 로드맵 |
| [architecture/chart_strategy.md](./architecture/chart_strategy.md) | 차트 라이브러리 비교, MVP/Post-MVP 전략, 멘토 발표 멘트 |

### 보존본

| 폴더 | 내용 |
|---|---|
| [V0/](./V0/) | 초기 요구사항 / 기술 명세 보관 |
| [V1/](./V1/) | 11장 wireframe 이미지 + 기존 산출물 보관. 5개 v1 문서(`*_v1.md`) 포함 |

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

## v2 페이지 번호 체계 (canonical)

이 섹션을 v2 페이지 번호 체계의 단일 기준으로 사용합니다. 다른 문서에는 페이지 번호 체계를 반복 정의하지 않고, 필요한 경우 "README.md의 v2 페이지 번호 체계 기준"이라고 참조한 뒤 해당 문서의 책임 범위에 맞는 상세 내용만 작성합니다.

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

현장 재고 관리자, 재고 운영 관리자, Super Admin, AI/시스템 모니터링 담당자는 같은 전체 카탈로그 안에서도 서로 다른 메뉴와 페이지를 봅니다. 번호는 Figma/wireframe 정리용 기준이고, 실제 노출 범위는 IA 문서를 우선합니다. **09 Account Profile은 4 role 모두에 노출**되는 공통 진입점입니다.

## 문서 읽는 순서

1. `role_based_ia.md` — 권한별 메뉴와 접근 범위
2. `page_feature_outline.md` — 각 페이지의 역할과 이동 흐름
3. `page_layout_outline.md` — 화면 UI 블록 + 화면 이동 파라미터 (Stitch / Figma 작업 기준)
4. `metric_definitions.md` — Capacity / Standard Qty / Safety Stock / 상태 판정 / 알림 기준 (단일 소스)
5. `page_data_requirements.md` — 페이지별 데이터 필드 + API 후보 + JSON 예시
6. `page_data_requirements_checklist.md` — 요구사항(F-ID / NF-ID) 반영 추적
7. `pending_design_decisions.md` — 결정 대기 / TODO 확인

## 작성 원칙

- **IA 문서**: 권한과 메뉴 구조를 적고, 페이지 내부 레이아웃을 상세히 적지 않습니다.
- **Feature 문서**: 페이지 역할과 기능 경계를 적고, API 필드 목록을 길게 적지 않습니다.
- **Layout 문서**: 화면 영역, UI 블록, 화면 이동 파라미터를 적고, 요구사항 F-ID 추적은 하지 않습니다. **Stitch / Figma 작업 기준 + 백엔드 공유용 화면 명세**의 단일 문서입니다.
- **Metric 문서**: 여러 화면에서 반복 사용되는 지표 공식, 상태 판정 기준, 화면 표시 용어를 모읍니다.
- **Data 문서**: 페이지별 데이터 그룹 + 필드 + API 후보 + JSON 예시. 프론트 UI/UX 시선의 내부 카탈로그입니다. 백엔드 전달용 정식 명세는 본 문서가 안정화된 뒤 별도 분리하거나 백엔드 요청 시점에 추출합니다.
- **Checklist 문서**: 요구사항(`docs/01_요구사항_명세.md`, `docs/03_기능_명세.md`)의 F-ID / NF-ID가 v2 페이지·문서에 어떻게 흡수됐는지 추적합니다. 기능 명세 기반으로 각 항목을 어떻게 그려낼지 고민하는 문서입니다.
- **Pending 문서**: 결정 대기 / 동기화 필요 / 신규 갭. checklist와 의도가 다르므로 분리 유지합니다.

## 문서 통합 / 정리 이력

- **2026-05-06**: `wireframe_data_specification.md` → `page_layout_outline.md`로 통합 (page_layout이 우선 문서). `data_specification.md` → `page_data_requirements.md`로 통합 (JSON 예시 + API 후보 + 백엔드 확인 항목 흡수). `implementation_status.md` 삭제 — 실제 코드 구현 진입 시 단계적으로 새로 만들어 작성 (`architecture/architecture_plan.md` §16 Phase 표 + 신규 진척도 문서 권장). `architecture_plan.md` / `chart_strategy.md`를 `architecture/` 폴더로 분리 (Track 2와 IA·페이지 기능 트랙 산출물 분리).

## 코드 구현 현황 추적 (개발 진입 시)

`implementation_status.md`는 와이어프레임 / 화면 예시가 안정화되지 않은 현재 시점에는 두지 않습니다. 실제 프론트엔드 구현이 시작되면 다음 순서로 단계적으로 문서를 만들어 추적합니다:

1. `architecture/architecture_plan.md` §16 Phase 표를 진척도 단일 기준으로 활용
2. 도메인별 파일 구현 시작 시점에 진척도 추적용 문서를 별도 신규 작성 (예: `implementation_progress.md`)
3. 각 v2 페이지(00–11)에 대해 [설계 반영 / UI 구현 / Mock 데이터 / API 연동] 컬럼으로 추적
4. Mock → 실 API 전환 시점부터 엔드포인트 / 응답 / 에러 상태 추가
