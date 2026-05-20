// infra/mongodb/init-data.js
// MongoDB 초기 시드 데이터 (시연용)
// 실행: docker exec -i mongodb mongosh aura --quiet < infra/mongodb/init-data.js
//   (또는 -u admin -p ... --authenticationDatabase admin)
//
// 시연 시나리오 (02_data.sql 정합):
//   DHL Korea / Singapore
//   ├─ site-001 한사랑종합병원 (8 SKU, 처방+OTC)
//   │  ├─ zone-A 처방약 → section_id 1·2·3
//   │  └─ zone-B OTC    → section_id 4·5·6
//   └─ site-002 365약국 정자점 (10 SKU, OTC)
//      ├─ zone-C 종합약 → section_id 7·8·9
//      └─ zone-D 비타민  → section_id 10·11·12

db = db.getSiblingDB("aura");

const now = new Date();
const daysAgo = (n) => new Date(now.getTime() - n * 86400000);
// expiry_date는 ISO 'YYYY-MM-DD' string으로 저장 (expiry_date_string_unify plan).
// BE Pydantic Batch/BatchAffected/ExpiryBatchItem 모두 expiry_date: str 정합.
const expiry = (m) => {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + m, now.getUTCDate()));
    return d.toISOString().slice(0, 10);   // 'YYYY-MM-DD'
};
// expiry_date를 N일 단위로 — 가까운 만료(곧/이미 만료)·정확한 days 차이 시연용
const expiryDays = (n) => {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + n));
    return d.toISOString().slice(0, 10);
};

