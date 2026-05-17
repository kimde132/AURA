# AURA 인프라 가이드

> 작성 기준: 2026-05-17  
> EC2: Ubuntu 22.04 / 43.203.121.15  
> 관련 문서: `infra/docs/runbook.md` (상세 운영 절차)

---

## 1. EC2 서버 구조

### 컨테이너 목록

| 컨테이너 | 이미지 | 외부 포트 | 내부 포트 | 역할 |
|---|---|---|---|---|
| nginx | nginx:alpine | 80, 443 | 80, 443 | 리버스 프록시, SSL 종단 |
| backend | app-backend | — | 8000 | FastAPI 백엔드 API |
| mongodb | mongo:6 | — | 27017 | MongoDB (Replica Set rs0) |
| mysql | mysql:8 | 127.0.0.1:3306 | 3306 | MySQL 8 메인 DB |
| redis | redis:7-alpine | — | 6379 | JWT blacklist, 알림 상태 캐시 |
| mosquitto | eclipse-mosquitto | 1883, 9001 | 1883, 9001 | MQTT 브로커 (TCP / WebSocket) |
| jenkins | jenkins/jenkins:lts | 8080 | 8080 | CI/CD 파이프라인 |
| prometheus | prom/prometheus | — | 9090 | 메트릭 수집 |
| grafana | grafana/grafana | — | 3000 | 메트릭 시각화 |
| pushgateway | prom/pushgateway | 9091 | 9091 | On-Premise 장비 메트릭 Push 수신 |

> **외부 노출 포트**: 80, 443 (nginx), 1883/9001 (MQTT), 8080 (Jenkins), 9091 (Pushgateway)  
> 나머지는 Docker 내부 네트워크만 사용. MySQL은 루프백(127.0.0.1)만 바인딩.

### Nginx 라우팅

```
/ → frontend (정적 파일)
/api/v1/ → backend:8000
/socket.io/ → backend:8000 (WebSocket)
```

---

## 2. docker-compose.yml 경로

Jenkins가 관리하는 **공식 경로**:

```
/var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/docker-compose.yml
```

> `/home/ubuntu/docker-compose.yml`은 구버전 사본일 수 있음. 직접 조작 시 반드시 Jenkins 경로 사용.

### 컨테이너 직접 조작

```bash
# 특정 서비스 재시작 (설정 변경 반영)
DC=/var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/docker-compose.yml

sudo docker compose -f $DC up -d {서비스명}      # 신규 기동
sudo docker compose -f $DC restart {서비스명}     # 재시작 (환경변수 미반영)
docker stop {서비스명} && docker rm {서비스명}
sudo docker compose -f $DC up -d {서비스명}      # .env 변경 반영 시 재생성 필요
```

---

## 3. .env 파일

### 위치

```
/home/ubuntu/app/.env
```

### 기타 설정 파일 위치

| 항목 | 경로 |
|---|---|
| 환경변수 | `/home/ubuntu/app/.env` |
| Nginx 설정 | `/home/ubuntu/app/nginx/default.conf` |
| Mosquitto 설정 | `/home/ubuntu/app/mosquitto/mosquitto.conf` |
| Prometheus 설정 | `/home/ubuntu/app/prometheus/prometheus.yml` |
| Grafana provisioning | `/home/ubuntu/app/grafana/provisioning/` |
| MongoDB keyFile | `/home/ubuntu/app/mongodb-keyfile` |
| SSL 인증서 | `/etc/letsencrypt/` |

### 필요한 환경변수 목록 (키 이름만 — 값은 별도 보관)

```bash
# 앱 메타
APP_NAME
DEBUG

# MongoDB
MONGO_INITDB_ROOT_USERNAME
MONGO_INITDB_ROOT_PASSWORD
MONGODB_HOST
MONGODB_PORT
MONGODB_DATABASE

# MySQL
MYSQL_USER
MYSQL_ROOT_PASSWORD
MYSQL_HOST
MYSQL_PORT
MYSQL_DATABASE

# Redis
REDIS_HOST
REDIS_PORT

# JWT
JWT_SECRET
JWT_ALGORITHM
JWT_EXPIRE

# MQTT
MQTT_BROKER_HOST
MQTT_BROKER_PORT

# AWS S3
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_S3_BUCKET_NAME
AWS_REGION
```

> 키 이름은 `backend/app/core/config.py`의 `Settings` 클래스가 정의한 이름과 동일해야 함.  
> 참고 템플릿: `backend/.env.example`

---

## 4. MySQL 접속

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
  Host/IP : 43.203.121.15
  Port    : 22
  User    : ubuntu
  Auth    : Public Key (K14S302T.pem)

Main 탭
  Server Host : 127.0.0.1
  Port        : 3306
  Database    : aura
  Username    : .env의 MYSQL_USER
  Password    : .env의 MYSQL_ROOT_PASSWORD

Driver Properties
  allowPublicKeyRetrieval : true
  useSSL                  : false
```

### 초기 데이터 재설정 (볼륨 삭제 후)

```bash
docker stop mysql && docker rm mysql
docker volume rm app_mysql_data
sudo docker compose -f $DC up -d mysql
# 볼륨 재생성 시 infra/mysql/init/ 스크립트 자동 실행됨
```

---

## 5. MongoDB 접속 및 주의사항

### 터미널 (EC2 내부)

```bash
docker exec -it mongodb mongosh \
  -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin
