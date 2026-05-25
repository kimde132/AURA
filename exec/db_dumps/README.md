# DB 덤프

> DB dump 파일 보관. 시연·복구·이관 시 사용.

## 0. 최신본 (v3 demo baseline, 2026-05-25)

본 dump 는 v3 narrative 정합 + 모든 데이터 정합성 fix 가 적용된 상태:

- 한글 mojibake 수복
- SKU id 13~14자리 숫자 (tmp- 접두어 제거)
- zone-A 단순화 (S-3 삭제, demo SKU 만)
- zone-C-001 신규 (정상 status)
- alert thresholds 완화 (120/80/50/20)

| 파일 | DB | 용량 | 비고 |
|---|---|---|---|
| `aura_mysql_demo_v3.sql` | MySQL `aura` | ~70 KB | 최신 v3 baseline |
| `mongodump_demo_v3/` | MongoDB `aura` | — | 최신 v3 baseline |
| `legacy_2026-05-22-pre-v3_*` | (모두) | — | 이전 freeze 본 (참고용, 사용 X) |

**무결성 검증** (선택):

```bash
sha256sum exec/db_dumps/aura_mysql_demo_v3.sql
```

## 1. 컨테이너 첫 부팅 시 (init 사용)

`infra/mysql/init/02_data.sql` 가 본 dump 의 INSERT 만 추출한 것 — **컨테이너 첫 부팅 시 자동 적재**. 별도 복원 불필요.

```bash
# 깨끗한 init
docker compose -f infra/docker-compose.local.yml down -v
docker compose -f infra/docker-compose.local.yml up -d
# → 02_data.sql 자동 적재. v3 baseline 즉시 준비.
```

Mongo 는 init script 가 없으므로 본 dump 복원 (아래 §3) 또는 demo helper 스크립트 사용.

## 2. 새 dump 생성 (로컬)

### MySQL

```powershell
docker exec aura-local-mysql sh -c "mysqldump --default-character-set=utf8mb4 -uroot -plocal_dev_pw --routines --triggers --single-transaction --skip-add-drop-table --no-tablespaces aura > /tmp/dump.sql 2>/dev/null"
docker cp aura-local-mysql:/tmp/dump.sql exec/db_dumps/aura_mysql_<YYYYMMDD>.sql
```

### MongoDB

```powershell
docker exec aura-local-mongo mongodump --quiet -u admin -p local_dev_pw --authenticationDatabase admin --db aura --out /tmp/dump
docker cp aura-local-mongo:/tmp/dump/aura exec/db_dumps/mongodump_<YYYYMMDD>
```

## 3. 복원

### MySQL

```bash
PASS=local_dev_pw   # local. EC2 면 .env 에서

docker exec aura-local-mysql mysql --default-character-set=utf8mb4 -uroot -p$PASS \
  -e "DROP DATABASE IF EXISTS aura; CREATE DATABASE aura CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

docker exec -i aura-local-mysql mysql --default-character-set=utf8mb4 \
  -uroot -p$PASS aura < exec/db_dumps/aura_mysql_demo_v3.sql

# 검증
docker exec aura-local-mysql mysql --default-character-set=utf8mb4 -uroot -p$PASS aura \
  -e "SELECT user_id, display_name FROM users LIMIT 5;"
# 기대: '관리자', '한사랑 운영자', ...
```

⚠️ **`--default-character-set=utf8mb4` 누락 시 한글 mojibake**.

### MongoDB

```bash
docker cp exec/db_dumps/mongodump_demo_v3/ aura-local-mongo:/tmp/restore
docker exec aura-local-mongo mongorestore \
  -u admin -p local_dev_pw --authenticationDatabase admin \
  --drop /tmp/restore --nsInclude='aura.*'

# 검증
docker exec aura-local-mongo mongosh aura --quiet \
  -u admin -p local_dev_pw --authenticationDatabase admin \
  --eval "['batches','alerts','scan_sessions'].forEach(c => print(c + ': ' + db[c].countDocuments()));"
```

