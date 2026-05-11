/**
 * 404 Not Found — 정의되지 않은 라우트 fallback
 */

export default function NotFoundPage() {
  return {
    html: `
      <section class="container py-5 text-center">
        <h1 class="display-4 fw-bold text-secondary mb-3">404</h1>
        <h2 class="h4 mb-3">Page not found</h2>
        <p class="text-muted mb-4">
          The page you requested does not exist. The URL may be incorrect.
        </p>
        <a href="#/dashboard" class="btn btn-primary">Go to Dashboard</a>
      </section>
    `,
    mount() {},
    destroy() {},
  };
}
