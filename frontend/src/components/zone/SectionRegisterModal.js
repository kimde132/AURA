/**
 * SectionRegisterModal — 03-2 Zone Detail 섹션 등록 (C-2, mock-first)
 * ─────────────────────────────────────────────────────────────
 * 배경: 고객 SSAFY §8 "section 영역 드래그 + 장비좌표 저장" 요청.
 *   단 고객이 카메라-드래그 전제는 본인 오해라며 철회 + backend `image_roi`
 *   = MVP 제외 확정(`06_pending_tasks:517`). → 드래그 캔버스 아닌 **좌표/식별자 폼**.
 *   pending §2.44 / work_plan §C-2.
 *
 * mock-first: 폼·검증·흐름은 실제 동작(가짜 아님), 데이터만 mock.
 *   backend 회신 시 `zoneApi.createSection` mock 분기만 실 endpoint로 교체(UI 변경 0).
 *
 * 라이프사이클 (AdjustStockModal 패턴 동일):
 *   mountSectionRegisterModal({ onSubmit })
 *   openSectionRegisterModal({ zoneId })
 *   closeSectionRegisterModal() / unmountSectionRegisterModal()
 *
 * 권한: Zone Detail 측에서 OPS_MANAGER·SUPER_ADMIN 에게만 진입 버튼 노출(섹션=인프라 셋업).
 */

import { Modal as BootstrapModal } from 'bootstrap';
import { t } from '../../core/i18n/index.js';
import { zoneStore } from '../../store/zoneStore.js';

// HW 실측 (docs/hw_calibration_measurements.md §1) — Zone 작업 영역
const ZONE_W_MM = 425;
const ZONE_H_MM = 610;
const PREVIEW_W_PX = 360;
const PREVIEW_H_PX = 516;   // 360 × (610/425) ≈ 516 (비례 유지)
const SECTION_SIZE_MM = 60; // Section 추정 영역 (좌표 중심 기준 ±30mm). 실 영역값 없어 시각화용 가정.

// stock_status 별 색 (metric_definitions §5 6단계 + empty)
const STATUS_COLOR = {
  out_of_stock: '#dc3545',
  critical:     '#dc3545',
  warning:      '#ffc107',
  watch:        '#0dcaf0',
  normal:       '#20c997',
  overstock:    '#fd7e14',
  empty:        '#adb5bd',
};

export const SECTION_REGISTER_MODAL_ID = 'section-register-modal';

let _container    = null;
let _modalEl      = null;
let _bsModal      = null;
let _onSubmit     = null;
let _clickHandler = null;
let _inputHandler = null;
let _mouseMoveHandler = null;
let _hoverSectionId = null;
let _animFrame      = null;
let _animStart      = 0;
let _state        = initialState();

function initialState() {
  return {
    zoneId:      '',
    sectionName: '',
    sectionNo:   '',
    sectionCode: '',
    xMm:         '',
    yMm:         '',
    zMm:         '',
    cameraId:    '',
    submitting:  false,
    submitted:   false,
    error:       null,
    response:    null,
    fieldErrors: {},
  };
}

export function mountSectionRegisterModal({ onSubmit }) {
  if (_container) return;
  _onSubmit = onSubmit;

  _container = document.createElement('div');
  _container.id = `${SECTION_REGISTER_MODAL_ID}-host`;
  _container.innerHTML = renderShell();
  document.body.appendChild(_container);

  _modalEl = _container.querySelector(`#${SECTION_REGISTER_MODAL_ID}`);
  paintContent();

  _bsModal = new BootstrapModal(_modalEl, { backdrop: 'static' });

  _clickHandler = (e) => handleClick(e);
  _inputHandler = (e) => handleInput(e);
  _mouseMoveHandler = (e) => handleMouseMove(e);
  _container.addEventListener('click', _clickHandler);
  _container.addEventListener('input', _inputHandler);
  _container.addEventListener('mousemove', _mouseMoveHandler);

  // modal close 시 anim 정지 + hover state reset
  _modalEl.addEventListener('hidden.bs.modal', () => {
    stopAnim();
    _hoverSectionId = null;
  });
}

