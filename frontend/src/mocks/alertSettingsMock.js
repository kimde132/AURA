/**
 * Alert Settings mock — 06 Alert Settings (MVP 임시본)
 * ─────────────────────────────────────────────────────────────
 * ⚠️ 본 page는 docs/api_connection_plan §7 기준 "layout 재설계 필요" 상태입니다.
 *    여기 schema는 layout outline §11에서 확정된 두 영역 (Stock Thresholds /
 *    Alert Rules)을 따르며, backend `/alerts/settings/*` 엔드포인트는 Phase 5
 *    진입 시점에 alerts §3.5로 정식 합의될 예정입니다.
 *
 * Schema (frontend 잠정):
 *  - stock_thresholds: SKU별 standard_qty 편집 — 즉 inventory schema의 일부.
 *    실제 backend는 `PUT /inventory/stock/{sku_id}` 또는 별도 `/alerts/settings/stock`로
 *    교체될 가능성이 있음. UI 검증 목적 mock이므로 단일 endpoint로 합성.
 *  - alert_rules: 4종 (validity_risk / device_issue / abnormal_access / fefo_violation).
 *    backend 현재는 alert_type / threshold_value / threshold_unit / is_active 일반 모델.
 *
 * 정책:
 *  - title/문구는 영문 hardcoded (Dashboard / SKU List와 동일).
 *  - mock 단계: 변경은 모듈 local state에 in-place 반영 (페이지 reload 시 초기값 복원).
 */

const envelope = (data) => ({ success: true, data, message: null });

// ─── 초기 mock state (in-memory) ─────────────────────────
let stockThresholds = [
  {
    sku_id: 'sku-004', display_name: 'Amoxicillin 250mg', category: '항생제',
    current_qty: 0,  standard_qty: 30, safety_stock: 6,
    alert_when: 'critical_or_below',
  },
  {
    sku_id: 'sku-002', display_name: 'Tylenol 500mg', category: '해열진통제',
    current_qty: 2,  standard_qty: 20, safety_stock: 5,
    alert_when: 'critical_or_below',
  },
  {
    sku_id: 'sku-012', display_name: 'Simvastatin 40mg', category: '고지혈증',
    current_qty: 4,  standard_qty: 25, safety_stock: 6,
    alert_when: 'critical_or_below',
  },
  {
    sku_id: 'sku-007', display_name: 'Omeprazole 20mg', category: '위장약',
    current_qty: 15, standard_qty: 50, safety_stock: 10,
    alert_when: 'warning_or_below',
  },
  {
    sku_id: 'sku-001', display_name: 'Aspirin 500mg', category: '해열진통제',
    current_qty: 38, standard_qty: 40, safety_stock: 8,
    alert_when: 'warning_or_below',
  },
  {
    sku_id: 'sku-011', display_name: 'Lisinopril 10mg', category: '고혈압',
    current_qty: 8,  standard_qty: 20, safety_stock: 4,
    alert_when: 'critical_or_below',
  },
];

let alertRules = {
  validity_risk: {
    is_active: true,
    warning_days:  30,
    critical_days: 7,
  },
  device_issue: {
    is_active: false,
    heartbeat_timeout_sec: 60,
    stream_timeout_sec:    120,
    collection_delay_min:  10,
  },
  abnormal_access: {
    is_active: false,
    detection_rule:  'access_outside_hours',
    action_required: 'log',
  },
  fefo_violation: {
    is_active: true,
  },
};

let updatedBy = { user_id: 'user-001', username: 'admin', display_name: 'Admin' };
let updatedAt = '2026-05-12T09:00:00Z';

// ─── GET /alerts/settings ────────────────────────────────
export function mockAlertSettings() {
  return envelope({
    scope_summary: {
      site_id:      'site-1',
      site_name:    'Default Site',
      sku_count:    stockThresholds.length,
      rules_active: Object.values(alertRules).filter((r) => r.is_active).length,
    },
    stock_thresholds: stockThresholds.map((t) => ({ ...t })),
    alert_rules:      JSON.parse(JSON.stringify(alertRules)),
    updated_by:       { ...updatedBy },
    updated_at:       updatedAt,
  });
}

// ─── PATCH /alerts/settings/thresholds/{sku_id} ─────────
//   payload: { standard_qty?, safety_stock?, alert_when? }
export function mockUpdateStockThreshold(skuId, payload = {}) {
  const idx = stockThresholds.findIndex((t) => t.sku_id === skuId);
  if (idx < 0) {
    return { success: false, data: null, message: `SKU not found: ${skuId}` };
  }
  stockThresholds[idx] = { ...stockThresholds[idx], ...payload };
  updatedAt = new Date().toISOString();
  return envelope({ ...stockThresholds[idx] });
}

// ─── PATCH /alerts/settings/rules/{rule_id} ─────────────
//   payload: { is_active?, ...rule-specific params }
export function mockUpdateAlertRule(ruleId, payload = {}) {
  if (!alertRules[ruleId]) {
    return { success: false, data: null, message: `Rule not found: ${ruleId}` };
  }
  alertRules[ruleId] = { ...alertRules[ruleId], ...payload };
  updatedAt = new Date().toISOString();
  return envelope({ rule_id: ruleId, ...alertRules[ruleId] });
}
