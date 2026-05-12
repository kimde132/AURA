/**
 * Inventory mock 응답 — 02 SKU 페이지군 (List / Detail / Refill)
 * ─────────────────────────────────────────────────────────────
 * Backend snake_case 그대로 mirror. Frontend api 어댑터(N1 패턴)에서 camelCase 변환.
 *
 * 작성 기준 (단일 진실):
 *  - architecture/api_feedback/backend_inventory_request.md (백엔드 합의 후 갱신 예정 schema)
 *  - page_data_requirements.md §5 (필요 데이터 카탈로그)
 *  - page_layout_outline.md §7 (UI 블록)
 *  - metric_definitions.md §5 (6단계 stockStatus)
 *
 * 정책:
 *  - role/scope는 무시 (단일 응답).
 *  - mock schema는 backend_inventory_request 합의 후의 **목표 schema**를 따름:
 *    · `display_name` (`sku_name` 아님)
 *    · `standard_qty` (`capacity` alias 아님)
 *    · `stock_status` enum 6단계 (frontend mock에서 derive)
 *    · `capacity_rate` (frontend mock에서 derive)
 *    · `section_id`, `section_name`, `zone_id`, `zone_name` denormalize
 *    · `target_shortage_qty` (= standard_qty - current_qty) — 본 단계 화면 미표시지만 schema엔 포함
 *  - backend가 합의 후 차이 발견 시 5-10줄 패치로 흡수 (Phase 3 schema mismatch 패턴)
 *  - mock 단계는 단일 응답 (period 없음, 실시간 갱신 없음).
 *
 * 대상 endpoint:
 *  · GET /inventory/stock           — 목록 (filter / sort / pagination)
 *  · GET /inventory/stock/{sku_id}  — 단건 (신설 요청 §3.3, mock에서 simulate)
 */

// ─── envelope 헬퍼 ───────────────────────────────────────
const envelope = (data) => ({ success: true, data, message: null });

// ─── 6단계 stockStatus derive (metric_definitions §5) ────
function deriveStockStatus(currentQty, standardQty) {
  if (currentQty === 0) return 'out_of_stock';
  if (standardQty <= 0) return 'normal';
  const rate = currentQty / standardQty;
  if (rate < 0.20) return 'critical';
  if (rate < 0.70) return 'warning';
  if (rate < 0.95) return 'watch';
  if (rate <= 1.05) return 'normal';
  return 'overstock';
}

