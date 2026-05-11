# EC2 서버 세팅 런북 (GitOps 방식)

> 프로젝트: AI 비전 기반 지능형 재고 자율 운영 시스템  
> 서버: k14s302.p.ssafy.io (43.203.121.15)  
> OS: Ubuntu 22.04  
> 작성일: 2026-04-28  
> 방식: GitOps — 모든 설정 파일을 GitLab 레포에서 관리, EC2는 git clone 후 실행만

---

## 설계 원칙

```
모든 인프라 설정은 GitLab 레포에서 관리한다.
EC2는 git clone + docker compose up 만으로 전체 환경이 재현되어야 한다.
비밀값(.env)과 프론트 정적 자원(~/app/frontend/)만 EC2 호스트에서 관리한다.
Jenkins가 모든 배포를 자동으로 처리한다. EC2에 직접 접속할 일이 거의 없다.
```

### 레포 구조

```
S14P31S302/
├── backend/                  # FastAPI 소스 + Dockerfile
├── frontend/                 # Vanilla JS
├── ai/                       # 추론 서버 (온프레미스 PC 별도 배포)
├── onpremise/embedded/       # Raspberry Pi 코드 + Device Control API
├── infra/
│   ├── nginx/
│   │   └── default.conf      # Nginx 설정
│   └── mosquitto/
│       └── mosquitto.conf    # Mosquitto 설정
├── docker-compose.yml        # 전체 서비스 구성
├── Jenkinsfile               # CI/CD 파이프라인 정의
├── .env.example              # 환경변수 템플릿
└── docs/
```

---

## 목차

