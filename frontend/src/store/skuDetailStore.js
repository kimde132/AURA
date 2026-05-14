/**
 * skuDetailStore — 02-2 SKU Detail 화면 상태
 * ─────────────────────────────────────────────────────────────
 * `GET /inventory/stock/{sku_id}` + `GET /alerts?sku_id=...` 합성.
 * 컴포넌트는 이 store만 subscribe하면 됨 (api/mock 분기는 어댑터가 흡수).
 *
 * State:
 *   isLoading   — fetch 진행 중
 *   error       — 실패 시 Error 객체
 *   data        — { detail, alerts } (camelCase). alerts = { items, totalCount, ... }
 *   skuId       — 마지막 fetch 대상 SKU ID
 *   receivedAt  — Promise.all 완료 시각 (M1)
 *
 * Actions:
 *   fetchDetail(skuId)  — 2개 endpoint 병렬 호출 + state 갱신
 *   reset()              — 초기 상태로 복구
 */

import { createStore } from '../core/createStore.js';
import { fetchInventoryStockDetail } from '../api/inventoryApi.js';
import { fetchAlerts } from '../api/alertsApi.js';

const initialState = {
  isLoading:  false,
  error:      null,
  data:       null,
  skuId:      null,
  receivedAt: null,
};

const inner = createStore(initialState);

async function fetchDetail(skuId) {
  if (!skuId) {
    inner.setState({ isLoading: false, error: new Error('SKU ID가 필요합니다.'), data: null, skuId: null });
    return;
  }
  inner.setState({ isLoading: true, error: null, skuId });

  // Promise.allSettled — detail은 critical, alerts는 graceful (backend가 sku_id filter에서 500 가능).
  //   alerts 실패 시 화면은 detail만으로도 표시되도록 빈 alerts로 fallback.
  const [detailResult, alertsResult] = await Promise.allSettled([
    fetchInventoryStockDetail(skuId),
    fetchAlerts({ sku_id: skuId, limit: 20 }),
  ]);

  if (detailResult.status === 'rejected') {
    inner.setState({ isLoading: false, error: detailResult.reason });
    return;
  }

  const alertsData = alertsResult.status === 'fulfilled'
    ? alertsResult.value.data
    : { items: [], totalCount: 0, pendingCount: 0, inProcessCount: 0, criticalCount: 0 };
  if (alertsResult.status === 'rejected') {
    console.warn('[skuDetailStore] alerts fetch failed (graceful fallback)', alertsResult.reason);
  }

  inner.setState({
    isLoading:  false,
    error:      null,
    data:       { detail: detailResult.value.data, alerts: alertsData },
    skuId,
    receivedAt: Date.now(),
  });
}

function reset() {
  inner.setState({ ...initialState });
}

export const skuDetailStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  fetchDetail,
  reset,
};
