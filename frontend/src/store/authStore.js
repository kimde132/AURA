/**
 * authStore — user / accessScope / token
 * ─────────────────────────────────────────────────────────────
 * MVP는 mock 기반. URL 쿼리 ?role= 으로 dev 시점 role 토글.
 * Phase 7 실 API 전환 시 hydrateFromStorage()에서 /auth/me 호출로 교체.
 *
 * 자세한 설계: docs/architecture/architecture_plan.md §5.8
 */

import { createStore } from '../core/createStore.js';
import { ROLE, isValidRole } from '../constants/roles.js';

const TOKEN_STORAGE_KEY = 'aura.auth.token';

/**
 * Role별 mock accessScope (MVP)
 * 모든 scope 필드를 배열로 통일: customerIds / regionIds / warehouseIds / zoneIds.
 *  - 길이 1 배열: 단일 옵션 고정
 *  - 길이 2+ 배열: ScopeSelector 드롭다운에서 토글 가능 + "All" 옵션 자동 추가
 *  - null: 권한 무한 (단 super_admin도 mock에서는 명시적 회사 ID 배열로)
 *
 * Phase 7에서는 backend /auth/login 응답으로 대체.
 */
const MOCK_SCOPE_BY_ROLE = {
  [ROLE.FIELD_MANAGER]: {
    customerIds:  ['C-1'],
    regionIds:    ['R-1'],
    warehouseIds: ['W-1'],
    zoneIds:      ['Z-1', 'Z-2'],
    siteId:       'site-001',
  },
  [ROLE.OPS_MANAGER]: {
    customerIds:  ['C-1'],
    regionIds:    ['R-1'],
    warehouseIds: ['W-1', 'W-2'],
    zoneIds:      null,         // null = 모든 zone (warehouse마다 다름 — Phase 3 scopeStore에서 동적 갱신)
    siteId:       'site-001',
  },
  [ROLE.SUPER_ADMIN]: {
    customerIds:  ['C-1', 'C-2', 'C-3'],   // 여러 회사 관리
    regionIds:    null,
    warehouseIds: null,
    zoneIds:      null,
    siteId:       'site-001',
  },
  [ROLE.AI_MONITOR]: {
    customerIds:  ['C-1', 'C-2'],          // mock: 여러 회사 모니터링
    regionIds:    null,
    warehouseIds: null,
    zoneIds:      null,
    siteId:       'site-001',
  },
};

const inner = createStore({
  user:        null,    // { id, name, email, role }
  accessScope: null,    // { customerId, regionId, warehouseIds, zoneIds, siteId }
  token:       null,
});

/**
 * URL 쿼리 ?role=ops_manager 등으로 dev 시점 role mock.
 * 예: http://localhost:3000/?role=field_manager#/dashboard
 */
function hydrateFromUrl() {
  const params = new URLSearchParams(window.location.search);
  const role = params.get('role');
  if (!role || !isValidRole(role)) return;

  inner.setState({
    user: {
      id:    'mock-1',
      name:  `Mock ${role}`,
      email: `${role}@mock.aura`,
      role,
    },
    accessScope: MOCK_SCOPE_BY_ROLE[role],
    token:       'mock-token-' + role,
  });
}

/**
 * localStorage 토큰 복구.
 * Phase 7 실 API 전환 시 token으로 /auth/me 호출 → user/accessScope 복구.
 */
function hydrateFromStorage() {
  try {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) return;
    if (inner.getState().token) return;   // 이미 hydrateFromUrl이 채웠으면 skip

    // Phase 7: token으로 /auth/me 호출 후 setState
    // MVP: stub
  } catch {
    // localStorage 접근 실패 — 무시
  }
}

function logout() {
  inner.setState({ user: null, accessScope: null, token: null });
  try {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // 무시
  }
}

export const authStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  hydrateFromUrl,
  hydrateFromStorage,
  logout,
};
