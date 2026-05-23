/**
 * SimPage — 플로터 디지털 트윈 화면 (/#/sim).
 *
 * v2 시연 시나리오 자동 재생:
 *   사람 접근 → 헤드 이동 → 카메라 snap → 박스 변화 → 알림 → 운영자 액션 → 알림 해제
 *
 * 우측 패널 — 수동 슬라이더는 디버그 용도로 유지, 메인은 "▶ Play v2" 자동.
 */

import { PlotterScene } from './PlotterScene.js';
import { PLOTTER_SPEC } from './spec.js';

const ROOT_ID = 'sim-root';
const CANVAS_ID = 'sim-canvas';
const LOG_ID = 'sim-log';

const sleep = (ms) => new Promise(r => setTimeout(r, ms));

function html() {
  return `
    <section id="${ROOT_ID}" class="container-fluid py-3">
      <div class="row g-3">
        <div class="col-md-9">
          <div class="card bg-dark text-light" style="height: 78vh;">
            <div class="card-body p-0 d-flex">
              <canvas id="${CANVAS_ID}" style="width: 100%; height: 100%; display: block;"></canvas>
            </div>
            <div class="card-footer small text-muted d-flex justify-content-between">
              <span>마우스 드래그 = 회전 / 휠 = 줌 / 우클릭 드래그 = 이동</span>
              <span id="sim-status" class="text-info"></span>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card mb-2 border-primary">
            <div class="card-header py-2 bg-primary text-white">
              <strong>▶ v2 시연 시나리오 (자동)</strong>
            </div>
            <div class="card-body py-2">
              <div class="d-grid gap-1 mb-2">
                <button id="sim-play" class="btn btn-primary">▶ 재생</button>
                <button id="sim-stop" class="btn btn-outline-secondary btn-sm" disabled>■ 정지</button>
                <button id="sim-reset-scenario" class="btn btn-outline-secondary btn-sm">↺ 초기 상태</button>
              </div>
              <div class="small text-muted">
                흐름: 사람 접근 → 헤드 이동 → 스캔 → 박스 변화 → 알림 → 운영자 액션 → 회복
              </div>
              <pre id="${LOG_ID}" class="small mb-0 mt-2" style="max-height: 18vh; overflow-y: auto; background: #f6f8fa; padding: 6px; font-size: 11px;"></pre>
            </div>
          </div>

          <details class="card">
            <summary class="card-header py-2 small text-muted" style="cursor: pointer;">
              디버그 — 수동 조작
            </summary>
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

              ${PLOTTER_SPEC.sections.map(sec => `
                <label class="form-label small mb-0">section ${sec.id} qty</label>
                <input id="sim-qty-${sec.id}" type="range" class="form-range" min="0" max="4" value="4" step="1">
                <div class="small text-muted mb-2" id="sim-qty-${sec.id}-val">4</div>
              `).join('')}
            </div>
          </details>
        </div>
      </div>
    </section>
  `;
}

