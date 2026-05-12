/**
 * UserListPage — 10 User Management (list + detail panel + Add User Modal)
 * ─────────────────────────────────────────────────────────────
 * Wireframe: docs/wireframes/10-1_user_list_default.png · 10-1_user_list_with_reset_request.png
 * Layout: docs/page_layout_outline.md §15
 *
 * 화면 구조:
 *   ┌─ header (title + Add User 버튼) ──────────────────────┐
 *   │  KPI 4 cards (Active / Disabled / Ops / Field)        │
 *   ├──────────────────────────────────────────────────────┤
 *   │  Toolbar (Search / Role filter / Status filter)       │
 *   ├──────────────────────────────────────────────────────┤
 *   │  ┌─ List ─────────────────┬─ Detail panel ─────────┐ │
 *   │  │ User / Role / Status   │ Selected user info     │ │
 *   │  │ row click → select     │ ┌ Pending reset strip ┐│ │
 *   │  │                        │ │ (옵션 C lazy load)  ││ │
 *   │  │                        │ └─────────────────────┘│ │
 *   │  │                        │ Account / Scope         │ │
 *   │  │                        │ Edit / Edit Zone / Disable│
 *   │  └────────────────────────┴────────────────────────┘ │
 *   └──────────────────────────────────────────────────────┘
 *
 * Phase 1 동작 (이번 구현):
 *  - list fetch + 필터 (search / role / status)
 *  - row 클릭 → permissions + reset requests 병렬 lazy load
 *  - Reset 버튼 → mockResetPassword + 임시 비번 alert (Phase 2에서 modal로 교체)
 *  - Add User Modal 통합 (create + 성공 시 list 새로고침 + 새 user 선택)
 *
 * Phase 2 (별도):
 *  - Edit Zone Access modal
 *  - Reset Password 결과 modal (temp password 표시)
 *  - Disable confirmation
 */

import { usersStore } from '../../store/usersStore.js';
import {
  createUser as createUserApi,
  resetUserPassword,
  updateUser,
  grantUserPermissions,
  revokeUserPermission,
} from '../../api/usersApi.js';
import {
  mountAddUserModal,
  unmountAddUserModal,
  openAddUserModal,
} from './AddUserModal.js';
import {
  mountTempPasswordModal,
  unmountTempPasswordModal,
  openTempPasswordModal,
} from './TempPasswordModal.js';
import {
  mountEditZoneAccessModal,
  unmountEditZoneAccessModal,
  openEditZoneAccessModal,
} from './EditZoneAccessModal.js';
import {
  mountEditUserModal,
  unmountEditUserModal,
  openEditUserModal,
} from './EditUserModal.js';
import {
  mountDisableConfirmModal,
  unmountDisableConfirmModal,
  openDisableConfirmModal,
} from './DisableConfirmModal.js';

const ROOT_ID = 'user-list-root';

const ROLE_LABEL = {
  field_manager: 'Field Manager',
  ops_manager:   'Ops Manager',
  super_admin:   'Super Admin',
  ai_monitor:    'AI Monitor',
};

const ROLE_FILTER_OPTIONS = [
  { value: 'all',           label: 'All Roles' },
  { value: 'field_manager', label: 'Field Manager' },
  { value: 'ops_manager',   label: 'Ops Manager' },
  { value: 'super_admin',   label: 'Super Admin' },
  { value: 'ai_monitor',    label: 'AI Monitor' },
];

const STATUS_FILTER_OPTIONS = [
  { value: 'all',      label: 'All Statuses' },
  { value: 'active',   label: 'Active' },
  { value: 'disabled', label: 'Disabled' },
];

