#!/usr/bin/env bash
# 시연 v3 — EC2 baseline setup (bash).
#
# v3 narrative (multi-section TSP 가시화):
#   시작 s-1 타이레놀 6/6 + s-2 판콜에이 5/6
#   Action 1: 작업자 ENTER → s-1 3개 꺼냄 + s-2 1개 입고 → EXIT
#             → multi-section scan [1,2] (TSP planner 활성)
#             → s-1 stock_warning (타이레놀 6→3), s-2 reconcile 5→6 (알림 없음)
#   Action 2: ENTER → s-1 2개 보충 (1개 critical expiry) → EXIT
#             → scan [1] → expiry_critical
#
# 사용 (EC2):
#   sudo bash /tmp/v3-setup-ec2.sh
#
# 전제:
#   - .env 의 MYSQL_ROOT_PASSWORD, MONGO_INITDB_ROOT_PASSWORD 설정
#   - mysql / mongodb / redis / device_control 컨테이너 running
#   - sites table 에 site-001 존재, sections table 에 S-1, S-2 (section_id 1, 2) 존재

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MYSQL_CTN="${MYSQL_CTN:-mysql}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
REDIS_CTN="${REDIS_CTN:-redis}"
DCA_URL="${DCA_URL:-http://localhost:8001}"

SITE_ID="${SITE_ID:-site-001}"
ADMIN_USER="${ADMIN_USER:-user-001}"

# section 1 — 타이레놀
SKU_1="20763000001136"
BARCODE_1="20763000001136"
SECTION_1=1
# section 2 — 판콜에이
SKU_2="20753000091136"
BARCODE_2="20753000091136"
SECTION_2=2

STANDARD_QTY=6
TOTAL_QTY_1=6   # s-1 baseline 6/6
TOTAL_QTY_2=5   # s-2 baseline 5/6 (Action 1 입고 → 6/6)

if [ ! -f "$ENV_FILE" ]; then
    echo "FAIL $ENV_FILE not found" >&2
    exit 1
fi

MYSQL_PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)
MONGO_PASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

echo "> v3 demo EC2 setup (s-1 Tylenol + s-2 Pankol-A baseline)"
echo "   mysql ctn = $MYSQL_CTN"
echo "   mongo ctn = $MONGO_CTN"
echo "   redis ctn = $REDIS_CTN"
echo "   DCA       = $DCA_URL"
echo ""

# ── 1. MySQL: SKUs + capacity_settings + sections 좌표 ─────────────────
echo "[1/5] MySQL skus + capacity_settings + sections coords ..."
sudo docker exec -i "$MYSQL_CTN" mysql --default-character-set=utf8mb4 -uroot -p"$MYSQL_PASS" aura <<EOF
SET NAMES utf8mb4;

INSERT IGNORE INTO skus
  (sku_id, site_id, sku_code, sku_name, sku_name_en, category, unit, barcode, safety_stock, is_active, is_temp)
VALUES
  ('$SKU_1', '$SITE_ID', 'TYL-500', '타이레놀 500mg',     'Tylenol 500mg',     NULL, NULL, '$BARCODE_1', 0, 1, 0),
  ('$SKU_2', '$SITE_ID', 'PAN-A',   '판콜에이 정 500mg',  'Pankol-A Tab 500mg', NULL, NULL, '$BARCODE_2', 0, 1, 0);

INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by, created_at, updated_at)
VALUES
  ('$SITE_ID', '$SKU_1', $SECTION_1, $STANDARD_QTY, '$ADMIN_USER', NOW(), NOW()),
  ('$SITE_ID', '$SKU_2', $SECTION_2, $STANDARD_QTY, '$ADMIN_USER', NOW(), NOW())
ON DUPLICATE KEY UPDATE standard_qty = VALUES(standard_qty), updated_at = NOW();

-- TSP planner 활성 필요 — sections 좌표 NULL 이면 _resolve_scan_order 가 skip
UPDATE sections SET x_mm = 100.0, y_mm = 200.0 WHERE section_id = $SECTION_1 AND (x_mm IS NULL OR y_mm IS NULL);
UPDATE sections SET x_mm = 300.0, y_mm = 200.0 WHERE section_id = $SECTION_2 AND (x_mm IS NULL OR y_mm IS NULL);
EOF
echo "  OK"

# ── 2. Mongo batches baseline ─────────────────────────────────────────
echo "[2/5] Mongo batches baseline (s-1 total_qty=$TOTAL_QTY_1, s-2 total_qty=$TOTAL_QTY_2) ..."
sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const today = new Date();
[
  {sku:'$SKU_1', section:$SECTION_1, qty:$TOTAL_QTY_1, source:'demo-v3-s1-baseline'},
  {sku:'$SKU_2', section:$SECTION_2, qty:$TOTAL_QTY_2, source:'demo-v3-s2-baseline'}
].forEach(function(b) {
    db.batches.updateOne(
        {site_id:'$SITE_ID', sku_id:b.sku},
        {\$set:{site_id:'$SITE_ID', zone_id:'zone-A', section_id:b.section, sku_id:b.sku,
                total_qty:b.qty, fefo_status:'compliant', last_updated_at:today,
                batches:[{batch_id:'batch-v3-'+b.sku, expiry_date:'2026-12-31', qty:b.qty, registered_at:today, source:b.source}]}},
        {upsert:true}
    );
});
"
echo "  OK"

# ── 3. alerts pending → completed (전체 sweep, 시연 깨끗하게 시작) ────
echo "[3/5] Mongo alerts pending close (broad sweep) ..."
sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const r = db.alerts.updateMany({status:'pending'},{\$set:{status:'completed',completed_at:new Date()}});
print('  closed=' + r.modifiedCount);
"

# ── 4. redis dedup 키 삭제 (전체 sweep) ─────────────────────────────────
echo "[4/5] Redis stock_status / expiry_status 키 삭제 ..."
sudo docker exec "$REDIS_CTN" sh -c \
    "redis-cli --scan --pattern 'stock_status:*' | xargs -r redis-cli DEL; \
     redis-cli --scan --pattern 'expiry_status:*' | xargs -r redis-cli DEL" > /dev/null 2>&1
echo "  OK"

# ── 5. DCA mock cycle reset ────────────────────────────────────────────
echo "[5/5] DCA mock cycle reset ..."
if curl -s -o /dev/null -X POST "$DCA_URL/debug/sss-mock/reset"; then
    echo "  OK"
else
    echo "  WARN DCA $DCA_URL not responding (skip — DCA 가 떠있으면 자동 재기동 후 적용)"
fi

echo ""
echo "OK v3 setup done."
echo "  next: bash exec/demo/v3-replay-ec2.sh   # vision 없이 자동 narrative 발사"
echo ""
