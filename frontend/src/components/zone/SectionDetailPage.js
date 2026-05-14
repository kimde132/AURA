/**
 * SectionDetailPage — 03-3 Section Detail
 * ─────────────────────────────────────────────────────────────
 * Layout: docs/page_layout_outline.md §7 + §8 final adjustment
 *
 * 화면 구조 (layout outline §7 + Zone Detail panel과 일관성):
 *   ┌─ Header (breadcrumb + Zone Detail 복귀) ─────────────┐
 *   │ Section 메타 카드 (zone_name / section_name +        │
 *   │ status + Storage Capacity bar)                       │
 *   ├──────────────────────────────────────────────────────┤
 *   │ SKU List (full list — Zone Detail의 max 3 확장본)    │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Open Alerts count (Alert List로 link)                │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Recent Section Events (Phase 6 socket fan-out 자리)  │
 *   └──────────────────────────────────────────────────────┘
 *
 * 정책 (layout outline §7 + §8 정합):
 *  - Section 메타는 Zone Detail 우측 panel과 동일 schema, 좀 더 큰 영역
 *  - SKU List는 row click → 02-2 SKU Detail
 *  - Open Alerts는 count만 (list는 05 Alert List에서 section_id 필터로 진입)
 *  - Recent Events는 Phase 6 socket fan-out 시점에 정식 연결
 *
 * URL: #/zone/section?zone=zone-A&id=sec-A1
 */

import { zoneStore } from '../../store/zoneStore.js';

const ROOT_ID = 'section-detail-root';

const STATUS_BADGE = {
  out_of_stock: 'bg-danger',
  critical:     'bg-danger',
  warning:      'bg-warning text-dark',
  watch:        'bg-info text-dark',
  normal:       'bg-success',
  overstock:    'bg-secondary',
  empty:        'bg-light text-muted',
};

const STATUS_LABEL = {
  out_of_stock: 'Out of stock',
  critical:     'Critical',
  warning:      'Warning',
  watch:        'Watch',
  normal:       'Normal',
  overstock:    'Overstock',
  empty:        'Empty',
};

export default function SectionDetailPage({ params } = {}) {
  const zoneId    = params?.zone;
  const sectionId = params?.id;
  let unsubStore = null;

  return {
    html: `<section id="${ROOT_ID}" class="section-detail-page"></section>`,

    mount() {
      if (!zoneId || !sectionId) {
        const root = document.getElementById(ROOT_ID);
        if (root) root.innerHTML = renderMissingParams();
        return;
      }
      unsubStore = zoneStore.subscribe(() => render(zoneId, sectionId));
      render(zoneId, sectionId);
      zoneStore.selectSection(zoneId, sectionId);
    },

    destroy() {
      unsubStore?.();
      unsubStore = null;
      zoneStore.reset();
    },
  };
}

function render(zoneId, sectionId) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const { sectionDetail } = zoneStore.getState();
  const { isLoading, error, data } = sectionDetail;

  root.innerHTML = `
    <header class="section-detail-header">
      <nav class="section-detail-breadcrumb">
        <a href="#/zone" class="text-muted">Zones</a>
        <span class="material-symbols-outlined">chevron_right</span>
        <a href="#/zone/detail?id=${encodeURIComponent(zoneId)}" class="text-muted">${escapeHtml(zoneId)}</a>
        <span class="material-symbols-outlined">chevron_right</span>
        <span class="fw-semibold">${escapeHtml(sectionId)}</span>
      </nav>
      <h1 class="h3 fw-bold mb-0">Section Detail</h1>
    </header>

    ${error
      ? renderError(error)
      : isLoading && !data
        ? renderLoading()
        : data ? renderBody(zoneId, data) : ''}
  `;
}