// ============================================================
// 1. batches — 재고 (18 docs, site별·section별·sku별 1 doc)
//    재고 상태 다양도: normal/watch/critical/out_of_stock/overstock/FEFO 위반
//    batches[] 배열로 expiry_date별 batch 보관 (ADR-044)
// ============================================================
print("=== batches seed ===");
db.batches.drop();
db.batches.insertMany([
    // site-001 한사랑종합병원
    {
        site_id: "site-001", zone_id: "zone-A", section_id: 1, sku_id: "sku-001",
        total_qty: 15, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-1001a", expiry_date: expiry(3),  qty: 15, registered_at: daysAgo(10), source: "manual" },
        ],
    },
    {
        site_id: "site-001", zone_id: "zone-A", section_id: 2, sku_id: "sku-002",
        total_qty: 33, fefo_status: "compliant", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-1002a", expiry_date: expiry(1),  qty: 5,  registered_at: daysAgo(20), source: "manual" },
            { batch_id: "batch-1002b", expiry_date: expiry(6),  qty: 28, registered_at: daysAgo(5),  source: "manual" },
        ],  // overstock — qty 33 vs std 30
    },
    {
        site_id: "site-001", zone_id: "zone-A", section_id: 3, sku_id: "sku-003",
        total_qty: 4, fefo_status: "compliant", last_updated_at: daysAgo(3),
        batches: [
            { batch_id: "batch-1003a", expiry_date: expiry(4),  qty: 4,  registered_at: daysAgo(15), source: "manual" },
        ],  // critical — qty 4 vs std 25
    },
    {
        site_id: "site-001", zone_id: "zone-B", section_id: 4, sku_id: "sku-004",
        total_qty: 28, fefo_status: "violated", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-1004a", expiry_date: expiry(2),  qty: 8,  registered_at: daysAgo(25), source: "manual" },
            { batch_id: "batch-1004b", expiry_date: expiry(5),  qty: 20, registered_at: daysAgo(8),  source: "manual" },
        ],  // FEFO 위반 시연 — 가까운 expiry batch가 작음
    },
    {
        site_id: "site-001", zone_id: "zone-B", section_id: 4, sku_id: "sku-005",
        total_qty: 30, fefo_status: "compliant", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-1005a", expiry_date: expiry(5),  qty: 30, registered_at: daysAgo(7),  source: "manual" },
        ],  // normal
    },
    {
        site_id: "site-001", zone_id: "zone-B", section_id: 5, sku_id: "sku-006",
        total_qty: 0, fefo_status: "unknown", last_updated_at: daysAgo(2),
        batches: [],  // out_of_stock 시연
    },
    {
        site_id: "site-001", zone_id: "zone-B", section_id: 6, sku_id: "sku-007",
        total_qty: 18, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-1007a", expiry_date: expiry(7),  qty: 18, registered_at: daysAgo(12), source: "manual" },
        ],
    },
    {
        site_id: "site-001", zone_id: "zone-B", section_id: 6, sku_id: "sku-008",
        total_qty: 22, fefo_status: "compliant", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-1008a", expiry_date: expiry(8),  qty: 22, registered_at: daysAgo(6),  source: "manual" },
        ],
    },
    // site-002 365약국 정자점
    {
        site_id: "site-002", zone_id: "zone-C", section_id: 7, sku_id: "sku-009",
        total_qty: 12, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-2009a", expiry_date: expiry(4),  qty: 12, registered_at: daysAgo(10), source: "manual" },
        ],
    },
    {
        site_id: "site-002", zone_id: "zone-C", section_id: 7, sku_id: "sku-010",
        total_qty: 18, fefo_status: "compliant", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-2010a", expiry_date: expiry(6),  qty: 18, registered_at: daysAgo(8),  source: "manual" },
        ],
    },
    {
        site_id: "site-002", zone_id: "zone-C", section_id: 8, sku_id: "sku-011",
        total_qty: 25, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-2011a", expiry_date: expiry(9),  qty: 25, registered_at: daysAgo(15), source: "manual" },
        ],  // normal
    },
    {
        site_id: "site-002", zone_id: "zone-C", section_id: 9, sku_id: "sku-012",
        total_qty: 8, fefo_status: "compliant", last_updated_at: daysAgo(3),
        batches: [
            { batch_id: "batch-2012a", expiry_date: expiryDays(20), qty: 8, registered_at: daysAgo(60), source: "manual" },
        ],  // 곧 만료 (20일 후) — expiry_warning 시연
    },
    {
        site_id: "site-002", zone_id: "zone-C", section_id: 9, sku_id: "sku-013",
        total_qty: 5, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-2013a", expiry_date: expiryDays(-5), qty: 5, registered_at: daysAgo(90), source: "manual" },
        ],  // 이미 만료 (5일 전) — expired 시연
    },
    {
        site_id: "site-002", zone_id: "zone-D", section_id: 10, sku_id: "sku-014",
        total_qty: 38, fefo_status: "compliant", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-2014a", expiry_date: expiry(10), qty: 20, registered_at: daysAgo(5),  source: "manual" },
            { batch_id: "batch-2014b", expiry_date: expiry(14), qty: 18, registered_at: daysAgo(2),  source: "manual" },
        ],
    },
    {
        site_id: "site-002", zone_id: "zone-D", section_id: 10, sku_id: "sku-015",
        total_qty: 28, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-2015a", expiry_date: expiry(12), qty: 28, registered_at: daysAgo(7),  source: "manual" },
        ],
    },
    {
        site_id: "site-002", zone_id: "zone-D", section_id: 10, sku_id: "sku-016",
        total_qty: 25, fefo_status: "compliant", last_updated_at: daysAgo(3),
        batches: [
            { batch_id: "batch-2016a", expiry_date: expiry(11), qty: 25, registered_at: daysAgo(9),  source: "manual" },
        ],
    },
    {
        site_id: "site-002", zone_id: "zone-D", section_id: 11, sku_id: "sku-017",
        total_qty: 10, fefo_status: "compliant", last_updated_at: daysAgo(2),
        batches: [
            { batch_id: "batch-2017a", expiry_date: expiry(8),  qty: 10, registered_at: daysAgo(11), source: "manual" },
        ],
    },
    {
        site_id: "site-002", zone_id: "zone-D", section_id: 11, sku_id: "sku-018",
        total_qty: 12, fefo_status: "compliant", last_updated_at: daysAgo(1),
        batches: [
            { batch_id: "batch-2018a", expiry_date: expiry(9),  qty: 12, registered_at: daysAgo(6),  source: "manual" },
        ],
    },
]);
print(`batches: ${db.batches.countDocuments()}`);

