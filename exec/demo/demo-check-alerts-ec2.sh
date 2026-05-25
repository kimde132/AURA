#!/usr/bin/env bash
# v2 narrative 결과 검증 — mongo batches + alerts 빠른 확인.
#
# v2-replay-ec2.sh 직후 (또는 시연 직후) 실행해서 baseline → 6→3 → 5 추이 +
# stock_warning / expiry_critical 알림 발생 여부 확인.
#
# 전제:
#   - mongodb 컨테이너 실행 중
#   - /home/ubuntu/app/.env 에 MONGO_INITDB_ROOT_PASSWORD 정의
#
# 사용:
#   bash demo-check-alerts-ec2.sh                  # 기본 (site-001, 타이레놀)
#   SKU_ID=tmp-... bash demo-check-alerts-ec2.sh   # 다른 SKU
#   ENV_FILE=... bash demo-check-alerts-ec2.sh     # 다른 env 경로

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
SITE_ID="${SITE_ID:-site-001}"
SKU_ID="${SKU_ID:-20763000001136}"

if [ ! -f "$ENV_FILE" ]; then
    echo "✗ $ENV_FILE 없음. ENV_FILE 환경변수로 다른 경로 지정 가능."
    exit 1
fi

MONGO_PASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

echo "▶ alerts/batches 검증 (site=$SITE_ID sku=$SKU_ID)"
echo ""

sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const sku = '$SKU_ID';
const site = '$SITE_ID';

// ── batches ────────────────────────────────────────────────
print('=== batches ===');
const b = db.batches.findOne({site_id: site, sku_id: sku});
if (!b) {
    print('  (batches doc 없음)');
} else {
    print('  total_qty=' + b.total_qty);
    (b.batches || []).forEach(x => {
        print('    batch ' + x.batch_id + ' qty=' + x.qty + ' expiry=' + x.expiry_date);
    });
}

// ── pending alerts ─────────────────────────────────────────
print('');
print('=== pending alerts (this SKU) ===');
const alerts = db.alerts.find(
    {status: 'pending', 'target.sku_id': sku},
    {alert_type: 1, 'target.batch_id': 1, 'target.expiry_date': 1, 'target.days_remaining': 1, 'target.current_qty': 1, 'target.standard_qty': 1, message: 1, created_at: 1}
).toArray();
if (alerts.length === 0) {
    print('  (없음)');
} else {
    alerts.forEach(a => {
        const tgt = a.target || {};
        const dr = tgt.days_remaining !== undefined ? 'days=' + tgt.days_remaining : '';
        const qty = tgt.current_qty !== undefined ? 'qty=' + tgt.current_qty + '/' + (tgt.standard_qty||'?') : '';
        const bid = tgt.batch_id ? 'batch=' + tgt.batch_id : '';
        print('  ' + a.alert_type + ' ' + bid + ' ' + qty + ' ' + dr);
        print('    message=' + (a.message || ''));
        print('    created_at=' + a.created_at);
    });
}

// ── counts summary ─────────────────────────────────────────
print('');
print('=== counts (this SKU) ===');
['stock_warning', 'stock_critical', 'out_of_stock', 'stock_overstock', 'expiry_warning', 'expiry_critical', 'expired'].forEach(t => {
    const n = db.alerts.countDocuments({status: 'pending', alert_type: t, 'target.sku_id': sku});
    if (n > 0) print('  ' + t + ' pending = ' + n);
});
"