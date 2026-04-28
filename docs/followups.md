# 보류 중인 후속 작업

> 작성일: 2026-04-27
> 직전 마일스톤: 인프라 GitOps 정리 — `docker-compose.yml` / `Jenkinsfile` / `backend/Dockerfile` 리포 루트로 이전 및 EC2 cutover 완료. 자세한 이력은 [`EC2_server_setup_runbook.md` §13](EC2_server_setup_runbook.md#13-컴포즈ci-정의-리포-이전-2026-04-28) 참조.

위 작업 후 의도적으로 **보류**한 항목 4건. 다음 작업 시작 전 우선순위 재검토 대상.

> **2026-04-28 업데이트** — 항목 3 (GitLab squash merge 강제) 완료. Fast-forward merge / Squash commits → Require 설정 적용.

---

## 1. 백엔드 도메인 로직 구현 (최우선)

**현황**
헥사고날 아키텍처 스켈레톤만 있고 구현은 비어 있다.
- `backend/app/domain/{inventory,expiry,operation,account}/` — `models.py` / `ports.py` / `schemas.py` 빈 클래스
- `backend/app/application/*/service.py` — 빈 서비스 클래스
- `backend/app/infrastructure/repositories/*.py` — 빈 어댑터

**다음 단계**
도메인 한 개씩(예: `inventory` 부터) `ports.py`(ABC 인터페이스) → `infrastructure/repositories/`(구현) → `application/service.py`(유스케이스) 순으로.

---

## 2. 프론트 Vite 빌드 파이프라인 도입

**현황**
`Jenkinsfile`의 Deploy Frontend 단계가 **소스를 그대로 cp** 한다.
```groovy
sh 'cp -r ${WORKSPACE}/frontend/* /home/ubuntu/app/frontend/'
```
프로젝트는 Vite 기반이라 `npm ci && npm run build` 후 `dist/` 를 떨궈야 SPA 가 동작한다. 현재는 nginx 루트가 사실상 미배포 상태(403).

**다음 단계**
- Jenkins agent 에 Node.js 설치 (또는 빌드용 컨테이너 사용)
- Jenkinsfile 에 build stage 추가
- cp 대상 경로를 `${WORKSPACE}/frontend/dist/*` 로 변경

**전제** 프론트 팀의 빌드 스크립트(`npm run build`) 결과물 검증이 먼저 있어야 함.

---

## 3. GitLab squash merge 강제 설정 ✅ 완료 (2026-04-28)

**현황**
GitLab의 일반 merge(--no-ff) 커밋은 Jenkins `changeset` 디렉티브가 변경 파일을 인식 못 해 모든 stage 가 skip 된다. **2026-04-27 1차 master 머지에서 실제 발생** — `Deploy Backend` / `Deploy Frontend` 가 모두 `skipped due to when conditional` 로 종료.

**조치** GitLab 프로젝트 Settings → Merge requests 에서 **Fast-forward merge** + **Squash commits → Require** 적용 완료. 다음 master 머지부터 squash 단일 커밋으로 들어와 `changeset` 정상 인식 예정.

---

## 4. nginx / mosquitto config 리포 이전

**현황**
다음 두 파일이 EC2 호스트에만 존재하고 git 추적이 안 된다.
- `~/app/nginx/default.conf` (980B, SSL/HTTPS 리다이렉트/프록시 라우팅)
- `~/app/mosquitto/mosquitto.conf` (187B, 포트/인증/persistence)

리스크
- 누가 EC2 에서 직접 손대도 팀이 모름 (변경 추적 불가)
- 디스크 사고 시 [runbook §6, §7, §10](EC2_server_setup_runbook.md) 의 코드블록에서 손으로 복구해야 함
- 의도된 conf 와 실제 운영 conf 가 일치하는지 검증 불가

**다음 단계**
1. 리포에 `infra/nginx/default.conf`, `infra/mosquitto/mosquitto.conf` 작성 (현재 EC2 conf 그대로 복사)
2. `docker-compose.yml` 의 nginx/mosquitto bind mount 경로를 리포 경로로 변경
3. EC2 에서 `docker compose up -d --force-recreate nginx mosquitto`
4. 검증 후 EC2 의 `~/app/nginx/`, `~/app/mosquitto/` 정리

**시급성** 안정 동작 중이라 낮음. nginx 30초 다운타임 발생.
**Trigger** nginx 라우팅 손댈 일 생기면 같이 묶어서. 또는 다른 큰 작업 끝나고 클린업 단계에서.
