/**
 * DashboardPage — 01 Dashboard
 * ─────────────────────────────────────────────────────────────
 * Mount 시 dashboardStore.fetchSummary() → 6 endpoint 병렬 호출 →
 * KPI 4개 + 본문 카드 3개 (Movement Top 5 / Validity Top / Stock Watchlist) 렌더.
 *
 * UI ↔ API 매핑 단일 진실: docs/architecture/ui_api_mapping.md §01 Dashboard
 *
 * 와이어프레임 정합 (2026-05-08 레퍼런스 합성):
 *  - KPI 아이콘은 라벨 좌측. Capacity 카드 하단 노란 progress bar.
 *  - 본문은 3 equal columns (Top / Validity / Watchlist).
 *  - Top Movement는 Inbound ↔ Outbound 토글 (split 아님, JS state로 전환).
 *  - 막대는 DHL yellow.
 *  - Validity Top List는 3 컬럼 (SKU / Location / D-day pill).
 *  - Watchlist는 3-col 테이블 + 헤더에 urgent / below standard 카운트.
 */

import { dashboardStore } from '../../store/dashboardStore.js';

const ROOT_ID = 'dashboard-root';

export default function DashboardPage() {
  let unsubStore = null;
  let clickHandler = null;
  let activeTopTab = 'inbound';   // 'inbound' | 'outbound'

  function rerender() {
    render(dashboardStore.getState(), { activeTopTab });
  }

  return {
    html: `<section id="${ROOT_ID}" class="dashboard-page"></section>`,

    mount() {
      unsubStore = dashboardStore.subscribe(rerender);
      rerender();

      // delegated click handler — Top Movement 토글
      const root = document.getElementById(ROOT_ID);
      clickHandler = (e) => {
        const btn = e.target.closest('[data-action="top-tab"]');
        if (!btn) return;
        const next = btn.dataset.tab;
        if (next === activeTopTab) return;
        activeTopTab = next;
        rerender();
      };
      root?.addEventListener('click', clickHandler);

      dashboardStore.fetchSummary();
    },

    destroy() {
      unsubStore?.();
      unsubStore = null;
      const root = document.getElementById(ROOT_ID);
      if (root && clickHandler) root.removeEventListener('click', clickHandler);
      clickHandler = null;
      dashboardStore.reset();
    },
  };
}

// ─── render ──────────────────────────────────────────────
function render(state, ctx) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  if (state.error) {
    root.innerHTML = renderError(state.error);
    return;
  }
  if (!state.data) {
    root.innerHTML = renderLoading();
    return;
  }

  const { inbound, outbound, validity, capacity, topItems, validityList } = state.data;

  root.innerHTML = `
    <header class="dashboard-header">
      <h1 class="h3 fw-bold mb-0">Dashboard</h1>
      <span class="dashboard-updated text-muted small">
        Updated ${formatHM(state.receivedAt)}
      </span>
    </header>

    <div class="dashboard-kpi-row">
      ${renderInboundKpi(inbound)}
      ${renderOutboundKpi(outbound)}
      ${renderValidityKpi(validity)}
      ${renderCapacityKpi(capacity)}
    </div>

    <div class="dashboard-body">
      ${renderTopItemsCard(topItems, ctx.activeTopTab)}
      ${renderValidityListCard(validityList)}
      ${renderWatchlistCard(capacity)}
    </div>
  `;
}

// ─── Loading / Error ─────────────────────────────────────
function renderLoading() {
  return `
    <div class="dashboard-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">Loading dashboard…</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4" role="alert">
      <strong>Failed to load dashboard.</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? 'Unknown error')}</div>
    </div>
  `;
}

// ─── KPI ─────────────────────────────────────────────────
function renderInboundKpi({ cases, units, changeRate }) {
  return movementKpi({ label: 'Inbound', icon: 'download', cases, units, changeRate });
}

function renderOutboundKpi({ cases, units, changeRate }) {
  return movementKpi({ label: 'Outbound', icon: 'upload', cases, units, changeRate });
}

