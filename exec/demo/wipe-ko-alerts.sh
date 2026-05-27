#!/usr/bin/env bash
# 납품용 i18n — 기존 한국어 alert 일괄 삭제.
#
# 한국어 title/message 가 박힌 alert 들 (frozen denormalize) 을 깔끔히 제거해
# 새 alert 부터 영문으로 보이도록.
#
# 정책:
#   - title 이 한글 포함 (예: '재고 위험', '유통기한 위험', 'FEFO 위반') 인 alert 모두 delete
#   - 또는 옵션으로 status='cancelled' 전환만 (보존 + 노출 차단)
#
# 사용:
#   bash exec/demo/wipe-ko-alerts.sh                  # delete (default)
#   MODE=cancel bash exec/demo/wipe-ko-alerts.sh      # status=cancelled 만 변경 (보존)
#   DRY_RUN=true bash exec/demo/wipe-ko-alerts.sh     # 영향 건수만 출력

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
MODE="${MODE:-delete}"
DRY_RUN="${DRY_RUN:-false}"

MONGO_PASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

if [ -z "$MONGO_PASS" ]; then
    echo "FAIL MONGO_INITDB_ROOT_PASSWORD 미정의."
    exit 1
fi

echo "▶ KO alert wipe (MODE=$MODE DRY_RUN=$DRY_RUN)"
echo ""

# 한글 detection: title / message 가 한글 (Hangul Syllables: U+AC00 ~ U+D7A3) 포함.
# mongo regex 로 [가-힣] 매칭 — alert insert 영문 통일 후엔 새 alert 는 안 잡힘.

sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const MODE = '$MODE';
const DRY_RUN = $DRY_RUN === true || '$DRY_RUN' === 'true';

// 한글 포함 alert filter
const hangulRegex = /[가-힣]/;
const filter = {
    \$or: [
        { title:   { \$regex: hangulRegex } },
        { message: { \$regex: hangulRegex } },
        { 'target.display_name':   { \$regex: hangulRegex } },
        { 'target.section_name':   { \$regex: hangulRegex } },
    ]
};

const count = db.alerts.countDocuments(filter);
print('KO alerts found: ' + count);

if (count === 0) {
    print('  (없음 — 이미 영문화됨)');
    quit();
}

if (DRY_RUN) {
    print('DRY_RUN — no changes.');
    // sample 3건 출력
    db.alerts.find(filter, { alert_id: 1, alert_type: 1, title: 1, message: 1, status: 1 })
        .limit(3).toArray()
        .forEach(a => print('  sample: ' + JSON.stringify(a)));
    quit();
}

if (MODE === 'cancel') {
    const r = db.alerts.updateMany(filter, { \$set: { status: 'cancelled', cancelled_at: new Date() } });
    print('cancelled ' + r.modifiedCount + ' alert(s).');
} else {
    const r = db.alerts.deleteMany(filter);
    print('deleted ' + r.deletedCount + ' alert(s).');
}
"

echo ""
echo "OK wipe complete. Redis stock_status:* / expiry_status:* 도 같이 reset 하면 다음 cron 에서 새 alert 가 영문으로 재생성됩니다."
echo ""
echo "redis flush (선택):"
echo "  sudo docker exec redis redis-cli --scan --pattern 'stock_status:*'  | xargs -r sudo docker exec redis redis-cli del"
echo "  sudo docker exec redis redis-cli --scan --pattern 'expiry_status:*' | xargs -r sudo docker exec redis redis-cli del"