/**
 * AlertListPage — 05 Alert List
 * ─────────────────────────────────────────────────────────────
 * Layout: docs/page_layout_outline.md §10
 * 정책 정합: ADR-019 (status 4단계 / severity 3단계 / target denormalize / title·message 자유)
 *           + pending_design_decisions §3.6 (Alert List sort / filter / row interaction)
 *
 * 화면 구조:
 *   ┌─ header (title + 부제 + Updated) ─────────────────────┐
 *   │ Summary chips (Pending / In Process / Critical)       │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Toolbar (Search / Type / Status / Severity / Sort)    │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Alert table (5 cols: Type / Description / Status /    │
 *   │              Severity / Created)                      │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Pagination footer                                     │
 *   └──────────────────────────────────────────────────────┘
 *
 * 정책:
 *   - Type 컬럼: 4종 카테고리 + 아이콘 (Stock Shortage / Validity Risk /
 *     Device Issue / Abnormal Access). raw alert_type은 modal 안에서만 노출.
 *     매핑 단일 진실: alertConstants.js
 *   - Description: title bold + message 1줄 (line-clamp:1).
 *     SKU·수치는 message 안에 자연어로 들어가 있으므로 list에서 우선순위 결정 가능.
 *     Location 등 target dict 전체는 modal로 이동.
 *   - Row click → AlertDetailModal open. inline 액션 없음. 상태 전이는 modal에서.
 *   - Cancelled row: 취소선 + 흐리게.
 *   - Chip 카운트는 mock/backend 응답의 site-wide count (filter 무관).
 *   - Status 필터 기본값 'active' (pending + in_process). 'all' 토글 시 전체.
 */

import { alertsStore } from '../../store/alertsStore.js';
import {
  ALERT_TYPE_CATEGORY,
  CATEGORY_META,
  CATEGORY_TO_ALERT_TYPES,
  STATUS_META,
  SEVERITY_META,
} from './alertConstants.js';
import {
  mountAlertDetailModal,
  unmountAlertDetailModal,
  openAlertDetailModal,
} from './AlertDetailModal.js';

const ROOT_ID    = 'alert-list-root';
const PAGE_LIMIT = 10;

const TYPE_FILTER_OPTIONS = [
  { value: 'all',             label: 'All types'         },
  { value: 'stock_shortage',  label: 'Stock Shortage'    },
  { value: 'validity_risk',   label: 'Validity Risk'     },
  { value: 'device_issue',    label: 'Device Issue'      },
  { value: 'abnormal_access', label: 'Abnormal Access'   },
];

const STATUS_FILTER_OPTIONS = [
  { value: 'active',     label: 'Active (Pending + In Process)' },
  { value: 'pending',    label: 'Pending'    },
  { value: 'in_process', label: 'In Process' },
  { value: 'completed',  label: 'Completed'  },
  { value: 'cancelled',  label: 'Cancelled'  },
  { value: 'all',        label: 'All'        },
];

const SEVERITY_FILTER_OPTIONS = [
  { value: 'all',      label: 'All severity' },
  { value: 'critical', label: 'Critical'     },
  { value: 'warning',  label: 'Warning'      },
  { value: 'info',     label: 'Info'         },
];

const SORT_OPTIONS = [
  { value: 'created_at', label: 'Created at' },
  { value: 'severity',   label: 'Severity'   },
  { value: 'status',     label: 'Status'     },
];

