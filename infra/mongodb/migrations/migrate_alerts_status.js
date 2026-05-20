// =============================================================
// alerts 컬렉션 status 4단계 마이그레이션 (S14P31S302-496)
//
// 기존:    unread | read       | dismissed
//         ↓        ↓             ↓
// 변경:    pending | in_process  | cancelled
// (completed 는 신규 — UI 에서 작업 완료 시점에 PATCH /alerts/{id} 로 전환)
//
// 실행 방법
//   1) 호스트에서 컨테이너로 스크립트 복사
//      sudo docker cp infra/mongodb/migrate_alerts_status.js mongodb:/tmp/
//
//   2) mongosh 로 실행 (관리자 비밀번호는 .env 의 MONGO_INITDB_ROOT_PASSWORD)
//      docker exec -it mongodb mongosh \
//        -u admin -p {pw} \
//        --authenticationDatabase admin \
//        /tmp/migrate_alerts_status.js
//
// 멱등성: 이미 신규 상태인 도큐먼트는 영향 없음 (filter 가 구 상태만 매칭).
// =============================================================

use('aura');

const STATUS_MAP = {
  unread:    'pending',
  read:      'in_process',
  dismissed: 'cancelled',
};

let totalBefore = 0;
let totalAfter = 0;

for (const [oldStatus, newStatus] of Object.entries(STATUS_MAP)) {
  const matchCount = db.alerts.countDocuments({ status: oldStatus });
  totalBefore += matchCount;

  const result = db.alerts.updateMany(
    { status: oldStatus },
    { $set: { status: newStatus } },
  );

  totalAfter += result.modifiedCount;

  print(
    `[migrate_alerts_status] ${oldStatus} → ${newStatus} : ` +
    `matched=${matchCount}, modified=${result.modifiedCount}`,
  );
}

print(`[migrate_alerts_status] done. total matched=${totalBefore}, modified=${totalAfter}`);
