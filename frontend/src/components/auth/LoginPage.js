/**
 * LoginPage — 00-1 Login (Phase 7 실 API 연결, wireframe 정합)
 * ─────────────────────────────────────────────────────────────
 * Wireframe: docs/wireframes/00-1_login_default.png · 00-1_login_error.png
 *
 * Flow:
 *   POST /auth/login (body: { username, password })
 *   → access_token 저장
 *   → GET /auth/me
 *   → user/accessScope 저장
 *   → router.navigate('/dashboard')
 *
 * UI 정합 (wireframe 기준):
 *  - 상단 로고 (sidebar와 동일 aura-logo.png)
 *  - 'AURA Inventory' / 'Login to system'
 *  - Username 입력 + 좌측 person icon
 *  - Password 입력 + 좌측 lock icon + 우측 visibility toggle (eye)
 *  - 에러: 'Email or password is incorrect.' (영문, 빨강 + 경고 아이콘)
 *  - Sign In 버튼 (DHL yellow + arrow_forward)
 *  - 'Request password reset' 링크 → modal 띄움 (backend 호출 없음 — Post-MVP)
 *
 * Backend 모델 (ADR-004, auth_service.py):
 *  - username 컬럼 + email 컬럼 별도 (DB). 로그인은 username 매칭만.
 *  - UI 라벨은 'Username' (wireframe 'Email Address'는 기획 초기 가정, 실제 schema는 username).
 *  - is_first_login=true는 MVP 무시 (layout outline §5.184)
 */

import { authStore } from '../../store/authStore.js';
import { router } from '../../core/router.js';

const ROOT_ID    = 'login-root';
const MODAL_ID   = 'password-reset-modal';
const LOGO_PATH  = '/aura-logo.png';

export default function LoginPage() {
  let submitting       = false;
  let errorMsg         = '';
  let username         = '';
  let password         = '';
  let passwordVisible  = false;

  let submitHandler = null;
  let inputHandler  = null;
  let clickHandler  = null;

  function rerender() {
    render({ submitting, errorMsg, username, password, passwordVisible });
    // 재렌더 후 포커스 복구 — 입력 중인 필드 유지
    // (현재는 한 번에 작성 후 submit이 일반적이라 별도 처리 안 함)
  }

  async function doSubmit(e) {
    e.preventDefault();
    if (submitting) return;
    if (!username.trim() || !password) {
      errorMsg = 'Please enter your username and password.';
      rerender();
      return;
    }
    submitting = true;
    errorMsg = '';
    rerender();

    try {
      await authStore.login(username.trim(), password);
      router.navigate('/dashboard');
    } catch (err) {
      submitting = false;
      // backend 401: HttpError.body = { success:false, message:'아이디 또는 비밀번호가 ...' }
      // wireframe 영문 메시지로 통일 — 사용자에게 노출되는 텍스트
      const status = err?.status;
      if (status === 401) {
        errorMsg = 'Email or password is incorrect.';
      } else if (status === 0 || !status) {
        errorMsg = 'Network error. Please check your connection.';
      } else {
        errorMsg = err?.body?.message || err?.message || 'Something went wrong. Try again.';
      }
      rerender();
    }
  }

  return {
    html: `<section id="${ROOT_ID}" class="login-page"></section>`,

    mount() {
      rerender();
      const root = document.getElementById(ROOT_ID);

      submitHandler = (e) => {
        if (e.target.closest('[data-form="login"]')) doSubmit(e);
      };
      root?.addEventListener('submit', submitHandler);

      inputHandler = (e) => {
        const input = e.target.closest('[data-field]');
        if (!input) return;
        if (input.dataset.field === 'username') username = input.value;
        else if (input.dataset.field === 'password') password = input.value;
      };
      root?.addEventListener('input', inputHandler);

      clickHandler = (e) => {
        const toggle = e.target.closest('[data-action="toggle-password"]');
        if (toggle) {
          e.preventDefault();
          passwordVisible = !passwordVisible;
          // input element만 type 변경하면 충돌 없이 부드럽게 — re-render 대신 직접 토글
          const pwd = root?.querySelector('[data-field="password"]');
          if (pwd) pwd.type = passwordVisible ? 'text' : 'password';
          // 아이콘만 토글
          const icon = toggle.querySelector('.material-symbols-outlined');
          if (icon) icon.textContent = passwordVisible ? 'visibility_off' : 'visibility';
          return;
        }
      };
      root?.addEventListener('click', clickHandler);
    },

    destroy() {
      const root = document.getElementById(ROOT_ID);
      if (root && submitHandler) root.removeEventListener('submit', submitHandler);
      if (root && inputHandler)  root.removeEventListener('input',  inputHandler);
      if (root && clickHandler)  root.removeEventListener('click',  clickHandler);
      submitHandler = inputHandler = clickHandler = null;
    },
  };
}