// ============================================================
// 2. inventory_events — 최근 7일 picking/replenishment 시뮬레이션 (~25 docs)
// ============================================================
print("=== inventory_events seed ===");
db.inventory_events.drop();
const events = [];
let evtNo = 1;
const makeEvent = (siteId, zoneId, sectionId, skuId, eventType, before, after, daysOffset, fefoCompliant = true) => ({
    event_id: `evt-${String(evtNo++).padStart(4, '0')}`,
    site_id: siteId, zone_id: zoneId, section_id: sectionId, sku_id: skuId,
    event_type: eventType,
    before_qty: before, after_qty: after, delta_qty: after - before,
    fefo_compliant: fefoCompliant,
    detected_by: "system",
    created_at: daysAgo(daysOffset),
    batches_affected: [
        { batch_id: `batch-${siteId === "site-001" ? "1" : "2"}${skuId.split("-")[1]}a`,
          expiry_date: expiry(3), qty_before: before, qty_after: after, qty_delta: after - before },
    ],
});
// site-001 한사랑
events.push(makeEvent("site-001", "zone-A", 1, "sku-001", "picking",      20, 17, 6));
events.push(makeEvent("site-001", "zone-A", 1, "sku-001", "picking",      17, 15, 3));
events.push(makeEvent("site-001", "zone-A", 2, "sku-002", "replenishment", 25, 38, 5));
events.push(makeEvent("site-001", "zone-A", 2, "sku-002", "picking",      38, 33, 1));
events.push(makeEvent("site-001", "zone-A", 3, "sku-003", "picking",      10, 7,  4));
events.push(makeEvent("site-001", "zone-A", 3, "sku-003", "picking",      7,  4,  2));
events.push(makeEvent("site-001", "zone-B", 4, "sku-004", "picking",      32, 28, 1, false));  // FEFO 위반
events.push(makeEvent("site-001", "zone-B", 4, "sku-005", "replenishment", 22, 30, 4));
events.push(makeEvent("site-001", "zone-B", 5, "sku-006", "picking",      5,  0,  3));  // OOS 진입
events.push(makeEvent("site-001", "zone-B", 6, "sku-007", "picking",      22, 18, 2));
events.push(makeEvent("site-001", "zone-B", 6, "sku-008", "picking",      26, 22, 1));
// site-002 365약국
events.push(makeEvent("site-002", "zone-C", 7, "sku-009", "picking",      15, 12, 2));
events.push(makeEvent("site-002", "zone-C", 7, "sku-010", "picking",      22, 18, 1));
events.push(makeEvent("site-002", "zone-C", 8, "sku-011", "replenishment", 18, 25, 5));
events.push(makeEvent("site-002", "zone-C", 9, "sku-012", "picking",      10, 8,  3));
events.push(makeEvent("site-002", "zone-C", 9, "sku-013", "picking",      8,  5,  4));
events.push(makeEvent("site-002", "zone-D", 10, "sku-014", "replenishment", 25, 38, 2));
events.push(makeEvent("site-002", "zone-D", 10, "sku-014", "picking",      38, 35, 1));
events.push(makeEvent("site-002", "zone-D", 10, "sku-015", "picking",      32, 28, 2));
events.push(makeEvent("site-002", "zone-D", 10, "sku-016", "picking",      28, 25, 3));
events.push(makeEvent("site-002", "zone-D", 11, "sku-017", "picking",      14, 10, 2));
events.push(makeEvent("site-002", "zone-D", 11, "sku-018", "replenishment", 8,  12, 1));
// snapshots endpoint 시연용 — 5개 event에 scan_id 연결 (image_assets row와 매칭)
// MySQL image_assets.reference_id == event.scan_id 기준으로 BE가 presigned URL 발급
events[1].scan_id  = 1716200000001;  // sku-001 picking → 아목시실린 이미지
events[3].scan_id  = 1716300000001;  // sku-002 picking → 메트포르민 이미지
events[6].scan_id  = 1716400000001;  // sku-004 picking (FEFO 위반) → 아스피린 이미지
events[14].scan_id = 1716500000002;  // sku-012 picking → 베타딘 이미지
events[16].scan_id = 1716600000001;  // sku-014 replenishment → 비타민C 이미지

db.inventory_events.insertMany(events);
print(`inventory_events: ${db.inventory_events.countDocuments()}`);

