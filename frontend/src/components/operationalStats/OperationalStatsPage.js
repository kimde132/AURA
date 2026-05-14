/**
 * OperationalStatsPage — 07 Operational Stats
 * ─────────────────────────────────────────────────────────────
 * Layout: docs/page_layout_outline.md §12 + Track 1 §66 + wireframes/07_operational_stats.png
 *
 * 화면 구조 (wireframe 정합):
 *   ┌─ Header (title + Period selector + Zone dropdown) ────┐
 *   │ ┌─ Operational Signals ─────────────────┐ ┌─ Refill ──┐│
 *   │ │ TOP PICKED + FEFO WATCH + LIVE FEED   │ ├─ PO ──────┤│
 *   │ └───────────────────────────────────────┘ └─ Inv Acc ─┘│
 *   ├──────────────────────────────────────────────────────┤
 *   │ KPI Trend (Last 7 Days) — Chart.js Phase 5 placeholder│
 *   ├──────────────────────────────────────────────────────┤
 *   │ ┌─ SKU Consumption ──┬─ Zone Activity ──┐             │
 *   │ │ Top 5 rank bars    │ Zone/Access/...  │             │
 *   │ └────────────────────┴──────────────────┘             │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Recent Operational Events                             │
 *   └──────────────────────────────────────────────────────┘
 *
 * 정책 정합 (wireframe + Track 1 §66):
 *  - Period selector: Today / 7 Days / 30 Days / Month
 *  - Zone dropdown: All Zones / 개별 zone (backend `zone_id` query 지원 endpoint만 영향)
 *  - Zone Activity CONFIRMED → **Confirm Rate** (confirmed_count / access_count, 소수점 1자리)
 *  - AVG DWELL: 60초 미만 `42s` / 60초 이상 `1m 20s`
 *  - Top Picked: `420 picks` / SKU Consumption: `1,240 units`
 *  - Compliance Rate / Inventory Accuracy: 소수점 1자리 %
 *  - Create Purchase Order: button-only placeholder (`API Offline` 배지 — MVP 외부 PO API 미연동)
 *  - LIVE FEED 배지: Phase 6 socket 활성 시 의미 활성. MVP는 정적 표기.
 *  - KPI Trend chart: Chart.js Phase 5 도입 대상 — 현재 raw 값 표로 표시
 */

import { operationalStatsStore } from '../../store/operationalStatsStore.js';

const ROOT_ID = 'operational-stats-root';

const PERIOD_OPTIONS = [
  { value: 'today', label: 'Today'   },
  { value: '7d',    label: '7 Days'  },
  { value: '30d',   label: '30 Days' },
  { value: 'month', label: 'Month'   },
];

export default function OperationalStatsPage() {
  let period = 'today';
  let zoneFilter = 'all';

  let unsubStore   = null;
  let clickHandler = null;
  let changeHandler = null;

  function buildParams() {
    const q = { period };
    if (zoneFilter !== 'all') q.zone_id = zoneFilter;
    return q;
  }

  function refetch() {
    operationalStatsStore.fetchSummary(buildParams());
  }

  function rerender() {
    render(operationalStatsStore.getState(), { period, zoneFilter });
  }

  return {
    html: `<section id="${ROOT_ID}" class="op-stats-page"></section>`,

    mount() {
      unsubStore = operationalStatsStore.subscribe(rerender);
      rerender();

      const root = document.getElementById(ROOT_ID);

      clickHandler = (e) => {
        const periodBtn = e.target.closest('[data-action="period"]');
        if (periodBtn) {
          const next = periodBtn.dataset.period;
          if (next && next !== period) {
            period = next;
            refetch();
          }
          return;
        }
        const poBtn = e.target.closest('[data-action="create-po"]');
        if (poBtn) {
          window.alert('Purchase Order API integration is not ready yet (MVP placeholder).');
          return;
        }
        const refillBtn = e.target.closest('[data-action="refill-requests"]');
        if (refillBtn) {
          window.alert('Refill Requests inbox is not implemented yet (Post-MVP).');
          return;
        }
      };
      root?.addEventListener('click', clickHandler);

      changeHandler = (e) => {
        const zoneSel = e.target.closest('[data-action="zone-filter"]');
        if (zoneSel) {
          zoneFilter = zoneSel.value;
          refetch();
          return;
        }
      };
      root?.addEventListener('change', changeHandler);

      refetch();
    },

    destroy() {
      unsubStore?.();
      unsubStore = null;
      const root = document.getElementById(ROOT_ID);
      if (root && clickHandler)  root.removeEventListener('click',  clickHandler);
      if (root && changeHandler) root.removeEventListener('change', changeHandler);
      clickHandler = changeHandler = null;
      operationalStatsStore.reset();
    },
  };
}

