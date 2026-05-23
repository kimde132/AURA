#!/usr/bin/env bash
# 시연 v2 — 추가했던 expired batch 1개 제거 (시연 후 정리).
#
# setup-v2-expired.sh 와 짝. 시연 중 운영자가 "폐기" 버튼으로 처리하지 못한 경우
# 다음 시연을 위한 baseline 복귀용.
#
# 사용:
#   bash exec/demo/teardown-v2-expired.sh

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
SKU_ID="${SKU_ID:-tmp-20763000001136}"
BATCH_ID="${BATCH_ID:-batch-demo-expired-001}"
SITE_ID="${SITE_ID:-site-001}"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ $ENV_FILE 없음." >&2
    exit 1
fi

MPASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

echo "▶ 시연 v2 expired batch 제거"
echo "   sku_id   = $SKU_ID"
echo "   batch_id = $BATCH_ID"
echo ""

sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MPASS" --authenticationDatabase admin --eval "
const skuId   = '$SKU_ID';
const batchId = '$BATCH_ID';
const siteId  = '$SITE_ID';

const before = db.batches.findOne(
    { site_id: siteId, sku_id: skuId, 'batches.batch_id': batchId },
    { batches: { \$elemMatch: { batch_id: batchId } } }
);
if (!before || !before.batches || before.batches.length === 0) {
    print('✓ ' + batchId + ' 이미 없음 — skip');
    quit(0);
}
const removedQty = before.batches[0].qty || 0;

const r = db.batches.updateOne(
    { site_id: siteId, sku_id: skuId },
    {
        \$pull: { batches: { batch_id: batchId } },
        \$inc: { total_qty: -removedQty },
        \$set: { last_updated_at: new Date() },
    }
);
print('✓ 제거 (modified=' + r.modifiedCount + ', qty -=' + removedQty + ')');

// fefo_status 재계산 — 남은 batches[] 중 expired 있으면 'expired' 유지, 아니면 'compliant'.
const after = db.batches.findOne({ site_id: siteId, sku_id: skuId });
const todayStr = new Date().toISOString().slice(0, 10);
const stillExpired = (after.batches || []).some(b =>
    b.expiry_date && b.expiry_date < todayStr && (b.qty || 0) > 0
);
db.batches.updateOne(
    { site_id: siteId, sku_id: skuId },
    { \$set: { fefo_status: stillExpired ? 'expired' : 'compliant' } }
);
print('✓ fefo_status=' + (stillExpired ? 'expired' : 'compliant'));
"

echo ""
echo "✓ 완료. 필요시 bash exec/demo/setup-v2-expired.sh 로 다시 세팅."