export default function UserListPage() {
  let unsubStore    = null;
  let clickHandler  = null;
  let inputHandler  = null;
  let changeHandler = null;
  let debounceTimer = null;

  function rerender() {
    render(usersStore.getState());
  }

  return {
    html: `<section id="${ROOT_ID}" class="user-mgmt-page"></section>`,

    mount() {
      unsubStore = usersStore.subscribe(rerender);
      rerender();

      // Add User Modal — body에 1회 mount
      mountAddUserModal({
        onSubmit:  (payload) => createUserApi(payload),
        onCreated: async (newUserId) => {
          await usersStore.fetchList();
          if (newUserId) await usersStore.selectUser(newUserId);
        },
      });

      // Temp Password Modal (Reset 결과 표시용)
      mountTempPasswordModal();

      // Edit Zone Access Modal — 차이(added/removed) 계산 후 API 호출은 외부에서
      mountEditZoneAccessModal({
        onSubmit: async ({ userId, added, removed }) => {
          if (added.length > 0) {
            await grantUserPermissions(userId, added);
          }
          for (const zoneId of removed) {
            await revokeUserPermission(userId, zoneId);
          }
          await usersStore.refreshSelected();
        },
      });

      // Edit User Modal — email 변경. backend §3.4 UpdateUserRequest는 email/is_active만 허용
      mountEditUserModal({
        onSubmit: async ({ userId, email }) => {
          await updateUser(userId, { email });
          await usersStore.fetchList();
          await usersStore.refreshSelected();
        },
      });

      // Disable / Enable Confirmation Modal
      mountDisableConfirmModal({
        onConfirm: async ({ userId, action }) => {
          await updateUser(userId, { is_active: action === 'enable' });
          await usersStore.fetchList();
          await usersStore.refreshSelected();
        },
      });

      const root = document.getElementById(ROOT_ID);

      // ── delegated click ────────────────────────────────
      clickHandler = async (e) => {
        // Add User
        const addBtn = e.target.closest('[data-action="add-user"]');
        if (addBtn) { openAddUserModal(); return; }

        // Detail panel close
        const detailCloseBtn = e.target.closest('[data-action="detail-close"]');
        if (detailCloseBtn) { usersStore.clearSelected(); return; }

        // row select
        const row = e.target.closest('[data-action="select-user"]');
        if (row) {
          const userId = row.dataset.userId;
          if (userId) await usersStore.selectUser(userId);
          return;
        }

        // Reset Password (detail panel 또는 reset strip)
        const resetBtn = e.target.closest('[data-action="reset-password"]');
        if (resetBtn) {
          const userId = usersStore.getState().selected.userId;
          if (!userId) return;
          try {
            const res = await resetUserPassword(userId);
            openTempPasswordModal({
              username:          res?.data?.username,
              temporaryPassword: res?.data?.temporaryPassword,
            });
            await usersStore.refreshSelected();
          } catch (err) {
            window.alert(`비밀번호 재설정 실패: ${err?.message ?? 'Unknown error'}`);
          }
          return;
        }

        // Disable / Enable — 정식 modal로 confirmation
        const disableBtn = e.target.closest('[data-action="toggle-active"]');
        if (disableBtn) {
          const userId = usersStore.getState().selected.userId;
          const user = userOf(userId);
          if (!user) return;
          openDisableConfirmModal({
            user:   { userId: user.userId, username: user.username },
            action: user.isActive ? 'disable' : 'enable',
          });
          return;
        }

        // Edit Zone Access
        const editZoneBtn = e.target.closest('[data-action="edit-zone-access"]');
        if (editZoneBtn) {
          const state = usersStore.getState();
          const userId = state.selected.userId;
          const user = userOf(userId);
          if (!user) return;
          // super_admin / ai_monitor는 zone permission 모델 자체가 없음 — backend §4.5
          if (user.role === 'super_admin' || user.role === 'ai_monitor') {
            window.alert(`${user.role === 'super_admin' ? 'Super Admin' : 'AI Monitor'} 계정은 zone 권한 모델을 사용하지 않습니다.`);
            return;
          }
          const currentZoneIds = (state.selected.permissions?.zonePermissions ?? [])
            .map((z) => z.zoneId);
          openEditZoneAccessModal({
            user: { userId: user.userId, username: user.username, role: user.role },
            currentZoneIds,
          });
          return;
        }

        // Edit User
        const editUserBtn = e.target.closest('[data-action="edit-user"]');
        if (editUserBtn) {
          const user = userOf(usersStore.getState().selected.userId);
          if (!user) return;
          openEditUserModal({
            user: {
              userId:   user.userId,
              username: user.username,
              email:    user.email,
              role:     user.role,
            },
          });
          return;
        }
      };
      root?.addEventListener('click', clickHandler);

      // ── delegated input — search (200ms debounce) ──────
      inputHandler = (e) => {
        const target = e.target.closest('[data-action="filter-search"]');
        if (!target) return;
        if (debounceTimer) clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
          usersStore.fetchList({ search: target.value });
        }, 200);
      };
      root?.addEventListener('input', inputHandler);

      // ── delegated change — role / status select ────────
      changeHandler = (e) => {
        const roleSel = e.target.closest('[data-action="filter-role"]');
        if (roleSel) { usersStore.fetchList({ role: roleSel.value }); return; }
        const statusSel = e.target.closest('[data-action="filter-status"]');
        if (statusSel) { usersStore.fetchList({ status: statusSel.value }); return; }
      };
      root?.addEventListener('change', changeHandler);

      // 초기 fetch
      usersStore.fetchList();
    },

    destroy() {
      if (debounceTimer) clearTimeout(debounceTimer);
      debounceTimer = null;
      unsubStore?.();
      unsubStore = null;
      const root = document.getElementById(ROOT_ID);
      if (root && clickHandler)  root.removeEventListener('click',  clickHandler);
      if (root && inputHandler)  root.removeEventListener('input',  inputHandler);
      if (root && changeHandler) root.removeEventListener('change', changeHandler);
      clickHandler = inputHandler = changeHandler = null;
      unmountAddUserModal();
      unmountTempPasswordModal();
      unmountEditZoneAccessModal();
      unmountEditUserModal();
      unmountDisableConfirmModal();
      usersStore.reset();
    },
  };
}

