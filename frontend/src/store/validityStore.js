/**
 * validityStore — 04 Validity Tracking 화면 상태
 * ─────────────────────────────────────────────────────────────
 * `GET /expiry/batches` 단일 endpoint 감싸는 store + 선택된 batch 보관.
 *
 * State:
 *   list      — { items, totalCount, expiredCount, criticalCount,
 *                 warningCount, fefoViolationCount,
 *                 isLoading, error, params, receivedAt }
 *   selectedBatchId — 현재 detail modal에 표시 중인 batch id
 *
 * Actions:
 *   fetchList(params)
 *   selectBatch(batchId)
 *   clearSelected()
 *   reset()
 */

import { createStore } from '../core/createStore.js';
import { fetchValidityBatches } from '../api/validityApi.js';

const initialList = {
  items:              [],
  totalCount:         0,
  expiredCount:       0,
  criticalCount:      0,
  warningCount:       0,
  fefoViolationCount: 0,
  isLoading:          false,
  error:              null,
  params:             null,
  receivedAt:         null,
};

const inner = createStore({
  list: { ...initialList },
  selectedBatchId: null,
});

async function fetchList(params = {}) {
  const state = inner.getState();
  inner.setState({ list: { ...state.list, isLoading: true, error: null, params } });
  try {
    const res = await fetchValidityBatches(params);
    const d = res.data ?? {};
    inner.setState({
      list: {
        items:              d.items ?? [],
        totalCount:         d.totalCount ?? 0,
        expiredCount:       d.expiredCount ?? 0,
        criticalCount:      d.criticalCount ?? 0,
        warningCount:       d.warningCount ?? 0,
        fefoViolationCount: d.fefoViolationCount ?? 0,
        isLoading:          false,
        error:              null,
        params,
        receivedAt:         res.receivedAt,
      },
    });
  } catch (err) {
    inner.setState({ list: { ...inner.getState().list, isLoading: false, error: err } });
  }
}

function selectBatch(batchId) {
  inner.setState({ selectedBatchId: batchId });
}

function clearSelected() {
  inner.setState({ selectedBatchId: null });
}

function reset() {
  inner.setState({ list: { ...initialList }, selectedBatchId: null });
}

export const validityStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  fetchList,
  selectBatch,
  clearSelected,
  reset,
};
