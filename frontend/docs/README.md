# Frontend Docs

AURA 프론트엔드의 화면 설계, 데이터 요구사항, API 연결 계획, 와이어프레임, 사용 매뉴얼, 발전 방향 문서를 보관합니다. 본 파일은 docs 폴더의 인덱스입니다.

> **2026-05-29 정리**: 내부 작업 추적 문서 (`checklist`, `pending_design_decisions`, `post_mvp_backlog`) 를 `.local.md` 로 분리 (gitignored, 외부 공유 제외). 외부 인수자용 발전 방향 문서 `future_directions.md` 신규 작성. 랜딩 페이지 기획서를 `architecture/` 로 이동.

---

## 외부 공유 진입점

기업 인수·운영 도입 검토 시 우선 보는 자료:

| 문서 | 내용 |
|---|---|
| [future_directions.md](./future_directions.md) | 향후 발전 방향 — AI 운영 자동화·LLM 분석·이상감지·운영 고도화·다국어 5개 영역 |
| [manual/README.md](./manual/README.md) | 역할별 사용 매뉴얼 인덱스 (현장 매니저 / 운영자 / 시스템 관리자 / AI 모니터) |
| [SSAFY 연동용 최종 정리 문서.md](./SSAFY%20연동용%20최종%20정리%20문서.md) | SSAFY ↔ 기업 분석 서버 연동 양식 확정본 |
| [../README.md](../README.md) | Frontend 배포·실행 README |

---

## 현재 구조

```text
frontend/docs/
├─ README.md                          ← 본 인덱스
├─ future_directions.md               ← 향후 발전 방향 (외부 공유)
├─ SSAFY 연동용 최종 정리 문서.md      ← 기업 측 연동 양식 확정본
│
├─ progress/                          ← 1) 진행 추적
│  └─ version_history.md                   ← V0 / V1 / V2 버전 요약
│
├─ specs/                             ← 2) 설계 명세 (reference)
│  ├─ role_based_ia.md
│  ├─ metric_definitions.md
│  ├─ page_feature_outline.md
│  ├─ page_layout_outline.md
│  └─ page_data_requirements.md
│
├─ architecture/                      ← 3) 아키텍처 / API 협의
│  ├─ architecture_plan.md
│  ├─ api_connection_plan.md
│  ├─ chart_strategy.md
│  ├─ socket_io_guide.md
│  ├─ ui_api_mapping.md
│  ├─ landing_page_plan.md                  ← 랜딩 페이지 기획
│  └─ api_feedback/
│     ├─ agreements/                             ← backend 회신 정착 (확정 schema)
│     └─ requests/                               ← backend 회신 대기 / 신규 요청
│
├─ wireframes/                        ← 4) v2 wireframe PNG / 스크린샷
│
├─ presentation/                      ← 5) 발표·시연 자료
│  ├─ scenarios/                            ← 역할별 시연 동선
│  │   ├─ field_manager.md
│  │   ├─ ops_manager.md
│  │   └─ plotter_sim.md                          ← 플로터 시뮬레이터 시연 시나리오
│  └─ *.local.md                            ← BK 발표 노트 (gitignored)
│
└─ manual/                            ← 6) 역할별 사용 매뉴얼
   ├─ README.md                              ← 매뉴얼 인덱스
   ├─ field_manager.md
   ├─ ops_manager.md
   ├─ super_admin.md
   └─ ai_monitor.md
```

`*.local.md` / `bk_agent_working.md` 는 BK 개인 작업 노트 (gitignored). 본 문서 하단 §내부 작업 노트 참조.

---

## 1) progress/ — 진행 추적

| 문서 | 역할 |
|---|---|
| [progress/version_history.md](./progress/version_history.md) | V0 / V1 / V2 버전 요약 |

## 2) specs/ — 설계 명세 (reference)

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
| [architecture/socket_io_guide.md](./architecture/socket_io_guide.md) | Socket.IO 사용 기준 (alert_type 7종 정합) |
| [architecture/landing_page_plan.md](./architecture/landing_page_plan.md) | 랜딩 페이지 기획 |
| [architecture/api_feedback/agreements/](./architecture/api_feedback/agreements/) | backend 회신 정착 (확정 schema) |
| [architecture/api_feedback/requests/](./architecture/api_feedback/requests/) | backend 회신 대기 / 신규 요청 |

## 4) wireframes/

| 위치 | 내용 |
|---|---|
| [wireframes/](./wireframes/) | v2 와이어프레임 PNG + 작업 후 코드 스크린샷 |

이전 V0/V1 와이어프레임 자산은 git history 에 보존 — 복원 방법은 [progress/version_history.md](./progress/version_history.md) 참조.

## 5) presentation/ — 발표·시연 자료

| 위치 | 내용 |
|---|---|
| [presentation/scenarios/field_manager.md](./presentation/scenarios/field_manager.md) | 현장 매니저 라이브 시연 동선 (4:00, step별 시간 누적·발표 멘트·트러블슈팅 fallback) |
| [presentation/scenarios/ops_manager.md](./presentation/scenarios/ops_manager.md) | 운영자 라이브 시연 동선 (4:30, 동일 톤) |
| [presentation/scenarios/plotter_sim.md](./presentation/scenarios/plotter_sim.md) | 플로터 시뮬레이터 (`/sim`) 시연 시나리오 — v2/v3 narrative, 알림 발화 흐름 |
| presentation/\*.local.md | BK 발표 노트 (gitignored) |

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

---

## 외부 / 상위 문서

| 위치 | 설명 |
|---|---|
| [../README.md](../README.md) | Frontend 배포용 README (빌드·환경 변수·배포 절차) |
| [../../README.md](../../README.md) | 루트 프로젝트 README (전체 시스템 개요) |

---

## 내부 작업 노트 (gitignored, 외부 공유 제외)

BK 개인 작업 추적 / 설계 결정 이력 / 발표 준비 노트는 `*.local.md` 명명으로 git 추적 외:

| 파일 | 용도 |
|---|---|
| `progress/page_data_requirements_checklist.local.md` | F-ID/NF-ID 요구사항 매핑 추적 |
| `progress/pending_design_decisions.local.md` | 설계 결정 대기 / 확정 이력 |
| `architecture/api_feedback/post_mvp_backlog.local.md` | Post-MVP 회색지대 추적 |
| `presentation/*.local.md` | BK 발표 준비 노트·개요·특강 적용 가이드 |
| `bk_agent_working.md` | BK 작업 노트 |
