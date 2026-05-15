/**
 * SkuDetailPage — 02-2 SKU Detail
 * ─────────────────────────────────────────────────────────────
 * Mount 시 skuDetailStore.fetchDetail(skuId) → inventory + alerts 합성 호출 → 렌더.
 *
 * Layout 정합: docs/page_layout_outline.md §02-2
 *
 * 구현 범위 (Phase 4 MVP):
 *  - Back to SKU List 링크
 *  - SKU hero header (ID / name / status / capacity / location / Request Refill)
 *  - SKU Information (category / supplier / uom / safety stock / last updated)
 *  - Related Alerts (mockAlerts({sku_id}) — ADR-019 schema)
 *  - Stock Trend / Validity Summary / Recent Stock Events: 영역만, Phase 4 후반에 채움
 *
 * 진입: SKU List에서 SKU ID 또는 Product Name 클릭 →
 *       `#/inventory/sku-detail?id=sku-xxx` → router가 params.id 전달.
 */

import { skuDetailStore } from '../../store/skuDetailStore.js';
import { appStore } from '../../store/appStore.js';
import { t, tf } from '../../core/i18n/index.js';
import { createRefillRequest } from '../../api/inventoryApi.js';
import { stockStatusBadgeClass } from '../../utils/statusDisplay.js';
import {
  mountRefillModal,
  unmountRefillModal,
  openRefillModal,
} from './RefillRequestModal.js';

const ROOT_ID = 'sku-detail-root';
// 모든 라벨은 i18n 키 사용 (inventory.status.*, alert.severity.*, alert.status.*)

export default function SkuDetailPage({ params } = {}) {
  const skuId = params?.id;
  let unsubStore   = null;
  let unsubApp     = null;
  let clickHandler = null;

  function rerender() {
    render(skuDetailStore.getState());
  }

  return {
    html: `<section id="${ROOT_ID}" class="sku-detail-page"></section>`,

    mount() {
      unsubStore = skuDetailStore.subscribe(rerender);
      unsubApp   = appStore.subscribe(rerender);   // lang 변경 자동 리렌더
      rerender();

      mountRefillModal({
        onSubmit: (payload) => createRefillRequest(payload),
      });

      const root = document.getElementById(ROOT_ID);
      clickHandler = (e) => {
        // Request Refill — 02-3 modal 진입 (단일 SKU)
        const refillBtn = e.target.closest('[data-action="refill"]');
        if (refillBtn) {
          const detail = skuDetailStore.getState().data?.detail;
          if (!detail) return;
          openRefillModal([{
            skuId:         detail.skuId,
            displayName:   detail.displayName,
            currentQty:    detail.currentQty,
            standardQty:   detail.standardQty,
            uom:           detail.uom,
            locationLabel: detail.locationLabel || `${detail.zoneName} / ${detail.sectionName}`,
          }]);
          return;
        }
      };
      root?.addEventListener('click', clickHandler);

      skuDetailStore.fetchDetail(skuId);
    },

    destroy() {
      unsubStore?.();
      unsubApp?.();
      unsubStore = unsubApp = null;
      const root = document.getElementById(ROOT_ID);
      if (root && clickHandler) root.removeEventListener('click', clickHandler);
      clickHandler = null;
      unmountRefillModal();
      skuDetailStore.reset();
    },
  };
}

// ─── render ──────────────────────────────────────────────
function render(state) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  if (state.error) {
    root.innerHTML = renderError(state.error);
    return;
  }
  if (state.isLoading || !state.data) {
    root.innerHTML = renderLoading();
    return;
  }

  const { detail, alerts } = state.data;

  root.innerHTML = `
    <a href="#/inventory/skus" class="sku-detail-back">
      <span class="material-symbols-outlined">arrow_back</span>
      ${escapeHtml(t('skuDetail.backToList'))}
    </a>

    ${renderHero(detail)}

    <div class="sku-detail-body">
      ${renderInfo(detail)}
      ${renderAlerts(alerts)}
      ${renderTrendPlaceholder()}
      ${renderValidityPlaceholder()}
      ${renderEventsPlaceholder()}
    </div>
  `;
}

function renderLoading() {
  return `
    <div class="sku-detail-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">${escapeHtml(t('skuDetail.loading'))}</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <a href="#/inventory/skus" class="sku-detail-back">
      <span class="material-symbols-outlined">arrow_back</span>
      ${escapeHtml(t('skuDetail.backToList'))}
    </a>
    <div class="alert alert-danger m-4" role="alert">
      <strong>${escapeHtml(t('skuDetail.errorTitle'))}</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? t('common.error'))}</div>
    </div>
  `;
}

