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
  try {
    const [detailRes, alertsRes] = await Promise.all([
      fetchInventoryStockDetail(skuId),
      fetchAlerts({ sku_id: skuId, limit: 20 }),
    ]);
    inner.setState({
      isLoading:  false,
      error:      null,
      data:       { detail: detailRes.data, alerts: alertsRes.data },
      skuId,
      receivedAt: Date.now(),
    });
  } catch (err) {
    inner.setState({ isLoading: false, error: err });
  }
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
