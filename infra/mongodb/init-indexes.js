// infra/mongodb/init-indexes.js
// MongoDB 컬렉션 인덱스 생성 스크립트
// 실행: mongosh -u admin -p {password} --authenticationDatabase admin aura init-indexes.js

db = db.getSiblingDB("aura");

// ============================================================
// 1. inventory_events
// ============================================================
db.inventory_events.createIndex({ site_id: 1, created_at: -1 });
db.inventory_events.createIndex({ sku_id: 1, created_at: -1 });
db.inventory_events.createIndex({ section_id: 1, created_at: -1 });
db.inventory_events.createIndex({ event_type: 1, created_at: -1 });
print("inventory_events 인덱스 생성 완료");

// ============================================================
// 2. batches
// ============================================================
db.batches.createIndex({ site_id: 1, section_id: 1, sku_id: 1 }, { unique: true });
db.batches.createIndex({ site_id: 1, sku_id: 1 });
db.batches.createIndex({ "batches.expiry_date": 1 });
db.batches.createIndex({ fefo_status: 1 });
print("batches 인덱스 생성 완료");

// ============================================================
// 3. scan_sessions
// ============================================================
db.scan_sessions.createIndex({ site_id: 1, section_id: 1, created_at: -1 });
db.scan_sessions.createIndex({ scan_id: 1 }, { unique: true });
db.scan_sessions.createIndex({ status: 1, created_at: -1 });
print("scan_sessions 인덱스 생성 완료");

// ============================================================
// 4. scan_items
// ============================================================
db.scan_items.createIndex({ scan_id: 1, item_id: 1 }, { unique: true });
db.scan_items.createIndex({ scan_id: 1, sku_identified: 1 });
db.scan_items.createIndex({ section_id: 1, created_at: -1 });
print("scan_items 인덱스 생성 완료");

// ============================================================
// 5. alerts
// ============================================================
db.alerts.createIndex({ site_id: 1, status: 1, created_at: -1 });
db.alerts.createIndex({ site_id: 1, alert_type: 1, created_at: -1 });
db.alerts.createIndex({ "target.sku_id": 1, created_at: -1 });
print("alerts 인덱스 생성 완료");

// ============================================================
// 6. scan_logs
// ============================================================
db.scan_logs.createIndex({ site_id: 1, created_at: -1 });
db.scan_logs.createIndex({ failure_reason: 1, created_at: -1 });
db.scan_logs.createIndex({ section_id: 1, created_at: -1 });
db.scan_logs.createIndex({ item_id: 1, scan_id: 1 });
print("scan_logs 인덱스 생성 완료");

// ============================================================
// 7. motion_logs
// ============================================================
db.motion_logs.createIndex({ site_id: 1, created_at: -1 });
db.motion_logs.createIndex({ log_type: 1, created_at: -1 });
db.motion_logs.createIndex({ zone_id: 1, created_at: -1 });
print("motion_logs 인덱스 생성 완료");

// ============================================================
// 8. zone_access_events
// ============================================================
db.zone_access_events.createIndex({ site_id: 1, zone_id: 1, created_at: -1 });
db.zone_access_events.createIndex({ site_id: 1, created_at: -1 });
db.zone_access_events.createIndex({ access_confirmed: 1, created_at: -1 });
print("zone_access_events 인덱스 생성 완료");

// ============================================================
// 9. detection_metrics (TTL 30일 포함)
// ============================================================
db.detection_metrics.createIndex({ site_id: 1, metric_type: 1, measured_at: -1 });
db.detection_metrics.createIndex({ is_below_threshold: 1, measured_at: -1 });
db.detection_metrics.createIndex({ component: 1, measured_at: -1 });
db.detection_metrics.createIndex(
    { measured_at: 1 },
    { expireAfterSeconds: 60 * 60 * 24 * 30 }  // TTL 30일
);
print("detection_metrics 인덱스 생성 완료 (TTL 30일)");

print("=== 전체 인덱스 생성 완료 ===");