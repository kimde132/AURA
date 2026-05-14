/**
 * alertSettingsApi — 06 Alert Settings (MVP 임시본)
 * ─────────────────────────────────────────────────────────────
 * ⚠️ Backend `/alerts/settings/*` 엔드포인트는 Phase 5 (alerts §3.5)에서 정식 합의 예정.
 *    현재 schema는 frontend layout outline §11 기준 잠정값이며, 합의 후 N1
 *    정규화 layer에서 5-10줄 패치로 흡수 가능하도록 분리되어 있습니다.
 *
 * 모드 분기:
 *  - VITE_USE_MOCK !== 'false' → mock (dev 기본값)
 *  - VITE_USE_MOCK === 'false' → 실 API (`http.*`) — endpoint는 Phase 5 진입 시 확정
 *
 * 응답 envelope: `{ data(camel), message, receivedAt }`
 */

import { http } from '../core/http.js';
import { toCamel } from '../core/normalize.js';
import {
  mockAlertSettings,
  mockUpdateStockThreshold,
  mockUpdateAlertRule,
} from '../mocks/alertSettingsMock.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false';

function fromMock(envelope) {
  if (!envelope?.success) {
    const err = new Error(envelope?.message || 'Mock error');
    err.status = 400;
    err.body = envelope;
    return Promise.reject(err);
  }
  return Promise.resolve({
    data:       toCamel(envelope.data),
    message:    envelope.message,
    receivedAt: Date.now(),
  });
}

// ─── GET /alerts/settings ────────────────────────────────
export function fetchAlertSettings(params) {
  if (USE_MOCK) return fromMock(mockAlertSettings(params));
  return http.get('/alerts/settings', params);
}

// ─── PATCH /alerts/settings/thresholds/{sku_id} ─────────
export function updateStockThreshold(skuId, payload) {
  if (USE_MOCK) return fromMock(mockUpdateStockThreshold(skuId, payload));
  return http.patch(`/alerts/settings/thresholds/${encodeURIComponent(skuId)}`, payload);
}

// ─── PATCH /alerts/settings/rules/{rule_id} ─────────────
export function updateAlertRule(ruleId, payload) {
  if (USE_MOCK) return fromMock(mockUpdateAlertRule(ruleId, payload));
  return http.patch(`/alerts/settings/rules/${encodeURIComponent(ruleId)}`, payload);
}
