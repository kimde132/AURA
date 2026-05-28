# AURA RUNBOOK — Docker 없이 운영

`docker compose` 한 줄로 끝나지 않는 환경(보안 정책 / 오프라인 / 기존 운영 인프라 재사용)을 위한 대안.

두 가지 모드를 안내한다:

| Track | 내용 | 권장 상황 |
|---|---|---|
| **A. 앱만 native** | backend / DCA / frontend 만 venv·Node 로 구동. MongoDB·MySQL·Redis·Mosquitto 는 docker | Docker는 쓸 수 있되 운영 노드에 Python·Node 도 직접 깔고 싶을 때 |
| **B. 100% native** | DB·MQTT·웹서버 모두 패키지 매니저로 설치 | Docker 자체가 안 되는 환경 |

Track B는 OS 별 차이가 크고 단계가 길다. Ubuntu 22.04 기준으로만 적는다. 다른 OS는 패키지 매니저만 갈아끼우면 흐름은 같다.

상세 설정값(포트·env 변수 정의)은 [`porting_manual.md`](porting_manual.md) 그대로 참조.

---

# Track A — 앱만 native, DB·MQTT는 docker

## A-1. 사전 패키지

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3-pip nodejs npm \
                    docker.io docker-compose-v2 nginx
```

## A-2. DB·MQTT 만 docker로 띄우기

```bash
unzip S14P31S302.zip -d /home/ubuntu/
cd /home/ubuntu/S14P31S302

# .env 작성 (포트는 localhost 노출)
nano .env

# MongoDB keyfile
openssl rand -base64 756 | sudo tee mongodb-keyfile > /dev/null
sudo chmod 400 mongodb-keyfile && sudo chown 999:999 mongodb-keyfile

# 필요 서비스만 기동
sudo docker compose up -d mongodb mysql redis mosquitto
```

MongoDB·MySQL·Redis·Mosquitto 가 host 의 27017/3306/6379/1883 으로 노출되도록 `docker-compose.yml` 에 `ports:` 매핑이 필요하다. 기본 compose 는 mongodb·redis 가 host 노출 없이 내부 network 만 쓰므로, 다음 한 줄씩 추가:

```yaml
mongodb:
  ports: ["127.0.0.1:27017:27017"]
redis:
  ports: ["127.0.0.1:6379:6379"]
```

(mysql·mosquitto 는 이미 노출됨)

## A-3. backend (Python venv)

```bash
cd /home/ubuntu/S14P31S302/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# .env 에서 host 를 localhost 로 (docker 컨테이너 이름이 아님)
#   MONGODB_HOST=localhost
#   MYSQL_HOST=localhost
#   REDIS_HOST=localhost
#   MQTT_BROKER_HOST=localhost
#   DCA_URL=http://localhost:8001
nano .env

# 기동
uvicorn app.main:socket_app --host 0.0.0.0 --port 8000
```

## A-4. DCA (Python venv)

```bash
cd /home/ubuntu/S14P31S302/edge/device_control_api
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# MQTT_BROKER_HOST=localhost
# BACKEND_URL=http://localhost:8000
nano .env

uvicorn app.main:app --host 0.0.0.0 --port 8001
```

## A-5. frontend (Vite 빌드 + nginx 정적 서빙)

```bash
cd /home/ubuntu/S14P31S302/frontend
npm install
# .env.production 에서 VITE_API_BASE_URL · VITE_SOCKET_URL 설정 후
npm run build
# dist/ 디렉토리가 정적 산출물

# nginx 가 dist/ 를 서빙하도록
sudo cp -r dist /var/www/aura
sudo cp /home/ubuntu/S14P31S302/infra/nginx/default.conf /etc/nginx/sites-available/aura
sudo ln -sf /etc/nginx/sites-available/aura /etc/nginx/sites-enabled/aura
sudo nginx -t && sudo systemctl reload nginx
```

`default.conf` 의 `root` 가 `/var/www/aura` 를 가리키도록, `proxy_pass` 가 `http://localhost:8000` 을 가리키도록 수정.

## A-6. DB 시드

