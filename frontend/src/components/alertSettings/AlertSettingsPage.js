/**
 * AlertSettingsPage — 06 Alert Settings (MVP 임시본)
 * ─────────────────────────────────────────────────────────────
 * ⚠️ docs/architecture/api_connection_plan §7 기준 "layout 재설계 필요" 상태.
 *    본 페이지는 layout outline §11 (Stock Thresholds + Alert Rules 2영역)을
 *    토대로 한 임시 구현이며, 재설계 회의(Track 1) 결과에 따라 교체될 수 있음.
 *    상단 banner로 사용자/리뷰어에게 임시본임을 안내합니다.
 *
 * 화면 구조:
 *   ┌─ header (title + Updated) ────────────────────────────┐
 *   │ Banner — "layout 재설계 대기" 안내                    │
 *   │ Scope summary chips (site / sku_count / rules_active) │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Section 1: Stock Thresholds (SKU 테이블, inline edit) │
 *   │ Section 2: Alert Rules (4 rule cards, toggle)         │
 *   ├──────────────────────────────────────────────────────┤
 *   │ Footer: Updated by / Updated at                       │
 *   └──────────────────────────────────────────────────────┘
 *
 * 정책:
 *  - Standard Qty / Safety Stock / Alert When만 편집. Critical trigger %는
 *    backend 정책값(20%)을 따르며 UI 노출 안 함 (layout outline §11 결정).
 *  - 각 행/카드 단위 저장 (Save 클릭 시 PATCH 호출). 전체 Reset 버튼은 두지 않음 —
 *    재설계 보류 상태이고, "전체 일괄 반영"은 백엔드 합의 후 정의.
 *
 * Store: alertSettingsStore
 */

import { alertSettingsStore } from '../../store/alertSettingsStore.js';

const ROOT_ID = 'alert-settings-root';

const ALERT_WHEN_OPTIONS = [
  { value: 'critical_or_below', label: 'Critical or below' },
  { value: 'warning_or_below',  label: 'Warning or below'  },
  { value: 'out_of_stock_only', label: 'Out of stock only' },
];

// 4 rule 메타 — UI에서 카드 헤더/설명/필드 정의
const RULE_META = {
  validity_risk: {
    title: 'Validity Risk',
    desc:  '유통기한 임박 알림 — warning/critical 기준일 설정.',
    fields: [
      { key: 'warningDays',  label: 'Warning Days',  unit: 'days', min: 1, max: 365 },
      { key: 'criticalDays', label: 'Critical Days', unit: 'days', min: 1, max: 90  },
    ],
  },
  device_issue: {
    title: 'Device Issue',
    desc:  'AI 카메라 / 스캐너 device heartbeat / stream / collection 지연 알림.',
    fields: [
      { key: 'heartbeatTimeoutSec', label: 'Heartbeat Timeout', unit: 'sec', min: 10, max: 600  },
      { key: 'streamTimeoutSec',    label: 'Stream Timeout',    unit: 'sec', min: 10, max: 1800 },
      { key: 'collectionDelayMin',  label: 'Collection Delay',  unit: 'min', min: 1,  max: 120  },
    ],
  },
  abnormal_access: {
    title: 'Abnormal Access',
    desc:  '비정상 접근 감지 규칙 — Post-MVP detection rule 후보.',
    fields: [
      { key: 'detectionRule',  label: 'Detection Rule',  type: 'select', options: [
        { value: 'access_outside_hours', label: 'Access outside hours' },
        { value: 'rapid_repeat_scan',    label: 'Rapid repeat scan'    },
      ]},
      { key: 'actionRequired', label: 'Action Required', type: 'select', options: [
        { value: 'log',     label: 'Log only'      },
        { value: 'notify',  label: 'Log + notify'  },
      ]},
    ],
  },
  fefo_violation: {
    title: 'FEFO Violation',
    desc:  'FEFO 위반 (만료 임박 lot 대신 신규 lot 출고) 감지 — 토글만.',
    fields: [],
  },
};