function movementKpi({ label, icon, cases, units, changeRate }) {
  return `
    <div class="kpi-card">
      <div class="kpi-label">
        <span class="material-symbols-outlined kpi-icon">${icon}</span>
        <span>${label}</span>
      </div>
      <div class="kpi-big">
        <span class="kpi-big-number">${(cases ?? 0).toLocaleString()}</span>
        <span class="kpi-big-unit">cases</span>
        <span class="kpi-big-divider">/</span>
        <span class="kpi-big-number">${(units ?? 0).toLocaleString()}</span>
        <span class="kpi-big-unit">units</span>
      </div>
      ${renderTrend(changeRate ?? 0, 'vs previous period')}
    </div>
  `;
}

function renderValidityKpi({ totalRiskCount, baseDays, deltaCount }) {
  const risk  = totalRiskCount ?? 0;
  const days  = baseDays ?? 0;
  const delta = deltaCount ?? 0;
  return `
    <div class="kpi-card">
      <div class="kpi-label">
        <span class="material-symbols-outlined kpi-icon">schedule</span>
        <span>Validity</span>
      </div>
      <div class="kpi-big">
        <span class="kpi-big-number">${risk.toLocaleString()}</span>
        <span class="kpi-big-unit">items</span>
      </div>
      <div class="kpi-trend kpi-trend-flat">
        <span>Within ${days} days</span>
        ${delta !== 0 ? `
          <span class="kpi-trend-sep">·</span>
          <span class="material-symbols-outlined ${delta > 0 ? 'kpi-trend-down' : 'kpi-trend-up'}">${delta > 0 ? 'arrow_upward' : 'arrow_downward'}</span>
          <span class="${delta > 0 ? 'kpi-trend-down' : 'kpi-trend-up'}">${Math.abs(delta)}</span>
        ` : ''}
      </div>
    </div>
  `;
}

function renderCapacityKpi({ scopeSummary }) {
  const pct = Math.round(scopeSummary.standardCoverage * 100);
  return `
    <div class="kpi-card kpi-card-with-bar">
      <div class="kpi-label">
        <span class="material-symbols-outlined kpi-icon">inventory_2</span>
        <span>Capacity</span>
      </div>
      <div class="kpi-big">
        <span class="kpi-big-number">${pct}%</span>
        <span class="kpi-big-unit">vs standard</span>
      </div>
      <div class="kpi-trend kpi-trend-flat">
        <span>${scopeSummary.belowBaselineCount} SKUs below standard</span>
      </div>
      <div class="kpi-capacity-bar">
        <div class="kpi-capacity-bar-fill" style="width: ${Math.min(pct, 100)}%"></div>
      </div>
    </div>
  `;
}

function renderTrend(rate, suffix) {
  const pct = Math.round(Math.abs(rate) * 100);
  let cls = 'kpi-trend-flat', icon = 'trending_flat';
  if (rate > 0) { cls = 'kpi-trend-up';   icon = 'arrow_upward'; }
  else if (rate < 0) { cls = 'kpi-trend-down'; icon = 'arrow_downward'; }
  return `
    <div class="kpi-trend ${cls}">
      <span class="material-symbols-outlined">${icon}</span>
      <span>${pct}% ${suffix}</span>
    </div>
  `;
}

// ─── Top Movement (toggle Inbound/Outbound) ─────────────
function renderTopItemsCard({ inbound, outbound }, activeTab) {
  const data = activeTab === 'outbound' ? outbound : inbound;
  const maxQty = data.length ? Math.max(...data.map((r) => r.quantity)) : 1;

  return `
    <div class="dashboard-card dashboard-top-items">
      <div class="dashboard-card-header">
        <h2 class="h6 fw-bold mb-0">SKU Movement Top 5</h2>
        <div class="top-items-toggle" role="tablist">
          <button type="button" role="tab"
                  data-action="top-tab" data-tab="inbound"
                  class="${activeTab === 'inbound' ? 'is-active' : ''}">Inbound</button>
          <button type="button" role="tab"
                  data-action="top-tab" data-tab="outbound"
                  class="${activeTab === 'outbound' ? 'is-active' : ''}">Outbound</button>
        </div>
      </div>
      <ol class="top-items-list">
        ${data.map((row) => topRow(row, maxQty)).join('')}
      </ol>
    </div>
  `;
}

