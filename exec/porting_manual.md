# AURA 포팅 매뉴얼

> GitLab 클론 후 빌드·배포까지 한 번에 진행할 수 있도록 정리한 문서.
> 운영 EC2 기준. 로컬 개발은 §11 참조.

## 1. 사용 기술 스택 및 버전

### 1-1. 백엔드 (FastAPI + Python)

| 항목 | 버전·설정 | 비고 |
|---|---|---|
| Python | 3.11 | `backend/Dockerfile` |
| 웹 프레임워크 | FastAPI 0.115+ | uvicorn ASGI 서버 |
| WAS | uvicorn 0.30+ | `uvicorn app.main:socket_app --host 0.0.0.0 --port 8000` |
| DB 드라이버 | motor (MongoDB async), aiomysql, redis-py | |
| 인증 | python-jose (JWT HS256) | `JWT_SECRET`·`JWT_ALGORITHM` |
| 스케줄러 | APScheduler 3.10 (AsyncIOScheduler) | |
| WebSocket | python-socketio (asgi mode) | FE 실시간 알림 |
| 의존성 정의 | `backend/requirements.txt` | |

### 1-2. Device Control API (DCA, FastAPI + Python)

| 항목 | 버전·설정 | 비고 |
|---|---|---|
| Python | 3.11 | `onpremise/embedded/device_control_api/Dockerfile` |
| 포트 | 8001 | nginx 미경유 시 직접 노출 |
| MQTT 라이브러리 | paho-mqtt 2.x | callback API VERSION2 |
| HTTP 클라이언트 | httpx 0.27+ | SSS · BE 호출 |
| 의존성 정의 | `onpremise/embedded/device_control_api/requirements.txt` | |

### 1-3. 프론트엔드 (Vanilla JS SPA + Vite)

| 항목 | 버전·설정 | 비고 |
|---|---|---|
| Node.js | 20.x (Vite 빌드) | `frontend/Dockerfile` |
| 빌드 도구 | Vite 5+ | `npm run build` → `frontend/dist/` 정적 생성물 |
| 라우팅 | Hash 기반 SPA 라우터 (자체 구현) | `frontend/src/core/router.js` |
| 상태 관리 | 자체 store 패턴 | `frontend/src/store/*` |
| 통신 | fetch + socket.io-client | |

### 1-4. 인프라

| 항목 | 버전·설정 | 비고 |
|---|---|---|
| Docker | 24+ | |
| docker compose | v2 | `docker-compose.yml` 단일 호스트 멀티 서비스 |
| nginx | nginx:1.27 | reverse proxy + TLS 종단 + FE 정적 |
| MongoDB | mongo:6 | **Replica Set rs0** (Change Stream 활성화) |
| MySQL | mysql:8.0 | utf8mb4 |
| Redis | redis:7 | 알림 상태 캐시 |
| Mosquitto | eclipse-mosquitto:latest | MQTT 1883 + WebSocket 9001 |
| Jenkins | jenkins/jenkins:lts | changeset 기반 자동 배포 |
| ROS 2 | Humble (Jetson Orin) | `onpremise/embedded/plotter_ws/` |

### 1-5. 외부 서비스

| 항목 | 호스트 | 비고 |
|---|---|---|
| AWS S3 | `ap-northeast-2` | 스캔 이미지 보관 |
| AWS EC2 | `k14s302.p.ssafy.io` | 운영 호스트 (Ubuntu 22.04) |
| Let's Encrypt | `*.p.ssafy.io` 와일드카드 | nginx HTTPS 인증서 |
| 기업 SSS | `paymentinapp.iptime.org:9000` | 외부 분석 서버 |

### 1-6. 권장 IDE

| 항목 | 버전 |
|---|---|
| VS Code | 1.95+ (또는 Cursor) |
| 확장: Python | ms-python.python |
| 확장: ESLint / Prettier | FE |
| 확장: MongoDB for VS Code | MongoDB |
| 확장: Docker | ms-azuretools.vscode-docker |

## 2. 환경 변수 — `.env` 정의

운영 EC2 위치: `/home/ubuntu/app/.env`
로컬 개발: 각 컴포넌트 폴더의 `.env.example` 복사 후 작성.

### 2-1. 공통 (`/home/ubuntu/app/.env`)