function userOf(userId) {
  if (!userId) return null;
  return usersStore.getState().list.items.find((u) => u.userId === userId) ?? null;
}

// ─── render ──────────────────────────────────────────────
function render(state) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const { list, selected, filters } = state;

  root.innerHTML = `
    <header class="user-mgmt-header">
      <div>
        <h1 class="h3 fw-bold mb-1">User Management</h1>
        <p class="text-muted small mb-0">Manage system users and zone access permissions.</p>
      </div>
      <button type="button" class="btn btn-warning user-mgmt-add-btn" data-action="add-user">
        <span class="material-symbols-outlined">person_add</span>
        Add User
      </button>
    </header>

    <div class="user-mgmt-body">
      <div class="user-mgmt-left">
        ${renderKpiRow(list.items)}
        ${renderToolbar(filters)}
        <div class="user-mgmt-list">
          ${list.error ? `
            <div class="alert alert-danger m-3">${escapeHtml(list.error?.message ?? 'Failed to load users.')}</div>
          ` : list.isLoading && list.items.length === 0 ? `
            <div class="user-mgmt-loading">
              <div class="spinner-border text-warning" role="status"></div>
              <span class="ms-2 text-muted">Loading users…</span>
            </div>
          ` : renderUserTable(list.items, selected.userId)}
        </div>
      </div>

      <aside class="user-mgmt-detail">
        <div class="user-mgmt-detail-header">
          <span class="user-mgmt-detail-header-title">USER DETAILS</span>
          ${selected.userId ? `
            <button type="button" class="btn-close" data-action="detail-close" aria-label="Close details"></button>
          ` : ''}
        </div>
        ${renderDetailPanel(selected, list.items)}
      </aside>
    </div>
  `;
}