```

### Replica Set 상태 확인

```bash
docker exec -it mongodb mongosh -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin \
  --eval "rs.status().members[0].stateStr"
# "PRIMARY" 출력되면 정상
```

### Replica Set 수동 초기화

> **주의**: 볼륨이 살아있는 상태에서 `rs.initiate()`를 다시 실행하면  
> 기존 데이터와 Replica Set 메타데이터가 충돌해 MongoDB가 재시작 루프에 빠질 수 있음.  
> **반드시 볼륨 삭제(`docker volume rm app_mongo_data`) 후 실행하거나, 기존 볼륨이 완전히 초기화된 상태를 확인 후 실행.**

```bash
docker exec -it mongodb mongosh \
  -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin \
  --eval "rs.initiate({_id:'rs0',members:[{_id:0,host:'mongodb:27017'}]})"
```

### MongoDB keyFile 권한 오류 시

```bash
sudo chown 999:999 /home/ubuntu/app/mongodb-keyfile
chmod 400 /home/ubuntu/app/mongodb-keyfile
docker restart mongodb
```

### 인덱스 생성 (초기화 후)

```bash
# init-indexes.js는 Jenkins workspace 기준 경로이므로 직접 cp 필요
sudo docker cp \
  /var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/infra/mongodb/init-indexes.js \
  mongodb:/tmp/

docker exec -it mongodb mongosh \
  -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin \
  /tmp/init-indexes.js
```

---

## 6. AWS S3 버킷

| 항목 | 값 |
|---|---|
| 버킷명 | `aura-s302-media-storage` |
| 리전 | `ap-northeast-2` (서울) |
| IAM 사용자 | `aura-s3-backend` |
| 접근 방식 | Access Key / Secret Key (`.env`에 설정) |

### prefix 구조

```
scan-images/{scan_id}/{uuid}.{ext}
```

예시:
```
scan-images/42/a3f8c1d2e4b5.jpg
scan-images/42/9e0f7a2b3c6d.jpg
```

### 백엔드 연동 지점

| 엔드포인트 | 동작 |
|---|---|
| `POST /internal/scan/{scan_id}/image` | 이미지 수신 → S3 업로드 → `image_assets` 테이블 insert |
| `GET /inventory/events/{event_id}/snapshots` | `image_assets` 조회 → presigned URL(1시간) 반환 |

> `image_assets.s3_url` 컬럼에는 S3 key(경로)를 저장. 전체 URL은 presigned URL 생성 시 동적으로 조립.

---

## 7. Jenkins 배포 흐름

### 자동 배포 트리거 (GitLab push)

```
backend/**               → Deploy Backend  (Docker 이미지 빌드 + 컨테이너 교체)
frontend/**              → Deploy Frontend (빌드 결과물 Nginx에 배포)
onpremise/embedded/
  device_control_api/**  → Deploy Device Control
infra/**, docker-compose.yml → Reload Infra (docker compose up -d)
```

### 수동 빌드

```
Jenkins UI (43.203.121.15:8080)
→ S14P31S302 파이프라인 → Build Now
```

> 수동 빌드는 `triggeredBy UserIdCause` 조건으로 **Reload Infra stage 항상 실행**.

### 주의사항

**`--no-recreate` 옵션**  
Jenkins Reload Infra stage는 `--no-recreate`를 사용하므로, `docker-compose.yml`이나 `.env`를 변경해도 기존 컨테이너는 자동 재생성되지 않음.  
→ 변경 반영이 필요한 컨테이너는 수동으로 `stop → rm → up -d` 처리.

**.env 변경 시**  
`docker restart`로는 환경변수가 반영되지 않음. 컨테이너 재생성 필요:
```bash
docker stop {서비스명} && docker rm {서비스명}
sudo docker compose -f $DC up -d {서비스명}
```

**init SQL 및 설정 파일 복사 필요 케이스**  
Jenkins workspace가 소스지만 Docker volume mount는 `/home/ubuntu/app/` 기준인 경우,  
파일이 자동으로 반영되지 않으므로 직접 복사 필요:

```bash
# MySQL 초기 스크립트 (볼륨 재생성 시에는 자동 실행되므로 이 케이스는 볼륨 유지 중 수동 적용할 때)
docker exec -it mysql mysql -u root -p aura < \
  /var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/infra/mysql/init/01_ddl.sql

# Prometheus 설정
mkdir -p /home/ubuntu/app/prometheus
cp /var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/infra/prometheus/prometheus.yml \
   /home/ubuntu/app/prometheus/prometheus.yml
docker stop prometheus && docker rm prometheus
sudo docker compose -f $DC up -d prometheus

# Nginx 설정
cp /var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/infra/nginx/default.conf \
   /home/ubuntu/app/nginx/default.conf
docker exec nginx nginx -s reload
```

**Jenkins 볼륨 삭제 후 복구**  
`docker compose down -v` 실행 시 Jenkins 볼륨도 삭제됨. 복구 시 재설정 필요 항목:
1. Jenkins 플러그인 재설치 (GitLab, Docker, Mattermost 등)
2. GitLab credentials 재등록
3. Mattermost webhook URL 재등록
4. 파이프라인 재생성
5. jenkins 컨테이너 내부 docker compose 재설치
6. `docker.sock` GID=988 권한 설정 (jenkins 그룹 GID와 일치 필요)

---

## 8. 로그 확인

```bash
docker logs backend --tail 50 -f
docker logs mongodb --tail 30
docker logs mysql --tail 30
docker logs nginx --tail 20
```