```dotenv
# === MySQL ===
MYSQL_ROOT_PASSWORD=<강력한 root 비밀번호>
MYSQL_DATABASE=aura
MYSQL_USER=aura
MYSQL_PASSWORD=<aura 사용자 비밀번호>
MYSQL_HOST=mysql
MYSQL_PORT=3306

# === MongoDB ===
MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=<MongoDB admin 비밀번호>
MONGODB_HOST=mongodb
MONGODB_PORT=27017
MONGODB_DATABASE=aura

# === Redis ===
REDIS_HOST=redis
REDIS_PORT=6379

# === MQTT (Mosquitto) ===
MQTT_BROKER_HOST=mosquitto
MQTT_BROKER_PORT=1883
MQTT_USERNAME=s302
MQTT_PASSWORD=1
MQTT_PLOTTER_ID=plotter-001
MQTT_RESPONSE_TIMEOUT=10.0

# === Backend (FastAPI) ===
APP_NAME=aura-backend
DEBUG=false
JWT_SECRET=<랜덤 32+ chars>
JWT_ALGORITHM=HS256
JWT_EXPIRE=3600
BACKEND_UPLOAD_TIMEOUT_SEC=30

# === DCA ===
SITE_ID=site-001
ZONE_ID=zone-A
CAMERA_ID=fixed-camera-01
BACKEND_URL=http://backend:8000
DCA_URL=http://device_control:8001
DCA_TIMEOUT=5.0
DELAY_SECONDS=5.0
NOISE_DELTA_THRESHOLD=1
Z_SETTLE_SEC=3.0
Z_HOME_SETTLE_SEC=1.0
XY_SETTLE_SEC=2.0
XY_MOVE_SETTLE_SEC=2.0
OVERVIEW_Z_MM=30.0
SCAN_MAX_ITERATIONS=20

# === SSS (분석 서버) ===
# 기본값(코드 하드코딩): http://paymentinapp.iptime.org:9000
# 변경 시에만 명시:
# SSS_BASE_URL=http://paymentinapp.iptime.org:9000

# === AWS ===
AWS_ACCESS_KEY_ID=<발급받은 키>
AWS_SECRET_ACCESS_KEY=<발급받은 시크릿>
AWS_S3_BUCKET_NAME=aura-scan-images
AWS_REGION=ap-northeast-2

# === Jenkins ===
# Jenkins UI에서 별도 자격증명 등록 (mattermost-webhook, mysql-user, mysql-password)
```

### 2-2. Frontend 빌드 시 (`frontend/.env`)

```dotenv
VITE_API_BASE_URL=https://k14s302.p.ssafy.io/api/v1
VITE_SOCKET_URL=https://k14s302.p.ssafy.io
VITE_USE_MOCK=false
```

Jenkinsfile에서 빌드 인자로 주입되어 별도 파일 불필요한 경우도 있음.

### 2-3. Mosquitto keyfile

운영 EC2 위치: `/home/ubuntu/app/mongodb-keyfile` (read-only mount)
권한: `chmod 400`, owner `999:999` (mongo 컨테이너 UID).

## 3. 빌드 및 기동 (운영 EC2)

### 3-1. 사전 준비

```bash
# 1. 도커 설치 (Ubuntu 22.04)
sudo apt update && sudo apt install -y docker.io docker-compose-v2

# 2. 작업 디렉토리
sudo mkdir -p /home/ubuntu/app
cd /home/ubuntu

# 3. 소스 클론
git clone https://lab.ssafy.com/s14-final/S14P31S302.git
cd S14P31S302
git checkout master

# 4. .env 작성 (위 §2-1 참조)
sudo nano /home/ubuntu/app/.env

# 5. MongoDB keyfile 생성
openssl rand -base64 756 | sudo tee /home/ubuntu/app/mongodb-keyfile > /dev/null
sudo chmod 400 /home/ubuntu/app/mongodb-keyfile
sudo chown 999:999 /home/ubuntu/app/mongodb-keyfile

# 6. nginx 설정 디렉토리 (인증서 + default.conf)
sudo mkdir -p /home/ubuntu/app/nginx
sudo cp infra/nginx/default.conf /home/ubuntu/app/nginx/
# Let's Encrypt 인증서는 §5 참조

# 7. Mosquitto 설정
sudo mkdir -p /home/ubuntu/app/mosquitto
sudo cp infra/mosquitto/mosquitto.conf /home/ubuntu/app/mosquitto/
```

### 3-2. 전체 기동

```bash
cd /home/ubuntu/S14P31S302
sudo docker compose -f docker-compose.yml up -d --build
```

기동 순서(의존성 자동):
1. mongodb·mysql·redis·mosquitto (인프라)
2. backend (mysql healthcheck 통과 후)
3. device_control (backend·mosquitto 후)
4. nginx (백엔드·FE 빌드 결과물 사용)
5. jenkins

### 3-3. 부분 빌드·재기동 (Jenkins 자동 빌드)

Jenkins가 `changeset`별로 자동 트리거:
- `backend/**` → backend 재빌드·재기동
- `onpremise/embedded/device_control_api/**` → device_control 재빌드·재기동
- `frontend/**` → frontend 빌드 후 nginx 재기동
- `infra/**` or `docker-compose.yml` → 모두 reload (`up -d --no-recreate`)