function topRow({ displayName, quantity }, maxQty) {
  const fillPct = Math.round((quantity / maxQty) * 100);
  return `
    <li class="top-items-row">
      <div class="top-items-row-main">
        <span class="top-items-name">${escapeHtml(displayName)}</span>
        <span class="top-items-qty">${quantity.toLocaleString()} units</span>
      </div>
      <div class="top-items-bar">
        <div class="top-items-bar-fill" style="width: ${fillPct}%"></div>
      </div>
    </li>
  `;
}

// ─── Validity Top List (3-col simplified) ────────────────
function renderValidityListCard({ items }) {
  return `
    <div class="dashboard-card dashboard-validity">
      <div class="dashboard-card-header">
        <h2 class="h6 fw-bold mb-0">Validity Top List</h2>
        <a href="#/validity" class="small">View more →</a>
      </div>
      <table class="validity-table">
        <thead>
          <tr>
            <th>SKU Name</th>
            <th>Location</th>
            <th class="text-end">D-day</th>
          </tr>
        </thead>
        <tbody>
          ${items.map(validityRow).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function validityRow(row) {
  return `
    <tr>
      <td class="fw-semibold">${escapeHtml(row.displayName)}</td>
      <td class="text-muted small">${escapeHtml(row.zoneName)} / ${escapeHtml(row.sectionName)}</td>
      <td class="text-end">${ddayPill(row.daysRemaining, row.status)}</td>
    </tr>
  `;
}

function ddayPill(days, status) {
  const cls =
    status === 'expired'  ? 'dday-expired'  :
    status === 'critical' ? 'dday-critical' :
    status === 'warning'  ? 'dday-warning'  :
                            'dday-normal';
  const label = days < 0 ? 'Expired' : `D-${days}`;
  return `<span class="dday-pill ${cls}">${label}</span>`;
}

// ─── Stock Watchlist (3-col table) ───────────────────────
function renderWatchlistCard({ alertSummary, scopeSummary, topAttentionList }) {
  return `
    <div class="dashboard-card dashboard-watchlist">
      <div class="dashboard-card-header">
        <h2 class="h6 fw-bold mb-0">Stock Watchlist</h2>
        <a href="#/alerts?alertType=stock_shortage" class="small">View All →</a>
      </div>
      <div class="watchlist-summary">
        <span class="watchlist-summary-urgent">
          <span class="material-symbols-outlined">error</span>
          ${alertSummary.urgentCount} urgent
        </span>
        <span class="watchlist-summary-below">
          <span class="material-symbols-outlined">remove_circle</span>
          ${scopeSummary.belowBaselineCount} below standard
        </span>
      </div>
      <table class="watchlist-table">
        <thead>
          <tr>
            <th>SKU</th>
            <th class="text-end">Shortage</th>
            <th class="text-end">Status</th>
          </tr>
        </thead>
        <tbody>
          ${topAttentionList.map(watchlistRow).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function watchlistRow(row) {
  const shortage = row.standardQty - row.currentQty;
  const statusKey = row.stockStatus.replace(/_/g, '-');
  const statusText = row.stockStatus.replace(/_/g, ' ');
  return `
    <tr>
      <td class="fw-semibold">${escapeHtml(row.displayName)}</td>
      <td class="text-end watchlist-shortage">${shortage.toLocaleString()} short</td>
      <td class="text-end"><span class="badge bg-status-${statusKey}">${statusText}</span></td>
    </tr>
  `;
}

// ─── helpers ─────────────────────────────────────────────
function formatHM(ms) {
  if (!ms) return '—';
  const d = new Date(ms);
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
}

function pad2(n) {
  return n < 10 ? `0${n}` : `${n}`;
}

function escapeHtml(s) {
  if (s == null) return '';
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