export default function AlertSettingsPage() {
  let unsubStore   = null;
  let clickHandler = null;
  let changeHandler = null;

  return {
    html: `<section id="${ROOT_ID}" class="alert-settings-page"></section>`,

    mount() {
      unsubStore = alertSettingsStore.subscribe(() => render(alertSettingsStore.getState()));
      render(alertSettingsStore.getState());

      const root = document.getElementById(ROOT_ID);

      clickHandler = async (e) => {
        // Stock threshold save (행 단위)
        const saveBtn = e.target.closest('[data-action="save-threshold"]');
        if (saveBtn) {
          const skuId = saveBtn.dataset.id;
          const row = saveBtn.closest('[data-row-sku]');
          const std = Number(row?.querySelector('[data-field="standard_qty"]')?.value);
          const sft = Number(row?.querySelector('[data-field="safety_stock"]')?.value);
          const aw  = row?.querySelector('[data-field="alert_when"]')?.value;
          if (skuId) {
            await alertSettingsStore.saveStockThreshold(skuId, {
              standard_qty: Number.isFinite(std) ? std : undefined,
              safety_stock: Number.isFinite(sft) ? sft : undefined,
              alert_when:   aw,
            });
          }
          return;
        }

        // Rule save (카드 단위)
        const ruleSaveBtn = e.target.closest('[data-action="save-rule"]');
        if (ruleSaveBtn) {
          const ruleId = ruleSaveBtn.dataset.id;
          const card = ruleSaveBtn.closest('[data-rule-card]');
          if (!ruleId || !card) return;
          const payload = collectRulePayload(card, ruleId);
          await alertSettingsStore.saveAlertRule(ruleId, payload);
          return;
        }

        // Rule toggle (즉시 저장)
        const ruleToggle = e.target.closest('[data-action="toggle-rule"]');
        if (ruleToggle) {
          const ruleId = ruleToggle.dataset.id;
          if (!ruleId) return;
          await alertSettingsStore.saveAlertRule(ruleId, { is_active: ruleToggle.checked });
          return;
        }
      };
      root?.addEventListener('click', clickHandler);

      changeHandler = async (e) => {
        // Rule toggle는 change 이벤트에서도 처리 (checkbox)
        const ruleToggle = e.target.closest('[data-action="toggle-rule"]');
        if (ruleToggle) {
          const ruleId = ruleToggle.dataset.id;
          if (!ruleId) return;
          await alertSettingsStore.saveAlertRule(ruleId, { is_active: ruleToggle.checked });
          return;
        }
      };
      root?.addEventListener('change', changeHandler);

      alertSettingsStore.fetchSettings();
    },

    destroy() {
      unsubStore?.();
      unsubStore = null;
      const root = document.getElementById(ROOT_ID);
      if (root && clickHandler)  root.removeEventListener('click',  clickHandler);
      if (root && changeHandler) root.removeEventListener('change', changeHandler);
      clickHandler = changeHandler = null;
      alertSettingsStore.reset();
    },
  };
}

// rule 카드에서 input/select 값 모아 payload 생성
function collectRulePayload(card, ruleId) {
  const payload = {};
  const meta = RULE_META[ruleId];
  if (!meta) return payload;
  for (const f of meta.fields) {
    const el = card.querySelector(`[data-field="${f.key}"]`);
    if (!el) continue;
    if (f.type === 'select') {
      payload[snake(f.key)] = el.value;
    } else {
      const n = Number(el.value);
      if (Number.isFinite(n)) payload[snake(f.key)] = n;
    }
  }
  return payload;
}

// camelCase → snake_case (mock api가 snake key를 기대)
function snake(s) {
  return s.replace(/[A-Z]/g, (m) => '_' + m.toLowerCase());
}