// ============================================================
// 3. scan_sessions — 최근 며칠 FINISHED 세션 (8 docs, scan_id int)
// ============================================================
print("=== scan_sessions seed ===");
db.scan_sessions.drop();
db.scan_sessions.insertMany([
    { scan_id: 1716200000001, site_id: "site-001", zone_id: "zone-A", section_id: 1, plotter_id: "plotter-001",
      status: "FINISHED", trigger_source: "access", started_at: daysAgo(3), finished_at: daysAgo(3),
      section_total_quantity: 17, identified_quantity: 17, unknown_quantity: 0 },
    { scan_id: 1716200000002, site_id: "site-001", zone_id: "zone-A", section_id: 1, plotter_id: "plotter-001",
      status: "FINISHED", trigger_source: "access", started_at: daysAgo(2), finished_at: daysAgo(2),
      section_total_quantity: 15, identified_quantity: 15, unknown_quantity: 0 },
    { scan_id: 1716300000001, site_id: "site-001", zone_id: "zone-A", section_id: 2, plotter_id: "plotter-001",
      status: "FINISHED", trigger_source: "manual", started_at: daysAgo(1), finished_at: daysAgo(1),
      section_total_quantity: 33, identified_quantity: 32, unknown_quantity: 1 },
    { scan_id: 1716400000001, site_id: "site-001", zone_id: "zone-B", section_id: 4, plotter_id: "plotter-001",
      status: "FINISHED", trigger_source: "access", started_at: daysAgo(1), finished_at: daysAgo(1),
      section_total_quantity: 58, identified_quantity: 56, unknown_quantity: 2 },
    { scan_id: 1716500000001, site_id: "site-002", zone_id: "zone-C", section_id: 7, plotter_id: "plotter-002",
      status: "FINISHED", trigger_source: "access", started_at: daysAgo(2), finished_at: daysAgo(2),
      section_total_quantity: 30, identified_quantity: 30, unknown_quantity: 0 },
    { scan_id: 1716500000002, site_id: "site-002", zone_id: "zone-C", section_id: 9, plotter_id: "plotter-002",
      status: "FINISHED", trigger_source: "access", started_at: daysAgo(1), finished_at: daysAgo(1),
      section_total_quantity: 13, identified_quantity: 12, unknown_quantity: 1 },
    { scan_id: 1716600000001, site_id: "site-002", zone_id: "zone-D", section_id: 10, plotter_id: "plotter-002",
      status: "FINISHED", trigger_source: "manual", started_at: daysAgo(1), finished_at: daysAgo(1),
      section_total_quantity: 91, identified_quantity: 89, unknown_quantity: 2 },
    { scan_id: 1716700000001, site_id: "site-002", zone_id: "zone-D", section_id: 11, plotter_id: "plotter-002",
      status: "FINISHED", trigger_source: "access", started_at: daysAgo(2), finished_at: daysAgo(2),
      section_total_quantity: 22, identified_quantity: 22, unknown_quantity: 0 },
]);
print(`scan_sessions: ${db.scan_sessions.countDocuments()}`);