// ─── SKU 마스터 데이터 (의약품 도메인, Dashboard mock과 일관성) ──
//   12 SKU + 6단계 stockStatus 모두 노출되도록 시나리오 설계
const SKU_MASTER = [
  // out_of_stock 1건
  {
    sku_id: 'sku-004', display_name: 'Amoxicillin 250mg',
    category: '항생제', supplier: 'KPharm', uom: '캡슐',
    current_qty: 0, standard_qty: 30, safety_stock: 6,
    monthly_consumption: 18, fefo_status: 'compliant',
    section_id: 'sec-A2', section_name: 'Section A2', zone_id: 'zone-A', zone_name: 'Zone A',
    last_updated_at: '2026-05-09T13:42:00Z',
  },
  // critical 2건 (rate < 0.20)
  {
    sku_id: 'sku-002', display_name: 'Tylenol 500mg',
    category: '해열진통제', supplier: 'JN-Med', uom: '정',
    current_qty: 2, standard_qty: 20, safety_stock: 5,
    monthly_consumption: 12, fefo_status: 'compliant',
    section_id: 'sec-A1', section_name: 'Section A1', zone_id: 'zone-A', zone_name: 'Zone A',
    last_updated_at: '2026-05-09T13:50:00Z',
  },
  {
    sku_id: 'sku-012', display_name: 'Simvastatin 40mg',
    category: '고지혈증', supplier: 'KPharm', uom: '정',
    current_qty: 4, standard_qty: 25, safety_stock: 6,
    monthly_consumption: 15, fefo_status: 'compliant',
    section_id: 'sec-B2', section_name: 'Section B2', zone_id: 'zone-B', zone_name: 'Zone B',
    last_updated_at: '2026-05-09T11:20:00Z',
  },
  // warning 4건 (0.20 ≤ rate < 0.70)
  {
    sku_id: 'sku-007', display_name: 'Omeprazole 20mg',
    category: '위장약', supplier: 'KPharm', uom: '캡슐',
    current_qty: 15, standard_qty: 50, safety_stock: 10,
    monthly_consumption: 22, fefo_status: 'compliant',
    section_id: 'sec-A2', section_name: 'Section A2', zone_id: 'zone-A', zone_name: 'Zone A',
    last_updated_at: '2026-05-09T12:35:00Z',
  },
  {
    sku_id: 'sku-011', display_name: 'Lisinopril 10mg',
    category: '고혈압', supplier: 'JN-Med', uom: '정',
    current_qty: 8, standard_qty: 20, safety_stock: 5,
    monthly_consumption: 10, fefo_status: 'compliant',
    section_id: 'sec-A3', section_name: 'Section A3', zone_id: 'zone-A', zone_name: 'Zone A',
    last_updated_at: '2026-05-09T10:15:00Z',
  },
  {
    sku_id: 'sku-003', display_name: 'Ibuprofen 200mg',
    category: '소염진통제', supplier: 'JN-Med', uom: '정',
    current_qty: 10, standard_qty: 20, safety_stock: 5,
    monthly_consumption: 14, fefo_status: 'compliant',
    section_id: 'sec-B1', section_name: 'Section B1', zone_id: 'zone-B', zone_name: 'Zone B',
    last_updated_at: '2026-05-09T09:50:00Z',
  },
  {
    sku_id: 'sku-001', display_name: 'Aspirin 500mg',
    category: '해열진통제', supplier: 'KPharm', uom: '정',
    current_qty: 13, standard_qty: 20, safety_stock: 5,
    monthly_consumption: 11, fefo_status: 'compliant',
    section_id: 'sec-A1', section_name: 'Section A1', zone_id: 'zone-A', zone_name: 'Zone A',
    last_updated_at: '2026-05-09T13:55:00Z',
  },
  // watch 2건 (0.70 ≤ rate < 0.95)
  {
    sku_id: 'sku-005', display_name: 'Vitamin C 1000mg',
    category: '비타민', supplier: 'KPharm', uom: '정',
    current_qty: 18, standard_qty: 25, safety_stock: 5,
    monthly_consumption: 8, fefo_status: 'compliant',
    section_id: 'sec-B1', section_name: 'Section B1', zone_id: 'zone-B', zone_name: 'Zone B',
    last_updated_at: '2026-05-09T11:00:00Z',
  },
  {
    sku_id: 'sku-009', display_name: 'Metformin 500mg',
    category: '당뇨', supplier: 'JN-Med', uom: '정',
    current_qty: 35, standard_qty: 40, safety_stock: 8,
    monthly_consumption: 20, fefo_status: 'compliant',
    section_id: 'sec-C1', section_name: 'Section C1', zone_id: 'zone-C', zone_name: 'Zone C',
    last_updated_at: '2026-05-09T08:30:00Z',
  },
  // normal 2건 (0.95 ≤ rate ≤ 1.05)
  {
    sku_id: 'sku-006', display_name: 'Cetirizine 10mg',
    category: '항히스타민', supplier: 'JN-Med', uom: '정',
    current_qty: 24, standard_qty: 25, safety_stock: 5,
    monthly_consumption: 13, fefo_status: 'compliant',
    section_id: 'sec-B2', section_name: 'Section B2', zone_id: 'zone-B', zone_name: 'Zone B',
    last_updated_at: '2026-05-09T12:10:00Z',
  },
  {
    sku_id: 'sku-010', display_name: 'Atorvastatin 20mg',
    category: '고지혈증', supplier: 'KPharm', uom: '정',
    current_qty: 22, standard_qty: 22, safety_stock: 4,
    monthly_consumption: 16, fefo_status: 'compliant',
    section_id: 'sec-A3', section_name: 'Section A3', zone_id: 'zone-A', zone_name: 'Zone A',
    last_updated_at: '2026-05-09T10:42:00Z',
  },
  // overstock 1건 (rate > 1.05)
  {
    sku_id: 'sku-008', display_name: 'Loratadine 10mg',
    category: '항히스타민', supplier: 'KPharm', uom: '정',
    current_qty: 30, standard_qty: 28, safety_stock: 5,
    monthly_consumption: 9, fefo_status: 'compliant',
    section_id: 'sec-C1', section_name: 'Section C1', zone_id: 'zone-C', zone_name: 'Zone C',
    last_updated_at: '2026-05-09T09:00:00Z',
  },
];