// ─── render ──────────────────────────────────────────────
function render(state, ctx) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const { isLoading, error, data, receivedAt } = state;

  root.innerHTML = `
    <header class="op-stats-header">
      <h1 class="h3 fw-bold mb-0">Operational Stats</h1>
      <div class="op-stats-controls">
        ${renderPeriodSelector(ctx.period)}
        ${renderZoneFilter(ctx.zoneFilter, data?.zoneAccess?.items ?? [])}
      </div>
    </header>

    ${error
      ? renderError(error)
      : isLoading && !data
        ? renderLoading()
        : data ? renderBody(data, receivedAt) : ''}
  `;
}

function renderPeriodSelector(period) {
  return `
    <div class="op-stats-period">
      ${PERIOD_OPTIONS.map((o) => `
        <button type="button" class="op-stats-period-btn ${o.value === period ? 'is-active' : ''}"
                data-action="period" data-period="${o.value}">${o.label}</button>
      `).join('')}
    </div>
  `;
}

function renderZoneFilter(value, zones) {
  const opts = [
    { zoneId: 'all', zoneName: 'All Zones' },
    ...zones.map((z) => ({ zoneId: z.zoneId, zoneName: z.zoneName })),
  ];
  return `
    <select data-action="zone-filter" class="form-select op-stats-zone-filter" aria-label="Zone filter">
      ${opts.map((z) => `
        <option value="${escapeHtml(z.zoneId)}" ${z.zoneId === value ? 'selected' : ''}>${escapeHtml(z.zoneName)}</option>
      `).join('')}
    </select>
  `;
}

function renderLoading() {
  return `
    <div class="op-stats-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">Loading operational stats…</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4" role="alert">
      <strong>Failed to load operational stats.</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? 'Unknown error')}</div>
    </div>
  `;
}

function renderBody(data, receivedAt) {
  return `
    <div class="op-stats-top-row">
      <div class="op-stats-signals-col">
        ${renderOperationalSignals(data.stats, data.outboundFrequency)}
      </div>
      <div class="op-stats-side-col">
        ${renderSideCard('inventory_2',   'Refill Requests',        'View field refill requests', 'refill-requests', null)}
        ${renderSideCard('shopping_cart', 'Create Purchase Order',  'API Offline',                'create-po',       'API Offline')}
        ${renderInventoryAccuracyCard(data.stats)}
      </div>
    </div>

    ${renderKpiTrendCard(data.kpi)}

    <div class="op-stats-bottom-row">
      ${renderSkuConsumption(data.consumption)}
      ${renderZoneActivity(data.zoneAccess)}
    </div>

    ${renderRecentEvents(data.events)}

    ${receivedAt ? `<div class="op-stats-footer text-muted small">Updated ${formatHM(receivedAt)}</div>` : ''}
  `;
}

