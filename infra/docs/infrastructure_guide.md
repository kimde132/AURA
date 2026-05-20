# AURA 인프라 퀵 레퍼런스

> 최종 업데이트: 2026-05-17
> EC2: Ubuntu 22.04 / 43.203.121.15 (k14s302.p.ssafy.io)
> 상세 운영 절차 → `runbook.md` | 초기 설치 → `EC2_server_setup_runbook_gitops.md`

---

## 1. 호스트 파일 구조

```
/home/ubuntu/
├── docker-compose.yml          ← 메인 compose 파일 (현행 기준)
├── app/
│   ├── .env                    ← 실제 환경변수 (git 미추적)
│   ├── mosquitto/mosquitto.conf
│   ├── nginx/default.conf
│   ├── prometheus/prometheus.yml
│   ├── grafana/provisioning/
│   ├── mongodb-keyfile
│   └── frontend/               ← 빌드된 프론트엔드 정적 파일
└── infra/
    ├── mysql/init/             ← 01_ddl.sql, 02_data.sql
    └── mongodb/init-replica.js
```

---

## 2. 컨테이너 목록

| 서비스 | 이미지 | 외부 포트 | 역할 |
|---|---|---|---|
| backend | app-backend | — (내부 8000) | FastAPI 백엔드 |
| device_control | app-device_control | 8001 | Device Control API (DCA) |
| nginx | aura-frontend | 80, 443 | 리버스 프록시 + 프론트 서빙 |
| mysql | mysql:8 | 127.0.0.1:3306 | MySQL 8 (루프백만 노출) |
| mongodb | mongo:6 | — (내부 27017) | MongoDB Replica Set rs0 |
| redis | redis:7-alpine | — (내부 6379) | JWT blacklist, 인원 캐시 |
| mosquitto | eclipse-mosquitto | 1883, 9001 | MQTT (TCP / WebSocket) |
| jenkins | jenkins/jenkins:lts | 8080 | CI/CD |
| prometheus | prom/prometheus | — (내부 9090) | 메트릭 수집 |
| pushgateway | prom/pushgateway | 9091 | On-Premise 메트릭 Push 수신 |
| grafana | grafana/grafana | — (내부 3000) | 메트릭 시각화 |

> 외부 노출 포트: **80, 443** (서비스), **8001** (DCA), **1883/9001** (MQTT), **8080** (Jenkins), **9091** (Pushgateway)

---

## 3. Jenkins 배포 구조

### Workspace 경로

```
/var/jenkins_home/workspace/S14P31S302/
```

레포 전체(backend/, frontend/, infra/ 등)가 이 경로에 체크아웃됨.

### 자동 배포 트리거

```
backend/**               → Deploy Backend  (Docker 이미지 빌드 + 컨테이너 교체)
frontend/**              → Deploy Frontend (빌드 결과물 → /home/ubuntu/app/frontend/)
onpremise/embedded/
  device_control_api/**  → Deploy Device Control
infra/**, docker-compose.yml → Reload Infra
```

수동 빌드(`Build Now`) 시 Reload Infra 항상 실행.

### 설정 파일 자동 cp

Jenkinsfile 에서 infra 설정 파일을 `/home/ubuntu/app/` 으로 복사:

```
infra/nginx/default.conf     → /home/ubuntu/app/nginx/
infra/mosquitto/mosquitto.conf → /home/ubuntu/app/mosquitto/
infra/prometheus/prometheus.yml → /home/ubuntu/app/prometheus/
```

### MySQL init SQL — 자동 cp 안 됨 ⚠️

DDL/데이터 파일 변경 시 수동 처리 필요:

```bash
docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/infra/mysql/init/01_ddl.sql \
  /home/ubuntu/infra/mysql/init/01_ddl.sql

docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/infra/mysql/init/02_data.sql \
  /home/ubuntu/infra/mysql/init/02_data.sql
```

이후 MySQL 볼륨 재초기화 필요 (아래 §5 참고).

---

## 4. .env 파일

### 위치

```
/home/ubuntu/app/.env
```

### 필요한 환경변수 키 목록

