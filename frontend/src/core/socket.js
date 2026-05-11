/**
 * Socket.io 클라이언트
 * ─────────────────────────────────────────────────────────────
 * Backend 가이드: docs/architecture/socket_io_guide.md
 *  - Endpoint: https://k14s302.p.ssafy.io
 *  - Auth: { site_id }   ← 사용자 site_id로 자동 room join
 *  - 이벤트:
 *      inventory_update  (type: 'inventory_event' | 'batches')
 *      alert             (alert_type: expiry_warning | expiry_critical |
 *                                     stock_low | stock_shortage |
 *                                     stock_empty | fefo_violation)
 *
 * Phase 1~5 (MVP 단계): initSocket() 호출 안 함 → 실제 연결 비활성. mock 데이터로 동작.
 * Phase 6 (활성화):     main.js boot()에서 로그인 후 initSocket() 호출.
 *
 * authStore는 Phase 1.C 산출물 — 현재는 import만 두고 Phase 6 진입 시 연결.
 */

import { io } from 'socket.io-client';
// import { authStore } from '../store/authStore.js';   // ← Phase 1.C 이후 활성화

const SOCKET_URL = import.meta.env.VITE_SOCKET_URL || 'https://k14s302.p.ssafy.io';

let socket = null;

/**
 * Socket 연결 시작 — Phase 6에서 main.js가 호출.
 * MVP 단계에서는 호출되지 않음.
 *
 * 호출자 책임으로 site_id 인자 전달. authStore의 accessScope.siteId 사용 권장.
 */
export function initSocket(siteId) {
  if (socket) return socket;
  if (!siteId) {
    console.warn('[socket] site_id missing — skip connect');
    return null;
  }

  socket = io(SOCKET_URL, {
    auth: { site_id: siteId },
    path: '/socket.io/',
    transports: ['polling', 'websocket'],
  });

  socket.on('connect',       () => console.log('[socket] connected:', socket.id));
  socket.on('disconnect',    (reason) => console.log('[socket] disconnected:', reason));
  socket.on('connect_error', (err)    => console.error('[socket] error:', err.message));

  return socket;
}

export function getSocket() {
  return socket;
}

export function disconnectSocket() {
  socket?.disconnect();
  socket = null;
}
