/**
 * ZoneDetailPage — 03-2 Zone Detail
 * ─────────────────────────────────────────────────────────────
 * Layout: docs/page_layout_outline.md §8 final Track1 adjustment + wireframe 03-2_zone_detail.png
 *
 * 화면 구조 (wireframe 정합):
 *   ┌─ Header (Zone breadcrumb) ───────────────────────────┐
 *   │ ┌─ Section Layout (grid) ───┬─ Selected Section ────┐│
 *   │ │ Sec-1 / Sec-2 / ...        │ name + status         ││
 *   │ │ tile: name, total_qty,     │ capacity bar          ││
 *   │ │       sku_count, color     │ SKU List (max 3)      ││
 *   │ │ click → 우측 panel 갱신    │ open_alert_count      ││
 *   │ └────────────────────────────┴───────────────────────┘│
 *   ├──────────────────────────────────────────────────────┤
 *   │ Recent Section Events (선택된 Section 기준)            │
 *   └──────────────────────────────────────────────────────┘
 *
 * 정책 (§8 final Track1 adjustment):
 *  - Section tile에 SKU 이름 X — `section_name / total_qty / sku_count / stock_status` 만
 *  - Color/badge는 backend stock_status enum 그대로
 *  - Empty section은 `total_qty === 0`이면 frontend가 derive
 *  - Tile click은 우측 패널만 갱신 — 03-3은 View Section Detail 명시 클릭
 *  - Section Capacity = sum(current_qty) / sum(standard_qty) (aggregate)
 *  - stock_status = worst SKU status (aggregate capacity 양호해도 critical SKU 표시)
 *  - Open Alerts는 count만 표시 (list 없음)
 *
 * URL: #/zone/detail?id=zone-A
 */

import { zoneStore } from '../../store/zoneStore.js';
import { getSectionLayout } from '../../constants/sectionLayout.js';

const ROOT_ID = 'zone-detail-root';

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

const STATUS_TILE_CLASS = {
  out_of_stock: 'section-tile-danger',
  critical:     'section-tile-danger',
  warning:      'section-tile-warning',
  watch:        'section-tile-info',
  normal:       'section-tile-normal',
  overstock:    'section-tile-overstock',
  empty:        'section-tile-empty',
};

export default function ZoneDetailPage({ params } = {}) {
  const zoneId = params?.id;
  let unsubStore = null;
  let clickHandler = null;

  return {
    html: `<section id="${ROOT_ID}" class="zone-detail-page"></section>`,

    mount() {
      if (!zoneId) {
        const root = document.getElementById(ROOT_ID);
        if (root) root.innerHTML = renderMissingZoneId();
        return;
      }

      unsubStore = zoneStore.subscribe(() => render(zoneId));
      render(zoneId);
      zoneStore.fetchSections(zoneId);

      const root = document.getElementById(ROOT_ID);
      clickHandler = (e) => {
        const tile = e.target.closest('[data-action="select-section"]');
        if (tile) {
          const sectionId = tile.dataset.sectionId;
          if (sectionId) zoneStore.selectSection(zoneId, sectionId);
          return;
        }
        const close = e.target.closest('[data-action="panel-close"]');
        if (close) {
          zoneStore.clearSelectedSection();
          return;
        }
      };
      root?.addEventListener('click', clickHandler);
    },

    destroy() {
      unsubStore?.();
      unsubStore = null;
      const root = document.getElementById(ROOT_ID);
      if (root && clickHandler) root.removeEventListener('click', clickHandler);
      clickHandler = null;
      zoneStore.reset();
    },
  };
}