// ─── render ──────────────────────────────────────────────
function render(state) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  const { isLoading, error, data, receivedAt } = state;

  root.innerHTML = `
    <header class="alert-settings-header">
      <h1 class="h3 fw-bold mb-0">Alert Settings</h1>
      <span class="alert-settings-updated text-muted small">
        ${receivedAt ? `Updated ${formatHM(receivedAt)}` : ''}
      </span>
    </header>

    <div class="alert-settings-banner">
      <span class="material-symbols-outlined">info</span>
      <span>
        이 화면은 <strong>MVP 임시 layout</strong>입니다. Track 1 재설계 회의 결과에 따라
        영역 구성과 필드가 교체될 수 있습니다 (<code>api_connection_plan §7</code>).
      </span>
    </div>

    ${error
      ? renderError(error)
      : isLoading && !data
        ? renderLoading()
        : data
          ? renderBody(state)
          : ''}
  `;
}

function renderLoading() {
  return `
    <div class="alert-settings-loading">
      <div class="spinner-border text-warning" role="status"></div>
      <span class="ms-2 text-muted">Loading settings…</span>
    </div>
  `;
}

function renderError(err) {
  return `
    <div class="alert alert-danger m-4" role="alert">
      <strong>Failed to load alert settings.</strong>
      <div class="small mt-1">${escapeHtml(err?.message ?? 'Unknown error')}</div>
    </div>
  `;
}

function renderBody(state) {
  const { data, savingSkuId, savingRuleId } = state;
  return `
    ${renderScopeSummary(data)}

    <section class="alert-settings-section">
      <h2 class="h5 fw-bold mb-2">Stock Thresholds</h2>
      <p class="text-muted small mb-3">SKU별 Standard Qty / Safety Stock / 알림 발동 조건을 설정합니다. 행 단위 저장.</p>
      ${renderThresholdsTable(data.stockThresholds ?? [], savingSkuId)}
    </section>

    <section class="alert-settings-section">
      <h2 class="h5 fw-bold mb-2">Alert Rules</h2>
      <p class="text-muted small mb-3">알림 유형별 활성화 / 임계 파라미터.</p>
      ${renderRulesGrid(data.alertRules ?? {}, savingRuleId)}
    </section>

    ${renderFooter(data)}
  `;
}

function renderScopeSummary(data) {
  const s = data.scopeSummary ?? {};
  return `
    <div class="alert-settings-scope">
      <span class="alert-settings-chip">
        <span class="alert-settings-chip-label">Site</span>
        <span class="alert-settings-chip-val">${escapeHtml(s.siteName ?? s.siteId ?? '—')}</span>
      </span>
      <span class="alert-settings-chip">
        <span class="alert-settings-chip-label">Tracked SKUs</span>
        <span class="alert-settings-chip-val">${s.skuCount ?? 0}</span>
      </span>
      <span class="alert-settings-chip">
        <span class="alert-settings-chip-label">Rules Active</span>
        <span class="alert-settings-chip-val">${s.rulesActive ?? 0}</span>
      </span>
    </div>
  `;
}

