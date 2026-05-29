# AURA RUNBOOK

받자마자 실행할 수 있게 정리한 1차 매뉴얼. 상세 설명·옵션·근거는 [`porting_manual.md`](porting_manual.md) 참조.

대상: 인수받은 운영자. 전제: Ubuntu 22.04 + Docker 24+ + docker compose v2 설치 완료.

> Docker 자체를 못 쓰는 환경이라면 [`RUNBOOK_NATIVE.md`](RUNBOOK_NATIVE.md) 로 분기.

---

## 1. 받은 것

소스 전체는 ZIP(`S14P31S302.zip` 등)으로 전달. 압축 해제 후 디렉토리 진입.

```bash
unzip S14P31S302.zip -d /home/ubuntu/
cd /home/ubuntu/S14P31S302
```

압축 풀면 보이는 핵심:

| 위치 | 내용 |
|---|---|
| `docker-compose.yml` (루트) | 전체 서비스 정의 (backend, frontend, device_control, mongodb, mysql, redis, mosquitto, nginx) |
| `infra/` | nginx · mosquitto · mongodb init 스크립트 · mysql DDL/시드 |
| `exec/db_dumps/` | DB 덤프 (MySQL `.sql`, MongoDB `mongodump/`) — 시연용 데이터 포함 |
| `exec/external_services.md` | AWS S3 · 외부 SSS 발급 정보 |

핵심 진입점은 모두 루트의 `docker-compose.yml`. 별도 빌드 스크립트 없음.

---

## 2. 첫 기동 (clean install)

```bash
# 1) 압축 해제
unzip S14P31S302.zip -d /home/ubuntu/
cd /home/ubuntu/S14P31S302

# 2) .env 작성 (루트에 .env 파일 생성)
#    템플릿: exec/porting_manual.md §2-1 의 dotenv 블록을 그대로 복사하여 비밀값만 채움
nano .env

# 3) MongoDB keyfile (replica set 인증용)
openssl rand -base64 756 | sudo tee mongodb-keyfile > /dev/null
sudo chmod 400 mongodb-keyfile
sudo chown 999:999 mongodb-keyfile

# 4) 전체 기동 (의존성 자동 정렬)
sudo docker compose up -d --build

# 5) DB 시드 — 최초 1회
#    MySQL: infra/mysql/init/01_ddl.sql, 02_data.sql 가 컨테이너 최초 부팅시 자동 적재
#    MongoDB:
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-data.js

# 6) 동작 확인
curl -fsS http://localhost/api/v1/        # → {"status":"ok"}
curl -fsS http://localhost:8001/          # → {"status":"ok","mode":"..."}
sudo docker exec mongodb mongosh --quiet -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin --eval 'rs.status().ok'   # → 1
```

> 한글 mojibake가 보이면 시드가 latin-1로 적재된 것. `--default-character-set=utf8mb4` 옵션 누락이 원인. 재적재 절차는 [`porting_manual.md`](porting_manual.md) §4-2.

---

## 3. 기존 데이터로 복원 (시연 DB 그대로 받기)

```bash
# MySQL — 한글 charset 필수
sudo docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$MYSQL_ROOT_PASSWORD" aura < exec/db_dumps/aura_mysql_demo_v3.sql

# MongoDB — mongorestore (호스트에서 archive 들고 들어가기)
sudo docker cp exec/db_dumps/mongodump_demo_v3 mongodb:/tmp/restore
sudo docker exec mongodb mongorestore \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  --db aura --drop /tmp/restore
```

---

## 4. 일상 운영

### 4-1. 헬스체크

```bash
sudo docker ps --format "table {{.Names}}\t{{.Status}}"
curl -fsS http://localhost/api/v1/
curl -fsS http://localhost:8001/
```

### 4-2. 로그 확인

```bash
sudo docker logs --tail 200 backend
sudo docker logs --tail 200 device_control
sudo docker logs --tail 200 nginx
sudo docker logs -f backend                # 실시간

# MQTT 토픽 스니핑
sudo docker exec -it mosquitto mosquitto_sub -h localhost -p 1883 -t 'plotter/#' -v
```

### 4-3. 단일 서비스 재기동

```bash
sudo docker compose up -d --force-recreate backend
sudo docker compose up -d --force-recreate device_control
sudo docker compose up -d --force-recreate nginx
```