## 4. 운영 EC2 dump (참고)

운영에선 비밀번호가 다름:

```bash
PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)
sudo docker exec mysql sh -c "mysqldump --default-character-set=utf8mb4 -uroot -p$PASS --single-transaction --routines --triggers --no-tablespaces aura > /tmp/d.sql"
sudo docker cp mysql:/tmp/d.sql exec/db_dumps/aura_mysql_ec2_$(date +%Y%m%d).sql
```

## 5. SKU id 매핑 (2026-05-26 갱신 — 14자리 2076 통일)

모든 SKU id 가 **14자리 숫자** — 예전 `sku-NNN` / `tmp-xxx` / `880xxxxxxxxxxx` 제거:

| sku_id | sku_name | zone | section | 비고 |
|---|---|---|---|---|
| `20763000001136` | 타이레놀 500mg | zone-A | S-1 | v3 demo (시연용) |
| `20753000091136` | 판콜에이 정 500mg | zone-A | S-2 | v3 demo (시연용) |
| `20760000000001` | 아목시실린 250mg | zone-B | S-4 | site-001 |
| `20760000000002` | 메트포르민 500mg | zone-B | S-5 | site-001 |
| `20760000000003` | 리시노프릴 10mg | zone-B | S-6 | site-001 |
| `20760000000004` | 아스피린 500mg | zone-B | S-4 | site-001 |
| `20760000000005` | 타이레놀 500mg PM | zone-B | S-4 | site-001 (demo 와 동명 회피) |
| `20760000000006` | 이부프로펜 200mg | zone-B | S-5 | site-001 |
| `20760000000007` | 오메프라졸 20mg | zone-B | S-6 | site-001 |
| `20760000000008` | 세티리진 10mg | zone-B | S-6 | site-001 |
| `20760000000013` | 비타민C 정 | zone-C-001 | S-13 | site-001 (정상 zone) |
| `20760000000014` | 오메가3 캡슐 | zone-C-001 | S-14 | site-001 (정상 zone) |
| `20760000000101` | 게보린 정 | zone-B | S-4 | 2026-05-26 증강 |
| `20760000000102` | 훼스탈 플러스 | zone-B | S-6 | 2026-05-26 증강 |
| `20760000000103` | 바이엘 아스피린 | zone-B | S-4 | 2026-05-26 증강 |
| `20760000000104` | 텀스 제산제 | zone-B | S-6 | 2026-05-26 증강 |
| `20760000000201` | 비타민D 1000IU | zone-C-001 | S-13 | 2026-05-26 증강 |
| `20760000000202` | 프로바이오틱스 | zone-C-001 | S-14 | 2026-05-26 증강 |
| `20760000000009`~`20760000000018`+`19/20` | 365약국 SKUs | site-002 zone-C/D | — | 시드 |

총 28 SKU (site-001: 18 + site-002: 10).

운영 EC2 DB 적용 시 동일 rename SQL 필요 (`exec/demo/rename-skus-to-barcode.sql` → `rename-to-2076-format.sql` 순차 적용).

## 6. .gitignore 권장

```gitignore
# 대용량 dump 는 commit 안 함 (필요 시 별도 전달)
exec/db_dumps/*_<YYYYMMDD>.sql
exec/db_dumps/mongo_aura_*.archive*

# 단 v3 baseline 과 legacy 는 git 추적 (재현용)
!exec/db_dumps/aura_mysql_demo_v3.sql
!exec/db_dumps/mongodump_demo_v3/
!exec/db_dumps/legacy_*
!exec/db_dumps/README.md
```

## 관련 문서

- [DB schema 검토 (2026-05-25)](../../docs/schema_review_2026-05-25.md) — 정규화 적절성, FK 무결성 평가
- [Local setup runbook](../../docs/runbooks/local_setup.md)
- [EC2 real-mode demo runbook](../../docs/runbooks/ec2_real_mode_demo.md)
