/**
 * authStore — user / accessScope / token
 * ─────────────────────────────────────────────────────────────
 * Phase 7 — backend `/auth/login` + `/auth/me` 실 API 연결.
 * 여전히 dev 보조로 `?role=` URL 쿼리 mock 진입 지원 (hydrateFromUrl).
 *
 * 응답 schema (ADR-004, account_request §3.1 B안):
 *   POST /auth/login  → { accessToken, tokenType, expiresIn, isFirstLogin }
 *   GET  /auth/me     → { user: { userId, name, email, role },
 *                          accessScope: { siteId, zoneIds } }
 *
 * Frontend state schema (camelCase, http.js의 toCamel 통과):
 *   user        : { id, name, email, role }
 *   accessScope : { siteId, zoneIds, ...(MVP는 zone만, 추후 확장) }
 *   token       : JWT string
 *
 * 자세한 설계: docs/architecture/architecture_plan.md §5.8
 */

import { createStore } from '../core/createStore.js';
import { ROLE, isValidRole } from '../constants/roles.js';
import { http } from '../core/http.js';

const TOKEN_STORAGE_KEY = 'aura.auth.token';

/**
 * Role별 mock accessScope (`?role=` 쿼리 진입 시에만 사용 — dev 보조).
 * 실 로그인 흐름은 `/auth/me` 응답 사용.
 */
const MOCK_SCOPE_BY_ROLE = {
  [ROLE.FIELD_MANAGER]: { customerIds: ['C-1'], regionIds: ['R-1'], warehouseIds: ['W-1'], zoneIds: ['Z-1', 'Z-2'], siteId: 'site-001' },
  [ROLE.OPS_MANAGER]:   { customerIds: ['C-1'], regionIds: ['R-1'], warehouseIds: ['W-1', 'W-2'], zoneIds: null, siteId: 'site-001' },
  [ROLE.SUPER_ADMIN]:   { customerIds: ['C-1', 'C-2', 'C-3'], regionIds: null, warehouseIds: null, zoneIds: null, siteId: 'site-001' },
  [ROLE.AI_MONITOR]:    { customerIds: ['C-1', 'C-2'], regionIds: null, warehouseIds: null, zoneIds: null, siteId: 'site-001' },
};

const inner = createStore({
  user:        null,
  accessScope: null,
  token:       null,
});

function applyMeResponse(token, meData) {
  // /auth/me 응답을 frontend state schema에 매핑
  const u = meData?.user ?? {};
  inner.setState({
    token,
    user: {
      id:    u.userId,
      name:  u.name,
      email: u.email,
      role:  u.role,
    },
    accessScope: meData?.accessScope ?? null,
  });
}

/**
 * URL 쿼리 ?role=ops_manager 등으로 dev 시점 role mock.
 * 예: http://localhost:3000/?role=field_manager#/dashboard
 */
function hydrateFromUrl() {
  const params = new URLSearchParams(window.location.search);
  const role = params.get('role');
  if (!role || !isValidRole(role)) return;

  inner.setState({
    user:        { id: 'mock-1', name: `Mock ${role}`, email: `${role}@mock.aura`, role },
    accessScope: MOCK_SCOPE_BY_ROLE[role],
    token:       'mock-token-' + role,
  });
}

/**
 * localStorage 토큰 복구 — 새 탭/새로고침 시 호출.
 * 토큰 있으면 `/auth/me` 호출해서 user/scope 복원. 401이면 토큰 제거.
 */
async function hydrateFromStorage() {
  let token = null;
  try {
    token = localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return;
  }
  if (!token) return;
  if (inner.getState().token) return;   // 이미 hydrateFromUrl이 채웠으면 skip

  try {
    const res = await http.get('/auth/me');
    applyMeResponse(token, res.data);
  } catch (err) {
    // 토큰 무효 (401 등) → 정리
    console.warn('[authStore] hydrateFromStorage failed, clearing token', err?.status ?? err);
    try { localStorage.removeItem(TOKEN_STORAGE_KEY); } catch {}
  }
}

/**
 * Login — LoginPage submit 핸들러에서 await로 호출.
 *   1) POST /auth/login → accessToken 받음 → localStorage 저장
 *   2) GET /auth/me     → user / accessScope 받음 → state 갱신
 * 실패 시 throw — LoginPage가 에러 메시지 노출.
 */
async function login(username, password) {
  const loginRes = await http.post('/auth/login', { username, password });
  const token = loginRes?.data?.accessToken;
  if (!token) {
    throw new Error('서버 응답에 토큰이 없습니다.');
  }
  try {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } catch {
    // localStorage 접근 실패 — 다음 fetch에 Authorization이 안 붙음 (세션 한정)
  }

  const meRes = await http.get('/auth/me');
  applyMeResponse(token, meRes.data);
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
  login,
  logout,
};
