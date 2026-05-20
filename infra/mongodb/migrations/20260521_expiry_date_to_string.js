// infra/mongodb/migrations/20260521_expiry_date_to_string.js
// expiry_date_string_unify plan 적용 마이그레이션:
//   1. batches[].batches[].expiry_date — datetime ISODate → 'YYYY-MM-DD' string
//   2. inventory_events.batches_affected[].expiry_date — 동일 변환
//   3. inventory_events.batches_affected가 legacy string list인 경우 dict 5 필드로 확장
//
// 멱등 — 이미 string인 doc은 변환 skip.
//
// 실행 (운영 EC2):
//   sudo docker exec -i mongodb mongosh aura --quiet \
//     -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
//     < infra/mongodb/migrations/20260521_expiry_date_to_string.js

db = db.getSiblingDB("aura");

function dateToString(d) {
    if (d === null || d === undefined) return null;
    if (typeof d === "string") return d.length > 10 ? d.slice(0, 10) : d;
    if (d instanceof Date) {
        return d.toISOString().slice(0, 10);
    }
    return null;
}

// ============================================================
// 1. batches.batches[].expiry_date — datetime → string
// ============================================================
print("=== batches.batches[].expiry_date 정규화 ===");
let batchesConverted = 0;
db.batches.find({}).forEach((doc) => {
    if (!doc.batches || !Array.isArray(doc.batches)) return;
    let changed = false;
    const newBatches = doc.batches.map((b) => {
        if (b && b.expiry_date && !(typeof b.expiry_date === "string")) {
            changed = true;
            return Object.assign({}, b, { expiry_date: dateToString(b.expiry_date) });
        }
        if (b && typeof b.expiry_date === "string" && b.expiry_date.length > 10) {
            changed = true;
            return Object.assign({}, b, { expiry_date: b.expiry_date.slice(0, 10) });
        }
        return b;
    });
    if (changed) {
        db.batches.updateOne({ _id: doc._id }, { $set: { batches: newBatches } });
        batchesConverted++;
    }
});
print(`batches doc 변환: ${batchesConverted}`);

// ============================================================
// 2. inventory_events.batches_affected[].expiry_date — datetime → string
//    + legacy string list → dict 5 필드 변환
// ============================================================
print("=== inventory_events.batches_affected 정규화 ===");
let eventsConverted = 0;
db.inventory_events.find({}).forEach((doc) => {
    if (!doc.batches_affected || !Array.isArray(doc.batches_affected)) return;
    let changed = false;
    const newAffected = doc.batches_affected.map((item) => {
        // legacy string list (batch_id만 적재)
        if (typeof item === "string") {
            changed = true;
            return {
                batch_id: item,
                expiry_date: null,
                qty_before: 0,
                qty_after: 0,
                qty_delta: 0,
            };
        }
        // dict 5 필드
        if (item && typeof item === "object") {
            const exp = item.expiry_date;
            if (exp !== null && exp !== undefined && !(typeof exp === "string")) {
                changed = true;
                return Object.assign({}, item, { expiry_date: dateToString(exp) });
            }
            if (typeof exp === "string" && exp.length > 10) {
                changed = true;
                return Object.assign({}, item, { expiry_date: exp.slice(0, 10) });
            }
            return item;
        }
        return item;
    });
    if (changed) {
        db.inventory_events.updateOne({ _id: doc._id }, { $set: { batches_affected: newAffected } });
        eventsConverted++;
    }
});
print(`inventory_events doc 변환: ${eventsConverted}`);

// ============================================================
// 3. 검증
// ============================================================
print("=== 검증 ===");
const batchesDtRemain = db.batches.countDocuments({ "batches.expiry_date": { $type: "date" } });
const eventsDtRemain = db.inventory_events.countDocuments({ "batches_affected.expiry_date": { $type: "date" } });
const eventsStringRemain = db.inventory_events.countDocuments({ "batches_affected": { $type: "string" } });
print(`batches[].expiry_date datetime 잔여: ${batchesDtRemain}`);
print(`inventory_events.batches_affected[].expiry_date datetime 잔여: ${eventsDtRemain}`);
print(`inventory_events.batches_affected가 string인 doc 잔여: ${eventsStringRemain}`);

if (batchesDtRemain === 0 && eventsDtRemain === 0 && eventsStringRemain === 0) {
    print("✅ 마이그레이션 완료 — 모두 string 정합");
} else {
    print("⚠️ 잔여 doc 있음 — _id 직접 확인 필요");
}
