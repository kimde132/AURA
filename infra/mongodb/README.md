# infra/mongodb

MongoDB 초기화·시드·마이그레이션 스크립트 모음.

## 파일 목록

| 파일 | 용도 | 실행 시점 |
|---|---|---|
| `init-replica.js` | Replica Set rs0 초기화 (Change Stream 사용 위해 필수) | **컨테이너 첫 부팅 자동** (`docker-entrypoint-initdb.d/`에 마운트 — `docker-compose.yml`) |
| `init-indexes.js` | 9개 컬렉션 인덱스 생성 | 컨테이너 부팅 후 **수동 1회** |
| `init-data.js` | 시연용 초기 시드 (`02_data.sql`과 정합) | 컨테이너 부팅 + 인덱스 생성 후 **수동 1회** (dev 환경) |
| `migrate_alerts_status.js` | 1회 마이그레이션 — alerts.status 4단계 도입 (ADR-019) | 적용 완료 — 이력 보존용 |
| `20260520_scan_id_int_unify.js` | 1회 마이그레이션 — scan_id string → int 통일 (erd_followup F7) | 운영 적용 대기 (dev 재초기화 시 불요) |

## dev EC2 재초기화 절차

`02_data.sql` 변경 등으로 MySQL/Mongo 통째 재초기화 시:

```bash
cd /home/ubuntu/app

# 1. 컨테이너 정지
sudo docker compose down mysql mongodb

# 2. 볼륨 삭제 (⚠ 운영 데이터 없는 dev 한정)
sudo docker volume rm app_mysql_data app_mongodb_data

# 3. 컨테이너 재기동
sudo docker compose up -d mysql mongodb

# 4. MySQL은 자동 — init/01_ddl.sql + init/02_data.sql 실행됨

# 5. Mongo Replica Set 자동 — init-replica.js 실행됨 (마운트)

# 6. Mongo 인덱스 생성 (수동)
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-indexes.js

# 7. Mongo 시드 적재 (수동)
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-data.js

# 8. backend·device_control 재기동 (앞 단계로 DB 새 상태)
sudo docker compose restart backend device_control
```

## 검증

```bash
# Mongo doc 수 확인
sudo docker exec mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  --eval '
    ["batches","inventory_events","scan_sessions","alerts","motion_logs","detection_metrics","scan_logs","calibrations"]
      .forEach(c => print(c + ": " + db[c].countDocuments()))
  '

# 기대값:
#   batches: 18
#   inventory_events: ~22
#   scan_sessions: 8
#   alerts: 7
#   motion_logs: 5
#   detection_metrics: 42  (2 sites × 7 days × 3 metrics)
#   scan_logs: 4
#   calibrations: 2
```

## 마이그레이션 파일 운영 적용

`migrate_*.js` 또는 `YYYYMMDD_*.js` 형태는 **1회성 운영 마이그레이션**:
- 적용 후 폐기 가능 (git history 보존)
- 본 폴더에 남겨두는 동안은 운영 적용 여부 추적 가능
- 새 마이그레이션 신설 시 파일명: `YYYYMMDD_<설명>.js`

```bash
# 운영 EC2에서 1회 실행 예시
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/20260520_scan_id_int_unify.js
```
