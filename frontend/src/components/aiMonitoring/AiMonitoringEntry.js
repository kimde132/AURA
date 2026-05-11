/**
 * 08 AI Monitoring Console — Grafana 진입점
 * ─────────────────────────────────────────────────────────────
 * 2026-05-06 결정: AI / 시스템 모니터링은 Grafana 위임 (pending §3.20).
 * Frontend는 진입점만 책임 — 외부 링크 / iframe / redirect 중 1택.
 *
 * Phase 4에서 Grafana URL 확정 후 redirect 또는 iframe 형태로 구현.
 * 현재는 placeholder.
 */

import { createPlaceholder } from '../common/_placeholder.js';

export default createPlaceholder({
  title: 'AI Monitoring Console (Grafana)',
  pageCode: '08',
  phaseTarget: 'Phase 4 (Grafana 진입점 결정 후)',
});
