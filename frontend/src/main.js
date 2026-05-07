/**
 * AURA Frontend Entry Point
 * ─────────────────────────────────────────────────────────────
 * 부팅 순서 (architecture_plan §5.6):
 *   1. appStore.init()         — i18n 사전 / 테마 복원
 *   2. authStore.hydrateFromUrl / hydrateFromStorage — user / scope 복원
 *   3. renderTempNav()         — Phase 1 임시 nav (Phase 2 후 제거)
 *   4. router.init()           — 해시 라우터 시작 + 첫 라우트 렌더
 */

import 'bootstrap/dist/css/bootstrap.min.css';
import 'bootstrap/dist/js/bootstrap.bundle.min.js';
import './index.css';

import { router } from './core/router.js';
import { appStore } from './store/appStore.js';
import { authStore } from './store/authStore.js';
import { renderTempNav } from './components/common/TempNav.js';

function boot() {
  // 1. appStore — 테마 / 언어 복원 (i18n 사전이 라우터 첫 렌더 전에 준비)
  appStore.init();

  // 2. authStore — URL 쿼리(?role=) 또는 localStorage 토큰 복원
  authStore.hydrateFromUrl();
  authStore.hydrateFromStorage();

  // 3. 임시 nav (Phase 1 검증 한정)
  renderTempNav();

  // 4. 라우터 시작 → handleRoute() 즉시 1회 실행
  router.init();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
