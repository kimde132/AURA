/**
 * usersApi — 10 User Management 도메인 API 어댑터
 * ─────────────────────────────────────────────────────────────
 * Backend `/admin/users/*` endpoint 호출 + mock 모드 분기.
 *
 * 자세한 패턴:
 *  - architecture/api_connection_plan.md §3.1 N1 (snake→camel)
 *  - architecture/api_connection_plan.md §3.8 M1 (Date.now receivedAt)
 *  - architecture/api_feedback/backend_user_management_request.md (통합 요청서)
 *
 * 모드 분기:
 *  - VITE_USE_MOCK !== 'false' → mock (dev 기본값)
 *  - VITE_USE_MOCK === 'false' → 실 API (`http.*`)
 *
 * 모든 응답은 `{ data(camel), message, receivedAt }` 모양으로 통일.
 */

import { http } from '../core/http.js';
import { toCamel } from '../core/normalize.js';
import {
  mockUsers,
  mockUserPermissions,
  mockUserResetRequests,
  mockCreateUser,
  mockUpdateUser,
  mockResetPassword,
  mockGrantPermissions,
  mockRevokePermission,
} from '../mocks/usersMock.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK !== 'false';

// ─── mock helper ─────────────────────────────────────────
function fromMock(envelope) {
  if (!envelope?.success) {
    // mock에서 실패 envelope 시뮬레이션 — HTTP 에러처럼 throw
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

// ─── GET /admin/users ───────────────────────────────────
//   query: search, role, status, page?, limit?
export function fetchUsers(params) {
  if (USE_MOCK) return fromMock(mockUsers(params));
  return http.get('/admin/users', params);
}

// ─── GET /admin/users/{user_id}/permissions ─────────────
export function fetchUserPermissions(userId) {
  if (USE_MOCK) return fromMock(mockUserPermissions(userId));
  return http.get(`/admin/users/${encodeURIComponent(userId)}/permissions`);
}

// ─── GET /admin/users/{user_id}/reset-password-requests ─────
//   옵션 C — backend §3.4-1번 신설 요청. 선택된 사용자만 lazy 호출
export function fetchUserResetRequests(userId) {
  if (USE_MOCK) return fromMock(mockUserResetRequests(userId));
  return http.get(`/admin/users/${encodeURIComponent(userId)}/reset-password-requests`);
}

// ─── POST /admin/users ──────────────────────────────────
//   payload: { username, email, role, site_id, zone_ids? }
//   응답: { userId, username, temporaryPassword }
//
//   실 API는 2단계 호출 (backend §3.4):
//     1) POST /admin/users  — user 생성 + temp_password 응답
//     2) POST /admin/users/{user_id}/permissions { zone_ids } — zone 권한 부여
//   zone_ids 비어 있거나 super_admin/ai_monitor 면 2단계 호출 skip
export async function createUser(payload) {
  if (USE_MOCK) return fromMock(mockCreateUser(payload));

  const { zone_ids: zoneIds, ...userBody } = payload ?? {};
  const createRes = await http.post('/admin/users', userBody);
  const userId = createRes?.data?.user_id;
  if (Array.isArray(zoneIds) && zoneIds.length > 0 && userId) {
    try {
      await http.post(
        `/admin/users/${encodeURIComponent(userId)}/permissions`,
        { zone_ids: zoneIds },
      );
    } catch (err) {
      // user는 생성됐는데 권한 부여 실패 — log만 (사용자 결정)
      console.warn('[usersApi] permissions grant failed after user create', err);
    }
  }
  return createRes;
}

// ─── PATCH /admin/users/{user_id} ────────────────────────
//   body: { email?, is_active? }
export function updateUser(userId, payload) {
  if (USE_MOCK) return fromMock(mockUpdateUser(userId, payload));
  return http.patch(`/admin/users/${encodeURIComponent(userId)}`, payload);
}

// ─── POST /admin/users/{user_id}/permissions (zone 권한 부여) ─────
//   body: { zone_ids: [...] }
export function grantUserPermissions(userId, zoneIds) {
  if (USE_MOCK) return fromMock(mockGrantPermissions(userId, zoneIds));
  return http.post(`/admin/users/${encodeURIComponent(userId)}/permissions`, { zone_ids: zoneIds });
}

// ─── DELETE /admin/users/{user_id}/permissions/{zone_id} ─────
export function revokeUserPermission(userId, zoneId) {
  if (USE_MOCK) return fromMock(mockRevokePermission(userId, zoneId));
  return http.delete(`/admin/users/${encodeURIComponent(userId)}/permissions/${encodeURIComponent(zoneId)}`);
}

// ─── POST /admin/users/{user_id}/reset-password ─────────
//   backend §3.1 ⏳ 신설 요청 — mock으로 시작
export function resetUserPassword(userId) {
  if (USE_MOCK) return fromMock(mockResetPassword(userId));
  return http.post(`/admin/users/${encodeURIComponent(userId)}/reset-password`);
}
