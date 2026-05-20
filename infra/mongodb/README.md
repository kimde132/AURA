# infra/mongodb

MongoDB 초기화·시드·마이그레이션 스크립트 모음.

## 폴더 구조

```
infra/mongodb/
├── init-replica.js          # Replica Set 자동 초기화 (마운트)
├── init-indexes.js          # 컬렉션 인덱스 (수동 1회)
├── init-data.js             # 시연용 시드 (수동 1회, dev 환경)
├── seed_s3_images.md        # S3 이미지 + image_assets 정합 가이드
├── README.md                # 본 파일
└── migrations/              # 1회성 운영 마이그레이션 보존
    ├── migrate_alerts_status.js
    └── 20260520_scan_id_int_unify.js
```

## 파일 용도

| 파일 | 용도 | 실행 시점 |
|---|---|---|
| `init-replica.js` | Replica Set rs0 초기화 (Change Stream 필수) | **컨테이너 첫 부팅 자동** (`docker-entrypoint-initdb.d/` 마운트) |
| `init-indexes.js` | 9개 컬렉션 인덱스 생성 | 컨테이너 부팅 후 **수동 1회** |
| `init-data.js` | 시연용 초기 시드 (`02_data.sql`과 정합) | 인덱스 생성 후 **수동 1회** (dev 환경) |
| `migrations/*` | 1회성 운영 DB 변환 스크립트 — 기존 historical 데이터 대상 | 운영 EC2에서 **1회**만. dev 재초기화 시 불요 |

## ⚠️ dev 재초기화 시 마이그레이션 재실행 불요

`docker volume rm`으로 새 볼륨에서 부팅하면:
- `init-data.js`가 이미 최신 포맷(scan_id int, alerts 4단계 status 등)으로 시드
- `migrations/*`는 *기존 운영 데이터를 변환*하는 용도 — 새 볼륨엔 변환 대상 없음

| 마이그레이션 | 변환 대상 | 새 볼륨 |
|---|---|---|
| `migrate_alerts_status.js` | 이전 status 포맷 alerts | init-data가 새 포맷으로 적재 — NOOP |
| `20260520_scan_id_int_unify.js` | string scan_id historical doc | init-data 모두 int — NOOP |

→ dev 재초기화 시 절차에 마이그레이션 실행 단계 **없음**.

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

`migrations/` 폴더의 파일은 **1회성 운영 마이그레이션**:
- 적용 후 폐기 가능 (git history 보존)
- 폴더에 남겨두는 동안은 운영 적용 여부 추적 가능
- 새 마이그레이션 신설 시 파일명: `migrations/YYYYMMDD_<설명>.js`

```bash
# 운영 EC2에서 1회 실행 예시
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/migrations/20260520_scan_id_int_unify.js
```