// ============================================================
// 4. alerts — 진행 중 알림 시연용 (7 docs)
// ============================================================
print("=== alerts seed ===");
db.alerts.drop();
db.alerts.insertMany([
    { alert_id: "alert-0001", site_id: "site-001", alert_type: "stock_critical", severity: "critical",
      title: "재고 임박", message: "리시노프릴 10mg 재고 critical (qty=4, std=25)",
      target: { sku_id: "sku-003", section_id: 3, zone_id: "zone-A", display_name: "리시노프릴 10mg" },
      status: "pending", created_at: daysAgo(2) },
    { alert_id: "alert-0002", site_id: "site-001", alert_type: "out_of_stock", severity: "critical",
      title: "재고 소진", message: "이부프로펜 200mg 재고 0",
      target: { sku_id: "sku-006", section_id: 5, zone_id: "zone-B", display_name: "이부프로펜 200mg" },
      status: "in_process", read_at: daysAgo(2), created_at: daysAgo(3) },
    { alert_id: "alert-0003", site_id: "site-001", alert_type: "stock_overstock", severity: "warning",
      title: "재고 과다", message: "메트포르민 500mg overstock (qty=33, std=30)",
      target: { sku_id: "sku-002", section_id: 2, zone_id: "zone-A", display_name: "메트포르민 500mg" },
      status: "pending", created_at: daysAgo(1) },
    { alert_id: "alert-0004", site_id: "site-001", alert_type: "fefo_violation", severity: "warning",
      title: "FEFO 위반", message: "아스피린 500mg 피킹 시 FEFO 미준수",
      target: { sku_id: "sku-004", section_id: 4, zone_id: "zone-B", display_name: "아스피린 500mg" },
      status: "pending", created_at: daysAgo(1) },
    { alert_id: "alert-0005", site_id: "site-002", alert_type: "expiry_warning", severity: "warning",
      title: "유통기한 임박", message: "베타딘 소독액 — 20일 후 만료",
      target: { sku_id: "sku-012", section_id: 9, zone_id: "zone-C", display_name: "베타딘 소독액", batch_id: "batch-2012a" },
      status: "pending", created_at: daysAgo(3) },
    { alert_id: "alert-0006", site_id: "site-002", alert_type: "expiry_critical", severity: "critical",
      title: "유통기한 만료", message: "후시딘 연고 — 5일 전 만료됨",
      target: { sku_id: "sku-013", section_id: 9, zone_id: "zone-C", display_name: "후시딘 연고", batch_id: "batch-2013a" },
      status: "pending", created_at: daysAgo(5) },
    { alert_id: "alert-0007", site_id: "site-001", alert_type: "stock_warning", severity: "info",
      title: "재고 주의", message: "아목시실린 250mg 재고 watch (qty=15, std=20)",
      target: { sku_id: "sku-001", section_id: 1, zone_id: "zone-A", display_name: "아목시실린 250mg" },
      status: "completed", read_at: daysAgo(3), completed_at: daysAgo(2), created_at: daysAgo(4) },
]);
print(`alerts: ${db.alerts.countDocuments()}`);

// ============================================================
// 5. motion_logs — AI 모니터링 시연 (5 docs)
// ============================================================
print("=== motion_logs seed ===");
db.motion_logs.drop();
db.motion_logs.insertMany([
    { log_id: "motion-0001", site_id: "site-001", zone_id: "zone-A", camera_id: "camera-001",
      log_type: "false_positive", detection_confidence: 0.62, motion_pattern: "shadow",
      created_at: daysAgo(2) },
    { log_id: "motion-0002", site_id: "site-001", zone_id: "zone-B", camera_id: "camera-001",
      log_type: "low_confidence", detection_confidence: 0.55, motion_pattern: "partial_occlusion",
      created_at: daysAgo(1) },
    { log_id: "motion-0003", site_id: "site-002", zone_id: "zone-C", camera_id: "camera-002",
      log_type: "false_positive", detection_confidence: 0.58, motion_pattern: "lighting_change",
      created_at: daysAgo(3) },
    { log_id: "motion-0004", site_id: "site-002", zone_id: "zone-D", camera_id: "camera-002",
      log_type: "false_negative", detection_confidence: 0.45, motion_pattern: "fast_motion",
      created_at: daysAgo(1) },
    { log_id: "motion-0005", site_id: "site-001", zone_id: "zone-A", camera_id: "camera-001",
      log_type: "low_confidence", detection_confidence: 0.68, motion_pattern: "reflection",
      created_at: daysAgo(0) },
]);
print(`motion_logs: ${db.motion_logs.countDocuments()}`);

// ============================================================
// 6. detection_metrics — AI 메트릭 시계열 (site별 7일 × 3 metric = 42 docs)
// ============================================================
print("=== detection_metrics seed ===");
db.detection_metrics.drop();
const metrics = [];
const metricTypes = [
    { type: "fps", base: 28, threshold: 25 },
    { type: "barcode_accuracy", base: 0.94, threshold: 0.80 },
    { type: "detection_accuracy", base: 0.96, threshold: 0.85 },
];
for (let site of ["site-001", "site-002"]) {
    for (let d = 0; d < 7; d++) {
        for (let m of metricTypes) {
            const jitter = (Math.random() - 0.5) * (m.type === "fps" ? 4 : 0.04);
            const value = m.base + jitter;
            metrics.push({
                site_id: site, component: "ai-detector",
                metric_type: m.type,
                value: parseFloat(value.toFixed(3)),
                threshold: m.threshold,
                is_below_threshold: value < m.threshold,
                measured_at: daysAgo(d),
            });
        }
    }
}
db.detection_metrics.insertMany(metrics);
print(`detection_metrics: ${db.detection_metrics.countDocuments()}`);