export function unmountSectionRegisterModal() {
  if (!_container) return;
  stopAnim();
  if (_clickHandler) _container.removeEventListener('click', _clickHandler);
  if (_inputHandler) _container.removeEventListener('input', _inputHandler);
  if (_mouseMoveHandler) _container.removeEventListener('mousemove', _mouseMoveHandler);
  _bsModal?.dispose();
  _container.remove();
  _container = _modalEl = _bsModal = _onSubmit = null;
  _clickHandler = _inputHandler = _mouseMoveHandler = null;
  _hoverSectionId = null;
  _state = initialState();
}

export function openSectionRegisterModal({ zoneId } = {}) {
  if (!_modalEl) return;
  _state = initialState();
  _state.zoneId = zoneId ?? '';
  paintContent();
  _bsModal?.show();
  startAnim();   // 펄스/hover 애니메이션
}

export function closeSectionRegisterModal() {
  _bsModal?.hide();
}

// ─── 내부 ────────────────────────────────────────────────
function paintContent() {
  if (!_modalEl) return;
  const inner = _modalEl.querySelector(`#${SECTION_REGISTER_MODAL_ID}-content`);
  if (inner) inner.innerHTML = renderContent(_state);
  // form 모드일 때만 preview canvas 페인트 (success 모드엔 canvas 없음)
  if (!_state.submitted) paintPreview();
}

// ─── 애니메이션 (펄스 + hover) ──────────────────────────
function startAnim() {
  if (_animFrame) return;
  _animStart = performance.now();
  const tick = () => {
    if (!_modalEl || _state.submitted) {
      _animFrame = null;
      return;
    }
    paintPreview();
    _animFrame = requestAnimationFrame(tick);
  };
  _animFrame = requestAnimationFrame(tick);
}

function stopAnim() {
  if (_animFrame) {
    cancelAnimationFrame(_animFrame);
    _animFrame = null;
  }
}

function handleMouseMove(e) {
  const canvas = e.target.closest('canvas[data-canvas="section-preview"]');
  if (!canvas) {
    if (_hoverSectionId !== null) _hoverSectionId = null;
    return;
  }
  const rect = canvas.getBoundingClientRect();
  const px = ((e.clientX - rect.left) / rect.width) * PREVIEW_W_PX;
  const py = ((e.clientY - rect.top) / rect.height) * PREVIEW_H_PX;
  const xMm = (px / PREVIEW_W_PX) * ZONE_W_MM;
  const yMm = ((PREVIEW_H_PX - py) / PREVIEW_H_PX) * ZONE_H_MM;
  const halfMm = SECTION_SIZE_MM / 2;
  const existing = zoneStore.getState().sections.items ?? [];
  const hovered = existing.find((s) =>
    s.xMm != null && s.yMm != null &&
    xMm >= s.xMm - halfMm && xMm <= s.xMm + halfMm &&
    yMm >= s.yMm - halfMm && yMm <= s.yMm + halfMm
  );
  _hoverSectionId = hovered?.sectionId ?? null;
}

// 좌표 mm → canvas px 변환. Y축 반전 (HW +Y = 위, canvas +y = 아래)
function mmToPx(xMm, yMm) {
  return {
    x: (xMm / ZONE_W_MM) * PREVIEW_W_PX,
    y: PREVIEW_H_PX - (yMm / ZONE_H_MM) * PREVIEW_H_PX,
  };
}

