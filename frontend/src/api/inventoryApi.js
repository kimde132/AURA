/**
 * inventoryApi — Inventory 도메인 API 어댑터
 * ─────────────────────────────────────────────────────────────
 * Backend `/inventory/*` endpoint 호출 + mock 모드 분기.
 *
 * 자세한 패턴:
 *  - architecture/api_connection_plan.md §3.1 N1 (snake→camel)
 *  - architecture/api_connection_plan.md §3.8 M1 (Date.now receivedAt)
 *  - architecture/api_feedback/backend_inventory_request.md (응답 schema 합의 진행 중)
 *
 * 모드 분기:
 *  - VITE_USE_MOCK !== 'false' → mock (dev 기본값)
 *  - VITE_USE_MOCK === 'false' → 실 API (`http.get`)
 *
 * 모든 응답은 `{ data(camel), message, receivedAt }` 모양으로 통일.
 */

import { http } from '../core/http.js';
import { toCamel } from '../core/normalize.js';
import {
  mockInventoryStock,
  mockInventoryStockDetail,
  mockCreateRefillRequest,
} from '../mocks/inventoryMock.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false';

// ─── mock helper ─────────────────────────────────────────
function fromMock(envelope) {
  return Promise.resolve({
    data:       toCamel(envelope.data),
    message:    envelope.message,
    receivedAt: Date.now(),
  });
}

// ─── /inventory/stock (목록) ─────────────────────────────
//   query: search, status, sort_by, order, zone_id, section_id, page, limit
export function fetchInventoryStock(params) {
  if (USE_MOCK) {
    return fromMock(mockInventoryStock(params));
  }
  return http.get('/inventory/stock', params);
}

// ─── /inventory/stock/{sku_id} (단건 상세) ──────────────
//   backend 신설 요청 진행 중 (backend_inventory_request §3.3)
//   mock은 이미 simulate
export function fetchInventoryStockDetail(skuId) {
  if (USE_MOCK) {
    return fromMock(mockInventoryStockDetail(skuId));
  }
  return http.get(`/inventory/stock/${encodeURIComponent(skuId)}`);
}

// ─── POST /refill-requests ──────────────────────────────
//   backend §3.4 후순위 — mock으로 시작. 실 API endpoint는 회신 후 확정.
//   payload: { items: [{ sku_id, requested_qty }], reason?: string }
export function createRefillRequest(payload) {
  if (USE_MOCK) {
    return fromMock(mockCreateRefillRequest(payload));
  }
  return http.post('/refill-requests', payload);
}
