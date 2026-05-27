#!/usr/bin/env bash
# 납품용 데이터 날짜 일괄 +N day shift (mongo + mysql).
#
# 모든 timestamp / date 필드를 N 일만큼 미래로 당김. 매일 시연이 필요할 때
# 전날 데이터를 오늘 기준으로 재정의하기 위함.
#
# 사용:
#   bash exec/demo/shift-data-dates.sh                # +1d (default)
#   SHIFT_DAYS=2 bash exec/demo/shift-data-dates.sh   # +2d
#   DRY_RUN=true bash exec/demo/shift-data-dates.sh   # 변경 없이 영향 행 수만 출력
#
# 전제:
#   - /home/ubuntu/app/.env 에 MONGO_INITDB_ROOT_PASSWORD, MYSQL_ROOT_PASSWORD
#   - mongodb / mysql 컨테이너 실행 중
#
# 멱등성: SHIFT_DAYS 만큼 매번 더함. 동일 데이터에 두 번 돌리면 +2d 됨 (주의).
# 회수 (rollback): SHIFT_DAYS=-1 로 재실행.

set -e

ENV_FILE="${ENV_FILE:-/home/ubuntu/app/.env}"
MONGO_CTN="${MONGO_CTN:-mongodb}"
MYSQL_CTN="${MYSQL_CTN:-mysql}"
SHIFT_DAYS="${SHIFT_DAYS:-1}"
DRY_RUN="${DRY_RUN:-false}"

if [ ! -f "$ENV_FILE" ]; then
    echo "FAIL $ENV_FILE 없음. ENV_FILE 환경변수로 다른 경로 지정 가능."
    exit 1
fi

MONGO_PASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)
MYSQL_PASS=$(sudo grep '^MYSQL_ROOT_PASSWORD=' "$ENV_FILE" | cut -d= -f2)

if [ -z "$MONGO_PASS" ] || [ -z "$MYSQL_PASS" ]; then
    echo "FAIL MONGO_INITDB_ROOT_PASSWORD 또는 MYSQL_ROOT_PASSWORD 미정의."
    exit 1
fi

SHIFT_MS=$((SHIFT_DAYS * 86400 * 1000))

echo "▶ Data date shift +${SHIFT_DAYS}d (DRY_RUN=$DRY_RUN)"
echo ""

# ── 1. MongoDB ──────────────────────────────────────────────────────────────
echo "=== MongoDB ==="

# mongo 컬렉션 + 필드 매핑. expiry_date 는 문자열('YYYY-MM-DD') 도 있고 Date 도 있어 따로.
sudo docker exec -i "$MONGO_CTN" mongosh aura --quiet \
    -u admin -p "$MONGO_PASS" --authenticationDatabase admin --eval "
const SHIFT_MS = $SHIFT_MS;
const SHIFT_DAYS = $SHIFT_DAYS;
const DRY_RUN = $DRY_RUN === true || '$DRY_RUN' === 'true';

function shiftDate(coll, field) {
    const filter = { [field]: { \$type: 'date' } };
    const count = db[coll].countDocuments(filter);
    if (count === 0) { print('  ' + coll + '.' + field + ' — no rows'); return; }
    if (DRY_RUN) { print('  ' + coll + '.' + field + ' — would shift ' + count + ' row(s)'); return; }
    const r = db[coll].updateMany(filter, [{ \$set: { [field]: { \$add: ['\$' + field, SHIFT_MS] } } }]);
    print('  ' + coll + '.' + field + ' — shifted ' + r.modifiedCount + ' row(s)');
}

// 상위 필드 (Date type)
shiftDate('inventory_events', 'created_at');
shiftDate('alerts',           'created_at');
shiftDate('alerts',           'completed_at');
shiftDate('alerts',           'read_at');
shiftDate('scan_sessions',    'created_at');
shiftDate('scan_sessions',    'finished_at');
shiftDate('scan_items',       'created_at');
shiftDate('scan_items',       'updated_at');
shiftDate('batches',          'last_updated_at');
shiftDate('scan_summaries',   'last_scan_at');

// batches[] 배열 안의 registered_at (Date) — \$map 으로 배열 변환
print('');
print('-- nested batches[].registered_at (Date)');
{
    const filter = { 'batches.registered_at': { \$type: 'date' } };
    const count = db.batches.countDocuments(filter);
    if (count === 0) { print('  no rows'); }
    else if (DRY_RUN) { print('  would update ' + count + ' batches doc(s)'); }
    else {
        const r = db.batches.updateMany(filter, [{
            \$set: {
                batches: {
                    \$map: {
                        input: '\$batches',
                        as: 'b',
                        in: {
                            \$mergeObjects: ['\$\$b', {
                                registered_at: {
                                    \$cond: [
                                        { \$eq: [{ \$type: '\$\$b.registered_at' }, 'date'] },
                                        { \$add: ['\$\$b.registered_at', SHIFT_MS] },
                                        '\$\$b.registered_at'
                                    ]
                                }
                            }]
                        }
                    }
                }
            }
        }]);
        print('  updated ' + r.modifiedCount + ' batches doc(s)');
    }
}