function paintPreview() {
  const canvas = _modalEl?.querySelector('canvas[data-canvas="section-preview"]');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = PREVIEW_W_PX;
  const H = PREVIEW_H_PX;

  // 1. 배경
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = '#fafafa';
  ctx.fillRect(0, 0, W, H);

  // 2. 격자 (50mm)
  ctx.strokeStyle = '#e9ecef';
  ctx.lineWidth = 1;
  for (let xMm = 0; xMm <= ZONE_W_MM; xMm += 50) {
    const { x } = mmToPx(xMm, 0);
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
    ctx.stroke();
  }
  for (let yMm = 0; yMm <= ZONE_H_MM; yMm += 50) {
    const { y } = mmToPx(0, yMm);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
    ctx.stroke();
  }

  // 3. 좌표축 라벨 (100mm) + 끝값 (425/610) + 단위·방향
  ctx.fillStyle = '#6c757d';
  ctx.font = '10px sans-serif';
  for (let xMm = 0; xMm <= 400; xMm += 100) {
    const { x } = mmToPx(xMm, 0);
    ctx.fillText(String(xMm), x + 2, H - 3);
  }
  for (let yMm = 0; yMm <= 600; yMm += 100) {
    const { y } = mmToPx(0, yMm);
    ctx.fillText(String(yMm), 2, y - 2);
  }
  // 끝값 강조 (작업영역 경계) — 축 화살표와 겹치지 않게 위치 분리
  ctx.fillStyle = '#d40511';
  ctx.font = 'bold 10px sans-serif';
  const endX = mmToPx(ZONE_W_MM, 0);
  ctx.fillText(`${ZONE_W_MM}`, endX.x - 22, H - 18);   // X 끝값: 화살표 위
  const endY = mmToPx(0, ZONE_H_MM);
  ctx.fillText(`${ZONE_H_MM}`, 18, endY.y + 10);       // Y 끝값: 화살표 우측
  // 축 화살표 + 단위
  ctx.fillStyle = '#495057';
  ctx.font = '9px sans-serif';
  ctx.fillText('X (mm) →', W - 56, H - 4);
  ctx.fillText('↑ Y', 4, 10);
  // G: 클릭 입력 안내 (우상단)
  ctx.fillStyle = '#d40511';
  ctx.font = 'bold 10px sans-serif';
  ctx.fillText('💡 ' + t('zoneDetail.registerSection.previewClickHint'), W - 130, 14);

  // 4. 기존 sections — 추정 영역 사각형 (status 색) + 중심점 + 라벨
  const existing = (zoneStore.getState().sections.items ?? [])
    .filter((s) => s.xMm != null && s.yMm != null);
  const halfMm = SECTION_SIZE_MM / 2;
  const rectWpx = (SECTION_SIZE_MM / ZONE_W_MM) * PREVIEW_W_PX;
  const rectHpx = (SECTION_SIZE_MM / ZONE_H_MM) * PREVIEW_H_PX;
  for (const s of existing) {
    if (s.xMm < 0 || s.xMm > ZONE_W_MM || s.yMm < 0 || s.yMm > ZONE_H_MM) continue;
    const status = s.stockStatus || 'empty';
    const color = STATUS_COLOR[status] || STATUS_COLOR.empty;
    // 사각형 (좌표=중심) — Y 반전 고려: 좌상단 = (xMm - halfMm, yMm + halfMm)
    const topLeft = mmToPx(s.xMm - halfMm, s.yMm + halfMm);
    ctx.fillStyle = color + '26';   // ~15% alpha (3 hex digits)
    ctx.fillRect(topLeft.x, topLeft.y, rectWpx, rectHpx);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(topLeft.x, topLeft.y, rectWpx, rectHpx);
    // 중심점 (좌표 정확 위치 명시)
    const c = mmToPx(s.xMm, s.yMm);
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(c.x, c.y, 2.5, 0, Math.PI * 2);
    ctx.fill();
    // hover 시 outline 굵게 + 채움 알파 ↑
    if (s.sectionId === _hoverSectionId) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(topLeft.x, topLeft.y, rectWpx, rectHpx);
      ctx.fillStyle = color + '40';   // ~25% alpha
      ctx.fillRect(topLeft.x, topLeft.y, rectWpx, rectHpx);
    }
    // 라벨 (사각형 상단 중앙) — 가독성 위해 반투명 흰 배경 박스
    const label = s.sectionCode ?? (s.sectionNo != null ? `S-${s.sectionNo}` : '');
    if (label) {
      ctx.font = '600 11px sans-serif';
      ctx.textAlign = 'center';
      const labelW = ctx.measureText(label).width + 8;
      ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
      ctx.fillRect(topLeft.x + rectWpx / 2 - labelW / 2, topLeft.y + 3, labelW, 15);
      ctx.fillStyle = '#212529';
      ctx.fillText(label, topLeft.x + rectWpx / 2, topLeft.y + 14);
      ctx.textAlign = 'start';
    }
  }

  // 5. 신규 좌표 — 미입력 시 placeholder 안내
  const nxRaw = _state.xMm;
  const nyRaw = _state.yMm;
  const hasNew = String(nxRaw).trim() !== '' && String(nyRaw).trim() !== '';
  if (!hasNew) {
    // 점선 박스 + 안내 텍스트 (캔버스 하단 1/3 빈 공간에 배치)
    const placeY = H * 0.72;
    ctx.strokeStyle = '#ced4da';
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.strokeRect(W / 2 - 90, placeY - 18, 180, 36);
    ctx.setLineDash([]);
    ctx.fillStyle = '#868e96';
    ctx.font = '11px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(t('zoneDetail.registerSection.previewEmpty'), W / 2, placeY + 4);
    ctx.textAlign = 'start';
  }
  if (hasNew) {
    const nx = Number(nxRaw);
    const ny = Number(nyRaw);
    if (Number.isFinite(nx) && Number.isFinite(ny)) {
      const inRange = nx >= 0 && nx <= ZONE_W_MM && ny >= 0 && ny <= ZONE_H_MM;
      const cxMm = Math.max(0, Math.min(ZONE_W_MM, nx));
      const cyMm = Math.max(0, Math.min(ZONE_H_MM, ny));
      const fillC = inRange ? '#ffcc00' : '#dc3545';
      const strokeC = inRange ? '#b38600' : '#a02732';
      // 추정 영역 사각형 (DHL 노랑 또는 범위 벗어남 빨강)
      const tl = mmToPx(cxMm - halfMm, cyMm + halfMm);
      ctx.fillStyle = fillC + '33';   // ~20% alpha
      ctx.fillRect(tl.x, tl.y, rectWpx, rectHpx);
      ctx.strokeStyle = strokeC;
      ctx.lineWidth = 2;
      ctx.strokeRect(tl.x, tl.y, rectWpx, rectHpx);
      // 중심 좌표 + 십자
      const { x: cx, y: cy } = mmToPx(cxMm, cyMm);
      // 펄스 ring (호흡) — animFrame 활성 시 점진적 확장
      const tNow = performance.now();
      const phase = ((tNow - _animStart) % 1400) / 1400;   // 0~1 주기 1.4s
      const ringR = 8 + phase * 16;
      const ringAlpha = (1 - phase) * 0.55;
      ctx.strokeStyle = `rgba(255, 204, 0, ${ringAlpha})`;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cx, cy, ringR, 0, Math.PI * 2);
      ctx.stroke();
      // 점
      ctx.fillStyle = fillC;
      ctx.beginPath();
      ctx.arc(cx, cy, 4, 0, Math.PI * 2);
      ctx.fill();
      // 십자
      ctx.strokeStyle = strokeC;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(cx - 9, cy);
      ctx.lineTo(cx + 9, cy);
      ctx.moveTo(cx, cy - 9);
      ctx.lineTo(cx, cy + 9);
      ctx.stroke();
      // 라벨 (사각형 상단 중앙) — 가독성 위해 반투명 흰 배경 박스
      const label = _state.sectionCode.trim() ||
        (_state.sectionNo !== '' ? `S-${_state.sectionNo}` : '');
      if (label) {
        ctx.font = 'bold 11px sans-serif';
        ctx.textAlign = 'center';
        const labelW = ctx.measureText(label).width + 8;
        ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
        ctx.fillRect(tl.x + rectWpx / 2 - labelW / 2, tl.y + 3, labelW, 15);
        ctx.fillStyle = '#212529';
        ctx.fillText(label, tl.x + rectWpx / 2, tl.y + 14);
        ctx.textAlign = 'start';
      }
    }
  }

  // 6. 경계 박스
  ctx.strokeStyle = '#6c757d';
  ctx.lineWidth = 1.5;
  ctx.strokeRect(0.5, 0.5, W - 1, H - 1);
}