function render(zoneId) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const { sections, sectionDetail } = zoneStore.getState();
  const selected = sectionDetail.sectionId ? sectionDetail.data : null;

  root.innerHTML = `
    <header class="zone-detail-header">
      <div>
        <nav class="zone-detail-breadcrumb">
          <a href="#/zone" class="text-muted">Zones</a>
          <span class="material-symbols-outlined">chevron_right</span>
          <span class="fw-semibold">${escapeHtml(zoneId)}</span>
        </nav>
        <h1 class="h3 fw-bold mb-0">Zone Detail</h1>
      </div>
      <span class="zone-detail-updated text-muted small">
        ${sections.receivedAt ? `Updated ${formatHM(sections.receivedAt)}` : ''}
      </span>
    </header>

    <div class="zone-detail-body ${selected ? 'with-panel' : ''}">
      <div class="zone-detail-main">
        ${renderSectionLayout(zoneId, sections, sectionDetail.sectionId)}
        ${renderRecentEvents(selected)}
      </div>
      ${selected ? renderSectionPanel(zoneId, selected, sectionDetail.isLoading) : ''}
    </div>
  `;
}

// ─── Section Layout (left main) ────────────────────────
function renderSectionLayout(zoneId, sectionsSlice, selectedSectionId) {
  const { isLoading, error, items } = sectionsSlice;

  if (error) {
    return `
      <article class="zone-detail-card">
        <div class="alert alert-danger m-0">
          <strong>Failed to load sections.</strong>
          <div class="small mt-1">${escapeHtml(error.message ?? 'Unknown error')}</div>
        </div>
      </article>
    `;
  }
  if (isLoading && items.length === 0) {
    return `
      <article class="zone-detail-card zone-detail-loading">
        <div class="spinner-border text-warning" role="status"></div>
        <span class="ms-2 text-muted">Loading sections…</span>
      </article>
    `;
  }

  const layout = getSectionLayout(zoneId);
  const itemMap = new Map(items.map((s) => [s.sectionId, s]));

  return `
    <article class="zone-detail-card">
      <header class="zone-detail-card-header">
        <h2 class="h6 fw-bold mb-0">${escapeHtml(zoneId)} Layout</h2>
        <div class="zone-detail-legend small text-muted">
          <span class="zone-detail-legend-dot zone-detail-legend-danger"></span> Critical
          <span class="zone-detail-legend-dot zone-detail-legend-warning ms-2"></span> Warning
          <span class="zone-detail-legend-dot zone-detail-legend-normal ms-2"></span> Normal
        </div>
      </header>

      <div class="zone-detail-grid" style="grid-template-columns: repeat(${layout.cols}, minmax(0, 1fr));">
        ${layout.sections.map((slot) => {
          const s = itemMap.get(slot.section_id);
          if (!s) return `
            <div class="section-tile section-tile-empty">
              <div class="section-tile-name">${escapeHtml(slot.section_id)}</div>
              <div class="section-tile-meta text-muted small">No data</div>
            </div>
          `;
          return renderSectionTile(s, selectedSectionId === s.sectionId);
        }).join('')}
      </div>
    </article>
  `;
}

function renderSectionTile(s, isSelected) {
  const status = (s.totalQty ?? 0) === 0 ? 'empty' : (s.stockStatus ?? 'normal');
  const tileCls = STATUS_TILE_CLASS[status] ?? '';
  return `
    <button type="button"
            class="section-tile ${tileCls} ${isSelected ? 'is-selected' : ''}"
            data-action="select-section"
            data-section-id="${escapeHtml(s.sectionId)}">
      <div class="section-tile-name">${escapeHtml(s.sectionName ?? s.sectionId)}</div>
      <div class="section-tile-qty">${(s.totalQty ?? 0).toLocaleString()} units</div>
      <div class="section-tile-meta">
        ${s.skuCount ?? 0} SKU${(s.skuCount ?? 0) === 1 ? '' : 's'}
        ${status !== 'empty' ? ` · <span class="badge ${STATUS_BADGE[status] ?? 'bg-secondary'} section-tile-status-badge">${STATUS_LABEL[status] ?? status}</span>` : ''}
      </div>
    </button>
  `;
}

