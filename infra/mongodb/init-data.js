// infra/mongodb/init-data.js
// MongoDB 초기 시드 데이터 (시연용 — 전수 보강 버전)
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
//
// 보강 컬렉션 (FE 빈 데이터 제거 목적):
//   inventory_events ~80건  · scan_sessions ~30건  · scan_items ~120건
//   zone_access_events ~40건 · alerts 16건 · motion_logs 20건
//   detection_metrics 84건  · scan_logs 12건 · calibrations 2건

db = db.getSiblingDB("aura");

const now = new Date();
const daysAgo    = (n) => new Date(now.getTime() - n * 86400000);
const hoursAgo   = (n) => new Date(now.getTime() - n * 3600000);
const minutesAgo = (n) => new Date(now.getTime() - n * 60000);
// expiry_date는 ISO 'YYYY-MM-DD' string으로 저장 (expiry_date_string_unify plan).
// BE Pydantic Batch/BatchAffected/ExpiryBatchItem 모두 expiry_date: str 정합.
const expiry = (m) => {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + m, now.getUTCDate()));
    return d.toISOString().slice(0, 10);
};
const expiryDays = (n) => {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + n));
    return d.toISOString().slice(0, 10);
};
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
const rand = (min, max) => Math.floor(Math.random() * (max - min + 1)) + min;

// site별 메타 (시드 전반에 재사용)
const SITE_META = {
    "site-001": {
        zones: ["zone-A", "zone-B"],
        sections: { "zone-A": [1, 2, 3], "zone-B": [4, 5, 6] },
        skus: ["sku-001","sku-002","sku-003","sku-004","sku-005","sku-006","sku-007","sku-008"],
        plotter: "plotter-001",
        camera: "camera-001",
    },
    "site-002": {
        zones: ["zone-C", "zone-D"],
        sections: { "zone-C": [7, 8, 9], "zone-D": [10, 11, 12] },
        skus: ["sku-009","sku-010","sku-011","sku-012","sku-013","sku-014","sku-015","sku-016","sku-017","sku-018"],
        plotter: "plotter-002",
        camera: "camera-002",
    },
};

// section_id → sku_id 매핑 (batches 시드와 정합)
const SECTION_TO_SKUS = {
    1:["sku-001"], 2:["sku-002"], 3:["sku-003"],
    4:["sku-004","sku-005"], 5:["sku-006"], 6:["sku-007","sku-008"],
    7:["sku-009","sku-010"], 8:["sku-011"], 9:["sku-012","sku-013"],
    10:["sku-014","sku-015","sku-016"], 11:["sku-017","sku-018"], 12:[],
};
const SKU_DISPLAY = {
    "sku-001":"아목시실린 250mg",  "sku-002":"메트포르민 500mg",
    "sku-003":"리시노프릴 10mg",   "sku-004":"아스피린 500mg",
    "sku-005":"파라세타몰 500mg",  "sku-006":"이부프로펜 200mg",
    "sku-007":"덱시부프로펜 300mg","sku-008":"세티리진 10mg",
    "sku-009":"타이레놀 500mg",    "sku-010":"게보린정",
    "sku-011":"판콜에이",          "sku-012":"베타딘 소독액",
    "sku-013":"후시딘 연고",       "sku-014":"비타민C 1000",
    "sku-015":"오메가3",           "sku-016":"마그네슘",
    "sku-017":"센트룸 멀티비타민", "sku-018":"칼슘+D",
};

