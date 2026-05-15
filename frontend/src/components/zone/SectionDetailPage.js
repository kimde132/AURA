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
import { appStore } from '../../store/appStore.js';
import { t, tf } from '../../core/i18n/index.js';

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

// status label은 i18n inventory.status.* 사용 (lang 변경 시 자동 번역).

export default function SectionDetailPage({ params } = {}) {
  const zoneId    = params?.zone;
  const sectionId = params?.id;
  let unsubStore = null;
  let unsubApp   = null;

  return {
    html: `<section id="${ROOT_ID}" class="section-detail-page"></section>`,

    mount() {
      if (!zoneId || !sectionId) {
        const root = document.getElementById(ROOT_ID);
        if (root) root.innerHTML = renderMissingParams();
        return;
      }
      unsubStore = zoneStore.subscribe(() => render(zoneId, sectionId));
      unsubApp   = appStore.subscribe(() => render(zoneId, sectionId));   // lang 변경 자동 리렌더
      render(zoneId, sectionId);
      zoneStore.selectSection(zoneId, sectionId);
    },

    destroy() {
      unsubStore?.();
      unsubApp?.();
      unsubStore = unsubApp = null;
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
        <a href="#/zone" class="text-muted">${escapeHtml(t('zoneDetail.breadcrumbZones'))}</a>
        <span class="material-symbols-outlined">chevron_right</span>
        <a href="#/zone/detail?id=${encodeURIComponent(zoneId)}" class="text-muted">${escapeHtml(zoneId)}</a>
        <span class="material-symbols-outlined">chevron_right</span>
        <span class="fw-semibold">${escapeHtml(sectionId)}</span>
      </nav>
      <h1 class="h3 fw-bold mb-0">${escapeHtml(t('sectionDetail.title'))}</h1>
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
  const label = t('inventory.status.' + detail.stockStatus);
  const capacityPct = Math.round((detail.capacityRate ?? 0) * 100);
  const alertHref = `#/alerts?sectionId=${encodeURIComponent(detail.sectionId)}&zoneId=${encodeURIComponent(zoneId)}`;
  const skuCount = detail.skus?.length ?? 0;
  const itemLabel = skuCount === 1
    ? tf('sectionDetail.skus.itemOne',   { n: skuCount })
    : tf('sectionDetail.skus.itemOther', { n: skuCount });
  const openAlertText = detail.openAlertCount === 1
    ? t('sectionDetail.openAlerts.pendingOne')
    : t('sectionDetail.openAlerts.pendingOther');

  return `
    <article class="section-detail-meta">
      <div class="section-detail-meta-top">
        <div>
          <div class="section-detail-eyebrow">${escapeHtml(detail.zoneName ?? zoneId)}</div>
          <h2 class="section-detail-name">${escapeHtml(detail.sectionName ?? detail.sectionId)}</h2>
        </div>
        <span class="badge ${badge} section-detail-status-badge">${escapeHtml(label)}</span>
      </div>

      <div class="section-detail-capacity">
        <div class="section-detail-capacity-label small text-muted">${escapeHtml(t('sectionDetail.capacity'))}</div>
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
        <h2 class="h6 fw-bold mb-0">${escapeHtml(t('sectionDetail.skus.title'))}</h2>
        <span class="text-muted small">${escapeHtml(itemLabel)}</span>
      </header>
      ${renderSkuList(detail.skus ?? [])}
    </article>

    <article class="section-detail-card">
      <header class="section-detail-card-header">
        <h2 class="h6 fw-bold mb-0">${escapeHtml(t('sectionDetail.openAlerts.title'))}</h2>
        ${detail.openAlertCount > 0
          ? `<a href="${alertHref}" class="section-detail-card-link">${escapeHtml(tf('sectionDetail.openAlerts.viewLink', { n: detail.openAlertCount }))}</a>`
          : ''}
      </header>
      ${detail.openAlertCount > 0
        ? `<div class="section-detail-alert-count">
            <span class="badge bg-danger section-detail-alert-badge">${detail.openAlertCount}</span>
            <span class="text-muted small">${escapeHtml(openAlertText)}</span>
          </div>`
        : `<div class="text-muted small">${escapeHtml(t('sectionDetail.openAlerts.none'))}</div>`}
    </article>

    <article class="section-detail-card">
      <header class="section-detail-card-header">
        <h2 class="h6 fw-bold mb-0">${escapeHtml(t('sectionDetail.events.title'))}</h2>
        <span class="text-muted small">${escapeHtml(t('sectionDetail.events.subtitle'))}</span>
      </header>
      <div class="text-muted small">
        ${escapeHtml(t('sectionDetail.events.body'))}
      </div>
    </article>
  `;
}

function renderSkuList(skus) {
  if (skus.length === 0) {
    return `<div class="text-muted small">${escapeHtml(t('sectionDetail.skus.empty'))}</div>`;
  }
  return `
    <table class="section-detail-sku-table">
      <thead>
        <tr>
          <th>${escapeHtml(t('sectionDetail.skus.col.sku'))}</th>
          <th class="text-end">${escapeHtml(t('sectionDetail.skus.col.currentQty'))}</th>
          <th class="text-end">${escapeHtml(t('sectionDetail.skus.col.standardQty'))}</th>
          <th class="text-end">${escapeHtml(t('sectionDetail.skus.col.capacity'))}</th>
          <th>${escapeHtml(t('sectionDetail.skus.col.status'))}</th>
          <th>${escapeHtml(t('sectionDetail.skus.col.fefo'))}</th>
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
  const label = t('inventory.status.' + sku.stockStatus);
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
      <td><span class="badge ${badge}">${escapeHtml(label)}</span></td>
      <td class="small text-muted">${escapeHtml(sku.fefoStatus ?? '—')}</td>
    </tr>
  `;
}

function renderLoading() {
  return `
    <div class="section-detail-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">${escapeHtml(t('sectionDetail.loading'))}</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4">
      <strong>${escapeHtml(t('sectionDetail.errorTitle'))}</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? t('common.error'))}</div>
    </div>
  `;
}

function renderMissingParams() {
  return `
    <div class="alert alert-warning m-4">
      <strong>${escapeHtml(t('sectionDetail.missingTitle'))}</strong>
      <div class="small mt-1">${escapeHtml(t('sectionDetail.missingBody'))}</div>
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
