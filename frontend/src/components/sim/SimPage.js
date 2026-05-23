/**
 * SimPage — 플로터 디지털 트윈 화면 (/#/sim).
 *
 * MVP:
 *   - Three.js scene (PlotterScene)
 *   - 우측 패널: section 박스 qty 슬라이더 + 헤드 위치 manual 조작
 *   - mock 모드: 입력 변경 시 scene 즉시 반영
 *   - 향후 socket.io 좌표 채널 연결로 real-time head 표시
 */

import { PlotterScene } from './PlotterScene.js';
import { PLOTTER_SPEC } from './spec.js';

const ROOT_ID = 'sim-root';
const CANVAS_ID = 'sim-canvas';

function html() {
  return `
    <section id="${ROOT_ID}" class="container-fluid py-3">
      <div class="row g-3">
        <div class="col-md-9">
          <div class="card bg-dark text-light" style="height: 78vh;">
            <div class="card-body p-0 d-flex">
              <canvas id="${CANVAS_ID}" style="width: 100%; height: 100%; display: block;"></canvas>
            </div>
            <div class="card-footer small text-muted">
              마우스 드래그 = 회전 / 휠 = 줌 / 우클릭 드래그 = 이동
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card mb-2">
            <div class="card-header py-2"><strong>헤드 위치 (mm)</strong></div>
            <div class="card-body py-2">
              <label class="form-label small mb-0">X (0 ~ ${PLOTTER_SPEC.strokes.x_mm})</label>
              <input id="sim-x" type="range" class="form-range" min="0" max="${PLOTTER_SPEC.strokes.x_mm}" value="200" step="5">
              <div class="small text-muted mb-2" id="sim-x-val">200</div>

              <label class="form-label small mb-0">Y (0 ~ ${PLOTTER_SPEC.strokes.y_mm})</label>
              <input id="sim-y" type="range" class="form-range" min="0" max="${PLOTTER_SPEC.strokes.y_mm}" value="340" step="5">
              <div class="small text-muted mb-2" id="sim-y-val">340</div>

              <label class="form-label small mb-0">Z (0 ~ ${PLOTTER_SPEC.strokes.z_mm_back_safe})</label>
              <input id="sim-z" type="range" class="form-range" min="0" max="${PLOTTER_SPEC.strokes.z_mm_back_safe}" value="0" step="1">
              <div class="small text-muted mb-2" id="sim-z-val">0</div>

              <div class="d-grid gap-2 mt-2">
                <button id="sim-goto-1" class="btn btn-sm btn-outline-primary">section 1 이동</button>
                <button id="sim-goto-2" class="btn btn-sm btn-outline-primary">section 2 이동</button>
              </div>
            </div>
          </div>

          <div class="card mb-2">
            <div class="card-header py-2"><strong>박스 qty (mock)</strong></div>
            <div class="card-body py-2">
              ${PLOTTER_SPEC.sections.map(sec => `
                <label class="form-label small mb-0">section ${sec.id} (${sec.demo_label})</label>
                <input id="sim-qty-${sec.id}" type="range" class="form-range" min="0" max="4" value="4" step="1">
                <div class="small text-muted mb-2" id="sim-qty-${sec.id}-val">4</div>
              `).join('')}
            </div>
          </div>

          <div class="card">
            <div class="card-header py-2"><strong>v2 시연 스크립트</strong></div>
            <div class="card-body py-2">
              <div class="d-grid gap-1">
                <button id="sim-v2-reset" class="btn btn-sm btn-outline-secondary">초기 (section 1: 4 + expired 1)</button>
                <button id="sim-v2-step1" class="btn btn-sm btn-outline-warning">Step 1 꺼냄 (4 → 3)</button>
                <button id="sim-v2-step3" class="btn btn-sm btn-outline-danger">Step 3 폐기 (3 → 2)</button>
                <button id="sim-v2-step4" class="btn btn-sm btn-outline-success">Step 4 입고 (2 → 4)</button>
              </div>
              <div class="small text-muted mt-2">
                <a href="#/demo/scenario_v2" tabindex="-1">v2 시나리오 문서</a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  `;
}