// ============================================================
// 1. batches — 재고 (18 docs)
// ============================================================
print("=== batches seed ===");
db.batches.drop();
db.batches.insertMany([
    // site-001 한사랑종합병원
    { site_id:"site-001", zone_id:"zone-A", section_id:1, sku_id:"sku-001",
      total_qty:15, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-1001a", expiry_date:expiry(3),  qty:15, registered_at:daysAgo(10), source:"manual" }] },
    { site_id:"site-001", zone_id:"zone-A", section_id:2, sku_id:"sku-002",
      total_qty:33, fefo_status:"compliant", last_updated_at:daysAgo(1),
      batches:[
          { batch_id:"batch-1002a", expiry_date:expiry(1), qty:5,  registered_at:daysAgo(20), source:"manual" },
          { batch_id:"batch-1002b", expiry_date:expiry(6), qty:28, registered_at:daysAgo(5),  source:"manual" },
      ] },
    { site_id:"site-001", zone_id:"zone-A", section_id:3, sku_id:"sku-003",
      total_qty:4, fefo_status:"compliant", last_updated_at:daysAgo(3),
      batches:[{ batch_id:"batch-1003a", expiry_date:expiry(4), qty:4, registered_at:daysAgo(15), source:"manual" }] },
    { site_id:"site-001", zone_id:"zone-B", section_id:4, sku_id:"sku-004",
      total_qty:28, fefo_status:"violated", last_updated_at:daysAgo(1),
      batches:[
          { batch_id:"batch-1004a", expiry_date:expiry(2), qty:8,  registered_at:daysAgo(25), source:"manual" },
          { batch_id:"batch-1004b", expiry_date:expiry(5), qty:20, registered_at:daysAgo(8),  source:"manual" },
      ] },
    { site_id:"site-001", zone_id:"zone-B", section_id:4, sku_id:"sku-005",
      total_qty:30, fefo_status:"compliant", last_updated_at:daysAgo(1),
      batches:[{ batch_id:"batch-1005a", expiry_date:expiry(5), qty:30, registered_at:daysAgo(7), source:"manual" }] },
    { site_id:"site-001", zone_id:"zone-B", section_id:5, sku_id:"sku-006",
      total_qty:0, fefo_status:"unknown", last_updated_at:daysAgo(2), batches:[] },
    { site_id:"site-001", zone_id:"zone-B", section_id:6, sku_id:"sku-007",
      total_qty:18, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-1007a", expiry_date:expiry(7), qty:18, registered_at:daysAgo(12), source:"manual" }] },
    { site_id:"site-001", zone_id:"zone-B", section_id:6, sku_id:"sku-008",
      total_qty:22, fefo_status:"compliant", last_updated_at:daysAgo(1),
      batches:[{ batch_id:"batch-1008a", expiry_date:expiry(8), qty:22, registered_at:daysAgo(6), source:"manual" }] },
    // site-002 365약국 정자점
    { site_id:"site-002", zone_id:"zone-C", section_id:7, sku_id:"sku-009",
      total_qty:12, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-2009a", expiry_date:expiry(4), qty:12, registered_at:daysAgo(10), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-C", section_id:7, sku_id:"sku-010",
      total_qty:18, fefo_status:"compliant", last_updated_at:daysAgo(1),
      batches:[{ batch_id:"batch-2010a", expiry_date:expiry(6), qty:18, registered_at:daysAgo(8), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-C", section_id:8, sku_id:"sku-011",
      total_qty:25, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-2011a", expiry_date:expiry(9), qty:25, registered_at:daysAgo(15), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-C", section_id:9, sku_id:"sku-012",
      total_qty:8, fefo_status:"compliant", last_updated_at:daysAgo(3),
      batches:[{ batch_id:"batch-2012a", expiry_date:expiryDays(20), qty:8, registered_at:daysAgo(60), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-C", section_id:9, sku_id:"sku-013",
      total_qty:5, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-2013a", expiry_date:expiryDays(-5), qty:5, registered_at:daysAgo(90), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-D", section_id:10, sku_id:"sku-014",
      total_qty:38, fefo_status:"compliant", last_updated_at:daysAgo(1),
      batches:[
          { batch_id:"batch-2014a", expiry_date:expiry(10), qty:20, registered_at:daysAgo(5), source:"manual" },
          { batch_id:"batch-2014b", expiry_date:expiry(14), qty:18, registered_at:daysAgo(2), source:"manual" },
      ] },
    { site_id:"site-002", zone_id:"zone-D", section_id:10, sku_id:"sku-015",
      total_qty:28, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-2015a", expiry_date:expiry(12), qty:28, registered_at:daysAgo(7), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-D", section_id:10, sku_id:"sku-016",
      total_qty:25, fefo_status:"compliant", last_updated_at:daysAgo(3),
      batches:[{ batch_id:"batch-2016a", expiry_date:expiry(11), qty:25, registered_at:daysAgo(9), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-D", section_id:11, sku_id:"sku-017",
      total_qty:10, fefo_status:"compliant", last_updated_at:daysAgo(2),
      batches:[{ batch_id:"batch-2017a", expiry_date:expiry(8), qty:10, registered_at:daysAgo(11), source:"manual" }] },
    { site_id:"site-002", zone_id:"zone-D", section_id:11, sku_id:"sku-018",
      total_qty:12, fefo_status:"compliant", last_updated_at:daysAgo(1),
      batches:[{ batch_id:"batch-2018a", expiry_date:expiry(9), qty:12, registered_at:daysAgo(6), source:"manual" }] },
]);
print(`batches: ${db.batches.countDocuments()}`);

// ============================================================
// 2. inventory_events — picking / replenishment 시뮬레이션
//    최근 1h(8) · 24h(20) · 7d(50) 분포로 ~78건
// ============================================================
print("=== inventory_events seed ===");
db.inventory_events.drop();
const events = [];
let evtNo = 1;
const makeEvent = (siteId, zoneId, sectionId, skuId, eventType, before, after, createdAt, fefoCompliant = true) => ({
    event_id: `evt-${String(evtNo++).padStart(4, '0')}`,
    site_id: siteId, zone_id: zoneId, section_id: sectionId, sku_id: skuId,
    event_type: eventType,
    before_qty: before, after_qty: after, delta_qty: after - before,
    fefo_compliant: fefoCompliant,
    detected_by: "system",
    created_at: createdAt,
    batches_affected: [
        { batch_id: `batch-${siteId === "site-001" ? "1" : "2"}${skuId.split("-")[1]}a`,
          expiry_date: expiry(3), qty_before: before, qty_after: after, qty_delta: after - before },
    ],
});

// (1) 시연 직전 1시간 — "실시간 운영" 분위기 (8건)
events.push(makeEvent("site-001","zone-A",1,"sku-001","picking",      17, 15, minutesAgo(5)));
events.push(makeEvent("site-001","zone-A",2,"sku-002","picking",      35, 33, minutesAgo(12)));
events.push(makeEvent("site-001","zone-B",4,"sku-005","picking",      32, 30, minutesAgo(18)));
events.push(makeEvent("site-002","zone-C",7,"sku-010","picking",      20, 18, minutesAgo(22)));
events.push(makeEvent("site-002","zone-D",10,"sku-014","replenishment", 30, 38, minutesAgo(28)));
events.push(makeEvent("site-002","zone-D",10,"sku-015","picking",      30, 28, minutesAgo(35)));
events.push(makeEvent("site-001","zone-B",6,"sku-007","picking",      20, 18, minutesAgo(45)));
events.push(makeEvent("site-002","zone-D",11,"sku-018","replenishment", 10, 12, minutesAgo(55)));

// (2) 24시간 내 — 활발 운영 (20건)
const last24h = [
    ["site-001","zone-A",1,"sku-001","picking",      20, 17, 2,  true],
    ["site-001","zone-A",2,"sku-002","replenishment", 25, 38, 5,  true],
    ["site-001","zone-A",2,"sku-002","picking",      38, 35, 1,  true],
    ["site-001","zone-A",3,"sku-003","picking",      10, 7,  4,  true],
    ["site-001","zone-A",3,"sku-003","picking",      7,  4,  2,  true],
    ["site-001","zone-B",4,"sku-004","picking",      32, 28, 6,  false],
    ["site-001","zone-B",4,"sku-005","replenishment", 22, 30, 8,  true],
    ["site-001","zone-B",5,"sku-006","picking",      5,  0,  10, true],
    ["site-001","zone-B",6,"sku-007","picking",      22, 18, 14, true],
    ["site-001","zone-B",6,"sku-008","picking",      26, 22, 16, true],
    ["site-002","zone-C",7,"sku-009","picking",      15, 12, 4,  true],
    ["site-002","zone-C",7,"sku-010","picking",      22, 18, 6,  true],
    ["site-002","zone-C",8,"sku-011","replenishment", 18, 25, 8,  true],
    ["site-002","zone-C",9,"sku-012","picking",      10, 8,  10, true],
    ["site-002","zone-C",9,"sku-013","picking",      8,  5,  12, true],
    ["site-002","zone-D",10,"sku-014","picking",     38, 35, 14, true],
    ["site-002","zone-D",10,"sku-015","picking",     32, 28, 16, true],
    ["site-002","zone-D",10,"sku-016","picking",     28, 25, 18, true],
    ["site-002","zone-D",11,"sku-017","picking",     14, 10, 20, true],
    ["site-002","zone-D",11,"sku-018","replenishment", 8,  12, 22, true],
];
for (const e of last24h) events.push(makeEvent(e[0], e[1], e[2], e[3], e[4], e[5], e[6], hoursAgo(e[7]), e[8]));

// (3) 2~7일 전 — 히스토리/그래프용 (50건, 자동 생성)
for (let i = 0; i < 50; i++) {
    const siteId = pick(["site-001","site-002","site-001","site-002"]);
    const meta = SITE_META[siteId];
    const zoneId = pick(meta.zones);
    const sectionId = pick(meta.sections[zoneId]);
    const skuCandidates = SECTION_TO_SKUS[sectionId] || meta.skus;
    if (skuCandidates.length === 0) continue;
    const skuId = pick(skuCandidates);
    const eventType = Math.random() < 0.75 ? "picking" : "replenishment";
    const before = rand(10, 35);
    const delta  = eventType === "picking" ? -rand(1, 5) : rand(3, 10);
    const after  = Math.max(0, before + delta);
    const daysOff = rand(2, 7);
    const fefoCompliant = Math.random() > 0.05;  // 5% FEFO 위반
    events.push(makeEvent(siteId, zoneId, sectionId, skuId, eventType, before, after, daysAgo(daysOff), fefoCompliant));
}

// (4) snapshots 시연 — image_assets 매핑 5건 (기존 reference_id와 정합)
//     events 인덱스: 0..7=1h, 8..27=24h(last24h 0..19), 28..=random.
const SCAN_ID_AMOX  = 1716200000001;  // sku-001 picking
const SCAN_ID_METF  = 1716300000001;  // sku-002 picking
const SCAN_ID_ASPI  = 1716400000001;  // sku-004 FEFO violation
const SCAN_ID_BETA  = 1716500000002;  // sku-012 picking
const SCAN_ID_VITC  = 1716600000001;  // sku-014 replenishment
events[0].scan_id  = SCAN_ID_AMOX;   // 1h, sku-001 picking
events[1].scan_id  = SCAN_ID_METF;   // 1h, sku-002 picking
events[4].scan_id  = SCAN_ID_VITC;   // 1h, sku-014 replenishment
events[13].scan_id = SCAN_ID_ASPI;   // 24h, last24h[5] = sku-004 FEFO 위반
events[21].scan_id = SCAN_ID_BETA;   // 24h, last24h[13] = sku-012 picking

db.inventory_events.insertMany(events);
print(`inventory_events: ${db.inventory_events.countDocuments()}`);

// ============================================================
// 3. scan_sessions — 30건 (FINISHED 26 · ABORTED 2 · SCANNING 1 · ACCEPTED 1)
// ============================================================
print("=== scan_sessions seed ===");
db.scan_sessions.drop();
const sessions = [];
const SCAN_IDS_WITH_IMAGES = [SCAN_ID_AMOX, SCAN_ID_METF, SCAN_ID_ASPI, SCAN_ID_BETA, SCAN_ID_VITC];

// 매핑된 5건 (image_assets와 정합)
const baseSessions = [
    { scan_id: SCAN_ID_AMOX, site:"site-001", zone:"zone-A", section:1,  status:"FINISHED", trigger:"access", started:daysAgo(3), finished:daysAgo(3), totalQ:17, identQ:17, unkQ:0 },
    { scan_id: SCAN_ID_METF, site:"site-001", zone:"zone-A", section:2,  status:"FINISHED", trigger:"manual", started:daysAgo(1), finished:daysAgo(1), totalQ:35, identQ:34, unkQ:1 },
    { scan_id: SCAN_ID_ASPI, site:"site-001", zone:"zone-B", section:4,  status:"FINISHED", trigger:"access", started:daysAgo(1), finished:daysAgo(1), totalQ:58, identQ:56, unkQ:2 },
    { scan_id: SCAN_ID_BETA, site:"site-002", zone:"zone-C", section:9,  status:"FINISHED", trigger:"access", started:daysAgo(1), finished:daysAgo(1), totalQ:13, identQ:12, unkQ:1 },
    { scan_id: SCAN_ID_VITC, site:"site-002", zone:"zone-D", section:10, status:"FINISHED", trigger:"manual", started:daysAgo(1), finished:daysAgo(1), totalQ:91, identQ:89, unkQ:2 },
];
for (const s of baseSessions) {
    sessions.push({
        scan_id:s.scan_id, site_id:s.site, zone_id:s.zone, section_id:s.section,
        plotter_id: SITE_META[s.site].plotter,
        status:s.status, trigger_source:s.trigger,
        started_at:s.started, finished_at:s.finished,
        section_total_quantity:s.totalQ, identified_quantity:s.identQ, unknown_quantity:s.unkQ,
    });
}

// 추가 자동 생성 (24건) — image 없음
let scanIdSeq = 1716010000001;
const buildSession = (started, finished, status) => {
    const siteId = pick(["site-001","site-002"]);
    const meta = SITE_META[siteId];
    const zoneId = pick(meta.zones);
    const sectionId = pick(meta.sections[zoneId]);
    const totalQ = rand(8, 40);
    const unkQ = Math.random() < 0.25 ? rand(0, 2) : 0;
    const identQ = Math.max(0, totalQ - unkQ);
    return {
        scan_id: scanIdSeq++, site_id: siteId, zone_id: zoneId, section_id: sectionId,
        plotter_id: meta.plotter,
        status, trigger_source: pick(["access","manual","access","access"]),
        started_at: started, finished_at: status === "FINISHED" || status === "ABORTED" ? finished : null,
        section_total_quantity: totalQ, identified_quantity: identQ, unknown_quantity: unkQ,
    };
};
// 최근 1시간 — SCANNING 1건 + ACCEPTED 1건
sessions.push(buildSession(minutesAgo(8), null, "SCANNING"));
sessions.push(buildSession(minutesAgo(2), null, "ACCEPTED"));
// 24시간 내 FINISHED 8건
for (let i = 0; i < 8; i++) {
    const t = hoursAgo(rand(1, 23));
    sessions.push(buildSession(t, new Date(t.getTime() + rand(15, 60) * 1000), "FINISHED"));
}
// 2~7일 ABORTED 2건
for (let i = 0; i < 2; i++) {
    const t = daysAgo(rand(2, 5));
    sessions.push(buildSession(t, new Date(t.getTime() + rand(5, 30) * 1000), "ABORTED"));
}
// 2~7일 FINISHED 12건
for (let i = 0; i < 12; i++) {
    const t = daysAgo(rand(2, 6));
    sessions.push(buildSession(t, new Date(t.getTime() + rand(15, 90) * 1000), "FINISHED"));
}
db.scan_sessions.insertMany(sessions);
print(`scan_sessions: ${db.scan_sessions.countDocuments()}`);

// ============================================================
// 4. scan_items — scan_sessions의 FINISHED 세션마다 detected items (~120건)
// ============================================================
print("=== scan_items seed ===");
db.scan_items.drop();
const scanItems = [];
for (const s of sessions) {
    if (s.status !== "FINISHED") continue;
    const skuCandidates = SECTION_TO_SKUS[s.section_id] || SITE_META[s.site_id].skus;
    if (skuCandidates.length === 0) continue;
    const itemCount = rand(3, 6);
    for (let i = 1; i <= itemCount; i++) {
        const skuId = pick(skuCandidates);
        const readSuccess = Math.random() > 0.10;  // 90% 성공
        const skuIdentified = readSuccess && Math.random() > 0.05;  // 90% × 95% ≈ 85.5% identified
        scanItems.push({
            scan_id: s.scan_id,
            section_id: s.section_id,
            item_id: i,
            sku_id: skuIdentified ? skuId : null,
            barcode: readSuccess ? `88099${String(rand(10000, 99999))}${String(rand(100, 999))}` : null,
            ocr_text: readSuccess ? SKU_DISPLAY[skuId] : null,
            expiry_date: readSuccess ? expiry(rand(1, 12)) : null,
            read_success: readSuccess,
            read_method: readSuccess ? pick(["barcode","ocr","barcode"]) : null,
            sku_identified: skuIdentified,
            created_at: s.finished_at || s.started_at,
            updated_at: s.finished_at || s.started_at,
        });
    }
}
db.scan_items.insertMany(scanItems);
print(`scan_items: ${db.scan_items.countDocuments()}`);

// ============================================================
// 5. zone_access_events — PLOTTER_ENTER/EXIT 누적 (~40건)
//    analytics_repo.aggregate_zone_access_*용 — access_confirmed + dwell_time_sec
// ============================================================
print("=== zone_access_events seed ===");
db.zone_access_events.drop();
const accessEvents = [];
for (const siteId of ["site-001","site-002"]) {
    const meta = SITE_META[siteId];
    for (const zoneId of meta.zones) {
        for (let d = 0; d < 7; d++) {
            const count = rand(1, 4);
            for (let i = 0; i < count; i++) {
                const t = daysAgo(d);
                t.setHours(rand(9, 18), rand(0, 59), 0, 0);
                accessEvents.push({
                    site_id: siteId,
                    zone_id: zoneId,
                    camera_id: meta.camera,
                    event_type: "PLOTTER_ENTER",
                    person_count: rand(1, 3),
                    access_confirmed: Math.random() > 0.15,
                    dwell_time_sec: rand(30, 600),
                    created_at: t,
                });
            }
        }
    }
}
db.zone_access_events.insertMany(accessEvents);
print(`zone_access_events: ${db.zone_access_events.countDocuments()}`);

// ============================================================
// 6. alerts — 진행 중·읽음·완료 다양화 (16 docs, 양쪽 site 균등)
// ============================================================
print("=== alerts seed ===");
db.alerts.drop();
db.alerts.insertMany([
    // site-001 진행 중
    { alert_id:"alert-0001", site_id:"site-001", alert_type:"stock_critical", severity:"critical",
      title:"재고 임박", message:"리시노프릴 10mg 재고 critical (qty=4, std=25)",
      target:{ sku_id:"sku-003", section_id:3, zone_id:"zone-A", display_name:"리시노프릴 10mg" },
      status:"pending", created_at:daysAgo(2) },
    { alert_id:"alert-0002", site_id:"site-001", alert_type:"out_of_stock", severity:"critical",
      title:"재고 소진", message:"이부프로펜 200mg 재고 0",
      target:{ sku_id:"sku-006", section_id:5, zone_id:"zone-B", display_name:"이부프로펜 200mg" },
      status:"in_process", read_at:daysAgo(2), created_at:daysAgo(3) },
    { alert_id:"alert-0003", site_id:"site-001", alert_type:"stock_overstock", severity:"warning",
      title:"재고 과다", message:"메트포르민 500mg overstock (qty=33, std=30)",
      target:{ sku_id:"sku-002", section_id:2, zone_id:"zone-A", display_name:"메트포르민 500mg" },
      status:"pending", created_at:daysAgo(1) },
    { alert_id:"alert-0004", site_id:"site-001", alert_type:"fefo_violation", severity:"warning",
      title:"FEFO 위반", message:"아스피린 500mg 피킹 시 FEFO 미준수",
      target:{ sku_id:"sku-004", section_id:4, zone_id:"zone-B", display_name:"아스피린 500mg" },
      status:"pending", created_at:hoursAgo(8) },
    { alert_id:"alert-0005", site_id:"site-001", alert_type:"stock_warning", severity:"info",
      title:"재고 주의", message:"아목시실린 250mg 재고 watch (qty=15, std=20)",
      target:{ sku_id:"sku-001", section_id:1, zone_id:"zone-A", display_name:"아목시실린 250mg" },
      status:"completed", read_at:daysAgo(3), completed_at:daysAgo(2), created_at:daysAgo(4) },
    { alert_id:"alert-0006", site_id:"site-001", alert_type:"expiry_warning", severity:"warning",
      title:"유통기한 임박", message:"메트포르민 500mg batch-1002a — 30일 후 만료",
      target:{ sku_id:"sku-002", section_id:2, zone_id:"zone-A", display_name:"메트포르민 500mg", batch_id:"batch-1002a" },
      status:"pending", created_at:hoursAgo(20) },
    { alert_id:"alert-0007", site_id:"site-001", alert_type:"scan_anomaly", severity:"info",
      title:"스캔 이상", message:"section-4 unknown_quantity=2",
      target:{ section_id:4, zone_id:"zone-B", scan_id:SCAN_ID_ASPI },
      status:"in_process", read_at:hoursAgo(5), created_at:daysAgo(1) },
    { alert_id:"alert-0008", site_id:"site-001", alert_type:"system_health", severity:"info",
      title:"운영 정상", message:"한사랑종합병원 zone-A 정상 운영 중",
      target:{ zone_id:"zone-A" },
      status:"completed", read_at:daysAgo(2), completed_at:daysAgo(2), created_at:daysAgo(3) },

    // site-002 진행 중
    { alert_id:"alert-0009", site_id:"site-002", alert_type:"expiry_warning", severity:"warning",
      title:"유통기한 임박", message:"베타딘 소독액 — 20일 후 만료",
      target:{ sku_id:"sku-012", section_id:9, zone_id:"zone-C", display_name:"베타딘 소독액", batch_id:"batch-2012a" },
      status:"pending", created_at:daysAgo(3) },
    { alert_id:"alert-0010", site_id:"site-002", alert_type:"expiry_critical", severity:"critical",
      title:"유통기한 만료", message:"후시딘 연고 — 5일 전 만료됨",
      target:{ sku_id:"sku-013", section_id:9, zone_id:"zone-C", display_name:"후시딘 연고", batch_id:"batch-2013a" },
      status:"pending", created_at:daysAgo(5) },
    { alert_id:"alert-0011", site_id:"site-002", alert_type:"stock_critical", severity:"critical",
      title:"재고 임박", message:"센트룸 멀티비타민 재고 부족 (qty=10, std=20)",
      target:{ sku_id:"sku-017", section_id:11, zone_id:"zone-D", display_name:"센트룸 멀티비타민" },
      status:"in_process", read_at:hoursAgo(10), created_at:daysAgo(2) },
    { alert_id:"alert-0012", site_id:"site-002", alert_type:"stock_warning", severity:"info",
      title:"재고 주의", message:"칼슘+D 재고 watch (qty=12, std=18)",
      target:{ sku_id:"sku-018", section_id:11, zone_id:"zone-D", display_name:"칼슘+D" },
      status:"pending", created_at:hoursAgo(15) },
    { alert_id:"alert-0013", site_id:"site-002", alert_type:"fefo_violation", severity:"warning",
      title:"FEFO 위반", message:"비타민C 1000 신규 batch가 기존보다 먼저 출고됨",
      target:{ sku_id:"sku-014", section_id:10, zone_id:"zone-D", display_name:"비타민C 1000" },
      status:"completed", read_at:daysAgo(2), completed_at:daysAgo(1), created_at:daysAgo(3) },
    { alert_id:"alert-0014", site_id:"site-002", alert_type:"system_health", severity:"info",
      title:"카메라 점검", message:"camera-002 detection_accuracy 일시 저하",
      target:{ camera_id:"camera-002" },
      status:"completed", read_at:daysAgo(1), completed_at:daysAgo(1), created_at:daysAgo(2) },
    { alert_id:"alert-0015", site_id:"site-002", alert_type:"scan_anomaly", severity:"info",
      title:"스캔 이상", message:"section-10 unknown_quantity=2",
      target:{ section_id:10, zone_id:"zone-D", scan_id:SCAN_ID_VITC },
      status:"pending", created_at:hoursAgo(18) },
    { alert_id:"alert-0016", site_id:"site-002", alert_type:"expiry_warning", severity:"warning",
      title:"유통기한 임박", message:"타이레놀 500mg batch-2009a — 120일 후 만료",
      target:{ sku_id:"sku-009", section_id:7, zone_id:"zone-C", display_name:"타이레놀 500mg", batch_id:"batch-2009a" },
      status:"in_process", read_at:hoursAgo(6), created_at:daysAgo(1) },
]);
print(`alerts: ${db.alerts.countDocuments()}`);

// ============================================================
// 7. motion_logs — AI 모니터링 (20 docs)
// ============================================================
print("=== motion_logs seed ===");
db.motion_logs.drop();
const motionLogs = [];
let motionNo = 1;
const motionTypes = ["false_positive","low_confidence","false_negative"];
const patterns = ["shadow","partial_occlusion","lighting_change","fast_motion","reflection","glare","blur"];
for (let d = 0; d < 7; d++) {
    const count = rand(2, 4);
    for (let i = 0; i < count; i++) {
        const siteId = pick(["site-001","site-002"]);
        const meta = SITE_META[siteId];
        motionLogs.push({
            log_id: `motion-${String(motionNo++).padStart(4,'0')}`,
            site_id: siteId,
            zone_id: pick(meta.zones),
            camera_id: meta.camera,
            log_type: pick(motionTypes),
            detection_confidence: parseFloat((0.4 + Math.random() * 0.45).toFixed(2)),
            motion_pattern: pick(patterns),
            created_at: d === 0 ? hoursAgo(rand(1, 12)) : daysAgo(d),
        });
    }
}
db.motion_logs.insertMany(motionLogs);
print(`motion_logs: ${db.motion_logs.countDocuments()}`);

// ============================================================
// 8. detection_metrics — AI 메트릭 시계열 (14일 × 2 site × 3 metric = 84 docs)
// ============================================================
print("=== detection_metrics seed ===");
db.detection_metrics.drop();
const metrics = [];
const metricTypes = [
    { type:"fps",                base:28,   threshold:25,   jitter:4 },
    { type:"barcode_accuracy",   base:0.94, threshold:0.80, jitter:0.06 },
    { type:"detection_accuracy", base:0.96, threshold:0.85, jitter:0.05 },
];
for (const site of ["site-001","site-002"]) {
    for (let d = 0; d < 14; d++) {
        for (const m of metricTypes) {
            const jitter = (Math.random() - 0.5) * m.jitter;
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
// 9. scan_logs — 스캔 실패 케이스 (12 docs)
// ============================================================
print("=== scan_logs seed ===");
db.scan_logs.drop();
const failureReasons = [
    { reason:"ocr_low_confidence",  conf:0.52, ocr:"AMOXIC1LL1N" },
    { reason:"barcode_unreadable",  conf:0.00, ocr:null },
    { reason:"sku_mapping_failed",  conf:0.88, ocr:"8809999999999" },
    { reason:"image_blurry",        conf:0.35, ocr:null },
    { reason:"read_failed",         conf:0.00, ocr:null },
    { reason:"auto_created_sku",    conf:0.71, ocr:"NEW_SKU_BARCODE" },
];
const scanLogs = [];
// 매핑 5개 scan_id에서 일부 + 나머지는 자동 생성 scan_id로
const scanIdsForLogs = SCAN_IDS_WITH_IMAGES.concat([1716010000001, 1716010000003, 1716010000005, 1716010000007, 1716010000009, 1716010000011, 1716010000013]);
for (let i = 0; i < 12; i++) {
    const fr = failureReasons[i % failureReasons.length];
    const siteId = pick(["site-001","site-002"]);
    const meta = SITE_META[siteId];
    const zoneId = pick(meta.zones);
    const sectionId = pick(meta.sections[zoneId]);
    scanLogs.push({
        scan_id: scanIdsForLogs[i % scanIdsForLogs.length],
        site_id: siteId, zone_id: zoneId, section_id: sectionId,
        failure_reason: fr.reason,
        confidence: fr.conf,
        retry_count: rand(0, 3),
        raw_ocr_text: fr.ocr,
        created_at: hoursAgo(rand(1, 144)),
    });
}
db.scan_logs.insertMany(scanLogs);
print(`scan_logs: ${db.scan_logs.countDocuments()}`);

// ============================================================
// 10. calibrations — site별 카메라 calibration (2 docs)
// ============================================================
print("=== calibrations seed ===");
db.calibrations.drop();
db.calibrations.insertMany([
    {
        site_id:"site-001", camera_id:"camera-001",
        camera_resolution:{ width:1920, height:1080 },
        plotters:[{ plotter_id:"plotter-001", region:{ x:100, y:100, w:800, h:600 } }],
        sections:[
            { section_code:"S-1", region:{ x:100, y:100, w:200, h:200 } },
            { section_code:"S-2", region:{ x:300, y:100, w:200, h:200 } },
            { section_code:"S-3", region:{ x:500, y:100, w:200, h:200 } },
            { section_code:"S-4", region:{ x:100, y:300, w:200, h:200 } },
            { section_code:"S-5", region:{ x:300, y:300, w:200, h:200 } },
            { section_code:"S-6", region:{ x:500, y:300, w:200, h:200 } },
        ],
        updated_at: daysAgo(5),
    },
    {
        site_id:"site-002", camera_id:"camera-002",
        camera_resolution:{ width:1920, height:1080 },
        plotters:[{ plotter_id:"plotter-002", region:{ x:100, y:100, w:800, h:600 } }],
        sections:[
            { section_code:"S-7",  region:{ x:100, y:100, w:200, h:200 } },
            { section_code:"S-8",  region:{ x:300, y:100, w:200, h:200 } },
            { section_code:"S-9",  region:{ x:500, y:100, w:200, h:200 } },
            { section_code:"S-10", region:{ x:100, y:300, w:200, h:200 } },
            { section_code:"S-11", region:{ x:300, y:300, w:200, h:200 } },
            { section_code:"S-12", region:{ x:500, y:300, w:200, h:200 } },
        ],
        updated_at: daysAgo(5),
    },
]);
print(`calibrations: ${db.calibrations.countDocuments()}`);

print("\n=== init-data 완료 (전수 보강) ===");
print("컬렉션별 doc 수:");
for (const c of ["batches","inventory_events","scan_sessions","scan_items","zone_access_events","alerts","motion_logs","detection_metrics","scan_logs","calibrations"]) {
    print(`  ${c.padEnd(22)}: ${db[c].countDocuments()}`);
}
