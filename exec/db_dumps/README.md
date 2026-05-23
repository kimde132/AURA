# DB 덤프 — 최신본 보관

> 운영 EC2 DB의 dump 파일 보관 위치. 시연·복구·이관 시 사용.

## 0. Freeze 상태 (2026-05-22)

- 본 디렉토리의 dump 파일은 **`demo-frozen-2026-05-22` tag 시점**의 운영 DB 상태로 동결됨
- 무결성 검증: `sha256sum -c CHECKSUMS.sha256` (모든 파일 OK 확인 완료)
- 파일이 변경되거나 새 dump로 교체된 경우 `CHECKSUMS.sha256`도 함께 갱신할 것
- 같은 디렉토리에 새 dump를 추가할 때는 **`<DB>_aura_<YYYYMMDD>.sql/archive` 형식**으로 명명하여 freeze 본과 구분

```
exec/db_dumps/
├── aura_mysql_dump.sql           ← freeze 본 (5/22)
├── mongodump/                    ← freeze 본 (5/22)
├── CHECKSUMS.sha256              ← 위 두 파일의 무결성 보장
└── README.md                     ← (이 파일)
```

## 1. 파일 (제출 시점 최신본)

| 파일 | DB | 용량 (대략) | 비고 |
|---|---|---|---|
| `aura_mysql_dump.sql` | MySQL `aura` | ~78 KB | freeze 본 (2026-05-22) |
| `mongodump/aura/*` | MongoDB `aura` | — | freeze 본 (2026-05-22) |
| `mysql_aura_<YYYYMMDD>.sql` | MySQL `aura` | — | 향후 추가 dump (운영자 생성) |
| `mongo_aura_<YYYYMMDD>.archive` | MongoDB `aura` | — | 향후 추가 dump (운영자 생성) |

## 2. 생성 방법 (운영 EC2에서)

### 2-1. MySQL 덤프

```bash
PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)
TODAY=$(date +%Y%m%d)

sudo docker exec mysql sh -c "
mysqldump --default-character-set=utf8mb4 --single-transaction --routines --triggers \
  -uroot -p\"$PASS\" aura
" > exec/db_dumps/mysql_aura_${TODAY}.sql

# 또는 컨테이너 외부에서
sudo docker exec mysql mysqldump --default-character-set=utf8mb4 \
  --single-transaction --routines --triggers \
  -uroot -p"$PASS" aura > exec/db_dumps/mysql_aura_${TODAY}.sql

# 압축 (선택)
gzip exec/db_dumps/mysql_aura_${TODAY}.sql
```

### 2-2. MongoDB 덤프

```bash
MPASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)
TODAY=$(date +%Y%m%d)

# archive 단일 파일 (압축 포함)
sudo docker exec mongodb mongodump \
  -u admin -p "$MPASS" --authenticationDatabase admin \
  --db aura --archive --gzip > exec/db_dumps/mongo_aura_${TODAY}.archive.gz

# 또는 디렉토리 형태
sudo docker exec mongodb mongodump \
  -u admin -p "$MPASS" --authenticationDatabase admin \
  --db aura --out /tmp/dump
sudo docker cp mongodb:/tmp/dump exec/db_dumps/mongo_aura_${TODAY}/
```

## 3. 복원 방법

### 3-1. MySQL 복원

```bash
PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)

# 압축 해제 (필요 시)
gunzip exec/db_dumps/mysql_aura_<YYYYMMDD>.sql.gz

# DDL 먼저 (스키마)
sudo docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$PASS" -e "DROP DATABASE IF EXISTS aura; CREATE DATABASE aura CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 덤프 적재 (charset 강제)
sudo docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$PASS" aura < exec/db_dumps/mysql_aura_<YYYYMMDD>.sql

# 검증
sudo docker exec -i mysql mysql --default-character-set=utf8mb4 \
  -uroot -p"$PASS" aura -e "
SELECT user_id, display_name, HEX(display_name) FROM users LIMIT 5;
"
# 기대: '관리자' HEX=EAB480EBA6ACEC9E90 (9 bytes)
```

⚠️ **`--default-character-set=utf8mb4` 누락 시 한글 mojibake**.
([상세](../../docs/plan/mysql_utf8mb4_reseed_runbook.md))

### 3-2. MongoDB 복원

```bash
MPASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)

# archive 형태 복원
gunzip exec/db_dumps/mongo_aura_<YYYYMMDD>.archive.gz
sudo docker exec -i mongodb mongorestore \
  -u admin -p "$MPASS" --authenticationDatabase admin \
  --archive --gzip < exec/db_dumps/mongo_aura_<YYYYMMDD>.archive

# 또는 디렉토리 형태
sudo docker cp exec/db_dumps/mongo_aura_<YYYYMMDD>/ mongodb:/tmp/restore
sudo docker exec mongodb mongorestore \
  -u admin -p "$MPASS" --authenticationDatabase admin \
  /tmp/restore

# 검증
sudo docker exec mongodb mongosh aura --quiet \
  -u admin -p "$MPASS" --authenticationDatabase admin --eval '
["batches","inventory_events","scan_sessions","alerts"].forEach(c =>
  print(c + ": " + db[c].countDocuments()));
'
```

## 4. 새 환경 부팅 시 권장 순서

1. `docker compose up -d mongodb mysql redis mosquitto` — 인프라만 먼저
2. **mongodb replica set 초기화 확인** (`rs.status().ok=1`)
3. MySQL DDL 적재 (`infra/mysql/init/01_ddl.sql`은 자동 실행되지만, 빈 컨테이너일 경우만)
4. **이 폴더의 dump 복원** (위 §3)
5. backend·device_control·nginx 기동

또는 dump 없이 초기 시드만 사용하려면:
- `infra/mysql/init/02_data.sql` 자동 적재 (charset 주의)
- `infra/mongodb/init-data.js` 수동 적재

## 5. 보안

- dump 파일에 **JWT 토큰·비밀번호 hash·이메일** 등 민감 데이터 포함
- Git 저장소에 push 시 주의 (저장소가 비공개라도 권한 제한 권장)
- 제출 시 압축 + 비공개 채널로 전달 검토

## 6. .gitignore 권장

```gitignore
# DB dumps — large files + 민감 데이터
exec/db_dumps/*.sql
exec/db_dumps/*.sql.gz
exec/db_dumps/*.archive
exec/db_dumps/*.archive.gz
exec/db_dumps/mongo_aura_*/

# 단, README.md는 보관
!exec/db_dumps/README.md
```

본 README는 git에 남기되 dump 파일 자체는 별도 전달.
