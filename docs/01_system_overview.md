# 01. 시스템 개요

## 프로젝트

| 항목 | 내용 |
|---|---|
| 프로젝트명 | **AURA** (AI 비전 기반 지능형 재고 자율 운영 시스템) |
| 도메인 | 병원 창고 의약품 재고 관리 |
| 목적 | AI 카메라로 재고 자동 스캔 → 실시간 재고 현황 제공 |
| 인계 대상 | DHL (오픈이노베이션 프로젝트) |

상세 기능 명세는 [`00_feature_spec.md`](./00_feature_spec.md) 참조.

---

## 기술 스택

### Backend
```
Python 3.11 + FastAPI 0.115+
Motor 3.6+              (MongoDB 비동기 드라이버)
SQLAlchemy 2.0+ async + aiomysql
redis[hiredis] 5.0+
python-socketio[asyncio] 5.11.4
APScheduler 3.10.4
passlib[bcrypt] 1.7.4 + bcrypt 4.0.1
python-jose             (JWT)
```

### Device Control API (온프레미스)
```
Python 3.11 + FastAPI
httpx                   (클라우드 백엔드 호출)
asyncio                 (Section별 타이머 관리)
```

### Frontend
```
Vanilla JS, HTML5, Bootstrap, D3.js
socket.io-client
```

### Infra
```
AWS EC2 (Ubuntu)
Docker Compose
Jenkins                 (CI/CD)
nginx                   (리버스 프록시, SSL 종료)
MongoDB 6               (Replica Set rs0)
MySQL 8
Redis 7
Mosquitto               (MQTT 브로커)
Prometheus + Grafana + Pushgateway
```

---

## EC2 인프라

| 항목 | 값 |
|---|---|
| EC2 IP | 43.203.121.15 |
| 도메인 | k14s302.p.ssafy.io |
| Jenkins | k14s302.p.ssafy.io:8080 |
| Swagger | https://k14s302.p.ssafy.io/api/v1/docs |

### 컨테이너 구성

| 서비스 | 포트 | 비고 |
|---|---|---|
| nginx | 80, 443 | SSL 종료, /api 프록시, /socket.io 프록시 |
| backend | 8000 (내부) | FastAPI 본체, healthy |
| device_control | 8001 | Device Control API (개발 EC2 임시 배포) |
| mongodb | 내부 | Replica Set PRIMARY (rs0) |
| mysql | 127.0.0.1:3306 | localhost-only |
| redis | 6379 (내부) | 알림 상태 / JWT blacklist |
| mosquitto | 1883, 9001 | MQTT 브로커 |
| jenkins | 8080 | CI/CD |
| prometheus | 9090 (내부) | 메트릭 수집 |
| grafana | 3000 (내부) | 대시보드 |
| pushgateway | 9091 | 온프레미스 메트릭 Push 수신 |

운영(온프레미스) 배포에서는 `device_control + mosquitto + Jetson`이 별도 노드로 분리됩니다 (ADR-016 결정 5).

---

## 주요 경로

```
Jenkins workspace : /var/jenkins_home/workspace/S14P31S302/
환경변수          : /home/ubuntu/app/.env
nginx 설정        : /home/ubuntu/app/nginx/default.conf
MongoDB keyFile   : /home/ubuntu/app/mongodb-keyfile
mosquitto 설정    : /home/ubuntu/app/mosquitto/
```

### `.env` 주요 항목

```
MYSQL_HOST=mysql
MYSQL_USER=root
MYSQL_DATABASE=aura

MONGODB_HOST=mongodb
MONGO_INITDB_ROOT_USERNAME=admin

REDIS_HOST=redis
MQTT_BROKER_HOST=mosquitto

JWT_SECRET=...
```

---

## DB 접속

### MySQL (DBeaver SSH 터널)
```
SSH    : 43.203.121.15:22, ubuntu, Public Key
DB     : 127.0.0.1:3306, aura, root
Driver : allowPublicKeyRetrieval=true, useSSL=false
```

### MongoDB (mongosh)
```
docker exec -it mongodb mongosh \
  -u admin -p {password} \
  --authenticationDatabase admin
```
비밀번호: `.env` 의 `MONGO_INITDB_ROOT_PASSWORD`.

### MySQL (직접)
```
docker exec -it mysql mysql -u root -p aura
```

---

## 초기 데이터

```
site  : site-001 (AURA 병원 창고)
admin : username=admin, password=Admin1234!
        password_hash=$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq
plotter: plotter-001 (전체 4 Section 담당, ADR-015)
```

상세 시드 데이터는 `infra/mysql/init/02_data.sql` 참조.

---

## GitLab 설정

```
배포 브랜치   : master
Merge method  : Merge commit
Squash        : Allow
```

브랜치 전략·커밋 컨벤션은 루트 `GIT_CONVENTION.md` 참조.