수동 재기동:
```bash
sudo docker compose -f /home/ubuntu/app/docker-compose.yml \
  up -d --force-recreate <service>
```

## 4. 배포 시 특이사항

### 4-1. MongoDB Replica Set 자동 초기화

`infra/mongodb/init-replica.js`가 컨테이너 최초 생성 시 `rs.initiate({...})` 자동 실행.
**Change Stream 활성화에 필수** — 별도 수동 작업 없음.

```bash
# 확인
sudo docker exec mongodb mongosh --quiet -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin --eval 'rs.status().ok'
# → 1 이면 정상
```

### 4-2. 한글 charset (utf8mb4)

MySQL DDL은 `CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci`로 정의되어 있으나,
**시드 적재 시 클라이언트가 latin-1로 동작하면 한글이 mojibake로 깨짐**.

시드/dump 적재 시 항상 `--default-character-set=utf8mb4`:

```bash
docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$MYSQL_ROOT_PASSWORD" aura < /path/to/02_data.sql
```

상세는 [`docs/plan/mysql_utf8mb4_reseed_runbook.md`](../docs/plan/mysql_utf8mb4_reseed_runbook.md).

### 4-3. EC2 보안그룹

| 포트 | 외부 노출 | 용도 |
|---|---|---|
| 80, 443 | ✅ (0.0.0.0/0) | nginx HTTP/HTTPS |
| 1883 | ✅ (Jetson IP 허용 권장) | MQTT 브로커 (외부 Jetson 접속) |
| 8001 | ✅ (Jetson IP 허용 권장) | DCA HTTP (Jetson 이미지 업로드) |
| 8080 | ✅ (관리자 IP만) | Jenkins UI |
| 27017, 3306, 6379, 8000 | ❌ (내부 docker network만) | DB·BE 직접 접근 차단 |

### 4-4. Let's Encrypt 인증서 갱신

```bash
# certbot 발급/갱신
sudo certbot certonly --webroot -w /home/ubuntu/app/certbot-webroot \
  -d k14s302.p.ssafy.io
# 인증서 위치
ls /etc/letsencrypt/live/k14s302.p.ssafy.io/
```

nginx의 `infra/nginx/default.conf`가 위 경로를 참조 (volume mount 필요).

### 4-5. Jenkins 자격증명 등록

Jenkins UI(`http://<ec2>:8080`) > Manage Credentials:
- `mattermost-webhook` — 배포 알림 webhook URL
- `mysql-user` — MySQL 사용자명
- `mysql-password` — MySQL 비밀번호

## 5. DB 초기화 & 시드

### 5-1. MySQL DDL + 시드

컨테이너 최초 부팅 시 `/docker-entrypoint-initdb.d/`의 SQL이 자동 실행:

| 파일 | 내용 |
|---|---|
| `infra/mysql/init/01_ddl.sql` | DDL — 15개 테이블, FK, 인덱스 |
| `infra/mysql/init/02_data.sql` | 시드 — customers / regions / sites / zones / sections / plotters / skus / users / capacity_settings / camera_roi_mappings / monthly_consumption / kpi_snapshots / image_assets |

자동 적재 시 charset 주의 (§4-2).

### 5-2. MongoDB 시드

```bash
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-data.js
```

10개 컬렉션 시드:
- batches, inventory_events, scan_sessions, scan_items, zone_access_events
- alerts, motion_logs, detection_metrics, scan_logs, calibrations

### 5-3. 마이그레이션 (선택)

```
infra/mysql/migrations/20260519_customer_region_backfill.sql
infra/mysql/migrations/20260519_sections_normalize.sql
infra/mysql/migrations/20260520_skus_drop_physical_dimensions.sql
infra/mongodb/migrations/20260520_scan_id_int_unify.js
infra/mongodb/migrations/20260521_expiry_date_to_string.js
```

모두 멱등(`INSERT IGNORE`, `$ne null` 체크 등) — 재실행 안전.

## 6. DB 접속 정보 — 프로젝트 활용 계정

| DB | 위치 | 계정 | 권한 | 비고 |
|---|---|---|---|---|
| MySQL | `mysql:3306` | `root` / `${MYSQL_ROOT_PASSWORD}` | ALL | 마이그레이션·시드 |
| MySQL | `mysql:3306` | `aura` / `${MYSQL_PASSWORD}` | aura.* ALL | 운영 backend 연결 |
| MongoDB | `mongodb:27017` | `admin` / `${MONGO_INITDB_ROOT_PASSWORD}` | root | backend·시드 |
| Redis | `redis:6379` | (인증 없음, docker network 내부) | — | 알림 상태 캐시 |
| MQTT | `mosquitto:1883` | `s302` / `1` | (allow_anonymous=true) | DCA·Jetson |