function render({ submitting, errorMsg, username, password, passwordVisible }) {
  const root = document.getElementById(ROOT_ID);
  if (!root) return;

  root.innerHTML = `
    <div class="login-card">
      <header class="login-card-header">
        <div class="login-logo">
          <img src="${LOGO_PATH}" alt="AURA"
               onerror="this.parentElement.classList.add('is-fallback'); this.style.display='none';" />
          <span class="login-logo-fallback">A</span>
        </div>
        <h1 class="login-title">AURA Inventory</h1>
        <p class="login-subtitle">Login to system</p>
      </header>

      <form data-form="login" class="login-form" novalidate>
        <div class="login-field">
          <label for="login-username" class="login-label">Username</label>
          <div class="login-input-wrap">
            <span class="material-symbols-outlined login-input-icon">person</span>
            <input
              id="login-username"
              type="text"
              data-field="username"
              class="login-input"
              placeholder="admin"
              value="${escapeHtml(username)}"
              autocomplete="username"
              autocapitalize="off"
              spellcheck="false"
              ${submitting ? 'disabled' : ''}
              required
            />
          </div>
        </div>

        <div class="login-field">
          <label for="login-password" class="login-label">Password</label>
          <div class="login-input-wrap">
            <span class="material-symbols-outlined login-input-icon">lock</span>
            <input
              id="login-password"
              type="${passwordVisible ? 'text' : 'password'}"
              data-field="password"
              class="login-input"
              placeholder="Enter your password"
              value="${escapeHtml(password)}"
              autocomplete="current-password"
              ${submitting ? 'disabled' : ''}
              required
            />
            <button type="button" class="login-input-toggle" data-action="toggle-password"
                    aria-label="${passwordVisible ? 'Hide password' : 'Show password'}"
                    ${submitting ? 'disabled' : ''}>
              <span class="material-symbols-outlined">${passwordVisible ? 'visibility_off' : 'visibility'}</span>
            </button>
          </div>
        </div>

        ${errorMsg ? `
          <div class="login-error" role="alert">
            <span class="material-symbols-outlined">error</span>
            <span>${escapeHtml(errorMsg)}</span>
          </div>
        ` : ''}

        <button type="submit" class="login-submit" ${submitting ? 'disabled' : ''}>
          ${submitting ? `
            <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
            Signing in…
          ` : `
            <span>Sign In</span>
            <span class="material-symbols-outlined">arrow_forward</span>
          `}
        </button>

        <button type="button" class="login-reset-link"
                data-bs-toggle="modal" data-bs-target="#${MODAL_ID}"
                ${submitting ? 'disabled' : ''}>
          Request password reset
        </button>
      </form>
    </div>

    ${renderResetModal()}
  `;
}

// ─── Password Reset Modal (Bootstrap 5) ────────────────────
// Post-MVP — backend 호출 없음. 사용자에게 안내 노출용. Submit 클릭 시 모달 닫기만.
function renderResetModal() {
  return `
    <div class="modal fade" id="${MODAL_ID}" tabindex="-1"
         aria-labelledby="${MODAL_ID}-title" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title" id="${MODAL_ID}-title">Request password reset</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <p class="text-muted small mb-3">
              Enter your email and submit. An administrator will review the request and provide a temporary password.
            </p>
            <div class="mb-3">
              <label for="reset-email" class="form-label small">Email</label>
              <input type="email" id="reset-email" class="form-control" placeholder="you@example.com" />
            </div>
            <p class="text-muted small mb-0">
              <em>Note: this feature is not connected to the backend yet (Post-MVP). Submitting will close this dialog without sending a request.</em>
            </p>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Cancel</button>
            <button type="button" class="btn btn-warning" data-bs-dismiss="modal">Submit request</button>
          </div>
        </div>
      </div>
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