// ─── KPI cards ───────────────────────────────────────────
function renderKpiRow(items) {
  const active   = items.filter((u) => u.isActive).length;
  const disabled = items.filter((u) => !u.isActive).length;
  const ops      = items.filter((u) => u.role === 'ops_manager').length;
  const field    = items.filter((u) => u.role === 'field_manager').length;
  return `
    <div class="user-mgmt-kpi-row">
      ${kpiCard('Active Users',   active)}
      ${kpiCard('Disabled',       disabled)}
      ${kpiCard('Ops Managers',   ops)}
      ${kpiCard('Field Managers', field)}
    </div>
  `;
}

function kpiCard(label, value) {
  return `
    <div class="user-mgmt-kpi-card">
      <div class="user-mgmt-kpi-label">${escapeHtml(label)}</div>
      <div class="user-mgmt-kpi-value">${value.toLocaleString()}</div>
    </div>
  `;
}

// ─── Toolbar ────────────────────────────────────────────
function renderToolbar(filters) {
  return `
    <div class="user-mgmt-toolbar">
      <div class="user-mgmt-search">
        <span class="material-symbols-outlined">search</span>
        <input type="search" data-action="filter-search" class="form-control"
               placeholder="Search users…" value="${escapeHtml(filters.search)}"
               aria-label="Search users" />
      </div>
      <select data-action="filter-role" class="form-select user-mgmt-filter" aria-label="Role filter">
        ${ROLE_FILTER_OPTIONS.map((o) => `
          <option value="${o.value}" ${o.value === filters.role ? 'selected' : ''}>${o.label}</option>
        `).join('')}
      </select>
      <select data-action="filter-status" class="form-select user-mgmt-filter" aria-label="Status filter">
        ${STATUS_FILTER_OPTIONS.map((o) => `
          <option value="${o.value}" ${o.value === filters.status ? 'selected' : ''}>${o.label}</option>
        `).join('')}
      </select>
    </div>
  `;
}

// ─── User table ─────────────────────────────────────────
function renderUserTable(items, selectedUserId) {
  if (items.length === 0) {
    return `<div class="user-mgmt-empty text-muted text-center py-5">No users match the current filter.</div>`;
  }
  return `
    <table class="user-mgmt-table">
      <thead>
        <tr>
          <th>User</th>
          <th>Role</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        ${items.map((u) => userRow(u, u.userId === selectedUserId)).join('')}
      </tbody>
    </table>
  `;
}

function userRow(u, isSelected) {
  const initials = (u.username ?? '?').slice(0, 2).toUpperCase();
  const statusCls = u.isActive ? 'is-active' : 'is-disabled';
  const statusLabel = u.isActive ? 'Active' : 'Disabled';
  return `
    <tr class="user-mgmt-row ${isSelected ? 'is-selected' : ''}"
        data-action="select-user" data-user-id="${escapeHtml(u.userId)}">
      <td>
        <div class="user-mgmt-row-user">
          <span class="user-mgmt-avatar">${escapeHtml(initials)}</span>
          <div>
            <div class="user-mgmt-row-name">${escapeHtml(u.username)}</div>
            <div class="user-mgmt-row-id">${escapeHtml(shortId(u.userId))}</div>
          </div>
        </div>
      </td>
      <td>${ROLE_LABEL[u.role] ?? u.role}</td>
      <td><span class="user-mgmt-status ${statusCls}">● ${statusLabel}</span></td>
    </tr>
  `;
}

function shortId(userId) {
  if (!userId) return '';
  return userId.replace(/^user-/, '').toUpperCase().slice(0, 8);
}