### 4-4. 새 ZIP 으로 코드 갱신

추후 새 버전 ZIP을 받으면:

```bash
# 1) .env 와 mongodb-keyfile 은 백업해두기 (덮어쓰지 않도록)
cp .env /tmp/aura.env.bak
cp mongodb-keyfile /tmp/aura.keyfile.bak

# 2) 기존 디렉토리 옆에 새로 풀기 (혹은 기존 위치에 덮어쓰기)
unzip -o S14P31S302-new.zip -d /home/ubuntu/

# 3) .env 와 keyfile 복원
cp /tmp/aura.env.bak /home/ubuntu/S14P31S302/.env
cp /tmp/aura.keyfile.bak /home/ubuntu/S14P31S302/mongodb-keyfile

# 4) 재빌드·재기동
cd /home/ubuntu/S14P31S302
sudo docker compose up -d --build               # 전체
# 또는 변경된 서비스만
sudo docker compose up -d --build backend
```

`mongodb` · `mysql` 컨테이너는 volume이 유지되므로 재빌드해도 DB 데이터는 보존된다.

### 4-5. 전체 정지·재기동

```bash
sudo docker compose down                  # 컨테이너만 제거 (volume 유지)
sudo docker compose down -v               # 데이터까지 삭제 — 주의
sudo docker compose up -d                 # 다시 켜기
```

---

## 5. 백업

### 5-1. MySQL

```bash
sudo docker exec mysql mysqldump --default-character-set=utf8mb4 \
  -uroot -p"$MYSQL_ROOT_PASSWORD" aura > backup_$(date +%F).sql
```

### 5-2. MongoDB

```bash
sudo docker exec mongodb mongodump \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  --db aura --out /tmp/dump_$(date +%F)
sudo docker cp mongodb:/tmp/dump_$(date +%F) ./mongo_backup_$(date +%F)
```

---

## 6. 자주 닿는 파일

| 파일 | 역할 |
|---|---|
| `.env` (repo 루트 또는 `/home/ubuntu/app/.env`) | 모든 비밀값·접속 정보 SSOT |
| `docker-compose.yml` | 서비스·포트·볼륨·env_file |
| `infra/nginx/default.conf` | reverse proxy + TLS 라우팅 |
| `infra/mosquitto/mosquitto.conf` | MQTT 브로커 설정 |
| `infra/mysql/init/01_ddl.sql`, `02_data.sql` | MySQL 초기 스키마·시드 |
| `infra/mongodb/init-replica.js`, `init-data.js` | MongoDB replica set + 시드 |
| `backend/app/core/config.py` | backend 환경변수 정의 |
| `edge/device_control_api/app/core/config.py` | DCA 환경변수 정의 |
| `exec/demo/v3-setup-ec2.sh`, `v3-replay-ec2.sh` 등 | 시연 baseline 데이터 셋업·replay·teardown (일상 운영에는 불필요. 인수 직후 시연 한 번 돌릴 때만 참고. 자세한 사용법은 각 스크립트 상단 주석) |
| `infra/up.sh`, `down.sh`, `setup.sh` | 로컬 개발용 인프라 헬퍼 (별도 `docker-compose.local.yml` + `.env.local` 사용 — 본 RUNBOOK 의 운영 compose 흐름과 별개. 코드 만질 일 있을 때만) |

---

## 7. 막혔을 때

| 증상 | 1차 확인 | 상세 |
|---|---|---|
| 컨테이너 안 뜸 | `docker logs <service>` | [`porting_manual.md`](porting_manual.md) §10 |
| 한글 깨짐 | MySQL 시드 charset | [`porting_manual.md`](porting_manual.md) §4-2 |
| Change Stream 안 됨 | `rs.status().ok` 가 1인지 | [`porting_manual.md`](porting_manual.md) §4-1 |
| MQTT 끊김 | `mosquitto_sub` 로 토픽 흐름 확인 | [`porting_manual.md`](porting_manual.md) §10 |
| HTTPS 인증서 | Let's Encrypt 갱신 | [`porting_manual.md`](porting_manual.md) §4-4 |

전체 상세 매뉴얼: [`porting_manual.md`](porting_manual.md)
시연 시나리오: [`demo_scenario.md`](demo_scenario.md)
외부 서비스 발급 정보: [`external_services.md`](external_services.md)