1. [SSH 접속](#1-ssh-접속)
2. [서버 초기 설정](#2-서버-초기-설정)
3. [Docker 설치](#3-docker-설치)
4. [SSL 인증서 발급](#4-ssl-인증서-발급)
5. [레포 클론 및 환경변수 설정](#5-레포-클론-및-환경변수-설정)
6. [Docker Compose 실행](#6-docker-compose-실행)
7. [Jenkins 초기 설정](#7-jenkins-초기-설정)
8. [GitLab 연동 및 CI/CD 설정](#8-gitlab-연동-및-cicd-설정)
9. [GitLab Merge Request 설정](#9-gitlab-merge-request-설정)
10. [트러블슈팅](#10-트러블슈팅)

---

## 1. SSH 접속

### pem 키 경로로 이동 (Windows)

```powershell
cd C:\Users\SSAFY\Desktop\final-project\key
```

### pem 키 권한 설정 (Windows - 최초 1회)

```powershell
icacls "K14S302T.pem" /inheritance:r
icacls "K14S302T.pem" /grant:r "$($env:USERNAME):(R)"
```

### SSH 접속

```bash
ssh -i "K14S302T.pem" ubuntu@k14s302.p.ssafy.io
```

### 포트포워딩 (대시보드 로컬 확인 시)

```bash
ssh -i "K14S302T.pem" -L 8080:localhost:8080 ubuntu@k14s302.p.ssafy.io
```

---

## 2. 서버 초기 설정

### 패키지 업데이트

```bash
sudo apt update && sudo apt upgrade -y
```

### 재시작

```bash
sudo reboot
```

### 유틸리티 설치

```bash
sudo apt install -y tree
```

### UFW 방화벽 포트 설정

```bash
sudo ufw allow 22/tcp      # SSH
sudo ufw allow 80/tcp      # HTTP
sudo ufw allow 443/tcp     # HTTPS
sudo ufw allow 8080/tcp    # Jenkins
sudo ufw allow 1883/tcp    # MQTT
sudo ufw allow 9001/tcp    # MQTT WebSocket
sudo ufw status
```

---

## 3. Docker 설치

```bash
# 기존 Docker 제거 (충돌 방지)
sudo apt remove docker docker-engine docker.io containerd runc

# 필수 패키지 설치
sudo apt install -y ca-certificates curl gnupg lsb-release

# Docker 공식 GPG 키 추가
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Docker 저장소 추가
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Docker 설치
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# sudo 없이 docker 사용
sudo usermod -aG docker ubuntu

# 설치 확인 (재로그인 후)
docker --version
docker compose version
```

---

## 4. SSL 인증서 발급

> ⚠️ 레포 클론 및 docker compose 실행 전에 먼저 발급해야 한다.  
> nginx 컨테이너가 인증서를 마운트하기 때문.

```bash
# Certbot 설치
sudo apt install -y certbot

# standalone 방식으로 발급 (nginx 없는 상태에서)
sudo certbot certonly --standalone -d k14s302.p.ssafy.io
```

### 발급 확인

```bash
ls /etc/letsencrypt/live/k14s302.p.ssafy.io/
# fullchain.pem, privkey.pem 존재하면 성공
```

### 자동 갱신 확인

```bash
sudo certbot renew --dry-run
```

> Let's Encrypt 인증서는 90일마다 만료. certbot 자동 갱신 크론잡이 등록되어 있음.

---

## 5. 레포 클론 및 환경변수 설정

### GitLab Access Token 발급

1. GitLab 프로젝트 → **Settings → Access Tokens**
2. 토큰 이름: `jenkins`, Role: `Developer`
3. 권한: `read_repository`, `write_repository`
4. 발급된 토큰 저장 (다시 볼 수 없음)

### 레포 클론

```bash
cd ~
git clone https://kfor11:ACCESS_TOKEN@lab.ssafy.com/s14-final/S14P31S302.git app
cd ~/app
```

> `app` 이름으로 클론하는 이유: docker-compose.yml의 `name: app` 설정과 일치시켜 기존 volume을 재사용하기 위함

### 환경변수 설정

```bash
cp .env.example .env
nano .env
```

`.env` 파일에서 실제 값 채우기:

```env
# DB
MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=실제비밀번호
MYSQL_ROOT_PASSWORD=실제비밀번호
MYSQL_DATABASE=inventory
REDIS_HOST=redis

# JWT
JWT_SECRET=실제시크릿
JWT_EXPIRE=3600

# AWS
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_S3_BUCKET_NAME=
AWS_REGION=ap-northeast-2

# MQTT
MQTT_BROKER_HOST=mosquitto
MQTT_BROKER_PORT=1883
```

> ⚠️ `.env` 파일은 절대 GitLab에 커밋하지 말 것

---

## 6. Docker Compose 실행

```bash
cd ~/app
docker compose up -d
```

### 상태 확인

```bash
docker compose ps
```

모든 컨테이너 `Up` 상태 확인:

| 컨테이너 | 포트 | 역할 |
|----------|------|------|
| nginx | 80, 443 | 리버스 프록시 + 프론트 서빙 |
| backend | - (내부) | FastAPI |
| mongodb | - (내부) | 이벤트·재고 데이터 |
| mysql | - (내부) | 집계·발주 이력 |
| redis | - (내부) | 캐시·중복 방지 |
| mosquitto | 1883, 9001 | MQTT 브로커 |
| jenkins | 8080 | CI/CD |

### 동작 확인

```
https://k14s302.p.ssafy.io/api/
→ {"status": "ok", "message": "Backend is running"}

http://k14s302.p.ssafy.io:8080
→ Jenkins 대시보드
```

---

## 7. Jenkins 초기 설정

### 초기 비밀번호 확인

```bash
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

### Jenkins 컨테이너 Docker 환경 설정

> Jenkins 컨테이너 안에서 docker 명령어를 사용하기 위해 필요

```bash
# Docker CLI 설치
docker exec -u root jenkins bash -c "apt-get update && apt-get install -y docker.io"

# Docker Compose V2 설치
docker exec -u root jenkins bash -c "
  mkdir -p /usr/local/lib/docker/cli-plugins && \
  curl -SL https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-linux-x86_64 \
    -o /usr/local/lib/docker/cli-plugins/docker-compose && \
  chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
"

# docker.sock 그룹 ID 맞추기
docker exec -u root jenkins bash -c "
  groupmod -g $(stat -c '%g' /var/run/docker.sock) docker && \
  usermod -aG docker jenkins
"

# Jenkins 재시작
docker restart jenkins
```

### 설치 확인

```bash
docker exec jenkins docker --version
docker exec jenkins docker compose version
```

### 초기 설정 순서

1. `http://k14s302.p.ssafy.io:8080` 접속
2. 초기 비밀번호 입력 → Continue
3. **Install suggested plugins** 선택
4. Admin 계정 생성
5. Jenkins URL: `http://k14s302.p.ssafy.io:8080/` → Save and Finish

### Jenkins API Token 발급

1. Jenkins → 우측 상단 **admin → Configure**
2. **API Token → Add new Token**
3. 토큰 이름: `gitlab-webhook`
4. **Generate → 토큰 복사** (다시 볼 수 없음)

---

## 8. GitLab 연동 및 CI/CD 설정

### GitLab 플러그인 설치

1. Jenkins → **Manage Jenkins → Plugins → Available plugins**
2. `GitLab` 검색 → **GitLab 1.9.x** 선택
3. **Install** → 재시작

### GitLab 자격증명 등록

1. Jenkins → **Manage Jenkins → Credentials**
2. **System → Global credentials → Add Credentials**
3. Kind: `Username with password`
   - Username: GitLab 아이디 (예: `kfor11`)
   - Password: GitLab Access Token
   - ID: `gitlab-credentials`

### Jenkins Pipeline 생성

1. Jenkins → **새로운 Item**
2. 이름: `S14P31S302`, **Pipeline** 선택 → OK
3. **Triggers** → **Build when a change is pushed to GitLab** 체크
   - Push Events만 체크, 나머지 해제
4. **Pipeline → Definition**: `Pipeline script from SCM`
   - SCM: `Git`
   - Repository URL: `https://lab.ssafy.com/s14-final/S14P31S302.git`
   - Credentials: `gitlab-credentials`
   - Branch: `*/master`
   - Script Path: `Jenkinsfile`
5. **Save**

### GitLab Webhook 설정

1. GitLab 프로젝트 → **Settings → Webhooks**
2. URL:
```
http://admin:API_TOKEN@k14s302.p.ssafy.io:8080/project/S14P31S302
```
3. Trigger: **Push events** → Wildcard pattern → `master`
4. SSL verification → **체크 해제**
5. **Add webhook** → **Test → Push events** → HTTP 200 확인

### Jenkinsfile (레포 루트에 존재)

```groovy
pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Deploy Backend') {
            when {
                changeset "backend/**"
            }
            steps {
                sh 'docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build backend'
            }
        }

        stage('Deploy Frontend') {
            when {
                changeset "frontend/**"
            }
            steps {
                // ⚠️ 현재는 Vite 빌드 산출물(dist/)이 아닌 소스를 그대로 떨군다.
                //    프론트가 빌드 단계 도입하면 cp 대상 경로를 dist/ 로 바꿔야 함.
                sh '''
                    cp -r ${WORKSPACE}/frontend/* /home/ubuntu/app/frontend/
                    docker compose -f ${WORKSPACE}/docker-compose.yml restart nginx
                '''
            }
        }

        stage('Reload Infra') {
            when {
                anyOf {
                    changeset "infra/**"
                    changeset "docker-compose.yml"
                }
            }
            steps {
                // infra 설정 변경 시 nginx/mosquitto 재시작
                // ⚠️ --force-recreate 로 약 30초 다운타임 발생
                sh '''
                    docker compose -f ${WORKSPACE}/docker-compose.yml \
                      up -d --force-recreate nginx mosquitto
                '''
            }
        }
    }

    post {
        success {
            echo '✅ 배포 성공!'
        }
        failure {
            echo '❌ 배포 실패!'
        }
    }
}
```

### 배포 트리거 요약

| 변경 경로 | 트리거 스테이지 | 동작 |
|-----------|----------------|------|
| `backend/**` | Deploy Backend | Docker 재빌드 + 재시작 |
| `frontend/**` | Deploy Frontend | 파일 복사 + nginx 재시작 |
| `infra/**` | Reload Infra | nginx + mosquitto 재시작 |
| `docker-compose.yml` | Reload Infra | nginx + mosquitto 재시작 |
| 그 외 (ai, embedded, docs 등) | 없음 | 배포 안됨 |

### 배포 대상

| 디렉토리 | 자동 배포 | 비고 |
|----------|-----------|------|
| `backend/` | ✅ | EC2 Docker 재빌드 |
| `frontend/` | ✅ | nginx 재시작 |
| `ai/` | ❌ | 온프레미스 PC 별도 배포 |
| `onpremise/embedded/` | ❌ | 온프레미스 노드 별도 배포 |
| `docs/` | ❌ | |

---

## 9. GitLab Merge Request 설정

### Merge 전략 설정

GitLab 프로젝트 → **Settings → Merge requests**

| 설정 | 값 | 이유 |
|------|-----|------|
| Merge method | `Fast-forward merge` | 머지 커밋 없이 깔끔한 히스토리 |
| Squash commits | `Require` | Jenkins changeset이 변경 파일 정확히 인식 |
| Enable "Delete source branch" | ✅ | 머지 후 브랜치 자동 삭제 |

> ⚠️ Squash + Fast-forward 조합이 아니면 Jenkins `changeset`이 변경 파일을 인식 못해 배포가 skip됨

### 브랜치 전략

```
master      → 배포 브랜치 (직접 push 금지, MR로만 merge)
develop     → 통합 브랜치
feature/*   → 기능 개발
  feature/be-xxx    백엔드
  feature/fe-xxx    프론트
  feature/ai-xxx    AI
  feature/em-xxx    임베디드
```

---

## 10. 트러블슈팅

### docker: not found (Jenkins 컨테이너)

```bash
docker exec -u root jenkins bash -c "apt-get update && apt-get install -y docker.io"
```

### docker compose: unknown shorthand flag '-f'

Docker Compose V2가 없는 것. V2 플러그인 설치 필요:

```bash
docker exec -u root jenkins bash -c "
  mkdir -p /usr/local/lib/docker/cli-plugins && \
  curl -SL https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-linux-x86_64 \
    -o /usr/local/lib/docker/cli-plugins/docker-compose && \
  chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
"
```

### permission denied: docker.sock

```bash
docker exec -u root jenkins bash -c "
  groupmod -g $(stat -c '%g' /var/run/docker.sock) docker && \
  usermod -aG docker jenkins
"
docker restart jenkins
```

### Jenkins Webhook 403 Unauthorized

Webhook URL에 Jenkins API Token 포함:
```
http://admin:API_TOKEN@k14s302.p.ssafy.io:8080/project/S14P31S302
```

### Deploy Backend/Frontend skipped due to when conditional

수동 빌드 시 정상 동작. GitLab push로 트리거되어야 `changeset`이 채워짐.  
Squash merge 미적용 시에도 발생 → GitLab MR 설정에서 Squash Require 확인.

### nginx: host not found in upstream "backend"

backend 컨테이너가 죽어있는 상태. backend 먼저 복구 후 nginx 재시작:

```bash
docker compose up -d --build backend
docker compose restart nginx
```

---

## 변경 이력

| 날짜 | 내용 |
|------|------|
| 2026-04-27 | 초기 EC2 직접 설정 방식으로 인프라 구성 완료 |
| 2026-04-28 | GitOps 방식으로 런북 재작성 (설정 파일 전체 레포 이전) |
| 2026-04-28 | Jenkinsfile Reload Infra 스테이지 추가 (infra/docker-compose.yml 변경 시 자동 재시작) |
| 2026-04-28 | ~/repo/ 삭제 완료 — Jenkins가 모든 배포 자동 처리 |