// ─── Detail panel ───────────────────────────────────────
function renderDetailPanel(selected, listItems) {
  if (!selected.userId) {
    return `
      <div class="user-mgmt-detail-empty">
        <span class="material-symbols-outlined">person_search</span>
        <p class="text-muted small mb-0 mt-2">Select a user to view details.</p>
      </div>
    `;
  }

  const user = listItems.find((u) => u.userId === selected.userId);
  if (!user) {
    return `<div class="user-mgmt-detail-empty text-muted">User not found in list.</div>`;
  }

  const hasReset = (selected.resetRequests?.items ?? [])
    .some((r) => r.status === 'pending');

  return `
    ${hasReset ? renderResetStrip() : ''}

    <div class="user-mgmt-detail-head">
      <div class="user-mgmt-avatar-lg">${escapeHtml((user.username ?? '?').slice(0, 2).toUpperCase())}</div>
      <h3 class="user-mgmt-detail-name">${escapeHtml(user.username)}</h3>
      <div class="user-mgmt-detail-role">${ROLE_LABEL[user.role] ?? user.role}</div>
      <span class="user-mgmt-status ${user.isActive ? 'is-active' : 'is-disabled'}">● ${user.isActive ? 'Active' : 'Disabled'}</span>
    </div>

    <section class="user-mgmt-detail-section">
      <h4 class="user-mgmt-detail-section-title">Account Details</h4>
      <dl class="user-mgmt-detail-grid">
        <dt>Username</dt>   <dd>${escapeHtml(user.username)}</dd>
        <dt>Email</dt>      <dd>${escapeHtml(user.email)}</dd>
        <dt>Last Login</dt> <dd>${formatDateTime(user.lastLoginAt)}</dd>
        <dt>Created At</dt> <dd>${formatDate(user.createdAt)}</dd>
      </dl>
    </section>

    <section class="user-mgmt-detail-section">
      <h4 class="user-mgmt-detail-section-title">Scope Access</h4>
      ${renderScope(selected)}
    </section>

    <div class="user-mgmt-detail-actions">
      <button type="button" class="btn btn-dark w-100" data-action="edit-user">
        <span class="material-symbols-outlined">edit</span> Edit User
      </button>
      <button type="button" class="btn btn-outline-secondary w-100" data-action="edit-zone-access">
        <span class="material-symbols-outlined">vpn_key</span> Edit Zone Access
      </button>
      <button type="button" class="btn btn-outline-danger w-100" data-action="toggle-active">
        <span class="material-symbols-outlined">${user.isActive ? 'block' : 'check_circle'}</span>
        ${user.isActive ? 'Disable User' : 'Enable User'}
      </button>
    </div>
  `;
}

function renderResetStrip() {
  return `
    <div class="user-mgmt-reset-strip">
      <span class="material-symbols-outlined">lock_reset</span>
      <span class="flex-grow-1">Password reset requested</span>
      <button type="button" class="btn btn-sm btn-warning" data-action="reset-password">Reset</button>
    </div>
  `;
}

function renderScope(selected) {
  if (selected.isLoading) {
    return `<div class="text-muted small">Loading access…</div>`;
  }
  if (selected.error) {
    return `<div class="text-danger small">Failed to load permissions.</div>`;
  }
  const perm = selected.permissions;
  const zones = perm?.zonePermissions ?? [];
  return `
    <dl class="user-mgmt-detail-grid">
      <dt>Primary Site</dt>
      <dd>Singapore Central A-1</dd>
    </dl>
    <div class="user-mgmt-zone-list mt-2">
      <div class="user-mgmt-zone-label">Zone Permissions</div>
      ${zones.length === 0 ? `
        <div class="text-muted small">권한 없음 — 모든 zone (super_admin / ai_monitor) 또는 부여 전</div>
      ` : `
        <div class="user-mgmt-zone-chips">
          ${zones.map((z) => `<span class="user-mgmt-zone-chip">${escapeHtml(z.zoneName)}</span>`).join('')}
        </div>
      `}
    </div>
  `;
}

// ─── helpers ─────────────────────────────────────────────
function formatDateTime(s) {
  if (!s) return '—';
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return '—';
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
}

function formatDate(s) {
  if (!s) return '—';
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return '—';
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}

function pad2(n) { return n < 10 ? `0${n}` : `${n}`; }

function escapeHtml(s) {
  if (s == null) return '';
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
