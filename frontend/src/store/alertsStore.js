/**
 * alertsStore — 05 Alert List 화면 상태
 * ─────────────────────────────────────────────────────────────
 * `GET /alerts` 단일 endpoint + PATCH 1종.
 * ADR-019: status 4단계(pending / in_process / completed / cancelled),
 *          severity 3단계(info / warning / critical), target denormalize.
 *
 * Inline action 패턴(2026-05-13 결정): row click 비활성, row 마지막 셀의
 * status 전이 버튼만으로 상태를 바꾼다. 따라서 store는 list + 전이 중인
 * alertId 한 개만 추적.
 *
 * State:
 *   list            — { items, totalCount, pendingCount, inProcessCount,
 *                       criticalCount, isLoading, error, params, receivedAt }
 *   transitioningId — 현재 PATCH 중인 alertId (해당 row 버튼 disable 용)
 *
 * Actions:
 *   fetchList(params)         — list 조회
 *   transitionStatus(id, st)  — PATCH /alerts/{id} + in-place 갱신
 *   reset()
 */

import { createStore } from '../core/createStore.js';
import { fetchAlerts, updateAlertStatus } from '../api/alertsApi.js';

const initialList = {
  items:           [],
  totalCount:      0,
  pendingCount:    0,
  inProcessCount:  0,
  criticalCount:   0,
  isLoading:       false,
  error:           null,
  params:          null,
  receivedAt:      null,
};

const inner = createStore({
  list:            { ...initialList },
  transitioningId: null,
});

async function fetchList(params = {}) {
  const state = inner.getState();
  inner.setState({
    list: { ...state.list, isLoading: true, error: null, params },
  });
  try {
    const res = await fetchAlerts(params);
    const d = res.data ?? {};
    inner.setState({
      list: {
        items:          d.items ?? [],
        totalCount:     d.totalCount ?? 0,
        pendingCount:   d.pendingCount ?? 0,
        inProcessCount: d.inProcessCount ?? 0,
        criticalCount:  d.criticalCount ?? 0,
        isLoading:      false,
        error:          null,
        params,
        receivedAt:     res.receivedAt,
      },
    });
  } catch (err) {
    inner.setState({
      list: { ...inner.getState().list, isLoading: false, error: err },
    });
  }
}

async function transitionStatus(alertId, nextStatus) {
  if (!alertId || !nextStatus) return;
  inner.setState({ transitioningId: alertId });
  try {
    await updateAlertStatus(alertId, nextStatus);
    const state = inner.getState();
    const items = state.list.items.map((a) =>
      a.alertId === alertId ? { ...a, status: nextStatus } : a,
    );
    inner.setState({
      list:            { ...state.list, items },
      transitioningId: null,
    });
  } catch (err) {
    inner.setState({
      transitioningId: null,
      list: { ...inner.getState().list, error: err },
    });
  }
}

function reset() {
  inner.setState({
    list:            { ...initialList },
    transitioningId: null,
  });
}

export const alertsStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  fetchList,
  transitionStatus,
  reset,
};
