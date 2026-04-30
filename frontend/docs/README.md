# Frontend Docs

이 폴더는 재고 확인 및 자동화 시스템의 프론트엔드 IA, 페이지 구성, 데이터 요구사항, 요구사항 반영 상태를 정리하는 문서 모음입니다.

## 문서 역할

| 문서 | 역할 | 주로 확인할 내용 |
|---|---|---|
| [role_based_ia.md](./role_based_ia.md) | 권한 / 메뉴 / 접근 범위 | 사용자 권한별 메뉴 트리, 데이터 Scope, 역할별 화면 차이 |
| [page_feature_outline.md](./page_feature_outline.md) | 페이지 역할 / 주요 기능 / drill-down 흐름 | 각 페이지가 왜 필요한지, 어떤 기능을 담당하는지, Dashboard에서 어디로 이동하는지 |
| [page_layout_outline.md](./page_layout_outline.md) | 페이지별 1차 레이아웃 / 화면 영역 / UI 블록 | 상단 필터, 요약 카드, 테이블, 상세 패널, Timeline 등 화면 구성 |
| [page_data_requirements.md](./page_data_requirements.md) | 페이지별 데이터 필드 / API 또는 Mock 기준 | 각 페이지 구현에 필요한 데이터 그룹, 필드, 데이터 출처 |
| [page_data_requirements_checklist.md](./page_data_requirements_checklist.md) | 요구사항명세서 F-ID 반영 위치 추적 | 기존 요구사항이 현재 어떤 페이지/문서에 흡수됐는지 |
| [pending_design_decisions.md](./pending_design_decisions.md) | 임시 설계 기준 확인 문서 | 아직 팀/멘토링에서 확정해야 하는 기준 |
| [implementation_status.md](./implementation_status.md) | 프론트엔드 구현 현황 점검 | 실제 코드 구현, Mock 데이터, API 연동 상태 |

## 문서 읽는 순서

1. `role_based_ia.md`에서 권한별 메뉴와 접근 범위를 먼저 확인합니다.
2. `page_feature_outline.md`에서 각 페이지의 역할과 이동 흐름을 확인합니다.
3. `page_layout_outline.md`에서 화면에 어떤 영역이 들어가는지 확인합니다.
4. `page_data_requirements.md`에서 필요한 데이터 필드를 확인합니다.
5. `page_data_requirements_checklist.md`에서 요구사항명세서의 F-ID가 빠지지 않았는지 대조합니다.
6. 구현이 진행되면 `implementation_status.md`에서 실제 코드 반영 상태를 점검합니다.

## 작성 원칙

- IA 문서에는 권한과 메뉴 구조를 적고, 페이지 내부 레이아웃을 상세히 적지 않습니다.
- Feature 문서에는 페이지 역할과 기능 경계를 적고, API 필드 목록을 길게 적지 않습니다.
- Layout 문서에는 화면 영역과 UI 블록을 적고, 요구사항 F-ID 추적은 하지 않습니다.
- Data 문서에는 데이터 그룹과 필드를 적고, 화면 설명은 최소화합니다.
- Checklist 문서에는 요구사항 반영 여부와 반영 위치를 추적합니다.