export default function AlertListPage() {
  let search    = '';
  let type      = 'all';
  let status    = 'active';
  let severity  = 'all';
  let sortBy    = 'created_at';
  let order     = 'desc';
  let page      = 1;
  let debounceTimer = null;

  let unsubStore = null;
  let clickHandler = null;
  let inputHandler = null;
  let changeHandler = null;

  function buildQuery() {
    const q = { page, limit: PAGE_LIMIT, sort_by: sortBy, order };
    if (search.trim()) q.search = search.trim();

    // Type 카테고리 → backend alert_type list 전개
    if (type !== 'all') {
      const types = CATEGORY_TO_ALERT_TYPES[type] ?? [];
      if (types.length > 0) q.alert_type = types.join(',');
      else q.alert_type = type;   // 빈 매핑 카테고리는 자체를 그대로 (backend가 받으면 0 결과)
    }
    if (severity !== 'all') q.severity = severity;
    // status: backend는 단일 Literal만 받음 (콤마 묶음 미지원).
    //   'active'는 alertsApi가 pending + in_process 두 번 호출 후 합성 (api 어댑터에서 처리).
    //   'all'은 status 생략 — backend 전체 반환.
    //   그 외(pending/in_process/completed/cancelled)는 단일값 전달.
    if (status === 'active')       q.status = 'active';
    else if (status !== 'all')     q.status = status;
    return q;
  }

  function refetch() {
    alertsStore.fetchList(buildQuery());
  }

  function rerender() {
    render(alertsStore.getState(), { search, type, status, severity, sortBy, order });
  }

  return {
    html: `<section id="${ROOT_ID}" class="alert-list-page"></section>`,

    mount() {
      mountAlertDetailModal();
      unsubStore = alertsStore.subscribe(rerender);
      rerender();

      const root = document.getElementById(ROOT_ID);

      clickHandler = (e) => {
        const pageBtn = e.target.closest('[data-action="page"]');
        if (pageBtn) {
          const next = Number(pageBtn.dataset.page);
          if (Number.isFinite(next) && next !== page) {
            page = next;
            refetch();
          }
          return;
        }

        const orderBtn = e.target.closest('[data-action="toggle-order"]');
        if (orderBtn) {
          order = order === 'asc' ? 'desc' : 'asc';
          page = 1;
          refetch();
          return;
        }

        const row = e.target.closest('[data-action="open-alert"]');
        if (row) {
          const id = row.dataset.id;
          if (id) openAlertDetailModal(id);
          return;
        }

        // summary chip → status 빠른 필터
        const chipBtn = e.target.closest('[data-action="chip"]');
        if (chipBtn) {
          const next = chipBtn.dataset.chip;
          if (next === 'pending')    { status = 'pending';    severity = 'all'; }
          if (next === 'in_process') { status = 'in_process'; severity = 'all'; }
          if (next === 'critical')   { status = 'active';     severity = 'critical'; }
          page = 1;
          refetch();
          return;
        }
      };
      root?.addEventListener('click', clickHandler);

      inputHandler = (e) => {
        const target = e.target.closest('[data-action="search"]');
        if (!target) return;
        search = target.value;
        if (debounceTimer) clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
          page = 1;
          refetch();
        }, 200);
      };
      root?.addEventListener('input', inputHandler);

      changeHandler = (e) => {
        const typeSel = e.target.closest('[data-action="type"]');
        if (typeSel) { type = typeSel.value; page = 1; refetch(); return; }
        const statusSel = e.target.closest('[data-action="status"]');
        if (statusSel) { status = statusSel.value; page = 1; refetch(); return; }
        const sevSel = e.target.closest('[data-action="severity"]');
        if (sevSel) { severity = sevSel.value; page = 1; refetch(); return; }
        const sortSel = e.target.closest('[data-action="sort"]');
        if (sortSel) { sortBy = sortSel.value; page = 1; refetch(); return; }
      };
      root?.addEventListener('change', changeHandler);

      refetch();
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
      unmountAlertDetailModal();
      alertsStore.reset();
    },
  };
}

// ─── render ──────────────────────────────────────────────
function render(state, ctx) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const { list } = state;
  const { isLoading, error, receivedAt } = list;

  // 'active' 필터는 alertsApi.fetchAlertsActive가 backend 두 번 호출 후 합성한 응답을
  //   이미 보내준다. frontend 추가 필터 불필요.
  const filteredList = list;

  root.innerHTML = `
    <header class="alert-list-header">
      <div>
        <h1 class="h3 fw-bold mb-1">Alert List</h1>
        <p class="text-muted small mb-0">
          Review stock, validity, device, and abnormal access issues that need your attention.
        </p>
      </div>
      <span class="alert-list-updated text-muted small">
        ${receivedAt ? `Updated ${formatHM(receivedAt)}` : ''}
      </span>
    </header>

    ${renderChips(list, ctx)}
    ${renderToolbar(ctx)}

    <div class="alert-list-main">
      ${error
        ? renderError(error)
        : isLoading && filteredList.items.length === 0
          ? renderLoading()
          : renderTable(filteredList)}
      ${filteredList.items.length > 0 ? renderPagination(filteredList) : ''}
    </div>
  `;
}

