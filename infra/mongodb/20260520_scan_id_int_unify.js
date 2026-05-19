// erd_followup F7: scan_sessions / scan_items 의 scan_id 타입 string → int 통일
//
// ADR-028 / ADR-030 / result.md C1 정합. BE 코드는 이미 int로 저장하지만
// DCA 초기 구현 시점에 string으로 저장된 historical doc이 남아있을 수 있어 마이그레이션.
//
// 실행 (운영 EC2에서):
//   docker exec -i mongodb mongosh aura < infra/mongodb/20260520_scan_id_int_unify.js
//
// 멱등 — 이미 int인 doc은 변경 없음.

print("=== scan_sessions: string → int 변환 ===");
let sessionsConverted = 0;
db.scan_sessions.find({ scan_id: { $type: "string" } }).forEach((doc) => {
    const intId = parseInt(doc.scan_id);
    if (!isNaN(intId)) {
        db.scan_sessions.updateOne(
            { _id: doc._id },
            { $set: { scan_id: intId } }
        );
        sessionsConverted++;
    }
});
print(`scan_sessions converted: ${sessionsConverted}`);

print("=== scan_items: string → int 변환 ===");
let itemsConverted = 0;
db.scan_items.find({ scan_id: { $type: "string" } }).forEach((doc) => {
    const intId = parseInt(doc.scan_id);
    if (!isNaN(intId)) {
        db.scan_items.updateOne(
            { _id: doc._id },
            { $set: { scan_id: intId } }
        );
        itemsConverted++;
    }
});
print(`scan_items converted: ${itemsConverted}`);

print("=== 검증 ===");
const remainingSessions = db.scan_sessions.countDocuments({ scan_id: { $type: "string" } });
const remainingItems = db.scan_items.countDocuments({ scan_id: { $type: "string" } });
print(`scan_sessions remaining string: ${remainingSessions}`);
print(`scan_items remaining string: ${remainingItems}`);

if (remainingSessions === 0 && remainingItems === 0) {
    print("✅ 마이그레이션 완료");
} else {
    print("⚠️ string 잔여 — parseInt 변환 실패 doc 있음. _id 직접 확인 필요");
}