// ─── row enrich — derived 필드 추가 ─────────────────────
function enrichRow(raw) {
  const cap = raw.standard_qty > 0 ? raw.current_qty / raw.standard_qty : 0;
  return {
    ...raw,
    capacity_rate: Math.round(cap * 1000) / 1000,                        // 0~1+ (소수 3자리)
    stock_status: deriveStockStatus(raw.current_qty, raw.standard_qty),  // 6단계 enum
    target_shortage_qty: Math.max(0, raw.standard_qty - raw.current_qty), // 목표 부족량
  };
}

// ─── /inventory/stock ────────────────────────────────────
// 목록 + filter / sort / pagination 시뮬레이트
//   query: search, status, sort_by, order, zone_id, section_id, page, limit
export function mockInventoryStock(params = {}) {
  let items = SKU_MASTER.map(enrichRow);

  // search filter (sku_id 또는 display_name 부분 일치)
  if (params.search) {
    const q = String(params.search).toLowerCase();
    items = items.filter(
      (r) =>
        r.sku_id.toLowerCase().includes(q) ||
        r.display_name.toLowerCase().includes(q),
    );
  }

  // status filter (csv 또는 단일)
  if (params.status) {
    const statuses = String(params.status).split(',').map((s) => s.trim());
    items = items.filter((r) => statuses.includes(r.stock_status));
  }

  // zone / section filter
  if (params.zone_id)    items = items.filter((r) => r.zone_id === params.zone_id);
  if (params.section_id) items = items.filter((r) => r.section_id === params.section_id);

  // sort (default: capacity_rate asc — 위험도 높은 SKU 우선)
  const sortBy = params.sort_by || 'capacity_rate';
  const order  = params.order   || 'asc';
  items.sort((a, b) => {
    const av = a[sortBy];
    const bv = b[sortBy];
    if (av === bv) return 0;
    const cmp = av < bv ? -1 : 1;
    return order === 'desc' ? -cmp : cmp;
  });

  const total_count = items.length;

  // pagination (default page=1, limit=10)
  const page  = Number(params.page)  || 1;
  const limit = Number(params.limit) || 10;
  const start = (page - 1) * limit;
  const paged = items.slice(start, start + limit);

  return envelope({
    total_count,
    page,
    limit,
    items: paged,
  });
}

// ─── /inventory/stock/{sku_id} ──────────────────────────
// 단건 SKU 상세 (신설 요청 §3.3 — backend 합의 후 활성)
//   응답에 SKU 메타 추가 필드 (category / supplier / uom)
export function mockInventoryStockDetail(skuId) {
  const raw = SKU_MASTER.find((r) => r.sku_id === skuId);
  if (!raw) {
    return { success: false, data: null, message: `SKU not found: ${skuId}` };
  }
  return envelope({
    ...enrichRow(raw),
    location_label: `${raw.zone_name} / ${raw.section_name}`,
  });
}

// ─── POST /refill-requests ──────────────────────────────
// 02-3 Refill Request Modal submit — backend §3.4 후순위, mock으로 시작
//   payload: { items: [{ sku_id, requested_qty }, ...], reason?: string }
//   response: { refill_request_id, submitted_at, items_count, status: 'pending' }
export function mockCreateRefillRequest(payload) {
  const items = Array.isArray(payload?.items) ? payload.items : [];
  const id = 'refill-' + Math.random().toString(36).slice(2, 10);
  return envelope({
    refill_request_id: id,
    submitted_at: new Date().toISOString(),
    items_count: items.length,
    status: 'pending',
  });
}