// batches[].expiry_date (string 'YYYY-MM-DD') — Date 로 변환해 더한 뒤 다시 string
print('');
print('-- nested batches[].expiry_date (string YYYY-MM-DD)');
{
    const filter = { 'batches.expiry_date': { \$type: 'string' } };
    const count = db.batches.countDocuments(filter);
    if (count === 0) { print('  no rows'); }
    else if (DRY_RUN) { print('  would update ' + count + ' batches doc(s)'); }
    else {
        const r = db.batches.updateMany(filter, [{
            \$set: {
                batches: {
                    \$map: {
                        input: '\$batches',
                        as: 'b',
                        in: {
                            \$mergeObjects: ['\$\$b', {
                                expiry_date: {
                                    \$cond: [
                                        { \$eq: [{ \$type: '\$\$b.expiry_date' }, 'string'] },
                                        {
                                            \$dateToString: {
                                                date: { \$add: [{ \$dateFromString: { dateString: '\$\$b.expiry_date', format: '%Y-%m-%d' } }, SHIFT_MS] },
                                                format: '%Y-%m-%d'
                                            }
                                        },
                                        '\$\$b.expiry_date'
                                    ]
                                }
                            }]
                        }
                    }
                }
            }
        }]);
        print('  updated ' + r.modifiedCount + ' batches doc(s)');
    }
}

// alerts.target.expiry_date (string) — 같은 패턴
print('');
print('-- alerts.target.expiry_date (string)');
{
    const filter = { 'target.expiry_date': { \$type: 'string' } };
    const count = db.alerts.countDocuments(filter);
    if (count === 0) { print('  no rows'); }
    else if (DRY_RUN) { print('  would update ' + count + ' alert(s)'); }
    else {
        const r = db.alerts.updateMany(filter, [{
            \$set: {
                'target.expiry_date': {
                    \$dateToString: {
                        date: { \$add: [{ \$dateFromString: { dateString: '\$target.expiry_date', format: '%Y-%m-%d' } }, SHIFT_MS] },
                        format: '%Y-%m-%d'
                    }
                }
            }
        }]);
        print('  updated ' + r.modifiedCount + ' alert(s)');
    }
}
"

echo ""

# ── 2. MySQL ────────────────────────────────────────────────────────────────
echo "=== MySQL ==="

SQL_VERB=$([ "$DRY_RUN" = "true" ] && echo "SELECT" || echo "UPDATE")

# 영향 받는 모든 timestamp / date 컬럼.
# capacity_settings / refill_requests / image_assets / sessions / scans / sections / skus 등.
sudo docker exec -i "$MYSQL_CTN" mysql -uroot -p"$MYSQL_PASS" aura <<SQL
SET @days = $SHIFT_DAYS;

-- DRY_RUN 일 땐 영향 받을 row 수 출력만, 아니면 실제 UPDATE.
SELECT '-- image_assets' AS '';
$([ "$DRY_RUN" = "true" ] && echo "SELECT COUNT(*) AS rows_to_shift FROM image_assets;" \
                          || echo "UPDATE image_assets SET created_at = created_at + INTERVAL @days DAY;")

SELECT '-- capacity_settings' AS '';
$([ "$DRY_RUN" = "true" ] && echo "SELECT COUNT(*) AS rows_to_shift FROM capacity_settings;" \
                          || echo "UPDATE capacity_settings SET created_at = created_at + INTERVAL @days DAY, updated_at = updated_at + INTERVAL @days DAY;")

SELECT '-- refill_requests' AS '';
$([ "$DRY_RUN" = "true" ] && echo "SELECT COUNT(*) AS rows_to_shift FROM refill_requests;" \
                          || echo "UPDATE refill_requests SET requested_at = requested_at + INTERVAL @days DAY, completed_at = IF(completed_at IS NULL, NULL, completed_at + INTERVAL @days DAY);")

SELECT '-- skus' AS '';
$([ "$DRY_RUN" = "true" ] && echo "SELECT COUNT(*) AS rows_to_shift FROM skus;" \
                          || echo "UPDATE skus SET created_at = created_at + INTERVAL @days DAY, updated_at = IF(updated_at IS NULL, NULL, updated_at + INTERVAL @days DAY);")

SELECT '-- sections' AS '';
$([ "$DRY_RUN" = "true" ] && echo "SELECT COUNT(*) AS rows_to_shift FROM sections;" \
                          || echo "UPDATE sections SET last_scanned_at = IF(last_scanned_at IS NULL, NULL, last_scanned_at + INTERVAL @days DAY), created_at = created_at + INTERVAL @days DAY, updated_at = IF(updated_at IS NULL, NULL, updated_at + INTERVAL @days DAY);")

SELECT '-- zones' AS '';
$([ "$DRY_RUN" = "true" ] && echo "SELECT COUNT(*) AS rows_to_shift FROM zones;" \
                          || echo "UPDATE zones SET created_at = created_at + INTERVAL @days DAY, updated_at = updated_at + INTERVAL @days DAY;")

SQL

echo ""
echo "OK shift complete (+${SHIFT_DAYS}d). DRY_RUN=$DRY_RUN."
echo ""
echo "검증:"
echo "  - dashboard 새로고침해서 '오늘' 날짜의 events 가 보이는지 확인"
echo "  - mongo:  db.inventory_events.find().sort({created_at:-1}).limit(3)"
echo "  - mysql:  SELECT MAX(created_at) FROM image_assets;"