```bash
# MySQL DDL + 시드 (host 의 docker mysql 컨테이너에)
sudo docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$MYSQL_ROOT_PASSWORD" < infra/mysql/init/01_ddl.sql
sudo docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$MYSQL_ROOT_PASSWORD" aura < infra/mysql/init/02_data.sql

# MongoDB replica set + 시드 (init-replica.js 는 컨테이너 entrypoint 가 자동 실행)
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-data.js
```

## A-7. systemd unit (앱 자동 기동)

`/etc/systemd/system/aura-backend.service`:

```ini
[Unit]
Description=AURA Backend
After=network.target docker.service
Requires=docker.service

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/S14P31S302/backend
EnvironmentFile=/home/ubuntu/S14P31S302/backend/.env
ExecStart=/home/ubuntu/S14P31S302/backend/.venv/bin/uvicorn app.main:socket_app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

`aura-dca.service` 도 같은 형식으로 (DCA 디렉토리·포트 8001).

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now aura-backend aura-dca
sudo systemctl status aura-backend
```

---

# Track B — 100% native (Docker 자체 불가)

## B-1. 사전 패키지

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3-pip nodejs npm \
                    mysql-server redis-server mosquitto mosquitto-clients \
                    nginx curl gnupg
```

MongoDB 는 공식 repo 추가 필요:

```bash
curl -fsSL https://www.mongodb.org/static/pgp/server-6.0.asc | \
  sudo gpg -o /usr/share/keyrings/mongodb-server-6.0.gpg --dearmor
echo "deb [signed-by=/usr/share/keyrings/mongodb-server-6.0.gpg] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/6.0 multiverse" | \
  sudo tee /etc/apt/sources.list.d/mongodb-org-6.0.list
sudo apt update
sudo apt install -y mongodb-org
```

## B-2. MySQL

```bash
sudo mysql_secure_installation                  # root 비밀번호 설정

# DB·사용자 생성
sudo mysql -uroot -p <<'SQL'
CREATE DATABASE aura CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aura'@'localhost' IDENTIFIED BY '<aura 비밀번호>';
GRANT ALL ON aura.* TO 'aura'@'localhost';
FLUSH PRIVILEGES;
SQL

# utf8mb4 강제 (/etc/mysql/mysql.conf.d/mysqld.cnf 에 추가)
#   [mysqld]
#   character-set-server=utf8mb4
#   collation-server=utf8mb4_unicode_ci
sudo systemctl restart mysql

# DDL + 시드 — charset 옵션 필수
mysql --default-character-set=utf8mb4 -uroot -p aura < infra/mysql/init/01_ddl.sql
mysql --default-character-set=utf8mb4 -uroot -p aura < infra/mysql/init/02_data.sql
```

## B-3. MongoDB (replica set 수동 초기화)

Change Stream 을 쓰려면 단일 노드라도 replica set 모드여야 한다.

`/etc/mongod.conf` 의 `replication` 섹션 추가·치환:

```yaml
replication:
  replSetName: rs0
security:
  authorization: enabled
  keyFile: /etc/mongodb/keyfile
net:
  bindIp: 127.0.0.1
  port: 27017
```

```bash
# keyfile 생성
sudo mkdir -p /etc/mongodb
openssl rand -base64 756 | sudo tee /etc/mongodb/keyfile > /dev/null
sudo chmod 400 /etc/mongodb/keyfile
sudo chown mongodb:mongodb /etc/mongodb/keyfile

# 1단계: authorization 끈 상태로 먼저 기동 → root 계정 생성
# /etc/mongod.conf 에서 security 섹션 잠시 주석 처리
sudo systemctl restart mongod
mongosh <<'JS'
use admin
db.createUser({
  user: "admin",
  pwd:  "<MONGO_INITDB_ROOT_PASSWORD>",
  roles: [{ role: "root", db: "admin" }]
})
JS

# 2단계: security 섹션 복구 후 재기동 + replica set 초기화
sudo systemctl restart mongod
mongosh -u admin -p "<MONGO_INITDB_ROOT_PASSWORD>" --authenticationDatabase admin <<'JS'
rs.initiate({
  _id: "rs0",
  members: [{ _id: 0, host: "127.0.0.1:27017" }]
})
JS

# 시드 적재
mongosh aura -u admin -p "<MONGO_INITDB_ROOT_PASSWORD>" --authenticationDatabase admin \
  < infra/mongodb/init-data.js