```bash
# 앱 메타
APP_NAME
DEBUG

# MongoDB (docker-compose의 mongo 컨테이너와 공유)
MONGO_INITDB_ROOT_USERNAME
MONGO_INITDB_ROOT_PASSWORD
MONGODB_HOST          # Docker 배포: "mongodb"
MONGODB_PORT
MONGODB_DATABASE

# MySQL (docker-compose의 mysql 컨테이너와 공유)
MYSQL_USER
MYSQL_ROOT_PASSWORD
MYSQL_HOST            # Docker 배포: "mysql"
MYSQL_PORT
MYSQL_DATABASE

# Redis
REDIS_HOST            # Docker 배포: "redis"
REDIS_PORT

# JWT
JWT_SECRET
JWT_ALGORITHM
JWT_EXPIRE

# MQTT
MQTT_BROKER_HOST      # Docker 배포: "mosquitto"
MQTT_BROKER_PORT

# AWS S3
AWS_ACCESS_KEY_ID     # IAM 사용자: aura-s3-backend
AWS_SECRET_ACCESS_KEY
AWS_S3_BUCKET_NAME    # aura-s302-media-storage
AWS_REGION            # ap-northeast-2
```

> 템플릿: `backend/.env.example`

---

## 5. MySQL 접속 및 초기화

### 터미널 (EC2 내부)

```bash
docker exec -it mysql mysql -u root -p
# 비밀번호: .env의 MYSQL_ROOT_PASSWORD
USE aura;
SHOW TABLES;
```

### DBeaver (SSH 터널)

```
SSH 탭
  Host/IP : 43.203.121.15  Port: 22
  User    : ubuntu  Auth: Public Key (K14S302T.pem)

Main 탭
  Server Host : 127.0.0.1  Port: 3306
  Database    : aura
  Username/Password: .env 값 사용

Driver Properties
  allowPublicKeyRetrieval: true
  useSSL: false
```

### MySQL 볼륨 재초기화 (DDL 반영)

```bash
docker stop mysql && docker rm mysql
docker volume rm app_mysql_data
docker compose -f /home/ubuntu/docker-compose.yml up -d mysql
# 볼륨 재생성 시 infra/mysql/init/ 스크립트 자동 실행
```

> ⚠️ MySQL 볼륨 재초기화 시 **MongoDB Replica Set이 깨질 수 있음** → §6 복구 절차 진행

---

## 6. MongoDB 접속 및 Replica Set

### 터미널 (EC2 내부)

```bash
docker exec -it mongodb mongosh \
  -u admin -p {MONGO_PASSWORD} --authenticationDatabase admin
```

### Replica Set 상태 확인

```bash
docker exec -it mongodb mongosh -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin \
  --eval "rs.status().members[0].stateStr"
# "PRIMARY" 출력 → 정상
```

### Replica Set 복구 ⚠️

MySQL 볼륨 재초기화 후 MongoDB Replica Set이 깨진 경우:

```bash
docker exec -it mongodb mongosh -u admin -p 'changeme123!' \
  --authenticationDatabase admin \
  --eval "rs.initiate({_id:'rs0', members:[{_id:0, host:'mongodb:27017'}]})"
# "already initialized" → 이미 정상 상태
```

> **주의**: 볼륨이 살아있는 상태에서 `rs.initiate()`를 재실행하면 "already initialized" 응답이 정상.
> 오류가 발생하는 경우만 볼륨 삭제 후 재초기화.

### keyFile 권한 오류 시

```bash
sudo chown 999:999 /home/ubuntu/app/mongodb-keyfile
chmod 400 /home/ubuntu/app/mongodb-keyfile
docker restart mongodb
```

---

## 7. AWS S3

| 항목 | 값 |
|---|---|
| 버킷명 | `aura-s302-media-storage` |
| 리전 | `ap-northeast-2` (서울) |
| IAM 사용자 | `aura-s3-backend` |
| 인증 방식 | Access Key / Secret Key (.env) |
| 오브젝트 prefix | `scan-images/{scan_id}/{uuid}.{ext}` |

### 백엔드 연동 엔드포인트

| 엔드포인트 | 동작 |
|---|---|
| `POST /internal/scan/{scan_id}/image` | 이미지 수신 → S3 업로드 → `image_assets` insert |
| `GET /inventory/events/{event_id}/snapshots` | `image_assets` 조회 → presigned URL (1시간) 반환 |

---

## 8. 주요 주의사항 요약

| 상황 | 대응 |
|---|---|
| `.env` 변경 | `docker restart` 불가 → 컨테이너 재생성 필요 |
| DDL 변경 | MySQL init SQL 수동 cp → 볼륨 재초기화 |
| MySQL 볼륨 재초기화 | MongoDB Replica Set 깨짐 → rs.initiate() 실행 |
| Reload Infra | `--no-recreate` 사용 → 변경된 컨테이너는 수동 재생성 |
| Jenkins 볼륨 날아감 | 플러그인·credentials·파이프라인 재설정 필요 |

---

## 9. 로그 확인

```bash
docker logs backend --tail 50 -f
docker logs device_control --tail 30
docker logs mongodb --tail 30
docker logs mysql --tail 30
docker logs nginx --tail 20
```
