# Frontend Docs

AURA 프론트엔드의 화면 설계, 데이터 요구사항, API 연결 계획, 와이어프레임, 사용자 매뉴얼을 보관합니다.

## 구조

```text
docs/frontend/
├─ README.md                          본 인덱스
│
├─ specs/                             설계 명세 (reference)
│  ├─ role_based_ia.md                  4-role IA, 접근 범위
│  ├─ metric_definitions.md             Capacity / stockStatus 등 운영 지표
│  ├─ page_feature_outline.md           페이지별 기능, 사용자 흐름
│  ├─ page_layout_outline.md            페이지별 UI 블록
│  └─ page_data_requirements.md         페이지별 데이터, API 후보, JSON
│
├─ architecture/                      아키텍처 / API 연결
│  ├─ architecture_plan.md              4-layer 아키텍처 (mock → api → store → components)
│  ├─ api_connection_plan.md            페이지별 API 매핑 + 가공 패턴 카탈로그
│  ├─ ui_api_mapping.md                 UI 표시 ↔ API 응답 필드 매핑
│  ├─ chart_strategy.md                 차트 라이브러리 / 구현 전략
│  ├─ socket_io_guide.md                Socket.IO 사용 기준
│  └─ theming_strategy.md               테마/스타일 전략
│
├─ wireframes/                        v2 와이어프레임 PNG (page_layout_outline의 시각 레퍼런스)
│
└─ manual/                            역할별 사용자 매뉴얼
   ├─ README.md                         매뉴얼 인덱스
   ├─ field_manager.md                  현장 매니저 (본인 zone 한정)
   ├─ ops_manager.md                    운영자 (site 전체 + 사용자/알림 관리)
   ├─ super_admin.md                    시스템 관리자
   └─ ai_monitor.md                     AI 모니터 (추론 메트릭·장비 상태)
```

## 어떤 문서를 봐야 하나

| 목적 | 문서 |
|---|---|
| 사용자 매뉴얼 (역할별 사용법) | [`manual/`](./manual/) |
| 화면 구성 / UI 블록 | [`specs/page_layout_outline.md`](./specs/page_layout_outline.md), [`wireframes/`](./wireframes/) |
| 페이지별 기능·흐름 | [`specs/page_feature_outline.md`](./specs/page_feature_outline.md) |
| 페이지별 데이터·API 매핑 | [`specs/page_data_requirements.md`](./specs/page_data_requirements.md), [`architecture/ui_api_mapping.md`](./architecture/ui_api_mapping.md) |
| 권한·역할 체계 | [`specs/role_based_ia.md`](./specs/role_based_ia.md) |
| 운영 지표·상태 라벨 | [`specs/metric_definitions.md`](./specs/metric_definitions.md) |
| 프론트엔드 아키텍처 (mock → api → store → components) | [`architecture/architecture_plan.md`](./architecture/architecture_plan.md) |
| API 연결 카탈로그 | [`architecture/api_connection_plan.md`](./architecture/api_connection_plan.md) |
| Socket.IO 이벤트 가이드 | [`architecture/socket_io_guide.md`](./architecture/socket_io_guide.md) |

## 상위 문서

| 위치 | 설명 |
|---|---|
| [`../../frontend/README.md`](../../frontend/README.md) | Frontend 배포용 README (빌드·환경 변수·배포 절차) |
| [`../../README.md`](../../README.md) | 루트 프로젝트 README |
| [`../../docs/api/`](../../docs/api/) | Backend·DCA·MQTT·SSS API 명세 |