function renderLoading() {
  return `
    <div class="alert-list-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">Loading alerts…</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4" role="alert">
      <strong>Failed to load alerts.</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? 'Unknown error')}</div>
    </div>
  `;
}

// ─── Summary chips ──────────────────────────────────────
function renderChips(list, ctx) {
  const isPendingActive   = ctx.status === 'pending';
  const isInProcessActive = ctx.status === 'in_process';
  const isCriticalActive  = ctx.severity === 'critical';

  return `
    <div class="alert-list-chips">
      <button type="button"
              class="alert-chip alert-chip-warning ${isPendingActive ? 'is-active' : ''}"
              data-action="chip" data-chip="pending">
        <span class="alert-chip-label">Pending</span>
        <span class="alert-chip-count">${list.pendingCount}</span>
      </button>
      <button type="button"
              class="alert-chip alert-chip-info ${isInProcessActive ? 'is-active' : ''}"
              data-action="chip" data-chip="in_process">
        <span class="alert-chip-label">In Process</span>
        <span class="alert-chip-count">${list.inProcessCount}</span>
      </button>
      <button type="button"
              class="alert-chip alert-chip-danger ${isCriticalActive ? 'is-active' : ''}"
              data-action="chip" data-chip="critical">
        <span class="alert-chip-label">Critical</span>
        <span class="alert-chip-count">${list.criticalCount}</span>
      </button>
    </div>
  `;
}

// ─── Toolbar ────────────────────────────────────────────
function renderToolbar(ctx) {
  const orderIcon  = ctx.order === 'asc' ? 'arrow_upward' : 'arrow_downward';
  const orderLabel = ctx.order === 'asc' ? 'Ascending' : 'Descending';
  return `
    <div class="alert-list-toolbar">
      <div class="alert-list-search">
        <span class="material-symbols-outlined">search</span>
        <input
          type="search"
          data-action="search"
          class="form-control"
          placeholder="Search alert title or message"
          value="${escapeHtml(ctx.search)}"
          aria-label="Search"
        />
      </div>

      <select data-action="type" class="form-select" aria-label="Type filter">
        ${TYPE_FILTER_OPTIONS.map((o) => `
          <option value="${o.value}" ${o.value === ctx.type ? 'selected' : ''}>${o.label}</option>
        `).join('')}
      </select>

      <select data-action="status" class="form-select" aria-label="Status filter">
        ${STATUS_FILTER_OPTIONS.map((o) => `
          <option value="${o.value}" ${o.value === ctx.status ? 'selected' : ''}>${o.label}</option>
        `).join('')}
      </select>

      <select data-action="severity" class="form-select" aria-label="Severity filter">
        ${SEVERITY_FILTER_OPTIONS.map((o) => `
          <option value="${o.value}" ${o.value === ctx.severity ? 'selected' : ''}>${o.label}</option>
        `).join('')}
      </select>

      <div class="alert-list-sort-group" role="group" aria-label="Sort">
        <label class="alert-list-sort-label" for="alert-list-sort-by">Sort by</label>
        <select id="alert-list-sort-by" data-action="sort" class="form-select" aria-label="Sort by">
          ${SORT_OPTIONS.map((o) => `
            <option value="${o.value}" ${o.value === ctx.sortBy ? 'selected' : ''}>${o.label}</option>
          `).join('')}
        </select>
        <button
          type="button"
          class="alert-list-sort-order"
          data-action="toggle-order"
          aria-label="Toggle sort order — currently ${orderLabel}"
          title="${orderLabel}"
        >
          <span class="material-symbols-outlined">${orderIcon}</span>
        </button>
      </div>
    </div>
  `;
}

// ─── Table ──────────────────────────────────────────────
function renderTable(list) {
  const items = list.items ?? [];

  if (items.length === 0) {
    return `
      <div class="alert-list-empty text-muted text-center py-5">
        No alerts match the current filter.
      </div>
    `;
  }

  return `
    <table class="alert-list-table">
      <thead>
        <tr>
          <th class="alert-list-col-type">Type</th>
          <th>Description</th>
          <th class="alert-list-col-status">Status</th>
          <th class="alert-list-col-severity">Severity</th>
          <th class="alert-list-col-created">Created</th>
        </tr>
      </thead>
      <tbody>
        ${items.map(renderRow).join('')}
      </tbody>
    </table>
  `;
}

