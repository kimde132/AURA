/**
 * ValidityDetailModal — 04 Validity Tracking row 상세 modal (view-only)
 * ─────────────────────────────────────────────────────────────
 * Layout: docs/page_layout_outline.md §9 ("MVP 상세는 view-only modal")
 * 자세한 설계:
 *  - row 기본 정보 + read_method / OCR 근거 / snapshot / scan time / FEFO 신호
 *  - 수정/보정 기능은 Post-MVP (본 modal에 포함 안 함)
 *
 * 라이프사이클 (AlertDetailModal 패턴):
 *   mountValidityDetailModal()       — body에 modal 1회 마운트 + store subscribe
 *   openValidityDetailModal(batchId) — batchId 보관 + show
 *   unmountValidityDetailModal()     — dispose
 */

import { Modal as BootstrapModal } from 'bootstrap';
import { validityStore } from '../../store/validityStore.js';

export const VALIDITY_DETAIL_MODAL_ID = 'validity-detail-modal';

const STATUS_META = {
  expired:  { label: 'Expired',  badge: 'bg-danger',           desc: '유통기한이 지난 batch. 즉시 폐기 / 분리 결정 필요.' },
  critical: { label: 'Critical', badge: 'bg-danger',           desc: '유통기한 7일 이내 — 즉시 출고 / 폐기 결정 필요.' },
  warning:  { label: 'Warning',  badge: 'bg-warning text-dark',desc: '유통기한 30일 이내 — 우선 출고 (FEFO) 대상.' },
  normal:   { label: 'Normal',   badge: 'bg-success',          desc: '유통기한 30일 초과. 즉각적인 조치 불필요.' },
};

let _container = null;
let _modalEl   = null;
let _bsModal   = null;
let _unsub     = null;
let _clickHandler = null;
let _currentBatchId = null;

export function mountValidityDetailModal() {
  if (_container) return;

  _container = document.createElement('div');
  _container.id = `${VALIDITY_DETAIL_MODAL_ID}-host`;
  _container.innerHTML = renderShell();
  document.body.appendChild(_container);

  _modalEl = _container.querySelector(`#${VALIDITY_DETAIL_MODAL_ID}`);
  paintContent();

  _bsModal = new BootstrapModal(_modalEl);

  _unsub = validityStore.subscribe(() => {
    if (_currentBatchId) paintContent();
  });

  // SKU Detail 링크 — modal hide 완료 후 hash 변경 (backdrop 잔존 / router race 방지)
  _clickHandler = (e) => {
    const skuLink = e.target.closest('[data-action="open-sku-detail"]');
    if (skuLink) {
      e.preventDefault();
      const skuId = skuLink.dataset.skuId;
      if (!skuId) return;
      const onHidden = () => {
        window.location.hash = '#/inventory/sku-detail?id=' + encodeURIComponent(skuId);
      };
      _modalEl.addEventListener('hidden.bs.modal', onHidden, { once: true });
      _bsModal?.hide();
    }
  };
  _container.addEventListener('click', _clickHandler);

  _modalEl.addEventListener('hidden.bs.modal', () => {
    _currentBatchId = null;
    validityStore.clearSelected();
  });
}

export function unmountValidityDetailModal() {
  if (!_container) return;
  if (_clickHandler) _container.removeEventListener('click', _clickHandler);
  _unsub?.();
  _bsModal?.dispose();
  _container.remove();
  _container = _modalEl = _bsModal = _unsub = _clickHandler = null;
  _currentBatchId = null;
}

export function openValidityDetailModal(batchId) {
  if (!_modalEl) return;
  _currentBatchId = batchId;
  validityStore.selectBatch(batchId);
  paintContent();
  _bsModal?.show();
}

function paintContent() {
  if (!_modalEl) return;
  const inner = _modalEl.querySelector(`#${VALIDITY_DETAIL_MODAL_ID}-content`);
  if (!inner) return;

  const state = validityStore.getState();
  const batch = _currentBatchId
    ? state.list.items.find((b) => b.batchId === _currentBatchId)
    : null;

  inner.innerHTML = renderContent(batch);
}

function renderShell() {
  return `
    <div class="modal fade" id="${VALIDITY_DETAIL_MODAL_ID}" tabindex="-1"
         aria-labelledby="${VALIDITY_DETAIL_MODAL_ID}-title" aria-hidden="true">
      <div class="modal-dialog modal-lg modal-dialog-centered">
        <div class="modal-content" id="${VALIDITY_DETAIL_MODAL_ID}-content"></div>
      </div>
    </div>
  `;
}

function renderContent(b) {
  if (!b) {
    return `
      <div class="modal-header">
        <h5 class="modal-title">Validity Batch</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body text-muted">Batch not found.</div>
    `;
  }

  const st = STATUS_META[b.status] ?? STATUS_META.normal;
  const dDay = b.daysRemaining > 0
    ? `D-${b.daysRemaining}`
    : b.daysRemaining === 0 ? 'D-day' : `D+${Math.abs(b.daysRemaining)} (expired)`;

  return `
    <div class="modal-header validity-modal-header">
      <div>
        <div class="validity-modal-eyebrow">${escapeHtml(b.skuId ?? '')}</div>
        <h5 class="modal-title mb-0" id="${VALIDITY_DETAIL_MODAL_ID}-title">${escapeHtml(b.displayName ?? '')}</h5>
      </div>
      <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
    </div>

    <div class="modal-body validity-modal-body">
      <div class="validity-modal-badges">
        <span class="badge ${st.badge}">${st.label}</span>
        ${b.fefoViolation ? `<span class="badge bg-danger">FEFO Violation</span>` : ''}
        <span class="text-muted small ms-2">${escapeHtml(st.desc)}</span>
      </div>

      <dl class="validity-modal-grid">
        <dt>Batch / Lot</dt> <dd>${escapeHtml(b.batchId ?? '—')}</dd>
        <dt>Expiry Date</dt> <dd>${escapeHtml(b.expiryDate ?? '—')} <span class="text-muted small">(${escapeHtml(dDay)})</span></dd>
        <dt>Quantity</dt>    <dd>${b.qty ?? '—'} units</dd>
        <dt>Location</dt>    <dd>${escapeHtml(b.zoneName ?? '—')} / ${escapeHtml(b.sectionName ?? '—')}</dd>
        <dt>Read Method</dt> <dd>${escapeHtml(b.readMethod ?? '—')}</dd>
        <dt>Scan ID</dt>     <dd><code>${escapeHtml(b.scanId ?? '—')}</code></dd>
      </dl>

      ${b.fefoViolation
        ? `<div class="alert alert-danger small mt-3 mb-0">
            <strong>FEFO Violation:</strong> 만료 임박 lot 대신 신규 lot이 우선 출고된 흔적이 있습니다.
            03 Section Detail에서 해당 위치의 최근 이벤트를 확인하세요.
          </div>`
        : ''}

      <div class="validity-modal-links mt-3">
        ${b.skuId
          ? `<a href="#/inventory/sku-detail?id=${encodeURIComponent(b.skuId)}"
                data-action="open-sku-detail" data-sku-id="${escapeHtml(b.skuId)}">View SKU Detail →</a>`
          : ''}
      </div>
    </div>

    <div class="modal-footer">
      <button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Close</button>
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