function intOrNull(v) {
  if (v == null || String(v).trim() === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : NaN;
}

function validateForm() {
  const errs = {};
  if (!_state.sectionName.trim()) errs.sectionName = t('zoneDetail.registerSection.errNameRequired');
  const no = intOrNull(_state.sectionNo);
  if (no == null || Number.isNaN(no) || no < 0 || !Number.isInteger(no)) {
    errs.sectionNo = t('zoneDetail.registerSection.errNoRequired');
  }
  // 좌표는 선택(HW 실측 전 비움 허용). 입력 시에만 숫자 검증.
  for (const k of ['xMm', 'yMm', 'zMm']) {
    if (String(_state[k]).trim() !== '' && Number.isNaN(Number(_state[k]))) {
      errs[k] = t('zoneDetail.registerSection.errCoordNumber');
    }
  }
  return errs;
}

// ─── delegated handlers ──────────────────────────────────
function handleInput(e) {
  const el = e.target.closest('[data-field]');
  if (!el) return;
  _state[el.dataset.field] = el.value;
  // preview 영향 필드 (좌표 + 라벨) 일 때만 repaint
  const f = el.dataset.field;
  if (f === 'xMm' || f === 'yMm' || f === 'sectionCode' || f === 'sectionNo') {
    paintPreview();
  }
}

async function handleClick(e) {
  if (e.target.closest('[data-action="sr-submit"]')) {
    await doSubmit();
    return;
  }
  if (e.target.closest('[data-action="sr-close-success"]')) {
    _bsModal?.hide();
    setTimeout(() => { _state = initialState(); paintContent(); }, 200);
    return;
  }
  // G: canvas 클릭 → 좌표 자동 입력 (px → mm 역변환, Y축 반전)
  const canvas = e.target.closest('canvas[data-canvas="section-preview"]');
  if (canvas) {
    const rect = canvas.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * PREVIEW_W_PX;
    const py = ((e.clientY - rect.top) / rect.height) * PREVIEW_H_PX;
    const xMm = Math.round((px / PREVIEW_W_PX) * ZONE_W_MM);
    const yMm = Math.round(((PREVIEW_H_PX - py) / PREVIEW_H_PX) * ZONE_H_MM);
    // clamp 0 ~ 작업영역
    _state.xMm = String(Math.max(0, Math.min(ZONE_W_MM, xMm)));
    _state.yMm = String(Math.max(0, Math.min(ZONE_H_MM, yMm)));
    // input 값도 동기화 (DOM 직접 갱신 — paintContent 호출 시 form 다시 그려져도 무관)
    const xInput = _modalEl.querySelector('input[data-field="xMm"]');
    const yInput = _modalEl.querySelector('input[data-field="yMm"]');
    if (xInput) xInput.value = _state.xMm;
    if (yInput) yInput.value = _state.yMm;
    paintPreview();
    return;
  }
}

async function doSubmit() {
  if (_state.submitting || !_onSubmit) return;
  const errs = validateForm();
  if (Object.keys(errs).length > 0) {
    _state.fieldErrors = errs;
    paintContent();
    return;
  }
  _state.submitting = true;
  _state.error = null;
  _state.fieldErrors = {};
  paintContent();

  const num = (v) => (String(v).trim() === '' ? null : Number(v));
  const payload = {
    zone_id:      _state.zoneId,
    section_name: _state.sectionName.trim(),
    section_no:   Number(_state.sectionNo),
    section_code: _state.sectionCode.trim() || null,   // null → backend/mock 가 S-{no} 기본
    x_mm:         num(_state.xMm),
    y_mm:         num(_state.yMm),
    z_mm:         num(_state.zMm),
    camera_id:    _state.cameraId.trim() || null,
  };

  try {
    const res = await _onSubmit(payload);
    _state.submitting = false;
    _state.submitted = true;
    _state.response = res?.data ?? {};
  } catch (err) {
    _state.submitting = false;
    _state.error = err?.body?.message || err?.message || t('zoneDetail.registerSection.errSubmit');
  }
  paintContent();
}

// ─── render ──────────────────────────────────────────────
function renderShell() {
  return `
    <div class="modal fade" id="${SECTION_REGISTER_MODAL_ID}" tabindex="-1"
         aria-labelledby="${SECTION_REGISTER_MODAL_ID}-title" aria-hidden="true">
      <div class="modal-dialog modal-xl modal-dialog-centered">
        <div class="modal-content section-register-modal" id="${SECTION_REGISTER_MODAL_ID}-content"></div>
      </div>
    </div>
  `;
}

function renderContent(state) {
  return `
    <div class="modal-header section-register-header">
      <div>
        <h5 class="modal-title" id="${SECTION_REGISTER_MODAL_ID}-title">${escapeHtml(t('zoneDetail.registerSection.title'))}</h5>
        <p class="section-register-subtitle">${escapeHtml(t('zoneDetail.registerSection.subtitle'))}</p>
      </div>
      <button type="button" class="btn-close" data-bs-dismiss="modal"
              aria-label="${escapeHtml(t('common.close'))}" ${state.submitting ? 'disabled' : ''}></button>
    </div>
    <div class="modal-body">
      ${state.submitted ? renderSuccess(state) : renderForm(state)}
    </div>
    <div class="modal-footer section-register-footer">
      ${state.submitted ? renderSuccessFooter() : renderFormFooter(state)}
    </div>
  `;
}

function field(label, name, opts = {}) {
  const { type = 'text', placeholder = '', required = false } = opts;
  const err = _state.fieldErrors[name];
  return `
    <div class="section-register-field${err ? ' has-error' : ''}">
      <label class="section-register-label">${escapeHtml(label)}${required ? ' *' : ''}</label>
      <input type="${type}" data-field="${name}" class="form-control"
             placeholder="${escapeHtml(placeholder)}"
             value="${escapeHtml(_state[name])}" ${_state.submitting ? 'disabled' : ''} />
      ${err ? `<div class="section-register-error">${escapeHtml(err)}</div>` : ''}
    </div>
  `;
}

function renderForm(state) {
  return `
    <p class="section-register-zone">
      ${escapeHtml(t('zoneDetail.registerSection.zone'))}: <code>${escapeHtml(state.zoneId)}</code>
    </p>
    <div class="section-register-split">
      <div class="section-register-form-col">
        <div class="section-register-grid">
          ${field(t('zoneDetail.registerSection.name'), 'sectionName', { required: true, placeholder: t('zoneDetail.registerSection.namePlaceholder') })}
          ${field(t('zoneDetail.registerSection.no'),   'sectionNo',   { type: 'number', required: true, placeholder: 'e.g. 1' })}
          ${field(t('zoneDetail.registerSection.code'), 'sectionCode', { placeholder: t('zoneDetail.registerSection.codePlaceholder') })}
          ${field(t('zoneDetail.registerSection.camera'), 'cameraId',  { placeholder: 'cam-001' })}
          ${field(t('zoneDetail.registerSection.xMm'), 'xMm', { type: 'number', placeholder: t('zoneDetail.registerSection.coordPlaceholder') })}
          ${field(t('zoneDetail.registerSection.yMm'), 'yMm', { type: 'number', placeholder: t('zoneDetail.registerSection.coordPlaceholder') })}
          ${field(t('zoneDetail.registerSection.zMm'), 'zMm', { type: 'number', placeholder: t('zoneDetail.registerSection.coordPlaceholder') })}
        </div>
        <p class="section-register-hint">${escapeHtml(t('zoneDetail.registerSection.hint'))}</p>
        ${state.error ? `<div class="alert alert-danger py-2 mt-2 mb-0 small" role="alert">${escapeHtml(state.error)}</div>` : ''}
      </div>
      <div class="section-register-preview-col">
        <div class="section-register-preview-title">
          ${escapeHtml(t('zoneDetail.registerSection.previewTitle'))}
        </div>
        <canvas data-canvas="section-preview"
                width="${PREVIEW_W_PX}" height="${PREVIEW_H_PX}"
                class="section-register-preview-canvas"></canvas>
        <div class="section-register-preview-legend">
          <span><span class="section-register-legend-dot is-new"></span> ${escapeHtml(t('zoneDetail.registerSection.legendNew'))}</span>
          <span><span class="section-register-legend-dot is-status-normal"></span> ${escapeHtml(t('zoneDetail.registerSection.legendStatusNormal'))}</span>
          <span><span class="section-register-legend-dot is-status-warning"></span> ${escapeHtml(t('zoneDetail.registerSection.legendStatusWarning'))}</span>
          <span><span class="section-register-legend-dot is-status-critical"></span> ${escapeHtml(t('zoneDetail.registerSection.legendStatusCritical'))}</span>
          <span><span class="section-register-legend-dot is-status-empty"></span> ${escapeHtml(t('zoneDetail.registerSection.legendStatusEmpty'))}</span>
        </div>
      </div>
    </div>
  `;
}

function renderFormFooter(state) {
  return `
    <button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal"
            ${state.submitting ? 'disabled' : ''}>${escapeHtml(t('zoneDetail.registerSection.cancel'))}</button>
    <button type="button" class="btn btn-warning" data-action="sr-submit"
            ${state.submitting ? 'disabled' : ''}>
      ${state.submitting ? `
        <span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span>
        ${escapeHtml(t('zoneDetail.registerSection.submitting'))}
      ` : escapeHtml(t('zoneDetail.registerSection.submit'))}
    </button>
  `;
}

function renderSuccess(state) {
  const r = state.response ?? {};
  return `
    <div class="section-register-success">
      <span class="material-symbols-outlined section-register-success-icon">check_circle</span>
      <div>
        <h4 class="section-register-success-title">${escapeHtml(t('zoneDetail.registerSection.successTitle'))}</h4>
        <p class="text-muted small mb-2">${escapeHtml(t('zoneDetail.registerSection.successBody'))}</p>
        <dl class="section-register-success-meta">
          <dt>${escapeHtml(t('zoneDetail.registerSection.fldSection'))}</dt>
          <dd>${escapeHtml(r.sectionName ?? state.sectionName)} (${escapeHtml(r.sectionCode ?? ('S-' + state.sectionNo))})</dd>
          <dt>${escapeHtml(t('zoneDetail.registerSection.zone'))}</dt>
          <dd>${escapeHtml(r.zoneId ?? state.zoneId)}</dd>
        </dl>
      </div>
    </div>
  `;
}

function renderSuccessFooter() {
  return `
    <button type="button" class="btn btn-warning"
            data-action="sr-close-success">${escapeHtml(t('zoneDetail.registerSection.ok'))}</button>
  `;
}

// ─── helpers ─────────────────────────────────────────────
function escapeHtml(s) {
  if (s == null) return '';
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
