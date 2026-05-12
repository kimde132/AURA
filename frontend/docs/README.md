# Frontend Docs

AURA 프론트엔드의 화면 설계, 데이터 요구사항, API 연결 계획, 와이어프레임을 보관합니다. 본 문서는 docs 폴더의 인덱스 역할입니다.

## 현재 구조

```text
frontend/docs/
├─ README.md                      ← 본 인덱스
├─ version_history.md             ← V0/V1/V2 버전 요약
├─ role_based_ia.md
├─ metric_definitions.md
├─ page_feature_outline.md
├─ page_layout_outline.md
├─ page_data_requirements.md
├─ page_data_requirements_checklist.md
├─ pending_design_decisions.md
├─ implementation_status.md
├─ bk_agent_working.md            ← 작업 로그 (gitignored)
├─ architecture/
│  ├─ architecture_plan.md
│  ├─ api_connection_plan.md
│  ├─ chart_strategy.md
│  ├─ socket_io_guide.md
│  ├─ ui_api_mapping.md
│  └─ api_feedback/
│     ├─ agreements/              ← backend 회신 정착
│     └─ requests/                ← 회신 대기
└─ wireframes/                    ← v2 wireframe PNG
```

## 활성 docs

| 문서 | 역할 |
|---|---|
| [role_based_ia.md](./role_based_ia.md) | 4-role IA, 메뉴, 접근 범위 기준 |
| [metric_definitions.md](./metric_definitions.md) | Capacity / Standard Qty / stockStatus / validityStatus 등 운영 지표·상태 단일 기준 |
| [page_feature_outline.md](./page_feature_outline.md) | 페이지별 기능, 사용자 흐름, drill-down 정의 |
| [page_layout_outline.md](./page_layout_outline.md) | 페이지별 레이아웃, UI 블록, 화면 구성 기준 |
| [page_data_requirements.md](./page_data_requirements.md) | 페이지별 필요 데이터, API 후보, JSON 형태 |
| [page_data_requirements_checklist.md](./page_data_requirements_checklist.md) | F-ID/NF-ID 요구사항 반영 여부 체크 |
| [pending_design_decisions.md](./pending_design_decisions.md) | 설계 결정 대기 항목 / TODO |
| [implementation_status.md](./implementation_status.md) | 설계 대비 프론트 구현 상태 추적 |
| [version_history.md](./version_history.md) | V0 / V1 / V2 버전 요약 |
| [bk_agent_working.md](./bk_agent_working.md) | 작업 로그 (개인 노트) |

## Architecture

| 문서 | 역할 |
|---|---|
| [architecture/architecture_plan.md](./architecture/architecture_plan.md) | 4-layer 아키텍처 (mock → api → store → components) 설계 |
| [architecture/api_connection_plan.md](./architecture/api_connection_plan.md) | 페이지별 API 매핑 + 가공 패턴 카탈로그 + 매트릭스 |
| [architecture/ui_api_mapping.md](./architecture/ui_api_mapping.md) | UI 표시 ↔ API 응답 필드 매핑 (페이지별) |
| [architecture/chart_strategy.md](./architecture/chart_strategy.md) | 차트 라이브러리 / 구현 전략 |
| [architecture/socket_io_guide.md](./architecture/socket_io_guide.md) | Socket.IO 사용 기준 |
| [architecture/api_feedback/agreements/](./architecture/api_feedback/agreements/) | backend 회신 정착 (확정 schema) |
| [architecture/api_feedback/requests/](./architecture/api_feedback/requests/) | backend 회신 대기 / 신규 요청 |

## 와이어프레임

| 위치 | 내용 |
|---|---|
| [wireframes/](./wireframes/) | v2 와이어프레임 PNG (00 Auth, 01 Dashboard, 10 User Management 등 상태별) |

이전 V0/V1 와이어프레임 자산(`screens_wireframe/`, `AURA_wireframe_flow.pdf`, `aura_wireframe_overview_updated.docx`)은 git history에 보존 — 복원 방법은 [`version_history.md`](./version_history.md) 참조.

## 운영 우선순위

1. **현재 설계 판단** — `role_based_ia.md`, `page_*`, `metric_definitions.md`, `pending_design_decisions.md` 우선
2. **API 연동 판단** — `architecture/api_connection_plan.md`, `architecture/ui_api_mapping.md`, `architecture/api_feedback/`
3. **버전 차이 / 이전 산출물** — `version_history.md` (V0/V1 보존본은 git history)
4. **운영 결정 단일 진실** — `metric_definitions.md` (임계값 / enum / 화면 표시 라벨)