function renderThresholdsTable(rows, savingSkuId) {
  if (rows.length === 0) {
    return `<div class="text-muted text-center py-4">No SKU thresholds configured.</div>`;
  }
  return `
    <div class="alert-settings-table-wrap">
      <table class="alert-settings-table">
        <thead>
          <tr>
            <th>SKU</th>
            <th class="text-end">Current Qty</th>
            <th class="text-end">Standard Qty</th>
            <th class="text-end">Safety Stock</th>
            <th>Alert When</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          ${rows.map((r) => renderThresholdRow(r, savingSkuId === r.skuId)).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function renderThresholdRow(r, isSaving) {
  return `
    <tr data-row-sku="${escapeHtml(r.skuId)}">
      <td>
        <div class="fw-semibold">${escapeHtml(r.displayName ?? '')}</div>
        <div class="text-muted small">${escapeHtml(r.skuId ?? '')} · ${escapeHtml(r.category ?? '')}</div>
      </td>
      <td class="text-end text-muted">${r.currentQty ?? '—'}</td>
      <td class="text-end">
        <input type="number" class="form-control form-control-sm alert-settings-num"
               data-field="standard_qty" value="${escapeHtml(String(r.standardQty ?? ''))}" min="0">
      </td>
      <td class="text-end">
        <input type="number" class="form-control form-control-sm alert-settings-num"
               data-field="safety_stock" value="${escapeHtml(String(r.safetyStock ?? ''))}" min="0">
      </td>
      <td>
        <select class="form-select form-select-sm" data-field="alert_when">
          ${ALERT_WHEN_OPTIONS.map((o) => `
            <option value="${o.value}" ${o.value === r.alertWhen ? 'selected' : ''}>${o.label}</option>
          `).join('')}
        </select>
      </td>
      <td class="text-end">
        <button type="button" class="btn btn-sm btn-warning"
                data-action="save-threshold" data-id="${escapeHtml(r.skuId)}"
                ${isSaving ? 'disabled' : ''}>
          ${isSaving ? 'Saving…' : 'Save'}
        </button>
      </td>
    </tr>
  `;
}

function renderRulesGrid(rules, savingRuleId) {
  return `
    <div class="alert-settings-rules-grid">
      ${Object.entries(RULE_META).map(([id, meta]) => {
        const r = rules[id] ?? { is_active: false };
        const isSaving = savingRuleId === id;
        return renderRuleCard(id, meta, r, isSaving);
      }).join('')}
    </div>
  `;
}

function renderRuleCard(ruleId, meta, ruleState, isSaving) {
  return `
    <article class="alert-settings-rule-card" data-rule-card data-id="${escapeHtml(ruleId)}">
      <header class="alert-settings-rule-header">
        <div>
          <h3 class="h6 fw-bold mb-0">${escapeHtml(meta.title)}</h3>
          <p class="text-muted small mb-0">${escapeHtml(meta.desc)}</p>
        </div>
        <label class="alert-settings-toggle">
          <input type="checkbox" data-action="toggle-rule" data-id="${escapeHtml(ruleId)}"
                 ${ruleState.isActive ? 'checked' : ''} ${isSaving ? 'disabled' : ''}>
          <span class="alert-settings-toggle-slider"></span>
        </label>
      </header>

      ${meta.fields.length > 0
        ? `<div class="alert-settings-rule-fields">
            ${meta.fields.map((f) => renderRuleField(f, ruleState)).join('')}
          </div>
          <div class="alert-settings-rule-actions">
            <button type="button" class="btn btn-sm btn-warning"
                    data-action="save-rule" data-id="${escapeHtml(ruleId)}"
                    ${isSaving ? 'disabled' : ''}>
              ${isSaving ? 'Saving…' : 'Save'}
            </button>
          </div>`
        : `<p class="text-muted small mb-0 mt-2">활성 여부만 설정합니다.</p>`}
    </article>
  `;
}

function renderRuleField(f, ruleState) {
  const val = ruleState[f.key];
  if (f.type === 'select') {
    return `
      <label class="alert-settings-rule-field">
        <span class="alert-settings-rule-field-label">${escapeHtml(f.label)}</span>
        <select class="form-select form-select-sm" data-field="${escapeHtml(f.key)}">
          ${f.options.map((o) => `
            <option value="${o.value}" ${o.value === val ? 'selected' : ''}>${escapeHtml(o.label)}</option>
          `).join('')}
        </select>
      </label>
    `;
  }
  return `
    <label class="alert-settings-rule-field">
      <span class="alert-settings-rule-field-label">${escapeHtml(f.label)}</span>
      <div class="alert-settings-rule-field-input">
        <input type="number" class="form-control form-control-sm" data-field="${escapeHtml(f.key)}"
               value="${escapeHtml(String(val ?? ''))}"
               ${f.min != null ? `min="${f.min}"` : ''} ${f.max != null ? `max="${f.max}"` : ''}>
        <span class="alert-settings-rule-field-unit text-muted small">${escapeHtml(f.unit ?? '')}</span>
      </div>
    </label>
  `;
}

function renderFooter(data) {
  return `
    <footer class="alert-settings-footer text-muted small">
      Last updated by <strong>${escapeHtml(data.updatedBy?.displayName ?? data.updatedBy?.username ?? '—')}</strong>
      at ${formatDateTime(data.updatedAt)}
    </footer>
  `;
}

// ─── helpers ────────────────────────────────────────────
function formatHM(ms) {
  if (!ms) return '—';
  const d = new Date(ms);
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
}

function formatDateTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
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
