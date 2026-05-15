/**
 * ZoneOverviewPage — 03-1 Zone Overview - All Zones
 * ─────────────────────────────────────────────────────────────
 * Layout: docs/page_layout_outline.md §8 (03-1) + §8 final lower-list decision
 *
 * 화면 구조 (layout outline §8):
 *   ┌─ Header (title + Updated) ────────────────────────────┐
 *   │ Zone 카드 그리드                                      │
 *   │  ├─ Zone name / status / below_standard / sections    │
 *   │  └─ 카드 click → 03-2 Zone Detail (?zone=X)           │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Cross-Zone Attention List (Dashboard top_attention 재사용 |
 *   │   별도 endpoint 없음 — backend_zone_request.md §7)    │
 *   └──────────────────────────────────────────────────────┘
 *
 * 정책 (§8 final adjustment):
 *  - Zone 카드는 정적인 색 시그널 — border/icon/tint. alarm 스타일 X (pending §3.8)
 *  - Cross-Zone Attention List는 최대 5행 (more는 03-2 진입)
 *  - 모든 SKU 나열 X — 조치 필요 항목만
 */

import { zoneStore } from '../../store/zoneStore.js';
import { dashboardStore } from '../../store/dashboardStore.js';
import { appStore } from '../../store/appStore.js';
import { scopeStatusStore } from '../../store/scopeStatusStore.js';
import { t } from '../../core/i18n/index.js';

const ROOT_ID = 'zone-overview-root';

const STATUS_BADGE = {
  out_of_stock: 'bg-danger',
  critical:     'bg-danger',
  warning:      'bg-warning text-dark',
  watch:        'bg-info text-dark',
  normal:       'bg-success',
  overstock:    'bg-secondary',
};

const STATUS_TINT = {
  out_of_stock: 'zone-card-tint-danger',
  critical:     'zone-card-tint-danger',
  warning:      'zone-card-tint-warning',
  watch:        'zone-card-tint-info',
  normal:       'zone-card-tint-normal',
  overstock:    'zone-card-tint-overstock',
};

// status label은 i18n inventory.status.* 사용 (lang 변경 시 자동 번역).

export default function ZoneOverviewPage() {
  let unsubZone      = null;
  let unsubDashboard = null;
  let unsubApp       = null;
  let unsubScope     = null;

  return {
    html: `<section id="${ROOT_ID}" class="zone-overview-page"></section>`,

    mount() {
      unsubZone = zoneStore.subscribe(rerender);
      unsubDashboard = dashboardStore.subscribe(rerender);
      unsubApp = appStore.subscribe(rerender);   // lang 변경 자동 리렌더
      unsubScope = scopeStatusStore.subscribe(rerender);   // hidden pending alert overlay
      rerender();

      // 03-1 데이터: zone overview + dashboard capacity(top_attention_list) + scope status (hidden alerts)
      zoneStore.fetchOverview();
      if (!dashboardStore.getState().data) {
        dashboardStore.fetchSummary();
      }
      scopeStatusStore.refresh();
    },

    destroy() {
      unsubZone?.();
      unsubDashboard?.();
      unsubApp?.();
      unsubScope?.();
      unsubZone = unsubDashboard = unsubApp = unsubScope = null;
      zoneStore.reset();
    },
  };
}

function rerender() {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const overview = zoneStore.getState().overview;
  const dashboard = dashboardStore.getState();
  const attentionList = dashboard.data?.capacity?.topAttentionList ?? [];

  root.innerHTML = `
    <header class="zone-overview-header">
      <div>
        <h1 class="h3 fw-bold mb-1">${escapeHtml(t('zoneOverview.title'))}</h1>
        <p class="text-muted small mb-0">${escapeHtml(t('zoneOverview.subtitle'))}</p>
      </div>
      <span class="zone-overview-updated text-muted small">
        ${overview.receivedAt ? `${escapeHtml(t('header.updated'))} ${formatHM(overview.receivedAt)}` : ''}
      </span>
    </header>

    ${overview.error
      ? renderError(overview.error)
      : overview.isLoading && overview.zones.length === 0
        ? renderLoading()
        : renderZoneGrid(overview.zones)}

    ${renderAttentionList(attentionList, dashboard.isLoading, dashboard.error)}
  `;
}

function renderLoading() {
  return `
    <div class="zone-overview-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">${escapeHtml(t('zoneOverview.loading'))}</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4" role="alert">
      <strong>${escapeHtml(t('zoneOverview.errorTitle'))}</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? t('common.error'))}</div>
    </div>
  `;
}

// ─── Zone 카드 그리드 ───────────────────────────────────
function renderZoneGrid(zones) {
  if (zones.length === 0) {
    return `<div class="zone-overview-empty text-muted text-center py-5">${escapeHtml(t('zoneOverview.empty'))}</div>`;
  }
  return `
    <div class="zone-overview-grid">
      ${zones.map(renderZoneCard).join('')}
    </div>
  `;
}

