/**
 * alertsApi — Alerts 도메인 API 어댑터
 * ─────────────────────────────────────────────────────────────
 * Backend `/alerts/*` endpoint 호출 + mock 모드 분기.
 *
 * 자세한 패턴:
 *  - architecture/api_connection_plan.md §3.1 N1 (snake→camel)
 *  - architecture/api_connection_plan.md §3.8 M1 (Date.now receivedAt)
 *  - ADR-019 Alerts status 정책 (status 4단계, severity 단일, target denormalize)
 *  - backend_alerts_request.md §3.1 (sku_id / section_id / zone_id query 확정)
 *
 * 모드 분기:
 *  - VITE_USE_MOCK !== 'false' → mock (dev 기본값)
 *  - VITE_USE_MOCK === 'false' → 실 API (`http.get`)
 *
 * 모든 응답은 `{ data(camel), message, receivedAt }` 모양으로 통일.
 */

import { http } from '../core/http.js';
import { toCamel } from '../core/normalize.js';
import { mockAlerts, mockAlertStatusUpdate } from '../mocks/alertsMock.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false';

// ─── mock helper ─────────────────────────────────────────
function fromMock(envelope) {
  return Promise.resolve({
    data:       toCamel(envelope.data),
    message:    envelope.message,
    receivedAt: Date.now(),
  });
}

// ─── GET /alerts (목록) ──────────────────────────────────
//   query: sku_id, section_id, zone_id, status, alert_type, severity, sort_by, order, page, limit
//   응답: { pendingCount, inProcessCount, criticalCount, items, totalCount }
export function fetchAlerts(params) {
  if (USE_MOCK) {
    return fromMock(mockAlerts(params));
  }
  return http.get('/alerts', params);
}

// ─── PATCH /alerts/{alert_id} (status 변경) ──────────────
//   body: { status: 'pending' | 'in_process' | 'completed' | 'cancelled' }
export function updateAlertStatus(alertId, status) {
  if (USE_MOCK) {
    return fromMock(mockAlertStatusUpdate(alertId, status));
  }
  return http.patch(`/alerts/${encodeURIComponent(alertId)}`, { status });
}
