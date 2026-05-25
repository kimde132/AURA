#!/usr/bin/env bash
# 시연 v2 — 타이레놀 standard_qty 4 로 복원 + alerts/batches 기본 상태.
#
# v2-setup-ec2.sh 짝. 시연 후 v1 기본 환경으로 돌아가기.
#
# 사용:
#   bash exec/demo/v2-teardown-ec2.sh

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MYSQL_CTN="${MYSQL_CTN:-mysql}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
SITE_ID="${SITE_ID:-site-001}"
SKU_ID="${SKU_ID:-20763000001136}"
SECTION_ID="${SECTION_ID:-1}"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ $ENV_FILE 없음." >&2
    exit 1
fi

MYSQL_PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)
MONGO_PASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

echo "▶ 시연 v2 teardown (standard_qty 4 복원 + batches reset)"

# standard_qty 복원
sudo docker exec -i "$MYSQL_CTN" mysql --default-character-set=utf8mb4 \
    -uroot -p"$MYSQL_PASS" aura -e "
UPDATE capacity_settings
   SET standard_qty = 4, updated_at = NOW()
 WHERE site_id='$SITE_ID' AND sku_id='$SKU_ID' AND section_id=$SECTION_ID;
"

# batches 기본 (qty=4, batch-baseline 1개) 로 복원
sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const today = new Date();
db.batches.updateOne(
    { site_id: '$SITE_ID', sku_id: '$SKU_ID' },
    { \$set: {
        total_qty: 4,
        fefo_status: 'compliant',
        last_updated_at: today,
        batches: [{
            batch_id:      'batch-' + '$SKU_ID' + '-a',
            expiry_date:   '2026-08-20',
            qty:           4,
            registered_at: today,
            source:        'manual',
        }],
    }}
);
print('batches reset 완료 — qty=4');
"

echo ""
echo "✓ teardown 완료. v1 시연용 기본 상태."
