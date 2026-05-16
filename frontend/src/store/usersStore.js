/**
 * usersStore — 10 User Management 화면 상태
 * ─────────────────────────────────────────────────────────────
 * list + 선택된 user의 permissions / reset requests를 lazy load 합성.
 *
 * 흐름:
 *   1) fetchList(params)   — GET /admin/users → state.list
 *   2) selectUser(userId)  — row 클릭 시. 선택된 user의 permissions / reset requests 병렬 호출
 *   3) refreshSelected()   — 작업(예: Reset Password) 후 선택 user 새로고침
 *   4) reset()             — 페이지 destroy 시
 *
 * State:
 *   list       — { items, isLoading, error, params, receivedAt }
 *   selected   — { userId, permissions, resetRequests, isLoading, error }
 *   filters    — { search, role, status }  (UI에서 입력. fetchList 호출 트리거)
 */

import { createStore } from '../core/createStore.js';
import {
  fetchUsers,
  fetchUserPermissions,
} from '../api/usersApi.js';

const initialState = {
  list: {
    items:      [],
    isLoading:  false,
    error:      null,
    receivedAt: null,
  },
  selected: {
    userId:        null,
    permissions:   null,
    resetRequests: null,
    isLoading:     false,
    error:         null,
  },
  filters: {
    search: '',
    role:   'all',
    status: 'all',
  },
};

const inner = createStore({ ...initialState, list: { ...initialState.list }, selected: { ...initialState.selected }, filters: { ...initialState.filters } });

// ─── List ────────────────────────────────────────────────
async function fetchList(params = {}) {
  const state = inner.getState();
  const merged = { ...state.filters, ...params };
  inner.setState({
    list:    { ...state.list, isLoading: true, error: null },
    filters: merged,
  });
  try {
    const res = await fetchUsers(merged);
    inner.setState({
      list: {
        items:      res.data?.items ?? [],
        isLoading:  false,
        error:      null,
        receivedAt: res.receivedAt,
      },
    });
  } catch (err) {
    inner.setState({
      list: { ...inner.getState().list, isLoading: false, error: err },
    });
  }
}

// 필터 변경 — UI에서 setFilter 후 fetchList 재호출 트리거용
function setFilter(patch) {
  const state = inner.getState();
  inner.setState({ filters: { ...state.filters, ...patch } });
}

// ─── 선택된 user의 메타 (permissions + reset requests) ─────
async function selectUser(userId) {
  if (!userId) return;
  inner.setState({
    selected: {
      userId,
      permissions:   null,
      resetRequests: null,
      isLoading:     true,
      error:         null,
    },
  });
  // resetRequests: backend에 user별 endpoint가 없음 (글로벌 큐 endpoint
  //   `GET /admin/users/password-reset-requests`만 존재). 통합 큐 화면을
  //   별도로 구현하는 다음 라운드에서 글로벌 endpoint 호출 + client-side
  //   user_id 필터 패턴으로 다시 연결 (pending §2.38 결정 후).
  //   본 라운드는 user 단위 lazy 조회 제거 — selected.resetRequests = null 고정.
  const permResult = await fetchUserPermissions(userId).then(
    (value) => ({ status: 'fulfilled', value }),
    (reason) => ({ status: 'rejected', reason }),
  );
  inner.setState({
    selected: {
      userId,
      permissions:   permResult.status === 'fulfilled' ? permResult.value.data : null,
      resetRequests: null,
      isLoading:     false,
      error:         permResult.status === 'rejected' ? permResult.reason : null,
    },
  });
}

// Reset Password 등 작업 후 선택 user 새로고침
async function refreshSelected() {
  const userId = inner.getState().selected.userId;
  if (userId) await selectUser(userId);
}

function clearSelected() {
  inner.setState({
    selected: { ...initialState.selected },
  });
}

function reset() {
  inner.setState({
    list:     { ...initialState.list },
    selected: { ...initialState.selected },
    filters:  { ...initialState.filters },
  });
}

export const usersStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  fetchList,
  setFilter,
  selectUser,
  refreshSelected,
  clearSelected,
  reset,
};