### 프로퍼티 정의 파일

| 파일 | 역할 |
|---|---|
| `/home/ubuntu/app/.env` | 운영 EC2 SSOT 시크릿 |
| `backend/app/core/config.py` | BE settings 정의 (BaseSettings) |
| `onpremise/embedded/device_control_api/app/core/config.py` | DCA settings 정의 |
| `frontend/.env` | FE Vite 빌드 환경변수 |
| `docker-compose.yml` | 서비스 정의 + env_file 참조 |
| `infra/mongodb/init-replica.js` | rs0 초기화 |
| `infra/mosquitto/mosquitto.conf` | MQTT 브로커 설정 |
| `infra/nginx/default.conf` | nginx reverse proxy + TLS |

## 7. 데이터베이스 ERD (요약)

[`docs/diagrams/erd.md`](../docs/diagrams/erd.md) 참조. 15개 테이블 + 10개 MongoDB 컬렉션.

핵심 관계:
```
customers ─< regions ─< sites ─< zones ─< sections
                                  │
                                  └─< plotters ─< plotter_sections >─ sections
                                  │
                                  └─< skus ─< capacity_settings >─ sections
                                                              │
                                  users ─< zone_permissions >─ zones
```

MongoDB:
- `batches` (site·zone·section·sku 단위, expiry_date별 batch 배열)
- `inventory_events` (picking/replenishment delta)
- `scan_sessions`·`scan_items`·`scan_logs` (스캔 이력)
- `alerts` (재고·유통기한 알림)
- `zone_access_events` (PLOTTER_ENTER/EXIT)
- `motion_logs`·`detection_metrics`·`calibrations` (AI 모니터링)

## 8. 헬스 체크

```bash
# 서비스 상태
sudo docker ps --format "table {{.Names}}\t{{.Status}}"

# Backend health
curl https://k14s302.p.ssafy.io/api/v1/  # 200 OK + {"status": "ok"}

# DCA health
curl http://localhost:8001/             # 200 OK + {"status":"ok","mode":"live"}

# MongoDB replica set
sudo docker exec mongodb mongosh --quiet -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin --eval 'rs.status().ok'  # → 1

# MySQL charset
sudo docker exec mysql mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "
SHOW VARIABLES LIKE 'character_set_connection';
"  # → utf8mb4
```

## 9. 로그 확인

```bash
sudo docker logs --tail 100 backend
sudo docker logs --tail 100 device_control
sudo docker logs --tail 100 mongodb
sudo docker logs --tail 100 nginx

# 실시간
sudo docker logs -f <service>

# MQTT 토픽 스니핑
sudo docker exec -it mosquitto mosquitto_sub -h localhost -p 1883 -t 'plotter/#' -v
```

## 10. 트러블슈팅

| 증상 | 원인 후보 | 복구 |
|---|---|---|
| `/api/v1/*` 500 + CORS 헤더 누락 | unhandled exception (Pydantic validation 등) | backend log stack trace 확인. 데이터 정합 fix. |
| 한글 mojibake | MySQL 시드가 latin-1로 적재 | `02_data.sql` `--default-character-set=utf8mb4` 재실행 ([runbook](../docs/plan/mysql_utf8mb4_reseed_runbook.md)) |
| Change Stream 작동 X | replica set 미초기화 | `rs.status()` 확인. `infra/mongodb/init-replica.js` 수동 실행 |
| MQTT timeout | Jetson MQTT 미연결 또는 broker_host 잘못 | mosquitto_sub로 토픽 흐름 확인 |
| DCA Jetson move_z 오류 | Z 모터 부품 또는 임시 보호 코드 | [`docs/plan/z_motor_temp_clamp.md`](../docs/plan/z_motor_temp_clamp.md) |

## 11. 로컬 개발

### 11-1. backend (Python 가상환경)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # 값 채우기 (로컬 docker DB 또는 원격)
uvicorn app.main:socket_app --host 0.0.0.0 --port 8000 --reload
```

### 11-2. frontend (Vite dev server)

```bash
cd frontend
npm install
npm run dev   # http://localhost:3000
# 또는 빌드
npm run build && npm run preview
```

### 11-3. DCA

```bash
cd onpremise/embedded/device_control_api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

### 11-4. 인프라 (로컬 docker)

```bash
sudo docker compose -f docker-compose.yml up -d mongodb mysql redis mosquitto
```

backend·DCA는 로컬 venv로, DB·MQTT는 docker로 실행하는 패턴 권장.
