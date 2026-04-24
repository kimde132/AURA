import { renderLayout } from '../components/common/layout.js';
import { store } from '../store/index.js';
import { dashboardView } from '../components/feature/dashboard.js';
import { inventoryView } from '../components/feature/inventory.js';
import { expiryTrackingView } from '../components/feature/expiry-tracking.js';
import { areaDetailView } from '../components/feature/area-detail.js';
import { logsView } from '../components/feature/logs.js';
import { motionAnalysisView } from '../components/feature/motion-analysis.js';
import { statsComprehensiveView } from '../components/feature/stats-comprehensive.js';
import { statsKpiView } from '../components/feature/stats-kpi.js';
import { statsAiView } from '../components/feature/stats-ai.js';
import { motionAnalysisLogsView } from '../components/feature/motion-analysis-logs.js';
import { loginView } from '../components/feature/login.js';

export const routes = {
  'login': { titleKey: 'login.title', render: loginView, depth: 0 },
  'dashboard': { titleKey: 'nav.dashboard', render: dashboardView, depth: 1 },
  'inventory': { titleKey: 'nav.inventory', render: inventoryView, depth: 1 },
  'expiry-tracking': { titleKey: 'nav.expiryTracking', render: expiryTrackingView, depth: 1 },
  'motion-analysis': { titleKey: 'nav.motionAnalysis', render: motionAnalysisView, depth: 1 },
  'motion-analysis-logs': { titleKey: 'nav.motionAnalysis', render: motionAnalysisLogsView, depth: 2, parent: 'motion-analysis' },
  'stats-comprehensive': { titleKey: 'nav.statsComprehensive', render: statsComprehensiveView, depth: 1, parent: 'stats' },
  'stats-kpi': { titleKey: 'nav.statsKpi', render: statsKpiView, depth: 1, parent: 'stats' },
  'stats-ai': { titleKey: 'nav.statsAi', render: statsAiView, depth: 1, parent: 'stats' },
  'area-detail': { titleKey: 'area.title', render: areaDetailView, depth: 2, parent: 'dashboard' },
  'logs': { titleKey: 'nav.logs', render: logsView, depth: 1 },
};

export class Router {
  constructor(rootElementId) {
    this.root = document.getElementById(rootElementId);
    window.addEventListener('hashchange', () => this.handleRoute());
    window.addEventListener('popstate', () => this.handleRoute()); // Handle browser back/forward
  }

  init() {
    this.handleRoute();
  }

  navigate(hash) {
    window.location.hash = hash;
  }

  back() {
    window.history.back();
  }

  handleRoute() {
    let hash = window.location.hash.replace(/^#\/?/, '') || 'dashboard';
    
    // Check if hash has query params (e.g., area-detail?zone=A)
    let [path, queryString] = hash.split('?');
    const params = new URLSearchParams(queryString);
    
    let route = routes[path];
    
    // Fallback to dashboard if route not found
    if (!route) {
      route = routes['dashboard'];
      hash = 'dashboard';
      path = 'dashboard';
    }

    // Auth Guard
    const isAuthenticated = store.getState().isAuthenticated;
    if (!isAuthenticated && path !== 'login') {
      this.navigate('login');
      return;
    }
    
    if (isAuthenticated && path === 'login') {
      this.navigate('dashboard');
      return;
    }

    // Render Layout & View
    this.root.innerHTML = renderLayout(route, path, params);

    // After rendering layout, we might need to initialize view-specific scripts
    if (route.render.init) {
      setTimeout(() => route.render.init(params), 0);
    }
  }
}

export const router = new Router('root');
