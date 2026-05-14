/**
 * alertSettingsStore — 06 Alert Settings (MVP 임시본)
 * ─────────────────────────────────────────────────────────────
 * `GET /alerts/settings` 단일 endpoint + PATCH 두 종으로 동작.
 * SKU 임계값 / Rule 토글 각각 단건 저장이므로 list 갱신 후 in-place 반영.
 *
 * State:
 *   isLoading / error / data
 *   data = {
 *     scopeSummary, stockThresholds[], alertRules{}, updatedBy, updatedAt
 *   }
 *   savingSkuId   — 현재 저장 중인 SKU id (UI에서 row spinner 표기)
 *   savingRuleId  — 현재 저장 중인 rule id
 *
 * Actions:
 *   fetchSettings()           — 초기 / refetch
 *   saveStockThreshold(id, p) — 단건 PATCH + in-place 갱신
 *   saveAlertRule(id, p)      — 단건 PATCH + in-place 갱신
 *   reset()
 */

import { createStore } from '../core/createStore.js';
import {
  fetchAlertSettings,
  updateStockThreshold,
  updateAlertRule,
} from '../api/alertSettingsApi.js';

const initialState = {
  isLoading:    false,
  error:        null,
  data:         null,
  savingSkuId:  null,
  savingRuleId: null,
  receivedAt:   null,
};

const inner = createStore({ ...initialState });

async function fetchSettings() {
  inner.setState({ isLoading: true, error: null });
  try {
    const res = await fetchAlertSettings();
    inner.setState({
      isLoading:  false,
      error:      null,
      data:       res.data,
      receivedAt: res.receivedAt,
    });
  } catch (err) {
    inner.setState({ isLoading: false, error: err });
  }
}

async function saveStockThreshold(skuId, payload) {
  inner.setState({ savingSkuId: skuId, error: null });
  try {
    const res = await updateStockThreshold(skuId, payload);
    const state = inner.getState();
    const list = state.data?.stockThresholds ?? [];
    const next = list.map((t) => (t.skuId === skuId ? { ...t, ...res.data } : t));
    inner.setState({
      savingSkuId: null,
      data: { ...state.data, stockThresholds: next, updatedAt: new Date().toISOString() },
    });
  } catch (err) {
    inner.setState({ savingSkuId: null, error: err });
  }
}

async function saveAlertRule(ruleId, payload) {
  inner.setState({ savingRuleId: ruleId, error: null });
  try {
    const res = await updateAlertRule(ruleId, payload);
    const state = inner.getState();
    const rules = { ...(state.data?.alertRules ?? {}) };
    // res.data: { ruleId, ...ruleFields } — ruleId는 store state로 보관 안 함
    const { ruleId: _ignore, ...ruleFields } = res.data ?? {};
    rules[ruleId] = { ...rules[ruleId], ...ruleFields };
    inner.setState({
      savingRuleId: null,
      data: { ...state.data, alertRules: rules, updatedAt: new Date().toISOString() },
    });
  } catch (err) {
    inner.setState({ savingRuleId: null, error: err });
  }
}

function reset() {
  inner.setState({ ...initialState });
}

export const alertSettingsStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  fetchSettings,
  saveStockThreshold,
  saveAlertRule,
  reset,
};
