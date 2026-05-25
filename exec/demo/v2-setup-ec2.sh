#!/usr/bin/env bash
# 시연 v2 — 타이레놀 capacity=6, total_qty=6 으로 임시 변경 + 직전 시연 잔여 정리.
#
# v2 narrative:
#   시작 6/6 normal → 박스 3개 꺼냄 → 3/6 warning → 입고 2개 (1 expiry=내일, 1 미래)
#   → 5/6 watch (stock_warning 유지) + expiry_critical 신규.
#   종료: 알림 2건 pending (stock_warning + expiry_critical), 후속 폐기 SOP 연결.
#
# 기본 standard_qty=4 인 상태에서 6/4 시작 = overstock 알림 떠 있음 (부자연).
# 따라서 시연 직전 standard_qty=6 으로 올리고, total_qty=6 으로 batches 재구성.
#
# 2026-05-25 추가 — 직전 시연 잔여물 정리 (시연 dashboard 깨끗하게 시작):
#   - 해당 SKU 의 pending alerts → completed
#   - redis stock_status / expiry_status 키 삭제 (alert state machine dedup 회피)
#   다른 SKU 의 운영 알림은 건들지 않음 (안전 범위 — 시연 SKU 만).
#
# 사용:
#   bash exec/demo/v2-setup-ec2.sh         # 시연 직전 (v1 §4-1~§4-4 후)
#   bash exec/demo/v2-teardown-ec2.sh      # 시연 후 복원 (standard_qty=4)
#
# 멱등: 같은 값으로 두 번 돌려도 결과 동일.

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MYSQL_CTN="${MYSQL_CTN:-mysql}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
REDIS_CTN="${REDIS_CTN:-redis}"
SITE_ID="${SITE_ID:-site-001}"
SKU_ID="${SKU_ID:-20763000001136}"   # 타이레놀
SECTION_ID="${SECTION_ID:-1}"
STANDARD_QTY="${STANDARD_QTY:-6}"
TOTAL_QTY="${TOTAL_QTY:-6}"

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ $ENV_FILE 없음." >&2
    exit 1
fi

MYSQL_PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)
MONGO_PASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

echo "▶ 시연 v2 setup (타이레놀 6/6 normal 시작 상태)"
echo "   sku        = $SKU_ID"
echo "   section    = $SECTION_ID"
echo "   standard   = $STANDARD_QTY (기본 4 → 임시 변경)"
echo "   total_qty  = $TOTAL_QTY"
echo ""

# ── 1. capacity_settings.standard_qty 변경 ─────────────────────
sudo docker exec -i "$MYSQL_CTN" mysql --default-character-set=utf8mb4 \
    -uroot -p"$MYSQL_PASS" aura <<EOF
UPDATE capacity_settings
   SET standard_qty = $STANDARD_QTY,
       updated_at   = NOW()
 WHERE site_id    = '$SITE_ID'
   AND sku_id     = '$SKU_ID'
   AND section_id = $SECTION_ID;
SELECT site_id, sku_id, section_id, standard_qty FROM capacity_settings
 WHERE site_id='$SITE_ID' AND sku_id='$SKU_ID' AND section_id=$SECTION_ID;
EOF

# ── 2. batches: total_qty + batches[] qty=$TOTAL_QTY 단일 batch 로 재구성 ──
sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const today = new Date();
db.batches.updateOne(
    { site_id: '$SITE_ID', sku_id: '$SKU_ID' },
    { \$set: {
        site_id:    '$SITE_ID',
        zone_id:    'zone-A',
        section_id: $SECTION_ID,
        sku_id:     '$SKU_ID',
        total_qty:  $TOTAL_QTY,
        fefo_status:    'compliant',
        last_updated_at: today,
        batches: [{
            batch_id:      'batch-v2-baseline',
            expiry_date:   '2026-12-31',
            qty:           $TOTAL_QTY,
            registered_at: today,
            source:        'demo-v2-baseline',
        }],
    }},
    { upsert: true }
);
const after = db.batches.findOne({ site_id: '$SITE_ID', sku_id: '$SKU_ID' }, { sku_id: 1, total_qty: 1, batches: 1 });
print(JSON.stringify(after, null, 2));
"

# ── 3. 직전 시연 잔여물 정리 — pending alerts 종료 (시연 SKU 만) ─────────
# 시연 dashboard 가 깨끗하게 시작되도록 본 SKU 의 stuck pending alerts close.
# 다른 SKU 운영 알림은 그대로 둠 (안전).
echo ""
echo "▶ pending alerts 종료 (시연 SKU 만)"
sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const r = db.alerts.updateMany(
    {status: 'pending', 'target.sku_id': '$SKU_ID'},
    {\$set: {status: 'completed', completed_at: new Date()}}
);
print('  closed=' + r.modifiedCount);
"

# ── 4. redis alert dedup 키 삭제 — 시연 SKU 만 ────────────────────────
# alert state machine 이 'prev_severity == new_severity' 면 fanout skip.
# 직전 시연에서 warning 까지 갔으면 키가 'warning' 으로 남아있어 다시 warning 떠도
# 새 알림 안 뜸. 본 SKU 패턴만 좁게 삭제 (다른 SKU 운영 dedup 키 보존).
echo ""
echo "▶ redis dedup 키 삭제 (시연 SKU 만)"
sudo docker exec "$REDIS_CTN" sh -c \
    "redis-cli --scan --pattern 'stock_status:$SITE_ID:$SKU_ID:*' | xargs -r redis-cli DEL; \
     redis-cli --scan --pattern 'expiry_status:$SITE_ID:$SKU_ID:*' | xargs -r redis-cli DEL" \
    > /dev/null 2>&1 || echo "  (redis 키 없음 또는 redis 컨테이너 미연결 — skip)"
echo "  ✓ 삭제 완료"

echo ""
echo "✓ 완료. 시연 시작 가능 (6/6 normal, pending alerts 0건, redis dedup clear)."
echo ""
echo "  다음 단계:"
echo "  bash exec/demo/v2-warmup-ec2.sh   # mock cycle reset (SSS_DEMO_STUB=true 환경)"
