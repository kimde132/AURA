/**
 * AURA Frontend Entry Point
 * ─────────────────────────────────────────────────────────────
 * 부팅 순서 (architecture_plan §5.6):
 *   1. appStore.init()         — i18n 사전 / 테마 복원
 *   2. authStore.hydrateFromUrl / hydrateFromStorage — user / scope 복원
 *   3. renderAppShell()        — Sidebar / TopBar / view-root wrapper 마운트
 *   4. router.init()           — 해시 라우터 시작 + 첫 라우트 렌더
 *
 * Phase 2.D부터 TempNav 제거됨. 임시 dev-nav 필요 시 ?role= URL 쿼리로 role 전환.
 */

import 'bootstrap/dist/css/bootstrap.min.css';
import 'bootstrap/dist/js/bootstrap.bundle.min.js';
import './index.css';

import { router } from './core/router.js';
import { appStore } from './store/appStore.js';
import { authStore } from './store/authStore.js';
import { initSocket, disconnectSocket } from './core/socket.js';
import { renderAppShell } from './components/common/Layout/AppShell.js';

/**
 * authStore의 accessScope.siteId 변화 감지 → socket lifecycle 관리.
 * - 로그인(siteId null → 있음)            → initSocket
 * - 로그아웃(siteId 있음 → null)          → disconnectSocket
 * - siteId 변경(드문 케이스, role switch 등) → reconnect
 */
function wireSocketToAuth() {
  let prevSiteId = authStore.getState().accessScope?.siteId ?? null;
  if (prevSiteId) initSocket(prevSiteId);

  authStore.subscribe(() => {
    const nextSiteId = authStore.getState().accessScope?.siteId ?? null;
    if (nextSiteId === prevSiteId) return;
    if (prevSiteId) disconnectSocket();
    if (nextSiteId) initSocket(nextSiteId);
    prevSiteId = nextSiteId;
  });
}

async function boot() {
  // 1. appStore — 테마 / 언어 복원 (i18n 사전이 라우터 첫 렌더 전에 준비)
  appStore.init();

  // 2. authStore — URL 쿼리(?role=) 또는 localStorage 토큰 복원
  //    hydrateFromStorage는 /auth/me 호출(async)이라 await 필수 — 안 그러면 router가 user=null로 첫 진입
  authStore.hydrateFromUrl();
  await authStore.hydrateFromStorage();

  // 3. socket lifecycle 연결 — 이미 로그인 상태면 즉시 initSocket, 이후 login/logout 자동 추적
  wireSocketToAuth();

  // 4. AppShell 마운트 — Sidebar / TopBar / view-root wrapping
  renderAppShell();

  // 5. 라우터 시작 → handleRoute() 즉시 1회 실행 → applyLayout 자동 트리거
  router.init();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