# 확인
mongosh -u admin -p "<MONGO_INITDB_ROOT_PASSWORD>" --authenticationDatabase admin \
  --eval 'rs.status().ok'        # → 1
```

## B-4. Redis · Mosquitto

```bash
sudo systemctl enable --now redis-server mosquitto

# Mosquitto 설정 (필요 시 /etc/mosquitto/mosquitto.conf)
#   listener 1883
#   allow_anonymous true
sudo systemctl restart mosquitto
```

## B-5. 앱 (backend / DCA / frontend)

Track A 의 §A-3 / §A-4 / §A-5 와 동일. `.env` 의 host 가 `localhost` 인 점만 같다.

## B-6. nginx (reverse proxy + TLS)

```bash
sudo cp infra/nginx/default.conf /etc/nginx/sites-available/aura
sudo ln -sf /etc/nginx/sites-available/aura /etc/nginx/sites-enabled/aura

# TLS (Let's Encrypt)
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d <your-domain>

sudo nginx -t && sudo systemctl reload nginx
```

`default.conf` 안의 `proxy_pass` 가 backend(8000) / DCA(8001) / socket.io 로 가도록, `root` 가 frontend 빌드 산출물(`/var/www/aura`) 을 가리키도록 수정.

## B-7. systemd unit

Track A §A-7 과 동일. `aura-backend.service` · `aura-dca.service` 두 개.

mysql · mongod · redis-server · mosquitto · nginx 는 패키지 설치 시 systemd unit 이 같이 깔리므로 `systemctl enable --now <name>` 만 하면 부팅 자동 시작.

---

# 헬스체크 (Track 공통)

```bash
curl -fsS http://localhost:8000/api/v1/                                # backend
curl -fsS http://localhost:8001/                                       # DCA
mysql -uroot -p -e "SHOW VARIABLES LIKE 'character_set_connection';"   # utf8mb4
mongosh -u admin -p --authenticationDatabase admin --eval 'rs.status().ok'  # 1
systemctl status aura-backend aura-dca nginx mysql mongod redis-server mosquitto
```

# 로그

```bash
journalctl -u aura-backend -f
journalctl -u aura-dca -f
sudo tail -f /var/log/nginx/error.log
sudo tail -f /var/log/mysql/error.log
sudo tail -f /var/log/mongodb/mongod.log
```

# 갱신 (새 ZIP)

```bash
cp /home/ubuntu/S14P31S302/backend/.env /tmp/be.env
cp /home/ubuntu/S14P31S302/edge/device_control_api/.env /tmp/dca.env
unzip -o S14P31S302-new.zip -d /home/ubuntu/
cp /tmp/be.env  /home/ubuntu/S14P31S302/backend/.env
cp /tmp/dca.env /home/ubuntu/S14P31S302/edge/device_control_api/.env

# 의존성 재설치 (변경 있는 경우만)
source /home/ubuntu/S14P31S302/backend/.venv/bin/activate
pip install -r /home/ubuntu/S14P31S302/backend/requirements.txt

# frontend 재빌드
cd /home/ubuntu/S14P31S302/frontend && npm install && npm run build
sudo rsync -a --delete dist/ /var/www/aura/

# 재기동
sudo systemctl restart aura-backend aura-dca nginx
```

---

# 막혔을 때

| 증상 | 원인 후보 | 조치 |
|---|---|---|
| backend `connection refused` | DB 호스트가 `localhost` 가 아님 | 각 `.env` 의 `*_HOST=localhost` 확인 |
| Change Stream 동작 안 함 | replica set 미초기화 | `rs.status().ok` 가 1인지. §B-3 2단계 다시 |
| 한글 mojibake | MySQL 시드가 latin-1 적재 | `--default-character-set=utf8mb4` 로 재적재 |
| MQTT timeout | mosquitto 미기동 또는 bind 안 됨 | `mosquitto_sub -t '#' -v` 로 확인 |
| MongoDB auth 실패 | keyfile 권한 / 소유자 | `chmod 400`, `chown mongodb:mongodb` 재확인 |
| nginx 502 | backend/DCA 미기동 또는 포트 오타 | `journalctl -u aura-backend` |

상세 매뉴얼: [`porting_manual.md`](porting_manual.md)
기본 docker 운영: [`RUNBOOK.md`](RUNBOOK.md)