// ─── Selected Section panel (right) ───────────────────
function renderSectionPanel(zoneId, detail, isLoading) {
  const badge = STATUS_BADGE[detail.stockStatus] ?? 'bg-secondary';
  const label = STATUS_LABEL[detail.stockStatus] ?? detail.stockStatus;
  const capacityPct = Math.round((detail.capacityRate ?? 0) * 100);
  const skus = (detail.skus ?? []).slice(0, 3);
  const sectionDetailHref = `#/zone/section?zone=${encodeURIComponent(zoneId)}&id=${encodeURIComponent(detail.sectionId)}`;

  return `
    <aside class="section-panel">
      <header class="section-panel-header">
        <div>
          <div class="section-panel-eyebrow">SELECTED SECTION</div>
          <h2 class="section-panel-title">${escapeHtml(detail.sectionName ?? detail.sectionId)}</h2>
        </div>
        <button type="button" class="btn-close" data-action="panel-close" aria-label="Close"></button>
      </header>

      <div class="section-panel-badges">
        <span class="badge ${badge}">${label}</span>
        ${detail.openAlertCount > 0
          ? `<span class="badge bg-danger ms-1">${detail.openAlertCount} open alert${detail.openAlertCount === 1 ? '' : 's'}</span>`
          : ''}
      </div>

      <div class="section-panel-capacity">
        <div class="section-panel-capacity-label small text-muted">Storage Capacity</div>
        <div class="section-panel-capacity-val">
          ${(detail.totalQty ?? 0).toLocaleString()} / ${(detail.standardQty ?? 0).toLocaleString()}
          <span class="text-muted small">(${capacityPct}%)</span>
        </div>
        <div class="section-panel-capacity-bar">
          <div class="section-panel-capacity-bar-fill" style="width: ${Math.min(capacityPct, 100)}%"></div>
        </div>
      </div>

      <div class="section-panel-skus">
        <div class="section-panel-skus-header small text-muted">SKUs (top ${skus.length})</div>
        ${skus.length === 0
          ? `<div class="text-muted small">No SKU in this section.</div>`
          : skus.map((sku) => {
              const skuBadge = STATUS_BADGE[sku.stockStatus] ?? 'bg-secondary';
              const skuLink = `#/inventory/sku-detail?id=${encodeURIComponent(sku.skuId)}`;
              return `
                <div class="section-panel-sku-row">
                  <a href="${skuLink}" class="section-panel-sku-name">${escapeHtml(sku.displayName ?? sku.skuId)}</a>
                  <span class="section-panel-sku-qty">${sku.currentQty ?? 0}</span>
                  <span class="badge ${skuBadge} section-panel-sku-badge">${STATUS_LABEL[sku.stockStatus] ?? sku.stockStatus}</span>
                </div>
              `;
            }).join('')}
      </div>

      <a href="${sectionDetailHref}" class="btn btn-warning section-panel-action">
        View Section Detail
        <span class="material-symbols-outlined ms-1">arrow_forward</span>
      </a>

      ${isLoading ? `<div class="text-muted small mt-2">Refreshing…</div>` : ''}
    </aside>
  `;
}

// ─── Recent Section Events ─────────────────────────────
function renderRecentEvents(detail) {
  // backend `/inventory/events?section_id=` 호출 — Phase 6 socket fan-out 시점에 정식 연결.
  // 우선 정적 안내 + Selected Section 표기만 (page_layout_outline §8 final adjustment).
  return `
    <article class="zone-detail-card zone-detail-events">
      <header class="zone-detail-card-header">
        <h2 class="h6 fw-bold mb-0">Recent Section Events</h2>
        <span class="text-muted small">
          ${detail
            ? `Selected: ${escapeHtml(detail.sectionName ?? detail.sectionId)}`
            : 'Select a section to view events'}
        </span>
      </header>
      ${detail
        ? `<div class="text-muted small">Section events feed will be wired when Phase 6 socket fan-out is enabled.</div>`
        : `<div class="text-muted small">—</div>`}
    </article>
  `;
}

function renderMissingZoneId() {
  return `
    <div class="alert alert-warning m-4">
      <strong>Zone not specified.</strong>
      <div class="small mt-1">Open this page from Zone Overview (<a href="#/zone">/zone</a>).</div>
    </div>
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