// ─── Hero header ─────────────────────────────────────────
function renderHero(detail) {
  const isOverstock = detail.stockStatus === 'overstock';
  const capacityPct = Math.round((detail.capacityRate ?? 0) * 100);
  const badgeClass  = stockStatusBadgeClass(detail.stockStatus);
  const statusLabel = t('inventory.status.' + detail.stockStatus);
  const location    = detail.locationLabel
    || `${detail.zoneName ?? ''}${detail.sectionName ? ' / ' + detail.sectionName : ''}`;

  return `
    <header class="sku-detail-hero">
      <div class="sku-detail-hero-main">
        <div class="sku-detail-id">${escapeHtml(detail.skuId)}</div>
        <h1 class="sku-detail-name">${escapeHtml(detail.displayName)}</h1>
        <div class="sku-detail-meta">
          <span class="sku-detail-location">
            <span class="material-symbols-outlined">place</span>
            ${escapeHtml(location)}
          </span>
        </div>
      </div>

      <div class="sku-detail-hero-status">
        <span class="badge ${badgeClass} sku-detail-status-badge">${escapeHtml(statusLabel)}</span>
        <div class="sku-detail-capacity">
          <span class="sku-detail-capacity-pct">${capacityPct}%</span>
          <span class="sku-detail-capacity-qty text-muted">
            ${(detail.currentQty ?? 0).toLocaleString()} / ${(detail.standardQty ?? 0).toLocaleString()} ${escapeHtml(detail.uom ?? '')}
          </span>
        </div>
        <button type="button" class="btn btn-warning sku-detail-refill" data-action="refill" ${isOverstock ? 'disabled' : ''}>
          ${escapeHtml(t('skuDetail.refill'))}
        </button>
      </div>
    </header>
  `;
}

// ─── SKU Information ─────────────────────────────────────
function renderInfo(detail) {
  return `
    <section class="sku-detail-card">
      <h2 class="sku-detail-card-title">${escapeHtml(t('skuDetail.info.title'))}</h2>
      <dl class="sku-detail-info">
        <dt>${escapeHtml(t('skuDetail.info.category'))}</dt>      <dd>${escapeHtml(detail.category ?? '—')}</dd>
        <dt>${escapeHtml(t('skuDetail.info.supplier'))}</dt>      <dd>${escapeHtml(detail.supplier ?? '—')}</dd>
        <dt>${escapeHtml(t('skuDetail.info.uom'))}</dt>           <dd>${escapeHtml(detail.uom ?? '—')}</dd>
        <dt>${escapeHtml(t('skuDetail.info.safetyStock'))}</dt>   <dd>${(detail.safetyStock ?? 0).toLocaleString()}</dd>
        <dt>${escapeHtml(t('skuDetail.info.lastUpdated'))}</dt>   <dd>${formatDateTime(detail.lastUpdatedAt)}</dd>
      </dl>
    </section>
  `;
}

// ─── Related Alerts (ADR-019 schema) ─────────────────────
function renderAlerts(alerts) {
  const items = alerts?.items ?? [];
  const total = alerts?.totalCount ?? 0;

  return `
    <section class="sku-detail-card">
      <header class="sku-detail-card-header">
        <h2 class="sku-detail-card-title">${escapeHtml(t('skuDetail.alerts.title'))}</h2>
        ${total > 0 ? `<a href="#/alerts?sku_id=${encodeURIComponent(alerts?.items?.[0]?.target?.skuId ?? '')}" class="sku-detail-card-link small">${escapeHtml(tf('skuDetail.alerts.viewAll', { total }))}</a>` : ''}
      </header>
      ${items.length === 0 ? `
        <div class="sku-detail-empty text-muted small">${escapeHtml(t('skuDetail.alerts.empty'))}</div>
      ` : `
        <ul class="sku-detail-alerts">
          ${items.map(alertRow).join('')}
        </ul>
      `}
    </section>
  `;
}

function alertRow(a) {
  const sevCls    = `bg-severity-${a.severity}`;
  const statusCls = `bg-alert-status-${a.status}`;
  const sevLabel    = t('alert.severity.' + a.severity);
  const statusLabel = t('alert.status.' + a.status);
  return `
    <li class="sku-detail-alert">
      <div class="sku-detail-alert-head">
        <span class="badge ${sevCls}">${escapeHtml(sevLabel)}</span>
        <span class="sku-detail-alert-title">${escapeHtml(a.title)}</span>
        <span class="badge ${statusCls}">${escapeHtml(statusLabel)}</span>
      </div>
      <div class="sku-detail-alert-msg text-muted small">${escapeHtml(a.message)}</div>
      <div class="sku-detail-alert-time text-muted small">${formatDateTime(a.createdAt)}</div>
    </li>
  `;
}

// ─── 후순위 영역 (Phase 4 후반에 채움) ─────────────────
function renderTrendPlaceholder() {
  return `
    <section class="sku-detail-card sku-detail-placeholder">
      <h2 class="sku-detail-card-title">${escapeHtml(t('skuDetail.trend.title'))}</h2>
      <p class="text-muted small mb-0">${escapeHtml(t('skuDetail.trend.placeholder'))}</p>
    </section>
  `;
}

function renderValidityPlaceholder() {
  return `
    <section class="sku-detail-card sku-detail-placeholder">
      <h2 class="sku-detail-card-title">${escapeHtml(t('skuDetail.validity.title'))}</h2>
      <p class="text-muted small mb-0">${escapeHtml(t('skuDetail.validity.placeholder'))}</p>
    </section>
  `;
}

function renderEventsPlaceholder() {
  return `
    <section class="sku-detail-card sku-detail-placeholder">
      <h2 class="sku-detail-card-title">${escapeHtml(t('skuDetail.events.title'))}</h2>
      <p class="text-muted small mb-0">${escapeHtml(t('skuDetail.events.placeholder'))}</p>
    </section>
  `;
}

// ─── helpers ────────────────────────────────────────────
function formatDateTime(s) {
  if (!s) return '—';
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return '—';
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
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
