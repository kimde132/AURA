/**
 * 403 Forbidden — RBAC 가드가 reject한 라우트로 redirect되었을 때 표시
 */

export default function ForbiddenPage({ user } = {}) {
  return {
    html: `
      <section class="container py-5 text-center">
        <h1 class="display-4 fw-bold text-danger mb-3">403</h1>
        <h2 class="h4 mb-3">Access denied</h2>
        <p class="text-muted mb-4">
          You do not have permission to view this page.
          ${user ? `Current role: <code>${user.role}</code>` : 'Please login first.'}
        </p>
        <a href="#/dashboard" class="btn btn-primary">Go to Dashboard</a>
        <a href="#/login" class="btn btn-link">Login as different user</a>
      </section>
    `,
    mount() {},
    destroy() {},
  };
}