// ─── Operational Signals (Top Picked + FEFO Watch + LIVE FEED) ─────
function renderOperationalSignals(stats, outboundFreq) {
  const top = (outboundFreq?.items ?? []).slice(0, 3);
  const fefo = stats?.fefoWatch ?? {};
  const issue = fefo.latestIssue ?? {};
  const compliancePct = fefo.complianceRate != null
    ? `${(fefo.complianceRate * 100).toFixed(1)}%` : '—';
  const barWidth = fefo.complianceRate != null
    ? Math.round(fefo.complianceRate * 100) : 0;

  return `
    <article class="op-stats-card op-stats-signals">
      <header class="op-stats-signals-header">
        <h2 class="h6 fw-bold mb-0">
          <span class="material-symbols-outlined">graphic_eq</span>
          Operational Signals
        </h2>
        <span class="op-stats-live-badge">LIVE FEED</span>
      </header>

      <div class="op-stats-signals-body">
        <div class="op-stats-signals-left">
          <div class="op-stats-signals-section-label">TOP PICKED SKUS</div>
          ${top.length === 0
            ? `<div class="text-muted small">No data.</div>`
            : top.map((row) => `
                <div class="op-stats-top-row-item">
                  <span class="op-stats-top-row-name">${escapeHtml(row.displayName ?? row.skuId)}</span>
                  <span class="op-stats-top-row-picks">${(row.picks ?? 0).toLocaleString()} picks</span>
                </div>
              `).join('')}
        </div>

        <div class="op-stats-signals-right">
          <div class="op-stats-signals-section-label">FEFO WATCH</div>
          <div class="op-stats-fefo-rate-row">
            <span class="op-stats-fefo-rate-label">Compliance Rate</span>
            <span class="op-stats-fefo-rate-value">${compliancePct}</span>
          </div>
          <div class="op-stats-fefo-rate-bar">
            <div class="op-stats-fefo-rate-bar-fill" style="width: ${barWidth}%"></div>
          </div>
          <div class="op-stats-fefo-detail-row">
            <div class="op-stats-fefo-chip op-stats-fefo-chip-violations">
              <span class="op-stats-fefo-chip-label">VIOLATIONS</span>
              <span class="op-stats-fefo-chip-value">${fefo.violations ?? 0}</span>
            </div>
            <div class="op-stats-fefo-chip">
              <span class="op-stats-fefo-chip-label">LATEST ISSUE</span>
              <span class="op-stats-fefo-chip-value">
                ${escapeHtml(issue.skuId ?? '—')}
                ${issue.zoneName ? `<span class="op-stats-fefo-chip-zone">${escapeHtml(issue.zoneName)}</span>` : ''}
              </span>
            </div>
          </div>
        </div>
      </div>
    </article>
  `;
}

// ─── Side cards (Refill / PO / Inventory Accuracy) ─────
function renderSideCard(icon, title, subtitle, action, badge) {
  return `
    <button type="button" class="op-stats-side-card" data-action="${action}">
      <span class="material-symbols-outlined op-stats-side-icon">${icon}</span>
      <div class="op-stats-side-text">
        <div class="op-stats-side-title">${escapeHtml(title)}</div>
        <div class="op-stats-side-subtitle">${escapeHtml(subtitle)}</div>
      </div>
      ${badge
        ? `<span class="op-stats-side-badge">${escapeHtml(badge)}</span>`
        : `<span class="material-symbols-outlined op-stats-side-chevron">chevron_right</span>`}
    </button>
  `;
}

function renderInventoryAccuracyCard(stats) {
  const accuracy = stats?.inventoryAccuracy != null
    ? `${(stats.inventoryAccuracy * 100).toFixed(1)}%` : '—';
  return `
    <div class="op-stats-side-card op-stats-side-card-static">
      <span class="material-symbols-outlined op-stats-side-icon">inventory_2</span>
      <div class="op-stats-side-text">
        <div class="op-stats-side-title">Inventory Accuracy</div>
        <div class="op-stats-side-subtitle">Real-time KPI</div>
      </div>
      <span class="op-stats-side-value">${accuracy}</span>
    </div>
  `;
}

// ─── KPI Trend (Chart.js Phase 5 placeholder) ──────────
function renderKpiTrendCard(kpi) {
  const days = kpi?.days ?? [];
  return `
    <article class="op-stats-card op-stats-kpi-trend">
      <header class="op-stats-kpi-trend-header">
        <h2 class="h6 fw-bold mb-0">KPI Trend <span class="text-muted small fw-normal">(Last 7 Days)</span></h2>
        <div class="op-stats-kpi-trend-legend">
          <span class="op-stats-legend-dot op-stats-legend-accuracy"></span> INVENTORY ACCURACY
          <span class="op-stats-legend-dot op-stats-legend-fefo ms-3"></span> FEFO COMPLIANCE
        </div>
      </header>
      <div class="op-stats-kpi-trend-placeholder">
        <div class="op-stats-kpi-trend-note">
          <span class="material-symbols-outlined">show_chart</span>
          Chart.js 도입은 Phase 5 — 현재는 일별 raw 값 표시
        </div>
        <table class="op-stats-kpi-trend-table">
          <thead>
            <tr>
              <th>Day</th>
              ${days.map((d) => `<th>${escapeHtml(d.label)}</th>`).join('')}
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>Accuracy</th>
              ${days.map((d) => `<td>${d.inventoryAccuracy != null ? (d.inventoryAccuracy * 100).toFixed(1) + '%' : '—'}</td>`).join('')}
            </tr>
            <tr>
              <th>FEFO</th>
              ${days.map((d) => `<td>${d.fefoCompliance != null ? (d.fefoCompliance * 100).toFixed(1) + '%' : '—'}</td>`).join('')}
            </tr>
          </tbody>
        </table>
      </div>
    </article>
  `;
}

