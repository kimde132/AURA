# EC2 서버 세팅 런북 (Runbook)

> 프로젝트: AI 비전 기반 지능형 재고 자율 운영 시스템  
> 서버: k14s302.p.ssafy.io (43.203.121.15)  
> OS: Ubuntu 22.04  
> 작성일: 2026-04-27  

> ⚠️ **[2026-04-28 갱신]** `docker-compose.yml` / `Jenkinsfile` / `backend/Dockerfile` 이 리포 루트로 이전되었습니다. 5·8·12 번 섹션의 인라인 정의는 **초기 셋업 시점의 기록**이며, 현재 운영 정의는 리포 파일을 따릅니다. 마이그레이션 절차 및 현재 canonical 위치는 → [13. 컴포즈/CI 정의 리포 이전](#13-컴포즈ci-정의-리포-이전-2026-04-28) 참조.

---

## 목차

1. [SSH 접속](#1-ssh-접속)
2. [서버 초기 설정](#2-서버-초기-설정)
3. [Docker 설치](#3-docker-설치)
4. [디렉토리 구조 구성](#4-디렉토리-구조-구성)
5. [Docker Compose 구성](#5-docker-compose-구성)
6. [Mosquitto 설정](#6-mosquitto-설정)
7. [Nginx 설정](#7-nginx-설정)
8. [Backend 임시 설정](#8-backend-임시-설정)
9. [Jenkins 초기 설정](#9-jenkins-초기-설정)
10. [SSL 인증서 발급](#10-ssl-인증서-발급)
11. [환경변수 관리](#11-환경변수-관리)
12. [CI/CD 파이프라인 (Jenkins + GitLab)](#12-cicd-파이프라인-jenkins--gitlab)
13. [컴포즈/CI 정의 리포 이전 (2026-04-28)](#13-컴포즈ci-정의-리포-이전-2026-04-28)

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

### SSH 접속 명령어

```bash
ssh -i "K14S302T.pem" ubuntu@k14s302.p.ssafy.io
```

### 포트포워딩 (대시보드 로컬 확인 시)

```bash
ssh -i "K14S302T.pem" -L 8080:localhost:8080 ubuntu@k14s302.p.ssafy.io
```

---

## 2. 서버 초기 설정

### 방화벽 상태 확인

```bash
sudo ufw status
```

현재 열려있는 포트:

| 포트 | 용도 |
|------|------|
| 22 | SSH |
| 443 | HTTPS |
| 8989/tcp | 기타 |

### 패키지 업데이트

```bash
sudo apt update && sudo apt upgrade -y
```

### 시스템 재시작

```bash
sudo reboot
```

> 재시작 후 약 1분 뒤 SSH 재접속

---

## 3. Docker 설치

> ✅ 완료 (2026-04-27) — Docker 29.4.1 / Docker Compose v5.1.3

```bash
# 기존 Docker 제거 (충돌 방지) — 없으면 에러 무시
sudo apt remove docker docker-engine docker.io containerd runc

# 필수 패키지 설치
sudo apt install -y ca-certificates curl gnupg lsb-release

# Docker 공식 GPG 키 추가
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# GPG 키 확인
ls -la /etc/apt/keyrings/docker.gpg
# 정상 출력: -rw-r--r-- 1 root root 2760 ...

# Docker 저장소 추가 (주소 등록만 하는 것, 다운로드 아님)
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Docker 설치
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# sudo 없이 docker 사용 설정 (재로그인 필요)
sudo usermod -aG docker ubuntu

# 설치 확인
docker --version        # Docker version 29.4.1
docker compose version  # Docker Compose version v5.1.3

# 재로그인 후 sudo 없이 동작 확인
docker ps
```

---

## 4. 디렉토리 구조 구성

### tree 설치 (디렉토리 구조 확인 도구)

```bash
sudo apt install tree -y
```

### 디렉토리 생성

```bash
mkdir -p ~/app/{backend,frontend,nginx,mosquitto}
```

### 구조 확인

```bash
tree ~/app
# tree 없을 경우
ls -la ~/app
```

최종 구조:

```
/home/ubuntu/
└── app/
    ├── backend/          # FastAPI 소스
    ├── frontend/         # Vanilla JS 빌드 결과물
    ├── nginx/            # Nginx 설정 파일
    ├── mosquitto/        # MQTT 브로커 설정
    ├── .env              # 환경변수
    └── docker-compose.yml
```

---

## 5. Docker Compose 구성

### 포트 설계 원칙

DB는 외부에 직접 노출하지 않고 Docker 내부 네트워크로만 통신한다.

```
외부 → Nginx (80/443) → FastAPI → DB (내부 통신)
외부 → Jenkins (8080) → CI/CD
외부 → Mosquitto (1883/9001) → Raspberry Pi MQTT 통신
```

| 컨테이너 | 이미지 | 외부 포트 | 비고 |
|----------|--------|-----------|------|
| nginx | nginx:alpine | 80, 443 | 외부 공개 |
| backend | python:3.11 | - | 내부만 |
| mongodb | mongo:6 | - | 내부만 |
| mysql | mysql:8 | - | 내부만 |
| redis | redis:7-alpine | - | 내부만 |
| mosquitto | eclipse-mosquitto | 1883, 9001 | Raspberry Pi 연결 |
| jenkins | jenkins/jenkins:lts | 8080 | CI/CD |

### docker-compose.yml 생성

```bash
cd ~/app
nano docker-compose.yml
```

```yaml
services:

  nginx:
    image: nginx:alpine
    container_name: nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx:/etc/nginx/conf.d
      - ./frontend:/usr/share/nginx/html
    depends_on:
      - backend
    networks:
      - app-network
    restart: unless-stopped

  backend:
    build: ./backend
    container_name: backend
    env_file:
      - .env
    depends_on:
      - mongodb
      - mysql
      - redis
    networks:
      - app-network
    restart: unless-stopped

  mongodb:
    image: mongo:6
    container_name: mongodb
    env_file:
      - .env
    volumes:
      - mongodb_data:/data/db
    networks:
      - app-network
    restart: unless-stopped

  mysql:
    image: mysql:8
    container_name: mysql
    env_file:
      - .env
    volumes:
      - mysql_data:/var/lib/mysql
    networks:
      - app-network
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    container_name: redis
    volumes:
      - redis_data:/data
    networks:
      - app-network
    restart: unless-stopped

  mosquitto:
    image: eclipse-mosquitto:latest
    container_name: mosquitto
    ports:
      - "1883:1883"
      - "9001:9001"
    volumes:
      - ./mosquitto:/mosquitto/config
    networks:
      - app-network
    restart: unless-stopped

  jenkins:
    image: jenkins/jenkins:lts
    container_name: jenkins
    ports:
      - "8080:8080"
    volumes:
      - jenkins_data:/var/jenkins_home
      - /var/run/docker.sock:/var/run/docker.sock
    networks:
      - app-network
    restart: unless-stopped

networks:
  app-network:
    driver: bridge

volumes:
  mongodb_data:
  mysql_data:
  redis_data:
  jenkins_data:
```

### UFW 포트 추가 (방화벽)

```bash
sudo ufw allow 80/tcp     # HTTP
sudo ufw allow 8080/tcp   # Jenkins
sudo ufw allow 1883/tcp   # MQTT
sudo ufw allow 9001/tcp   # MQTT WebSocket
sudo ufw status
```

### 문법 검증

```bash
docker compose -f ~/app/docker-compose.yml config
```

> `.env` 파일 없으면 에러 발생 → 8번 환경변수 설정 먼저 진행

### 실행 확인

```bash
docker compose up -d
docker compose ps
```

---

## 6. Mosquitto 설정

> ✅ 완료 (2026-04-27)

### mosquitto.conf 생성

```bash
nano ~/app/mosquitto/mosquitto.conf
```

```conf
listener 1883
listener 9001
protocol websockets

allow_anonymous true

persistence true
persistence_location /mosquitto/data/

log_dest file /mosquitto/log/mosquitto.log
log_dest stdout
```

| 설정 | 의미 |
|------|------|
| `listener 1883` | MQTT 기본 포트 |
| `listener 9001` + `protocol websockets` | 브라우저/Socket.io 연결용 WebSocket |
| `allow_anonymous true` | 인증 없이 연결 허용 (개발용, 나중에 변경) |
| `persistence true` | 메시지 파일로 저장 (재시작해도 유지) |
| `log_dest` | 로그 파일 + 콘솔 동시 출력 |

> ⚠️ `allow_anonymous true`는 개발용 설정. 운영 전 반드시 인증 설정으로 변경할 것

---

## 7. Nginx 설정

> ✅ 완료 (2026-04-27)

### default.conf 생성

```bash
nano ~/app/nginx/default.conf
```

```nginx
server {
    listen 80;
    server_name k14s302.p.ssafy.io;

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /socket.io/ {
        proxy_pass http://backend:8000/socket.io/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

| 설정 | 의미 |
|------|------|
| `listen 80` | HTTP 포트 (SSL 설정 후 443 추가) |
| `try_files` | SPA 라우팅 지원 (새로고침해도 index.html 반환) |
| `location /api/` | `/api/`로 오는 요청을 FastAPI로 전달 |
| `proxy_set_header` | 클라이언트 실제 IP 등 헤더 전달 |
| `location /socket.io/` | WebSocket 업그레이드 처리 |

---

## 8. Backend 임시 설정

> ✅ 완료 (2026-04-27) — 백엔드 팀 코드 완성 후 교체 예정

### Dockerfile

```bash
nano ~/app/backend/Dockerfile
```

```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN pip install fastapi uvicorn

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

> ⚠️ `COPY . .` 없으면 main.py가 컨테이너 안에 복사되지 않아 실행 실패

### main.py (임시)

```bash
nano ~/app/backend/main.py
```

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"status": "ok", "message": "Backend is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}
```

### 재빌드 및 실행

```bash
docker compose down
docker compose up -d --build
```

### 동작 확인

```bash
# 컨테이너 상태 확인
docker compose ps

# 로그 확인
docker logs backend

# 브라우저 확인: http://k14s302.p.ssafy.io/api/
# → {"status": "ok", "message": "Backend is running"}
```

---

## 9. Jenkins 초기 설정

> ✅ 완료 (2026-04-27) — Jenkins 2.555.1

### 초기 비밀번호 확인

```bash
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

### 설정 순서

1. `http://k14s302.p.ssafy.io:8080` 접속
2. 초기 비밀번호 입력 후 Continue
3. **Install suggested plugins** 선택
4. Admin 계정 생성
5. Jenkins URL 설정 후 완료

---

## 10. SSL 인증서 발급

> ✅ 완료 (2026-04-27)

### Certbot 설치

```bash
sudo apt install -y certbot python3-certbot-nginx
```

### 인증서 발급

> ⚠️ certbot `--nginx` 옵션은 호스트 nginx를 재시작하려 해서 Docker nginx와 포트 충돌 발생  
> → `standalone` 방식으로 Docker nginx를 잠깐 내리고 발급

```bash
# Docker nginx 중지
docker compose stop nginx

# standalone 방식으로 발급
sudo certbot certonly --standalone -d k14s302.p.ssafy.io

# Docker nginx 재시작
docker compose start nginx
```

### docker-compose.yml nginx 볼륨에 인증서 마운트 추가

```yaml
  nginx:
    volumes:
      - ./nginx:/etc/nginx/conf.d
      - ./frontend:/usr/share/nginx/html
      - /etc/letsencrypt:/etc/letsencrypt:ro
```

### nginx/default.conf HTTPS 설정으로 교체

```nginx
server {
    listen 80;
    server_name k14s302.p.ssafy.io;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name k14s302.p.ssafy.io;

    ssl_certificate /etc/letsencrypt/live/k14s302.p.ssafy.io/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/k14s302.p.ssafy.io/privkey.pem;

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /socket.io/ {
        proxy_pass http://backend:8000/socket.io/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

### 동작 확인

```
https://k14s302.p.ssafy.io        → 403 (프론트 파일 없음, 정상)
https://k14s302.p.ssafy.io/api/   → {"status": "ok", "message": "Backend is running"}
```

### 인증서 자동 갱신 확인

```bash
sudo certbot renew --dry-run
```

> Let's Encrypt 인증서는 90일마다 만료 → certbot 자동 갱신 크론잡이 등록되어 있음

---

## 11. 환경변수 관리

> ✅ 완료 (2026-04-27)

### .env 파일 생성

```bash
nano ~/app/.env
```

### .env 파일 구조

```env
# DB
MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=changeme123!
MYSQL_ROOT_PASSWORD=changeme123!
MYSQL_DATABASE=inventory
REDIS_HOST=redis

# JWT
JWT_SECRET=changeme_jwt_secret
JWT_EXPIRE=3600

# AWS
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_S3_BUCKET=

# MQTT
MQTT_BROKER_HOST=mosquitto
MQTT_BROKER_PORT=1883
```

> ⚠️ `changeme123!` 비밀번호는 팀원들과 협의 후 반드시 변경할 것  
> ⚠️ `.env` 파일은 절대 GitLab에 커밋하지 말 것 → `.gitignore`에 추가 필요

---

## 변경 이력

| 날짜 | 내용 | 작성자 |
|------|------|--------|
| 2026-04-27 | 최초 작성 (SSH 접속, 초기 설정) | - |
| 2026-04-27 | Docker 설치, 디렉토리 구성, Docker Compose 작성, 환경변수 설정 완료 | - |
| 2026-04-27 | Mosquitto, Nginx, Backend 임시 설정, Jenkins 초기 설정 완료 | - |
| 2026-04-27 | SSL 인증서 발급 완료 (HTTPS 적용) | - |
| 2026-04-27 | CI/CD 파이프라인 구성 시작 (브랜치 전략 확정) | - |
| 2026-04-27 | CI/CD 파이프라인 완료 (Jenkins + GitLab Webhook 연동) | - |
| 2026-04-28 | docker-compose / Jenkinsfile / Dockerfile 리포 루트로 이전, backend 자동 배포 정상화 | - |

---

## 12. CI/CD 파이프라인 (Jenkins + GitLab)

> ✅ 완료 (2026-04-27)

### 브랜치 전략

```
master    → 배포 브랜치 (merge 시 Jenkins 자동 배포)
develop   → 통합 브랜치
feature/* → 기능 개발 (feature/be-xxx, feature/fe-xxx)
```

### 배포 대상

| 디렉토리 | 배포 대상 | 비고 |
|----------|-----------|------|
| `backend/` | ✅ EC2 자동 배포 | |
| `frontend/` | ✅ EC2 자동 배포 | |
| `ai/` | ❌ 배포 안함 | 온프레미스 PC |
| `onpremise/embedded/` | ❌ 배포 안함 | 온프레미스 노드 |
| `docs/` | ❌ 배포 안함 | |

### GitLab Access Token 발급

1. GitLab 프로젝트 → **Settings → Access Tokens**
2. 토큰 이름: `jenkins`
3. 권한: `read_repository`, `write_repository`
4. 발급된 토큰 복사 (다시 볼 수 없으니 저장)

### Jenkins에 GitLab 자격증명 등록

1. Jenkins → **Dashboard → Manage Jenkins → Credentials**
2. **System → Global credentials → Add Credentials**
3. Kind: `Username with password`
   - Username: GitLab 아이디
   - Password: 발급받은 Access Token
   - ID: `gitlab-credentials`

### Jenkins Pipeline 생성

1. Jenkins → **새로운 Item**
2. 이름: `S14P31S302`
3. **Pipeline** 선택 후 OK
4. Pipeline → Definition: `Pipeline script from SCM`
5. SCM: `Git`
6. Repository URL: `https://lab.ssafy.com/s14-final/S14P31S302`
7. Credentials: `gitlab-credentials`
8. Branch: `*/master`
9. Script Path: `Jenkinsfile`

### Jenkinsfile 작성

프로젝트 루트에 `Jenkinsfile` 생성:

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
                sh '''
                    cd /home/ubuntu/app
                    docker compose up -d --build backend
                '''
            }
        }

        stage('Deploy Frontend') {
            when {
                changeset "frontend/**"
            }
            steps {
                sh '''
                    cp -r frontend/* /home/ubuntu/app/frontend/
                    docker compose restart nginx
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

### Jenkins API Token 발급

> ⚠️ Anonymous 빌드 권한 대신 API Token 방식 사용 (보안)

1. Jenkins → 우측 상단 **admin → Configure**
2. **API Token → Add new Token**
3. 토큰 이름: `gitlab-webhook`
4. **Generate → 토큰 복사** (다시 볼 수 없음)

### GitLab Webhook 설정

1. GitLab 프로젝트 → **Settings → Webhooks**
2. URL:
```
http://admin:API_TOKEN@k14s302.p.ssafy.io:8080/project/S14P31S302
```
3. Trigger: **Push events** → Wildcard pattern → `master`
4. SSL verification → **체크 해제**
5. **Add webhook**

### Webhook 동작 테스트

1. Webhooks 목록 → **Test → Push events**
2. GitLab: `Hook executed successfully: HTTP 200` 확인
3. Jenkins: 자동 빌드 시작 확인

### 전체 CI/CD 흐름

```
GitLab master push/merge
        ↓
GitLab Webhook 트리거
        ↓
Jenkins 빌드 시작
        ↓
backend/ 변경 → Docker 재빌드
frontend/ 변경 → nginx 재시작
        ↓
EC2 자동 배포 완료
```

---

## 13. 컴포즈/CI 정의 리포 이전 (2026-04-28)

> ✅ 완료 (2026-04-28)

### 배경

초기 셋업(섹션 5·8·12)에서는 `docker-compose.yml`, `backend/Dockerfile`, Jenkinsfile 사본이 EC2 호스트(`/home/ubuntu/app/`)에 직접 작성됐다. 다음 문제가 있었다.

1. **Backend 자동 배포가 동작 불가** — compose 의 `build: ./backend` 가 `/home/ubuntu/app/backend/` 를 가리키는데 그 디렉터리에 소스를 넣어주는 단계가 Jenkinsfile 에 없었음.
2. **Jenkins 가 컨테이너 안에서 돌면서 호스트 경로 접근 불가** — 원래 Jenkinsfile 의 `cd /home/ubuntu/app` 이 항상 실패.
3. **버전 관리 부재** — compose/Dockerfile/Jenkinsfile 변경 이력이 git 에 없음.

### 변경 요약

| 항목 | 이전 위치 | 현재 위치 |
|---|---|---|
| `docker-compose.yml` | `/home/ubuntu/app/docker-compose.yml` | 리포 루트 `/docker-compose.yml` |
| `Jenkinsfile` | (이미 리포 루트) | 리포 루트 (workspace 기준 경로로 수정) |
| Backend `Dockerfile` | `/home/ubuntu/app/backend/Dockerfile` (단일 라인 임시본) | 리포 `backend/Dockerfile` (운영용, healthcheck 포함) |
| `.dockerignore` | 없음 | 리포 `backend/.dockerignore` |
| `.env` (비밀값) | `/home/ubuntu/app/.env` | **변경 없음** (호스트에만 존재) |
| `nginx/`, `mosquitto/` 설정 | `/home/ubuntu/app/nginx/`, `/home/ubuntu/app/mosquitto/` | **변경 없음** (호스트에만 존재) |
| Named volume (`mongodb_data` 등) | `app_*` | **변경 없음** (compose 의 `name: app` 으로 고정) |

### Compose project name 보존

리포 루트로 옮기면 compose 가 디렉터리 이름을 project name 으로 쓰므로 named volume 이름이 바뀌어 기존 DB 와 끊긴다. 이를 방지하기 위해 컴포즈 파일 상단에 다음을 명시했다.

```yaml
name: app
```

### Bind mount 설계

이 컴포즈는 EC2 1 대 전용이며, 다음 호스트 경로를 절대경로로 마운트한다.

| 호스트 경로 | 컨테이너 경로 | 용도 |
|---|---|---|
| `/home/ubuntu/app/.env` | `(env_file)` | 비밀값 |
| `/home/ubuntu/app/nginx` | `/etc/nginx/conf.d` | nginx conf |
| `/home/ubuntu/app/frontend` | `/usr/share/nginx/html` | 프론트 정적 자원 |
| `/home/ubuntu/app/mosquitto` | `/mosquitto/config` | MQTT 설정 |
| `/etc/letsencrypt` | `/etc/letsencrypt:ro` | SSL 인증서 |
| `/home/ubuntu/app` | `/home/ubuntu/app` (jenkins) | (a) Deploy Frontend 의 cp 대상, (b) compose CLI 가 backend env_file 을 읽기 위함 |
| `/var/run/docker.sock` | `/var/run/docker.sock` (jenkins) | 호스트 docker daemon 사용 |

### Cutover 절차

1. **EC2 에 리포 클론** — Jenkins 와 별도로 호스트에 한 벌 둔다 (재기동/디버깅용).

   ```bash
   ssh -i "K14S302T.pem" ubuntu@k14s302.p.ssafy.io
   cd ~
   git clone https://lab.ssafy.com/s14-final/S14P31S302 repo
   cd repo
   git checkout master
   ```

2. **새 컴포즈로 up** — `name: app` 이 명시돼 있어 기존 named volume 을 그대로 이어받는다.

   ```bash
   docker compose -f ~/repo/docker-compose.yml up -d
   docker compose -f ~/repo/docker-compose.yml ps
   ```

   변경된 서비스(jenkins: bind mount 추가, nginx: 동일 효과지만 절대경로로 명시 등)만 recreate 되고 나머지는 그대로 둔다.

3. **검증**

   ```bash
   docker logs backend       # FastAPI 부팅 로그
   curl http://localhost:8000/   # backend 헬스체크 (host network 가 아니면 nginx 경유)
   curl https://k14s302.p.ssafy.io/api/   # nginx → backend 경로
   ```

4. **이전 정의 정리** — 검증 완료 후 호스트의 구버전을 비활성화한다.

   ```bash
   mv ~/app/docker-compose.yml      ~/app/docker-compose.yml.bak.20260428
   mv ~/app/backend/Dockerfile      ~/app/backend/Dockerfile.bak.20260428
   mv ~/app/backend/main.py         ~/app/backend/main.py.bak.20260428
   ```

   > ⚠️ `~/app/.env`, `~/app/nginx/`, `~/app/mosquitto/`, `~/app/frontend/` 는 **계속 사용**한다. 지우면 안 됨.

### 운영 명령 변경

| 작업 | 이전 | 현재 |
|---|---|---|
| 전체 재기동 | `cd ~/app && docker compose up -d` | `cd ~/repo && git pull && docker compose up -d` |
| 백엔드만 빌드 | (불가) | Jenkins 자동 / 수동시 `docker compose -f ~/repo/docker-compose.yml up -d --build backend` |
| Jenkins 자체 재기동 | `cd ~/app && docker compose up -d --force-recreate jenkins` | `cd ~/repo && git pull && docker compose up -d --force-recreate jenkins` |