function renderBody(zoneId, detail) {
  const badge = STATUS_BADGE[detail.stockStatus] ?? 'bg-secondary';
  const label = STATUS_LABEL[detail.stockStatus] ?? detail.stockStatus;
  const capacityPct = Math.round((detail.capacityRate ?? 0) * 100);
  const alertHref = `#/alerts?sectionId=${encodeURIComponent(detail.sectionId)}&zoneId=${encodeURIComponent(zoneId)}`;

  return `
    <article class="section-detail-meta">
      <div class="section-detail-meta-top">
        <div>
          <div class="section-detail-eyebrow">${escapeHtml(detail.zoneName ?? zoneId)}</div>
          <h2 class="section-detail-name">${escapeHtml(detail.sectionName ?? detail.sectionId)}</h2>
        </div>
        <span class="badge ${badge} section-detail-status-badge">${label}</span>
      </div>

      <div class="section-detail-capacity">
        <div class="section-detail-capacity-label small text-muted">Storage Capacity</div>
        <div class="section-detail-capacity-val">
          ${(detail.totalQty ?? 0).toLocaleString()} / ${(detail.standardQty ?? 0).toLocaleString()}
          <span class="text-muted small">(${capacityPct}%)</span>
        </div>
        <div class="section-detail-capacity-bar">
          <div class="section-detail-capacity-bar-fill" style="width: ${Math.min(capacityPct, 100)}%"></div>
        </div>
      </div>
    </article>

    <article class="section-detail-card">
      <header class="section-detail-card-header">
        <h2 class="h6 fw-bold mb-0">SKUs in this Section</h2>
        <span class="text-muted small">${detail.skus?.length ?? 0} item${(detail.skus?.length ?? 0) === 1 ? '' : 's'}</span>
      </header>
      ${renderSkuList(detail.skus ?? [])}
    </article>

    <article class="section-detail-card">
      <header class="section-detail-card-header">
        <h2 class="h6 fw-bold mb-0">Open Alerts</h2>
        ${detail.openAlertCount > 0
          ? `<a href="${alertHref}" class="section-detail-card-link">View ${detail.openAlertCount} in Alert List →</a>`
          : ''}
      </header>
      ${detail.openAlertCount > 0
        ? `<div class="section-detail-alert-count">
            <span class="badge bg-danger section-detail-alert-badge">${detail.openAlertCount}</span>
            <span class="text-muted small">pending or in-process alert${detail.openAlertCount === 1 ? '' : 's'} for this Section.</span>
          </div>`
        : `<div class="text-muted small">No open alerts for this Section.</div>`}
    </article>

    <article class="section-detail-card">
      <header class="section-detail-card-header">
        <h2 class="h6 fw-bold mb-0">Recent Section Events</h2>
        <span class="text-muted small">Phase 6 socket fan-out 시점 연결 예정</span>
      </header>
      <div class="text-muted small">
        Section 단위 events feed (<code>/inventory/events?section_id=...</code>)는 Phase 6 실시간 push와 함께 본 카드로 fan-out 됩니다.
      </div>
    </article>
  `;
}

function renderSkuList(skus) {
  if (skus.length === 0) {
    return `<div class="text-muted small">No SKU in this Section.</div>`;
  }
  return `
    <table class="section-detail-sku-table">
      <thead>
        <tr>
          <th>SKU</th>
          <th class="text-end">Current Qty</th>
          <th class="text-end">Standard Qty</th>
          <th class="text-end">Capacity</th>
          <th>Status</th>
          <th>FEFO</th>
        </tr>
      </thead>
      <tbody>
        ${skus.map(renderSkuRow).join('')}
      </tbody>
    </table>
  `;
}

function renderSkuRow(sku) {
  const badge = STATUS_BADGE[sku.stockStatus] ?? 'bg-secondary';
  const label = STATUS_LABEL[sku.stockStatus] ?? sku.stockStatus;
  const capacityPct = Math.round((sku.capacityRate ?? 0) * 100);
  const skuLink = `#/inventory/sku-detail?id=${encodeURIComponent(sku.skuId)}`;
  return `
    <tr>
      <td>
        <a href="${skuLink}" class="section-detail-sku-link fw-semibold">${escapeHtml(sku.displayName ?? sku.skuId)}</a>
        <div class="text-muted small">${escapeHtml(sku.skuId ?? '')}</div>
      </td>
      <td class="text-end">${(sku.currentQty ?? 0).toLocaleString()}</td>
      <td class="text-end">${(sku.standardQty ?? 0).toLocaleString()}</td>
      <td class="text-end">${capacityPct}%</td>
      <td><span class="badge ${badge}">${label}</span></td>
      <td class="small text-muted">${escapeHtml(sku.fefoStatus ?? '—')}</td>
    </tr>
  `;
}

function renderLoading() {
  return `
    <div class="section-detail-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">Loading section…</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4">
      <strong>Failed to load section.</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? 'Unknown error')}</div>
    </div>
  `;
}

function renderMissingParams() {
  return `
    <div class="alert alert-warning m-4">
      <strong>Section not specified.</strong>
      <div class="small mt-1">URL에 <code>?zone=...&id=...</code> 가 필요합니다. Zone Detail에서 진입하세요.</div>
    </div>
  `;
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