// ─── SKU Consumption ────────────────────────────────────
function renderSkuConsumption(consumption) {
  const items = consumption?.items ?? [];
  const max = items.reduce((m, x) => Math.max(m, x.consumedUnits ?? 0), 0) || 1;

  return `
    <article class="op-stats-card op-stats-consumption">
      <header><h2 class="h6 fw-bold mb-3">SKU Consumption</h2></header>
      ${items.length === 0
        ? `<div class="text-muted small">No data.</div>`
        : items.map((row) => `
            <div class="op-stats-consumption-row">
              <div class="op-stats-consumption-rank">${row.rank ?? ''}</div>
              <div class="op-stats-consumption-body">
                <div class="op-stats-consumption-name">${escapeHtml(row.displayName ?? row.skuId)}</div>
                <div class="op-stats-consumption-bar">
                  <div class="op-stats-consumption-bar-fill"
                       style="width: ${Math.round((row.consumedUnits ?? 0) / max * 100)}%"></div>
                </div>
              </div>
              <div class="op-stats-consumption-units">${(row.consumedUnits ?? 0).toLocaleString()} <span class="text-muted small">units</span></div>
            </div>
          `).join('')}
    </article>
  `;
}

// ─── Zone Activity (CONFIRMED → Confirm Rate derive) ───
function renderZoneActivity(zoneAccess) {
  const items = zoneAccess?.items ?? [];

  return `
    <article class="op-stats-card op-stats-zone-activity">
      <header class="op-stats-zone-activity-header">
        <h2 class="h6 fw-bold mb-0">Zone Activity</h2>
        <a href="#/zone" class="op-stats-zone-activity-link">Full Heatmap →</a>
      </header>
      ${items.length === 0
        ? `<div class="text-muted small">No data.</div>`
        : `
          <table class="op-stats-zone-table">
            <thead>
              <tr>
                <th>Zone</th>
                <th class="text-end">Access Count</th>
                <th class="text-end">Confirm Rate</th>
                <th class="text-end">Avg Dwell</th>
              </tr>
            </thead>
            <tbody>
              ${items.map((z) => {
                const access = z.accessCount ?? 0;
                const confirmed = z.confirmedCount ?? 0;
                const rate = access > 0 ? (confirmed / access * 100) : 0;
                const dwell = formatDwell(z.avgDwellTimeSec ?? 0);
                const rateCls = rate >= 95 ? 'is-good' : rate >= 80 ? 'is-watch' : 'is-bad';
                return `
                  <tr>
                    <td>${escapeHtml(z.zoneName ?? z.zoneId)}</td>
                    <td class="text-end">${access.toLocaleString()}</td>
                    <td class="text-end op-stats-confirm-rate ${rateCls}">${rate.toFixed(1)}%</td>
                    <td class="text-end">${dwell}</td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        `}
    </article>
  `;
}

// ─── Recent Operational Events ─────────────────────────
function renderRecentEvents(events) {
  const items = events?.items ?? [];
  return `
    <article class="op-stats-card op-stats-events">
      <header><h2 class="h6 fw-bold mb-3">Recent Operational Events</h2></header>
      ${items.length === 0
        ? `<div class="text-muted small">No events.</div>`
        : `
          <ul class="op-stats-events-list">
            ${items.map((ev) => `
              <li class="op-stats-events-item">
                <span class="op-stats-events-type op-stats-events-type-${escapeHtml(ev.eventType ?? 'default')}">${escapeHtml(eventTypeLabel(ev.eventType))}</span>
                <span class="op-stats-events-msg">${escapeHtml(ev.message ?? '')}</span>
                <span class="op-stats-events-time text-muted small">${formatRelative(ev.occurredAt)}</span>
              </li>
            `).join('')}
          </ul>
        `}
    </article>
  `;
}

function eventTypeLabel(t) {
  return ({
    fefo_violation: 'FEFO Violation',
    low_stock:      'Low Stock',
    replenishment:  'Replenishment',
    picking:        'Picking',
    scan_failure:   'Scan Failure',
  })[t] ?? (t ?? 'Event');
}

// ─── helpers ────────────────────────────────────────────
function formatDwell(sec) {
  if (sec == null) return '—';
  if (sec < 60) return `${sec}s`;
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return s === 0 ? `${m}m` : `${m}m ${s}s`;
}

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
  return `${Math.floor(hr / 24)}일 전`;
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
