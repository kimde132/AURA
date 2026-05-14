/**
 * validityApi — 04 Validity Tracking API 어댑터
 * ─────────────────────────────────────────────────────────────
 * Backend `/expiry/batches` endpoint 호출 + mock 모드 분기.
 *
 * 참조 문서:
 *  - docs/project/04_api_endpoints.md (`/expiry/batches`)
 *  - docs/page_layout_outline.md §9
 *  - docs/architecture/api_connection_plan.md §7 (04 layout 재설계 진행 중)
 *
 * 모드 분기:
 *  - VITE_USE_MOCK !== 'false' → mock (dev 기본값)
 *  - VITE_USE_MOCK === 'false' → 실 API (`http.get`)
 *
 * 응답 envelope: `{ data(camel), message, receivedAt }`
 */

import { http } from '../core/http.js';
import { toCamel } from '../core/normalize.js';
import { mockValidityBatches } from '../mocks/validityMock.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false';

function fromMock(envelope) {
  return Promise.resolve({
    data:       toCamel(envelope.data),
    message:    envelope.message,
    receivedAt: Date.now(),
  });
}

// ─── GET /expiry/batches ────────────────────────────────
//   query: sku_id, zone_id, section_id, status, fefo_violation,
//          sort_by, order, page, limit, search
export function fetchValidityBatches(params) {
  if (USE_MOCK) return fromMock(mockValidityBatches(params));
  return http.get('/expiry/batches', params);
}
