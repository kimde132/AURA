# Frontend Docs

AURA 프론트엔드의 화면 설계, 데이터 요구사항, API 연결 계획, 와이어프레임을 보관합니다. 본 문서는 docs 폴더의 인덱스 역할입니다.

> **2026-05-16 정리**: docs 폴더를 4개 카테고리로 분리. `progress/` 진행 추적, `specs/` 설계 명세, `architecture/` 기존 그대로, `wireframes/` 기존 그대로. `bk_agent_working.md` 등 개인 노트는 루트에 단독 (gitignored).

## 현재 구조

```text
frontend/docs/
├─ README.md                          ← 본 인덱스
│
├─ progress/                          ← 1) 진행 추적 (단일 진실, 항상 갱신)
│  ├─ page_data_requirements_checklist.md  ← F-ID/NF-ID 단일 진실 (구현 상태도 여기서 추적)
│  ├─ pending_design_decisions.md          ← 결정 대기 / 확정 이력
│  └─ version_history.md                   ← V0/V1/V2 버전 요약
│
├─ specs/                             ← 2) 설계 명세 (reference)
│  ├─ role_based_ia.md                     ← 4-role IA, 접근 범위
│  ├─ metric_definitions.md                ← Capacity / stockStatus 등 운영 지표
│  ├─ page_feature_outline.md              ← 페이지별 기능, 사용자 흐름
│  ├─ page_layout_outline.md               ← 페이지별 UI 블록
│  └─ page_data_requirements.md            ← 페이지별 데이터, API 후보, JSON
│
├─ architecture/                      ← 3) 아키텍처 / API 협의
│  ├─ architecture_plan.md
│  ├─ api_connection_plan.md
│  ├─ chart_strategy.md
│  ├─ socket_io_guide.md
│  ├─ ui_api_mapping.md
│  └─ api_feedback/
│     ├─ agreements/                       ← backend 회신 정착 (확정 schema)
│     ├─ requests/                         ← backend 회신 대기 / 신규 요청
│     └─ post_mvp_backlog.md               ← Post-MVP 회색지대 항목
│
├─ wireframes/                        ← 4) v2 wireframe PNG / 스크린샷
│
├─ presentation/                      ← 5) 발표·시연 자료
│  ├─ scenarios/                            ← 역할별 시연 동선 (Field/Ops Manager)
│  └─ *.local.md / *.pptx / *.pdf           ← 발표 노트·슬라이드 (일부 gitignored)
│
├─ manual/                            ← 6) 역할별 사용 매뉴얼
│  ├─ README.md                             ← 매뉴얼 인덱스
│  ├─ field_manager.md
│  ├─ ops_manager.md
│  ├─ super_admin.md
│  └─ ai_monitor.md
│
├─ bk_agent_working.md                ← BK 개인 작업 노트 (gitignored)
├─ access_credentials.local.md        ← (gitignored)
└─ SSAFY 연동용 최종 정리 문서.md       ← 기업 측 연동 양식 확정본
```

## 머리속 모델 — 3개만 기억하면 됨

```
① 어디까지 했나?     → progress/page_data_requirements_checklist.md
② 이건 결정해야 함   → progress/pending_design_decisions.md
③ Post-MVP 회색지대 → architecture/api_feedback/post_mvp_backlog.md
```

나머지(specs / architecture / wireframes)는 reference. 필요할 때 찾아가는 형태.

## 1) progress/ — 진행 추적 (단일 진실)

| 문서 | 역할 |
|---|---|
| [progress/page_data_requirements_checklist.md](./progress/page_data_requirements_checklist.md) | F-ID/NF-ID 요구사항 반영 여부 체크 + 구현 상태 단일 진실 |
| [progress/pending_design_decisions.md](./progress/pending_design_decisions.md) | 설계 결정 대기 / 확정 이력 (§2.x 대기, §3.x 확정) |
| [progress/version_history.md](./progress/version_history.md) | V0 / V1 / V2 버전 요약 |

## 2) specs/ — 설계 명세 (reference, 결정 시 참조)

| 문서 | 역할 |
|---|---|
| [specs/role_based_ia.md](./specs/role_based_ia.md) | 4-role IA, 메뉴, 접근 범위 기준 |
| [specs/metric_definitions.md](./specs/metric_definitions.md) | Capacity / Standard Qty / stockStatus / validityStatus 등 운영 지표·상태 단일 기준 |
| [specs/page_feature_outline.md](./specs/page_feature_outline.md) | 페이지별 기능, 사용자 흐름, drill-down 정의 |
| [specs/page_layout_outline.md](./specs/page_layout_outline.md) | 페이지별 레이아웃, UI 블록, 화면 구성 기준 |
| [specs/page_data_requirements.md](./specs/page_data_requirements.md) | 페이지별 필요 데이터, API 후보, JSON 형태 |

