#!/usr/bin/env bash
# 시연 v2 — 타이레놀 section 1 에 expired batch 1개 추가 (운영자 1회 실행).
#
# docs/demo/demo_scenario_v2.md §3-2 mongo 명령을 wrapping.
# 시연 직전 EC2 운영자 shell 에서 한 줄로 실행 가능하도록 묶었음.
#
# 사용:
#   bash exec/demo/setup-v2-expired.sh
#
# 사전 조건 (EC2 시연 환경):
#   - /home/ubuntu/app/.env 에 MONGO_INITDB_ROOT_PASSWORD 정의됨
#   - docker container 이름 `mongodb` 가 떠 있음
#
# 멱등성:
#   - batches[].batch_id == "batch-demo-expired-001" 가 이미 있으면 skip.
#   - $push 가 중복 누적되지 않도록 검사 후 진행.
#
# 시연 직후 정리는 exec/demo/teardown-v2-expired.sh 참고.

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
SKU_ID="${SKU_ID:-tmp-20763000001136}"   # 타이레놀
BATCH_ID="${BATCH_ID:-batch-demo-expired-001}"
SITE_ID="${SITE_ID:-site-001}"           # batches 컬렉션 site_id 는 string

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ $ENV_FILE 없음. ENV_FILE=... 으로 override 하거나 EC2 에서 실행." >&2
    exit 1
fi

MPASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)
if [ -z "$MPASS" ]; then
    echo "❌ $ENV_FILE 에서 MONGO_INITDB_ROOT_PASSWORD 못 읽음." >&2
    exit 1
fi

echo "▶ 시연 v2 expired batch 세팅"
echo "   sku_id   = $SKU_ID (타이레놀)"
echo "   batch_id = $BATCH_ID"
echo "   site_id  = $SITE_ID"
echo ""

sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MPASS" --authenticationDatabase admin --eval "
const skuId   = '$SKU_ID';
const batchId = '$BATCH_ID';
const siteId  = '$SITE_ID';

const existing = db.batches.findOne(
    { site_id: siteId, sku_id: skuId, 'batches.batch_id': batchId },
    { _id: 1 }
);
if (existing) {
    print('✓ 이미 ' + batchId + ' 존재 — skip');
} else {
    const today      = new Date();
    const expiredAt  = new Date(today.getTime() - 3 * 24 * 60 * 60 * 1000);  // 3일 전
    const expiredStr = expiredAt.toISOString().slice(0, 10);

    const r = db.batches.updateOne(
        { site_id: siteId, sku_id: skuId },
        {
            \$push: { batches: {
                batch_id:      batchId,
                expiry_date:   expiredStr,
                qty:           1,
                registered_at: today,
                source:        'demo-v2-seed',
            }},
            \$inc: { total_qty: 1 },
            \$set: { fefo_status: 'expired', last_updated_at: today },
        }
    );
    if (r.matchedCount === 0) {
        print('❌ 타이레놀 batches doc 없음 — 먼저 docs/demo/demo_scenario.md §4-1 실행 필요');
        quit(1);
    }
    print('✓ expired batch 추가 완료 (expiry_date=' + expiredStr + ')');
}

const after = db.batches.findOne(
    { site_id: siteId, sku_id: skuId },
    { sku_id: 1, total_qty: 1, fefo_status: 1, batches: 1 }
);
print('');
print('--- after ---');
print(JSON.stringify(after, null, 2));
"

echo ""
echo "✓ 완료. 대시보드 진입 시 expired 알림 자동 생성됨."
