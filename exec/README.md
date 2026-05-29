# exec/ — AURA 포팅 매뉴얼 모음

본 폴더는 SSAFY 자율 프로젝트 제출용 운영·배포 문서를 모은다.

## 구성

| 파일 | 내용 |
|---|---|
| [`RUNBOOK.md`](RUNBOOK.md) | 인수인계용 1차 매뉴얼 — ZIP 압축해제 → 기동 → 일상 운영까지 명령어 위주 (먼저 읽기) |
| [`RUNBOOK_NATIVE.md`](RUNBOOK_NATIVE.md) | Docker 없이 운영해야 할 때 — 앱만 native / 100% native 두 트랙 |
| [`porting_manual.md`](porting_manual.md) | 빌드·배포·환경변수·DB 접속 정보 상세 (RUNBOOK 보다 깊이) |
| [`external_services.md`](external_services.md) | 외부 서비스(AWS S3, SSS, GitLab 등) 가입·연동 정보 |
| [`demo_scenario.md`](demo_scenario.md) | 시연 시나리오 — site 화면별·실행별 상세 |
| [`db_dumps/`](db_dumps/) | DB 덤프 파일(.sql / .archive) 보관 위치 + 생성·복원 절차 |

## 프로젝트 정보

| 항목 | 값 |
|---|---|
| 프로젝트명 | AURA — AI 비전 기반 지능형 재고 자율 운영 시스템 |
| 도메인 | 의약품 재고 관리 (병원·약국 PoC) |
| 기간 | 2026-04 ~ 2026-05 |
| 소스 저장소 | https://your-git-host.example.com/your-repo |
| 운영 URL | https://your-domain.example.com |
| GitLab 그룹 | s14-final |

## 빠른 시작 (운영자)

1. [`RUNBOOK.md`](RUNBOOK.md) — clone부터 기동·헬스체크·일상 운영까지 명령어 그대로 따라치기
2. [`external_services.md`](external_services.md) — `.env` 비밀값 발급 후 EC2 `/home/ubuntu/app/.env`에 반영
3. [`demo_scenario.md`](demo_scenario.md) — 시연 시나리오 walkthrough
4. 막히면 [`porting_manual.md`](porting_manual.md) — 상세 매뉴얼 + 트러블슈팅