## 3) architecture/ — 아키텍처 / API 협의

| 문서 | 역할 |
|---|---|
| [architecture/architecture_plan.md](./architecture/architecture_plan.md) | 4-layer 아키텍처 (mock → api → store → components) 설계 |
| [architecture/api_connection_plan.md](./architecture/api_connection_plan.md) | 페이지별 API 매핑 + 가공 패턴 카탈로그 |
| [architecture/ui_api_mapping.md](./architecture/ui_api_mapping.md) | UI 표시 ↔ API 응답 필드 매핑 (페이지별) |
| [architecture/chart_strategy.md](./architecture/chart_strategy.md) | 차트 라이브러리 / 구현 전략 |
| [architecture/socket_io_guide.md](./architecture/socket_io_guide.md) | Socket.IO 사용 기준 (2026-05-16 갱신 — alert_type 7종 정합) |
| [architecture/api_feedback/agreements/](./architecture/api_feedback/agreements/) | backend 회신 정착 (확정 schema) |
| [architecture/api_feedback/requests/](./architecture/api_feedback/requests/) | backend 회신 대기 / 신규 요청 |
| [architecture/api_feedback/post_mvp_backlog.md](./architecture/api_feedback/post_mvp_backlog.md) | Post-MVP 회색지대 항목 추적 |

## 4) wireframes/

| 위치 | 내용 |
|---|---|
| [wireframes/](./wireframes/) | v2 와이어프레임 PNG + 작업 후 코드 스크린샷 |

이전 V0/V1 와이어프레임 자산은 git history에 보존 — 복원 방법은 [progress/version_history.md](./progress/version_history.md) 참조.

## 5) presentation/ — 발표·시연 자료

| 위치 | 내용 |
|---|---|
| [presentation/scenarios/field_manager.md](./presentation/scenarios/field_manager.md) | 현장 매니저 라이브 시연 동선 (4:00, step별 시간 누적·발표 멘트·트러블슈팅 fallback) |
| [presentation/scenarios/ops_manager.md](./presentation/scenarios/ops_manager.md) | 운영자 라이브 시연 동선 (4:30, 동일 톤) |
| [presentation/scenarios/plotter_sim.md](./presentation/scenarios/plotter_sim.md) | 플로터 시뮬레이터 (`/sim`) 시연 시나리오 — v2/v3 narrative, 알림 발화 흐름 |
| presentation/\*.local.md / \*.pptx / \*.pdf | BK 발표 노트·슬라이드 (일부 gitignored) |

> 일반 사용자 안내용 매뉴얼은 6) manual/ 참조 — 시연 시나리오와 톤·구조가 다릅니다.

## 6) manual/ — 역할별 사용 매뉴얼

mock 계정 기반의 일반 사용자 안내 매뉴얼. 메뉴별 사용법·자주 묻는 동작을 평이체로 안내합니다.

| 문서 | 대상 |
|---|---|
| [manual/README.md](./manual/README.md) | 매뉴얼 인덱스 + 공통 UI + mock 계정 표 |
| [manual/field_manager.md](./manual/field_manager.md) | 현장 매니저 (본인 zone 한정) |
| [manual/ops_manager.md](./manual/ops_manager.md) | 운영자 (site 전체 + 사용자/알림 관리) |
| [manual/super_admin.md](./manual/super_admin.md) | 시스템 관리자 (회사/사이트/운영자 발급) |
| [manual/ai_monitor.md](./manual/ai_monitor.md) | AI 모니터 (추론 메트릭·장비 상태) |

## 외부 / 상위 문서

| 위치 | 설명 |
|---|---|
| [../README.md](../README.md) | Frontend 배포용 README (빌드·환경 변수·배포 절차) |
| [../../README.md](../../README.md) | 루트 프로젝트 README (전체 시스템 개요) |

## 운영 우선순위

1. **지금 작업**: `progress/page_data_requirements_checklist.md` + `progress/pending_design_decisions.md`
2. **설계 판단**: `specs/role_based_ia.md`, `specs/page_*`, `specs/metric_definitions.md`, `progress/pending_design_decisions.md`
3. **API 연동 판단**: `architecture/api_connection_plan.md`, `architecture/ui_api_mapping.md`, `architecture/api_feedback/`
4. **운영 결정 단일 진실**: `specs/metric_definitions.md` (임계값 / enum / 화면 표시 라벨)
</content>
</invoke>