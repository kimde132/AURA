# Git 전략 가이드
> 플랫폼: GitLab self-hosted | 구조: Monorepo  
> 연동: Jira (S14P31S302) + Mattermost  
> 작성 기준: 4/21 기준 팀 구성 6인

---

## 목차

1. [브랜치 전략](#1-브랜치-전략)
2. [커밋 컨벤션](#2-커밋-컨벤션)
3. [MR(Merge Request) 규칙](#3-mr-merge-request-규칙)
4. [Monorepo 폴더 구조](#4-monorepo-폴더-구조)
5. [Jira 연동 규칙](#5-jira-연동-규칙)
6. [GitLab → Mattermost 알림 연동](#6-gitlab--mattermost-알림-연동)
7. [CI/CD 파이프라인 구성](#7-cicd-파이프라인-구성)
8. [Git 운영 규칙 요약](#8-git-운영-규칙-요약)

---

## 1. 브랜치 전략

### 브랜치 구조

```
main                        ← 배포 + 통합 테스트 브랜치
  │
  ├── develop/be            ← 백엔드 통합 브랜치
  ├── develop/fe            ← 프론트엔드 통합 브랜치
  ├── develop/ai            ← AI 추론 엔진 통합 브랜치
  ├── develop/edge          ← Raspberry Pi 엣지 코드 통합 브랜치
  │
  ├── feature/S14P31S302-123-yolo-object-detection   ← 기능 개발
  ├── fix/S14P31S302-456-ocr-mapping-error           ← 버그 수정
  │
  ├── research/ai           ← Colab 실험, 모델링 코드 (배포 없음)
  └── research/hw           ← HW 테스트, 회로 설계 코드 (배포 없음)
```

### 브랜치 종류 및 규칙

| 브랜치 | 역할 | 직접 푸시 | 배포 | 삭제 |
|---|---|---|---|---|
| `main` | 배포 + 통합 테스트. develop/* 안정화 후 머지 | ❌ 금지 | ✅ 서버 자동 배포 | ❌ 금지 |
| `develop/be` | 백엔드 기능 통합 브랜치 | ❌ 금지 | ❌ | ❌ 금지 |
| `develop/fe` | 프론트엔드 기능 통합 브랜치 | ❌ 금지 | ❌ | ❌ 금지 |
| `develop/ai` | AI 추론 엔진 통합 브랜치 | ❌ 금지 | ❌ | ❌ 금지 |
| `develop/edge` | Raspberry Pi 엣지 코드 통합 브랜치 | ❌ 금지 | ⚠️ 수동 | ❌ 금지 |
| `feature/*` | 기능 개발. Jira Task 1개 = 브랜치 1개 | ✅ 본인만 | ❌ | ✅ MR 머지 후 |
| `fix/*` | 버그 수정 (develop/* 에서 분기) | ✅ 본인만 | ❌ | ✅ MR 머지 후 |
| `research/ai` | Colab 실험, 모델링 코드. main 머지 안 함 | ✅ 자유 | ❌ | ❌ |
| `research/hw` | HW 테스트, 회로 설계 코드. main 머지 안 함 | ✅ 자유 | ❌ | ❌ |

### 브랜치 네이밍 규칙

```
형식: {타입}/{Jira-이슈키}-{짧은-설명-kebab-case}

예시:
feature/S14P31S302-123-yolo-object-detection
feature/S14P31S302-456-sku-inventory-api
feature/S14P31S302-789-jwt-auth-middleware
fix/S14P31S302-321-ocr-sku-mapping-error
```

**규칙:**
- Jira 이슈 키 반드시 포함 (자동 연동 기준)
- 설명은 영어 소문자 + 하이픈 (kebab-case)
- 20자 이내 권장
- `research/*` 브랜치는 이슈 키 불필요

### feature 브랜치 분기 기준

```
feature/* 브랜치는 반드시 해당 컴포넌트의 develop/* 에서 분기한다.

BE 작업   → develop/be   에서 분기 → develop/be   로 MR
FE 작업   → develop/fe   에서 분기 → develop/fe   로 MR
AI 작업   → develop/ai   에서 분기 → develop/ai   로 MR
Edge 작업 → develop/edge 에서 분기 → develop/edge 로 MR
```

### main 머지 기준 및 흐름

```
각 develop/* 에서 단위 테스트 통과
         +
MR 리뷰 승인 완료
         ↓
develop/* → main MR 생성 (팀장 또는 담당자)
         ↓
main 머지 → 서버 자동 배포 트리거
         ↓
통합 테스트 수행
         ↓
문제 있으면 → fix/* 브랜치로 수정 → 해당 develop/* → main 재머지
문제 없으면 → 태그 생성 (v1.0.0)
```

### 컴포넌트별 배포 방식

| 브랜치 | 배포 대상 | 방식 |
|---|---|---|
| `main` (be + fe + ai) | AWS EC2 | CI/CD 자동 배포 |
| `develop/edge` | Raspberry Pi | 수동 `git pull` + 재시작 |
| `research/ai` | 없음 | Colab 실험용, 배포 없음 |
| `research/hw` | 없음 | HW 테스트용, 배포 없음 |

### research 브랜치 운영 규칙

```
research/ai
- Colab 실험 코드, 모델 학습 스크립트, 데이터셋 처리 코드
- main / develop/* 에 절대 머지 안 함
- 실험 결과 중 실제 서비스에 쓸 코드만 추출
  → ai/ 폴더에 이식 후 develop/ai 로 MR

research/hw
- HW 테스트 코드, 회로 설계 관련 파일, 3D 모델 파일
- main / develop/* 에 절대 머지 안 함
- 실제 서비스에 필요한 제어 코드만 추출
  → edge/ 폴더에 이식 후 develop/edge 로 MR
```

---

## 2. 커밋 컨벤션

> Google Conventional Commits 표준을 따른다. scope는 사용하지 않는다.

### 형식

```
{type}: {subject} [{Jira-이슈키}]

{body} (선택)

{footer} (선택)
```

### type 종류

| type | 용도 | 예시 |
|---|---|---|
| `feat` | 새로운 기능 추가 | feat: YOLO 사람 객체 탐지 구현 |
| `fix` | 버그 수정 | fix: OCR SKU 매핑 오류 수정 |
| `docs` | 문서 수정 | docs: 재고 조회 API 명세 업데이트 |
| `style` | 코드 포맷, 세미콜론 등 (로직 변경 없음) | style: 들여쓰기 정리 |
| `refactor` | 리팩토링 (기능 변경 없음) | refactor: 재고 서비스 레이어 분리 |
| `test` | 테스트 코드 추가/수정 | test: SKU 조회 API 단위 테스트 추가 |
| `chore` | 빌드, 패키지, 설정 변경 | chore: Docker Compose 서비스 추가 |
| `perf` | 성능 개선 | perf: YOLO 추론 배치 처리 최적화 |
| `ci` | CI/CD 파이프라인 변경 | ci: GitLab Runner 스테이지 추가 |

### 커밋 메시지 예시

**기본형 (한 줄)**
```
feat: YOLO 모델 연동 및 고정 카메라 사람 객체 탐지 구현 [S14P31S302-123]
fix: OCR 유통기한값 SKU 매핑 오류 수정 [S14P31S302-456]
docs: Zone 접근 여부 판단 API 명세 추가 [S14P31S302-789]
chore: Redis 컨테이너 Docker Compose에 추가 [S14P31S302-321]
refactor: 재고 서비스 레이어 Hexagonal 구조로 분리 [S14P31S302-654]
```

**body 포함형 (변경 내용이 복잡할 때)**
```
feat: SKU별 재고 수량 산출 및 집계 API 구현 [S14P31S302-456]

- AI 스냅샷 기반 SKU별 수량 산출 로직 구현
- 월간 피킹 이벤트 누적 집계 추가
- 부족 수량 산출 공식 적용 (MAX(0, 안전재고 - 현재재고))
```

**footer 포함형 (이슈 종료 연동)**
```
fix: pendingReview 큐 상태 전환 오류 수정 [S14P31S302-789]

OCR confidence 임계값 비교 로직에서 부등호 방향 오류 수정

Closes S14P31S302-789
```

### 커밋 규칙

```
1. 커밋 1개 = 논리적으로 독립된 변경 1개
2. Jira 이슈 키 반드시 포함 [ ] 안에
3. subject는 한국어로 작성 (팀 합의)
4. subject 끝에 마침표 없음
5. 제목 포함 72자 이내 권장
6. WIP 커밋은 MR 전에 squash 처리
7. research/* 브랜치는 이슈 키 불필요
```

---

## 3. MR (Merge Request) 규칙

### MR 제목 형식

```
[{type}] {작업 내용} [{Jira-이슈키}]

예시:
[feat] YOLO 사람 객체 탐지 구현 [S14P31S302-123]
[fix] OCR SKU 매핑 오류 수정 [S14P31S302-456]
[feat] develop/be → main 통합 머지 (Sprint 2)
```

### MR 템플릿

> 저장 위치: `.gitlab/merge_request_templates/default.md`

```markdown
## 작업 내용
<!-- 어떤 작업을 했는지 간략히 설명 -->

## 관련 Jira 이슈
- 이슈: S14P31S302-XXX

## 변경 사항
- [ ] 변경 내용 1
- [ ] 변경 내용 2

## 테스트 항목
- [ ] 로컬 테스트 완료
- [ ] 관련 단위 테스트 통과
- [ ] 연관 기능 동작 확인

## 스크린샷 / 로그 (선택)
<!-- UI 변경이나 API 응답 결과가 있으면 첨부 -->

## 리뷰어 참고사항
<!-- 리뷰어가 특별히 봐줬으면 하는 부분 -->
```

### MR 규칙

```
1. feature/* → 해당 컴포넌트의 develop/* 로만 MR 생성
2. develop/* → main MR은 팀장 또는 컴포넌트 담당자가 생성
3. 리뷰어 최소 1명 지정 필수
4. 승인 1개 이상 있어야 머지 가능
5. CI 파이프라인 통과 후 머지
6. 머지 방식: Squash and merge (커밋 히스토리 정리)
7. 머지 후 feature/* 브랜치 자동 삭제 설정
8. MR 크기: 변경 파일 10개 이하 권장 (초과 시 분리 검토)
9. research/* 브랜치는 MR 규칙 적용 안 함
```

### 코드 리뷰 기준

```
필수 확인:
- 기능이 Jira Task의 완료 조건을 충족하는가
- 명백한 버그나 로직 오류가 없는가
- 기존 기능을 깨뜨리지 않는가

권장 확인:
- 코드 가독성
- 불필요한 주석/디버그 코드 제거
- 변수/함수 네이밍 일관성
```

---

## 4. Monorepo 폴더 구조

```
project-root/
├── .gitlab/
│   ├── merge_request_templates/
│   │   └── default.md              # MR 템플릿
│   └── issue_templates/
│       └── bug.md
├── .gitlab-ci.yml                  # CI/CD 파이프라인
│
├── backend/                        # FastAPI 백엔드
│   ├── app/
│   │   ├── domain/                 # 도메인 레이어 (Hexagonal)
│   │   │   ├── inventory/
│   │   │   ├── expiry/
│   │   │   ├── operation/
│   │   │   └── account/
│   │   ├── application/            # 유스케이스
│   │   ├── infrastructure/         # DB, 외부 연동
│   │   └── api/                    # FastAPI 라우터
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/                       # Vanilla JS
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   └── utils/
│   ├── public/
│   └── Dockerfile
│
├── ai/                             # AI 추론 엔진 (서버 배포)
│   ├── detection/                  # YOLO 객체 탐지
│   ├── ocr/                        # OCR 유통기한 인식
│   ├── pipeline/                   # 이벤트 트리거 파이프라인
│   └── models/                     # 학습 완료 모델 파일
│                                   # (research/ai에서 이식된 것만)
│
├── edge/                           # Raspberry Pi 엣지 (수동 배포)
│   ├── camera/                     # 카메라 제어
│   ├── motor/                      # 모터 제어
│   └── mqtt/                       # MQTT 통신
│
├── research/                       # 실험/연구 코드 (배포 없음)
│   ├── ai/                         # Colab 실험, 모델 학습 스크립트
│   │   ├── notebooks/              # Jupyter/Colab 노트북
│   │   ├── experiments/            # 실험 결과
│   │   └── datasets/               # 데이터셋 처리 스크립트
│   └── hw/                         # HW 테스트 코드, 회로 설계
│       ├── circuit/                # 회로 설계 파일
│       ├── 3d-models/              # 3D 모델 파일
│       └── test-scripts/           # HW 테스트 스크립트
│
├── infra/                          # 인프라 설정
│   ├── docker-compose.yml          # 개발 환경
│   ├── docker-compose.prod.yml     # 운영 환경
│   ├── mosquitto/                  # MQTT 브로커 설정
│   └── nginx/
│
├── docs/                           # 프로젝트 문서
│   ├── api/
│   ├── architecture/
│   └── guides/
│
└── scripts/                        # 유틸리티 스크립트
    ├── setup.sh
    ├── edge-deploy.sh              # Raspberry Pi 배포 스크립트
    └── seed-data.sh
```

---

## 5. Jira 연동 규칙

### 자동 연동 방식

브랜치명 또는 커밋 메시지에 Jira 이슈 키가 포함되면 자동으로 연동된다.

```
브랜치명에 이슈 키 포함
→ Jira 이슈 상세 "개발" 섹션에 브랜치 자동 표시

커밋 메시지에 이슈 키 포함
→ Jira 이슈에 커밋 자동 연결

MR 제목/본문에 이슈 키 포함
→ Jira 이슈에 MR 자동 연결
```

### Jira 이슈 상태 자동 전환 (Webhook 설정 시)

```
feature 브랜치 생성   → Jira Task: To Do → In Progress
MR 생성              → Jira Task: In Progress → In Review
MR 머지 (develop/*)  → Jira Task: In Review → Done
```

### GitLab-Jira 연동 설정

```
GitLab 프로젝트 → Settings → Integrations → Jira
→ Jira URL 입력
→ 인증 정보 입력 (API Token)
→ Trigger: Commit / MR 모두 체크
→ Save
```

---

## 6. GitLab → Mattermost 알림 연동

### 알림 설정 방법

```
1. Mattermost → 채널 설정 → Integrations → Incoming Webhook
   → Webhook URL 복사

2. GitLab 프로젝트 → Settings → Integrations → Mattermost notifications
   → Webhook URL 붙여넣기
   → 아래 권장 트리거 설정
   → Save
```

### 권장 알림 트리거 설정

| 트리거 | 설정 | 이유 |
|---|---|---|
| Push events | ❌ 끔 | 너무 빈번, 노이즈 |
| MR events | ✅ 켬 | 리뷰 요청/승인/머지 인지 필요 |
| Pipeline events | ✅ 켬 | CI 실패 즉시 인지 필요 |
| Issue events | ❌ 끔 | Jira에서 관리 |
| Tag push events | ✅ 켬 | 배포 시점 팀 공유 필요 |
| Comment events | ❌ 끔 | 노이즈 |

### Mattermost 알림 예시

```
✅ [MR Merged] [feat] YOLO 사람 객체 탐지 구현 [S14P31S302-123]
   by @홍길동 → develop/ai

❌ [Pipeline Failed] feature/S14P31S302-123-yolo-object-detection
   Stage: test | Job: unit-test
   by @홍길동

🏷️ [Tag Created] v1.0.0-mvp → 서버 배포 완료
   by @홍길동
```

### Jira → Mattermost 알림 연동 (선택)

```
Jira → 프로젝트 설정 → Automation → 새 규칙
→ 트리거: 이슈 상태 변경 → Done
→ 액션: Webhook → Mattermost Incoming Webhook URL
→ 메시지: "✅ {{issue.key}} {{issue.summary}} 완료 by {{issue.assignee}}"
```

---

## 7. CI/CD 파이프라인 구성

### 파이프라인 실행 기준

```
feature/* 푸시     → lint + test (변경된 컴포넌트만)
develop/* 머지     → lint + test (변경된 컴포넌트만)
main 머지          → lint + test + build + deploy (자동)
main 태그 생성     → deploy:production (수동 트리거)
research/* 푸시   → 파이프라인 없음
```

### `.gitlab-ci.yml`

```yaml
stages:
  - lint
  - test
  - build
  - deploy

# ──────────────────────────────────────
# research/* 브랜치는 CI 제외
# ──────────────────────────────────────
workflow:
  rules:
    - if: '$CI_COMMIT_BRANCH =~ /^research\//'
      when: never
    - when: always

# ──────────────────────────────────────
# BE
# ──────────────────────────────────────
be:lint:
  stage: lint
  image: python:3.11
  script:
    - cd backend
    - pip install flake8 black --quiet
    - black --check .
    - flake8 .
  rules:
    - changes:
        - backend/**/*

be:test:
  stage: test
  image: python:3.11
  script:
    - cd backend
    - pip install -r requirements.txt --quiet
    - pytest tests/ -v
  rules:
    - changes:
        - backend/**/*

# ──────────────────────────────────────
# FE
# ──────────────────────────────────────
fe:lint:
  stage: lint
  image: node:20
  script:
    - cd frontend
    - npm ci
    - npm run lint
  rules:
    - changes:
        - frontend/**/*

# ──────────────────────────────────────
# AI
# ──────────────────────────────────────
ai:test:
  stage: test
  image: python:3.11
  script:
    - cd ai
    - pip install -r requirements.txt --quiet
    - pytest tests/ -v
  rules:
    - changes:
        - ai/**/*

# ──────────────────────────────────────
# 빌드 & 배포 (main 머지 시 자동)
# ──────────────────────────────────────
build:
  stage: build
  image: docker:24
  services:
    - docker:dind
  script:
    - docker-compose -f infra/docker-compose.prod.yml build
  only:
    - main

deploy:
  stage: deploy
  script:
    - ssh $EC2_USER@$EC2_HOST
      "cd /app &&
       git pull origin main &&
       docker-compose -f infra/docker-compose.prod.yml up -d --build"
  only:
    - main
  environment:
    name: production

# ──────────────────────────────────────
# edge 배포는 CI 없음 → 수동 스크립트 사용
# scripts/edge-deploy.sh 참고
# ──────────────────────────────────────
```

### Edge(Raspberry Pi) 수동 배포 스크립트

> `scripts/edge-deploy.sh`

```bash
#!/bin/bash
# Raspberry Pi 수동 배포 스크립트
# 사용법: ./scripts/edge-deploy.sh

EDGE_HOST="pi@192.168.x.x"
EDGE_PATH="/home/pi/project/edge"

echo "Edge 배포 시작..."
ssh $EDGE_HOST "
  cd $EDGE_PATH &&
  git pull origin develop/edge &&
  pip install -r requirements.txt &&
  sudo systemctl restart edge-agent
"
echo "Edge 배포 완료"
```

---

## 8. Git 운영 규칙 요약

### 일반 규칙

```
1. main, develop/* 직접 푸시 금지
2. feature/* 브랜치는 반드시 Jira 이슈 키 포함
3. 커밋 메시지는 반드시 Jira 이슈 키 포함
4. MR 없이 develop/* 머지 금지
5. 리뷰어 승인 1개 이상 필수
6. CI 파이프라인 통과 후 머지
7. 머지 후 feature/* 브랜치 삭제
8. research/* 브랜치는 위 규칙 적용 안 함 (자유롭게 사용)
```

### 일반 작업 흐름 (1 Task = 1 브랜치 = 1 MR)

```bash
# 1. Jira Task 확인 → 이슈 키 메모 (예: S14P31S302-123)

# 2. 해당 컴포넌트 develop/* 에서 분기
git checkout develop/be   # BE 작업이면
git pull origin develop/be
git checkout -b feature/S14P31S302-123-sku-inventory-api

# 3. 작업 + 커밋
git add .
git commit -m "feat: SKU별 재고 수량 산출 API 구현 [S14P31S302-123]"

# 4. 원격 푸시
git push origin feature/S14P31S302-123-sku-inventory-api

# 5. GitLab에서 MR 생성
#    Source: feature/S14P31S302-123-...
#    Target: develop/be
#    템플릿 작성 + 리뷰어 지정

# 6. 리뷰 승인 + CI 통과 → 머지
# 7. Jira Task Done 처리 (Webhook 설정 시 자동)
```

### research 작업 흐름

```bash
# 실험 코드는 자유롭게 커밋
git checkout research/ai
git add notebooks/yolo-experiment.ipynb
git commit -m "YOLO v8 vs v9 정확도 비교 실험"
git push origin research/ai

# 실험 결과 중 서비스에 쓸 코드 추출 시
# → ai/ 폴더에 이식 후 develop/ai로 MR
git checkout develop/ai
git pull origin develop/ai
git checkout -b feature/S14P31S302-456-yolo-model-integration
# ai/ 폴더에 코드 이식 후 MR 생성
```

### develop/* → main 머지 흐름

```bash
# 컴포넌트별 안정화 확인 후 팀장/담당자가 진행

# 1. develop/be → main MR 생성
# 2. develop/fe → main MR 생성
# 3. develop/ai → main MR 생성
# (각각 MR 생성 후 순서대로 머지)

# 4. main 머지 → CI/CD 자동 배포 트리거
# 5. 서버에서 통합 테스트 수행
# 6. 이상 없으면 태그 생성
git tag -a v1.0.0-mvp -m "MVP 배포"
git push origin v1.0.0-mvp
```

### 태그 전략

```
형식: v{major}.{minor}.{patch}

v1.0.0-mvp   MVP 최초 배포
v1.0.1       버그 수정 배포
v1.1.0       Post-MVP 기능 추가
v2.0.0       대규모 변경
```