export default function SimPage() {
  let scene = null;
  const handlers = [];
  let scenarioRunning = false;
  let scenarioCancel = false;

  function appendLog(line) {
    const el = document.getElementById(LOG_ID);
    if (!el) return;
    const t = new Date().toLocaleTimeString();
    el.textContent += `[${t}] ${line}\n`;
    el.scrollTop = el.scrollHeight;
  }
  function setStatus(text) {
    const el = document.getElementById('sim-status');
    if (el) el.textContent = text;
  }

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
    if (!scene || scenarioRunning) return;
    const x = Number(document.getElementById('sim-x').value);
    const y = Number(document.getElementById('sim-y').value);
    const z = Number(document.getElementById('sim-z').value);
    scene.setHeadPosition(x, y, z);
  }

  /** v2 시나리오 step-by-step 자동 재생. */
  async function runScenario() {
    if (!scene || scenarioRunning) return;
    scenarioRunning = true;
    scenarioCancel = false;

    const SEC_1 = 1;   // section 1 (상단, 타이레놀)
    const sec1 = PLOTTER_SPEC.sections.find(s => s.id === SEC_1);
    const playBtn = document.getElementById('sim-play');
    const stopBtn = document.getElementById('sim-stop');
    if (playBtn) playBtn.disabled = true;
    if (stopBtn) stopBtn.disabled = false;

    const yield_ = async (ms) => {
      for (let i = 0; i < ms; i += 50) {
        if (scenarioCancel) throw new Error('cancelled');
        await sleep(50);
      }
    };

    try {
      // 초기 상태
      appendLog('초기 상태 — section 1: 타이레놀 4개 (1개 expired)');
      scene.resetAllIndicators();
      scene.setSectionQty(SEC_1, 4);
      scene.setSectionBoxExpired(SEC_1, 3, true);     // 4번째 박스 expired
      scene.setSectionQty(2, 4);
      await scene.animateHeadTo(0, 0, 0, 1200);       // home = 좌하단 (0,0)
      await yield_(800);

      // Step 1 — 사람 접근
      appendLog('Step 1: 사람이 section 1 에 접근');
      setStatus('▶ Step 1 — 사람 접근');
      scene.setAccessIndicator(SEC_1, true);
      await yield_(2000);

      // 헤드 이동 → snap
      appendLog('  헤드가 section 1 로 이동');
      setStatus('▶ Step 1 — 헤드 이동');
      await scene.animateHeadTo(sec1.x_mm, sec1.y_mm, 0, 2000);
      await yield_(400);
      appendLog('  📷 snap');
      setStatus('▶ Step 1 — 스캔 (snap)');
      scene.flashSnap(700);
      await yield_(900);

      // 박스 1개 꺼냄
      appendLog('  → 박스 1개 꺼냄 (4→3, expired 잔존)');
      scene.setSectionQty(SEC_1, 3);
      scene.setSectionBoxExpired(SEC_1, 2, true);   // 남은 3번째가 expired
      scene.setAccessIndicator(SEC_1, false);
      await yield_(1000);

      // 알림 2건 (stock low + expired) — 시각화는 단일 indicator
      appendLog('  ⚠️  알림: 재고 부족 + 유통기한 만료');
      setStatus('⚠️ Step 2 — 알림 2건');
      scene.setAlertIndicator(SEC_1, true);
      await yield_(2500);

      // Step 3 — 운영자 expired 폐기
      appendLog('Step 3: 운영자 expired batch 폐기 (3→2)');
      setStatus('▶ Step 3 — expired 폐기');
      scene.setSectionQty(SEC_1, 2);
      scene.setSectionBoxExpired(SEC_1, 1, false);
      await yield_(1500);
      appendLog('  ✓ expired 알림 close');

      // Step 4 — replenish
      appendLog('Step 4: 운영자 replenish 2개 입고 (2→4)');
      setStatus('▶ Step 4 — replenish');
      scene.setSectionQty(SEC_1, 4);
      await yield_(1500);
      appendLog('  ✓ stock low 알림 close');
      scene.setAlertIndicator(SEC_1, false);
      await yield_(800);

      appendLog('완료 — section 1: 정상 4개 (expired 0)');
      setStatus('✓ 완료');
    } catch (err) {
      if (err.message === 'cancelled') {
        appendLog('— 정지됨');
        setStatus('정지됨');
      } else {
        appendLog(`error: ${err.message}`);
        setStatus('에러');
      }
    } finally {
      scenarioRunning = false;
      if (playBtn) playBtn.disabled = false;
      if (stopBtn) stopBtn.disabled = true;
    }
  }

  function resetScenario() {
    if (!scene) return;
    scenarioCancel = true;
    scene.resetAllIndicators();
    scene.setSectionQty(1, 4);
    scene.setSectionQty(2, 4);
    scene.setSectionBoxExpired(1, 3, true);   // 초기 expired 1개
    for (let i = 0; i < 3; i++) scene.setSectionBoxExpired(1, i, false);
    for (let i = 0; i < 4; i++) scene.setSectionBoxExpired(2, i, false);
    scene.animateHeadTo(0, 0, 0, 800);                 // home = 좌하단 (0,0)
    appendLog('— 초기 상태로 리셋');
    setStatus('');
  }

  return {
    html: html(),
    mount() {
      const canvas = document.getElementById(CANVAS_ID);
      if (!canvas) {
        console.error('[SimPage] canvas 없음');
        return;
      }
      requestAnimationFrame(() => {
        scene = new PlotterScene(canvas);
        resetScenario();
      });

      wireRange('sim-x', 'sim-x-val', () => setHeadFromRanges());
      wireRange('sim-y', 'sim-y-val', () => setHeadFromRanges());
      wireRange('sim-z', 'sim-z-val', () => setHeadFromRanges());
      for (const sec of PLOTTER_SPEC.sections) {
        wireRange(`sim-qty-${sec.id}`, `sim-qty-${sec.id}-val`, (v) => {
          if (!scenarioRunning) scene?.setSectionQty(sec.id, v);
        });
      }

      const wireBtn = (id, fn) => {
        const el = document.getElementById(id);
        if (!el) return;
        el.addEventListener('click', fn);
        handlers.push(() => el.removeEventListener('click', fn));
      };
      wireBtn('sim-play', () => runScenario());
      wireBtn('sim-stop', () => { scenarioCancel = true; });
      wireBtn('sim-reset-scenario', () => resetScenario());
    },
    destroy() {
      scenarioCancel = true;
      handlers.forEach(off => off());
      handlers.length = 0;
      scene?.destroy();
      scene = null;
    },
  };
}