function renderRow(a) {
  const categoryId = ALERT_TYPE_CATEGORY[a.alertType] ?? 'stock_shortage';
  const cat = CATEGORY_META[categoryId];
  const st  = STATUS_META[a.status]    ?? STATUS_META.pending;
  const sev = SEVERITY_META[a.severity] ?? SEVERITY_META.info;
  const isCancelled = a.status === 'cancelled';

  return `
    <tr class="alert-list-row ${isCancelled ? 'is-cancelled' : ''}"
        data-action="open-alert"
        data-id="${escapeHtml(a.alertId)}">
      <td class="alert-list-col-type">
        <span class="alert-list-type-cell">
          <span class="material-symbols-outlined alert-list-type-icon alert-list-type-icon-${categoryId}">${cat.icon}</span>
          <span>${escapeHtml(cat.label)}</span>
        </span>
      </td>
      <td class="alert-list-desc">
        <div class="alert-list-desc-title fw-semibold">${escapeHtml(a.title ?? '')}</div>
        <div class="alert-list-desc-msg text-muted small">${escapeHtml(a.message ?? '')}</div>
      </td>
      <td><span class="badge ${st.badge}">${st.label}</span></td>
      <td><span class="badge ${sev.badge}">${sev.label}</span></td>
      <td class="text-muted small">${formatRelative(a.createdAt)}</td>
    </tr>
  `;
}

// ─── Pagination ─────────────────────────────────────────
function renderPagination(list) {
  const total  = list.totalCount ?? 0;
  const params = list.params ?? {};
  const page   = Number(params.page)  || 1;
  const limit  = Number(params.limit) || PAGE_LIMIT;
  const start  = total === 0 ? 0 : (page - 1) * limit + 1;
  const end    = Math.min(total, page * limit);
  const pages  = Math.max(1, Math.ceil(total / limit));

  return `
    <div class="alert-list-pagination">
      <div class="alert-list-pagination-info text-muted small">
        Showing ${start} to ${end} of ${total} results
      </div>
      <nav aria-label="Alert list pagination">
        <ul class="pagination pagination-sm mb-0">
          <li class="page-item ${page === 1 ? 'disabled' : ''}">
            <button type="button" class="page-link" data-action="page" data-page="${page - 1}" ${page === 1 ? 'disabled' : ''}>‹</button>
          </li>
          ${buildPageNumbers(page, pages).map((p) => p === '…' ? `
            <li class="page-item disabled"><span class="page-link">…</span></li>
          ` : `
            <li class="page-item ${p === page ? 'active' : ''}">
              <button type="button" class="page-link" data-action="page" data-page="${p}">${p}</button>
            </li>
          `).join('')}
          <li class="page-item ${page >= pages ? 'disabled' : ''}">
            <button type="button" class="page-link" data-action="page" data-page="${page + 1}" ${page >= pages ? 'disabled' : ''}>›</button>
          </li>
        </ul>
      </nav>
    </div>
  `;
}

function buildPageNumbers(current, total) {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
  const pages = new Set([1, total, current, current - 1, current + 1]);
  const sorted = [...pages].filter((p) => p >= 1 && p <= total).sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < sorted.length; i += 1) {
    out.push(sorted[i]);
    if (i < sorted.length - 1 && sorted[i + 1] - sorted[i] > 1) out.push('…');
  }
  return out;
}

// ─── helpers ────────────────────────────────────────────
function formatHM(ms) {
  if (!ms) return '—';
  const d = new Date(ms);
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
}

function formatRelative(iso) {
  if (!iso) return '—';
  const diff = Date.now() - new Date(iso).getTime();
  const min = Math.floor(diff / 60000);
  if (min < 1)  return '방금 전';
  if (min < 60) return `${min}분 전`;
  const hr = Math.floor(min / 60);
  if (hr < 24)  return `${hr}시간 전`;
  const day = Math.floor(hr / 24);
  return `${day}일 전`;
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