// ============================================================
// 7. scan_logs — 스캔 실패 케이스 (4 docs)
// ============================================================
print("=== scan_logs seed ===");
db.scan_logs.drop();
db.scan_logs.insertMany([
    { scan_id: 1716200000001, site_id: "site-001", zone_id: "zone-A", section_id: 1,
      failure_reason: "ocr_low_confidence", confidence: 0.52, retry_count: 2,
      raw_ocr_text: "AMOXIC1LL1N", created_at: daysAgo(3) },
    { scan_id: 1716400000001, site_id: "site-001", zone_id: "zone-B", section_id: 4,
      failure_reason: "barcode_unreadable", confidence: 0.0, retry_count: 3,
      raw_ocr_text: null, created_at: daysAgo(1) },
    { scan_id: 1716500000002, site_id: "site-002", zone_id: "zone-C", section_id: 9,
      failure_reason: "sku_mapping_failed", confidence: 0.88, retry_count: 1,
      raw_ocr_text: "8809999999999", created_at: daysAgo(1) },
    { scan_id: 1716600000001, site_id: "site-002", zone_id: "zone-D", section_id: 10,
      failure_reason: "image_blurry", confidence: 0.35, retry_count: 2,
      raw_ocr_text: null, created_at: daysAgo(1) },
]);
print(`scan_logs: ${db.scan_logs.countDocuments()}`);

// ============================================================
// 8. calibrations — site별 카메라 calibration (2 docs)
// ============================================================
print("=== calibrations seed ===");
db.calibrations.drop();
db.calibrations.insertMany([
    {
        site_id: "site-001", camera_id: "camera-001",
        camera_resolution: { width: 1920, height: 1080 },
        plotters: [{ plotter_id: "plotter-001", region: { x: 100, y: 100, w: 800, h: 600 } }],
        sections: [
            { section_code: "S-1", region: { x: 100, y: 100, w: 200, h: 200 } },
            { section_code: "S-2", region: { x: 300, y: 100, w: 200, h: 200 } },
            { section_code: "S-3", region: { x: 500, y: 100, w: 200, h: 200 } },
            { section_code: "S-4", region: { x: 100, y: 300, w: 200, h: 200 } },
            { section_code: "S-5", region: { x: 300, y: 300, w: 200, h: 200 } },
            { section_code: "S-6", region: { x: 500, y: 300, w: 200, h: 200 } },
        ],
        updated_at: daysAgo(5),
    },
    {
        site_id: "site-002", camera_id: "camera-002",
        camera_resolution: { width: 1920, height: 1080 },
        plotters: [{ plotter_id: "plotter-002", region: { x: 100, y: 100, w: 800, h: 600 } }],
        sections: [
            { section_code: "S-7",  region: { x: 100, y: 100, w: 200, h: 200 } },
            { section_code: "S-8",  region: { x: 300, y: 100, w: 200, h: 200 } },
            { section_code: "S-9",  region: { x: 500, y: 100, w: 200, h: 200 } },
            { section_code: "S-10", region: { x: 100, y: 300, w: 200, h: 200 } },
            { section_code: "S-11", region: { x: 300, y: 300, w: 200, h: 200 } },
            { section_code: "S-12", region: { x: 500, y: 300, w: 200, h: 200 } },
        ],
        updated_at: daysAgo(5),
    },
]);
print(`calibrations: ${db.calibrations.countDocuments()}`);

print("\n=== init-data 완료 ===");
print("컬렉션별 doc 수:");
for (let c of ["batches", "inventory_events", "scan_sessions", "alerts", "motion_logs", "detection_metrics", "scan_logs", "calibrations"]) {
    print(`  ${c}: ${db[c].countDocuments()}`);
}
