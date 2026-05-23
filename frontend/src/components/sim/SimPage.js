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

  // person_simulator endpoint (default — docs/runbooks/local_setup.md 참고)
  const SIM_URL = 'http://localhost:9100/sim/run';

  /** person_simulator HTTP 호출 — 실패해도 시각화는 계속. */
  async function triggerPersonSimulator(section_id) {
    try {
      const r = await fetch(SIM_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ section_id }),
      });
      if (r.ok) {
        appendLog(`✓ person_simulator trigger (section ${section_id}) — DCA 실 호출 background 진행`);
      } else {
        appendLog(`⚠️ person_simulator 응답 ${r.status} — 시각화만 진행`);
      }
    } catch (e) {
      appendLog('⚠️ person_simulator 미실행 (localhost:9100) — 시각화만 진행');
      appendLog('   → 실 API 흐름 검증하려면: vision/sim 에서 python person_simulator.py serve');
    }
  }

  /** v2 시나리오 자동 재생 — 사람 + 헤드 + 박스 동시 진행 + person_simulator 실 호출. */
  async function runScenario() {
    if (!scene || scenarioRunning) return;
    scenarioRunning = true;
    scenarioCancel = false;

    const SEC_1 = 1;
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
      // 초기 상태 — v2 narrative: 4/4 normal, 알림 0건
      appendLog('초기 상태 — section 1: 4개 (normal, 알림 0건)');
      scene.resetAllIndicators();
      scene.setSectionQty(SEC_1, 4);
      scene.setSectionQty(2, 4);
      scene.setPersonVisible(false);
      scene.setPersonHoldingBox(false);
      scene.setHandRaise(0);
      await scene.animateHeadTo(0, 0, 0, 1000);    // home
      await yield_(500);

      // ─── person_simulator 실 호출 (background, 4단계 자동 진행) ─────
      appendLog('▶ person_simulator trigger ...');
      triggerPersonSimulator(SEC_1);   // await 안 함 — background

      // ─── FE 시각화 동시 진행 (simulator dwell 2s 와 sync) ─────────────
      // 1) 사람 등장 + 좌→플로터 정면
      appendLog('[1/5] 사람 PLOTTER_ENTER');
      setStatus('▶ 사람 접근 중');
      scene.setPersonVisible(true);
      scene.setPersonPosition(-1.1, 0.45);
      await scene.animatePersonTo(-0.30, 0.35, 1800);
      await yield_(200);

      // 2) 손 들기 — APPROACH_CONFIRMED (선반 안쪽으로 reach)
      appendLog('[2/5] APPROACH_CONFIRMED — section 1 손 들기 (선반 안쪽)');
      setStatus('🤚 접근 확정');
      scene.setAccessIndicator(SEC_1, true);
      await new Promise(r => setTimeout(r, 0));
      // 손 점진 들기 600ms — +PI/2 회전으로 선반 안 -z 방향
      for (let i = 0; i <= 10; i++) {
        scene.setHandRaise(i / 10);
        await yield_(60);
      }
      await yield_(1000);

      // 3) 박스 2개 꺼냄 (손 내림 + held box visible)
      appendLog('[3/5] 박스 2개 꺼냄');
      setStatus('📦 박스 꺼냄');
      scene.setHandRaise(0);
      scene.setPersonHoldingBox(true);
      scene.setAccessIndicator(SEC_1, false);
      await yield_(500);

      // 4) 사람 이탈 — PLOTTER_EXIT (ADR-014: 플로터는 사람 나간 *후* 움직임)
      appendLog('[4/5] 사람 이탈 (PLOTTER_EXIT) — 플로터 대기');
      setStatus('🚶 사람 이탈');
      const exitPromise = scene.animatePersonTo(-1.1, 0.45, 1800);
      await exitPromise;
      scene.setPersonVisible(false);
      scene.setPersonHoldingBox(false);

      // ADR-014 delay (운영 5s → 시연 1.5s 압축, 멘트로 정책 강조)
      appendLog('  ADR-014: section ROI 사람==0 후 N초 대기 → 플로터 시동');
      setStatus('⏱️ ADR-014 delay');
      await yield_(1500);

      // 5) 플로터 section 1 로 이동 + snap → qty 갱신 + 알림 발생
      appendLog('[5/5] 플로터 → section 1 + scan + reconcile 4→2');
      setStatus('📷 플로터 scan');
      const headPromise = scene.animateHeadTo(sec1.x_mm, sec1.y_mm, 0, 1800);
      await yield_(900);
      scene.flashSnap(700);
      await headPromise;
      await yield_(300);
      scene.setSectionQty(SEC_1, 2);
      appendLog('⚠️ 알림 +1: stock_warning (2/4)');
      scene.setAlertIndicator(SEC_1, true);
      await yield_(1500);

      // ─── 운영자 액션 (입고 modal qty=2 expiry=내일) — 자동 시뮬 ─────
      appendLog('운영자 입고 modal: qty=2, expiry=*내일* (실수)');
      setStatus('📥 입고 (실수 expiry)');
      scene.setSectionQty(SEC_1, 4);
      scene.setSectionBoxExpired(SEC_1, 3, true);   // 새 batch 2 박스 중 표시
      await yield_(1000);
      appendLog('  stock_warning auto-close (4/4 normal)');
      appendLog('  ⚠️ 알림 신규: expiry_critical (1일 남음)');
      // stock 알림 indicator off → expiry indicator on (단순화: 같은 indicator 노란→빨강 토글 없어 그대로 유지)
      await yield_(1200);
      await scene.animateHeadTo(0, 0, 0, 1000);    // home 복귀

      appendLog('✓ 완료 — expiry_critical 알림만 pending (후속 폐기 SOP)');
      setStatus('✓ 완료');
    } catch (err) {
      if (err.message === 'cancelled') {
        appendLog('— 정지됨'); setStatus('정지됨');
      } else {
        appendLog(`error: ${err.message}`); setStatus('에러');
      }
      scene.setPersonVisible(false);
      scene.setPersonHoldingBox(false);
      scene.setHandRaise(0);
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
    scene.setSectionBoxExpired(1, 3, true);
    for (let i = 0; i < 3; i++) scene.setSectionBoxExpired(1, i, false);
    for (let i = 0; i < 4; i++) scene.setSectionBoxExpired(2, i, false);
    scene.setPersonVisible(false);
    scene.setPersonHoldingBox(false);
    scene.setHandRaise(0);
    scene.animateHeadTo(0, 0, 0, 800);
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