function renderZoneCard(z) {
  const badge = STATUS_BADGE[z.status] ?? 'bg-secondary';
  const label = t('inventory.status.' + z.status);
  const tint  = STATUS_TINT[z.status]  ?? '';
  const detailHref = `#/zone/detail?id=${encodeURIComponent(z.zoneId)}`;
  // hidden pending alert overlay — scopeStatusStore (5.7)
  const hiddenCount = scopeStatusStore.getState().byZone[z.zoneId]?.count ?? 0;
  const overlayCls = hiddenCount > 0 ? ' has-hidden-pending' : '';
  return `
    <a href="${detailHref}" class="zone-card ${tint}${overlayCls}">
      <header class="zone-card-header">
        <h2 class="zone-card-title">${escapeHtml(z.zoneName ?? z.zoneId)}</h2>
        <span class="badge ${badge}">${escapeHtml(label)}</span>
      </header>
      <div class="zone-card-stats">
        <div class="zone-card-stat">
          <div class="zone-card-stat-label">${escapeHtml(t('zoneOverview.card.sections'))}</div>
          <div class="zone-card-stat-value">${z.sectionCount ?? 0}</div>
        </div>
        <div class="zone-card-stat">
          <div class="zone-card-stat-label">${escapeHtml(t('zoneOverview.card.lowStock'))}</div>
          <div class="zone-card-stat-value">${z.lowStockSectionCount ?? 0}</div>
        </div>
        <div class="zone-card-stat">
          <div class="zone-card-stat-label">${escapeHtml(t('zoneOverview.card.belowStandard'))}</div>
          <div class="zone-card-stat-value">${z.belowStandardSkuCount ?? 0}</div>
        </div>
      </div>
      <footer class="zone-card-footer text-muted small">
        ${escapeHtml(t('zoneOverview.viewZone'))} <span class="material-symbols-outlined">arrow_forward</span>
      </footer>
    </a>
  `;
}

// ─── Cross-Zone Attention List (Dashboard 재사용) ──────
function renderAttentionList(items, isLoading, error) {
  return `
    <section class="zone-overview-attention">
      <header class="zone-overview-attention-header">
        <h2 class="h6 fw-bold mb-0">${escapeHtml(t('zoneOverview.attention.title'))}</h2>
        <span class="text-muted small">${escapeHtml(t('zoneOverview.attention.subtitle'))}</span>
      </header>
      ${error
        ? `<div class="text-muted small">${escapeHtml(t('zoneOverview.attention.loadError'))}</div>`
        : isLoading && items.length === 0
          ? `<div class="text-muted small">${escapeHtml(t('zoneOverview.attention.loading'))}</div>`
          : renderAttentionTable(items)}
    </section>
  `;
}

function renderAttentionTable(items) {
  if (!items || items.length === 0) {
    return `<div class="text-muted small">${escapeHtml(t('zoneOverview.attention.empty'))}</div>`;
  }
  const shown = items.slice(0, 5);
  return `
    <table class="zone-overview-attention-table">
      <thead>
        <tr>
          <th>${escapeHtml(t('zoneOverview.attention.col.sku'))}</th>
          <th class="text-end">${escapeHtml(t('zoneOverview.attention.col.qty'))}</th>
          <th class="text-end">${escapeHtml(t('zoneOverview.attention.col.capacity'))}</th>
          <th>${escapeHtml(t('zoneOverview.attention.col.location'))}</th>
          <th>${escapeHtml(t('zoneOverview.attention.col.status'))}</th>
        </tr>
      </thead>
      <tbody>
        ${shown.map(renderAttentionRow).join('')}
      </tbody>
    </table>
  `;
}

function renderAttentionRow(row) {
  const badge = STATUS_BADGE[row.stockStatus] ?? 'bg-secondary';
  const label = t('inventory.status.' + row.stockStatus);
  const capacityPct = Math.round((row.capacityRate ?? 0) * 100);
  const skuLink = `#/inventory/sku-detail?id=${encodeURIComponent(row.skuId)}`;
  const sectionLink = row.sectionId ? `#/zone/section?zone=${encodeURIComponent(row.zoneId)}&id=${encodeURIComponent(row.sectionId)}` : null;
  return `
    <tr>
      <td>
        <a href="${skuLink}" class="zone-overview-link">${escapeHtml(row.displayName ?? row.skuId)}</a>
        <div class="text-muted small">${escapeHtml(row.skuId)}</div>
      </td>
      <td class="text-end">${row.currentQty ?? 0} / ${row.standardQty ?? 0}</td>
      <td class="text-end">${capacityPct}%</td>
      <td>
        ${sectionLink
          ? `<a href="${sectionLink}" class="zone-overview-link">${escapeHtml(row.zoneName ?? row.zoneId)} / ${escapeHtml(row.sectionName ?? row.sectionId)}</a>`
          : `<span class="text-muted small">${escapeHtml(row.zoneName ?? '—')}</span>`}
      </td>
      <td><span class="badge ${badge}">${escapeHtml(label)}</span></td>
    </tr>
  `;
}

// ─── helpers ────────────────────────────────────────────
function formatHM(ms) {
  if (!ms) return '—';
  const d = new Date(ms);
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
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