export default function SimPage() {
  let scene = null;
  const handlers = [];

  function wireRange(id, valId, onChange) {
    const input = document.getElementById(id);
    const valEl = document.getElementById(valId);
    if (!input || !valEl) return;
    const fn = () => {
      valEl.textContent = input.value;
      onChange(Number(input.value));
    };
    input.addEventListener('input', fn);
    handlers.push(() => input.removeEventListener('input', fn));
  }

  function setHeadFromRanges() {
    const x = Number(document.getElementById('sim-x').value);
    const y = Number(document.getElementById('sim-y').value);
    const z = Number(document.getElementById('sim-z').value);
    scene?.setHeadPosition(x, y, z);
  }

  function gotoSection(secId) {
    const sec = PLOTTER_SPEC.sections.find(s => s.id === secId);
    if (!sec) return;
    const xInput = document.getElementById('sim-x');
    const yInput = document.getElementById('sim-y');
    const zInput = document.getElementById('sim-z');
    xInput.value = sec.x_mm;
    yInput.value = sec.y_mm + 80;  // 약간 위
    zInput.value = 0;
    xInput.dispatchEvent(new Event('input'));
    yInput.dispatchEvent(new Event('input'));
    zInput.dispatchEvent(new Event('input'));
  }

  function runV2Step(step) {
    // 시연 v2 시나리오 step별 박스 상태 + 헤드 위치 동기화
    const SEC_1 = 1;
    if (step === 'reset') {
      scene?.setSectionQty(SEC_1, 4);
      scene?.setSectionBoxExpired(SEC_1, 3, true);
      scene?.setSectionQty(2, 4);
      document.getElementById('sim-qty-1').value = 4;
      document.getElementById('sim-qty-1-val').textContent = 4;
    } else if (step === 'step1') {
      scene?.setSectionQty(SEC_1, 3);
      scene?.setSectionBoxExpired(SEC_1, 2, true);
      document.getElementById('sim-qty-1').value = 3;
      document.getElementById('sim-qty-1-val').textContent = 3;
      gotoSection(1);
    } else if (step === 'step3') {
      scene?.setSectionQty(SEC_1, 2);
      scene?.setSectionBoxExpired(SEC_1, 1, false);
      document.getElementById('sim-qty-1').value = 2;
      document.getElementById('sim-qty-1-val').textContent = 2;
    } else if (step === 'step4') {
      scene?.setSectionQty(SEC_1, 4);
      // 폐기 후 expired 없음 — 모두 normal 색상
      for (let i = 0; i < 4; i++) scene?.setSectionBoxExpired(SEC_1, i, false);
      document.getElementById('sim-qty-1').value = 4;
      document.getElementById('sim-qty-1-val').textContent = 4;
    }
  }

  return {
    html: html(),
    mount() {
      const canvas = document.getElementById(CANVAS_ID);
      if (!canvas) {
        console.error('[SimPage] canvas 요소 없음');
        return;
      }
      // 약간 지연 — layout 완료 후 canvas size 정확히
      requestAnimationFrame(() => {
        scene = new PlotterScene(canvas);
        // 초기 v2 reset (section 1에 expired batch 1개 표시)
        runV2Step('reset');
      });

      wireRange('sim-x', 'sim-x-val', () => setHeadFromRanges());
      wireRange('sim-y', 'sim-y-val', () => setHeadFromRanges());
      wireRange('sim-z', 'sim-z-val', () => setHeadFromRanges());
      for (const sec of PLOTTER_SPEC.sections) {
        wireRange(`sim-qty-${sec.id}`, `sim-qty-${sec.id}-val`, (v) => {
          scene?.setSectionQty(sec.id, v);
        });
      }

      const wireBtn = (id, fn) => {
        const el = document.getElementById(id);
        if (!el) return;
        el.addEventListener('click', fn);
        handlers.push(() => el.removeEventListener('click', fn));
      };
      wireBtn('sim-goto-1', () => gotoSection(1));
      wireBtn('sim-goto-2', () => gotoSection(2));
      wireBtn('sim-v2-reset', () => runV2Step('reset'));
      wireBtn('sim-v2-step1', () => runV2Step('step1'));
      wireBtn('sim-v2-step3', () => runV2Step('step3'));
      wireBtn('sim-v2-step4', () => runV2Step('step4'));
    },
    destroy() {
      handlers.forEach(off => off());
      handlers.length = 0;
      scene?.destroy();
      scene = null;
    },
  };
}
