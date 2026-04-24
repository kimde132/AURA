import './index.css';
import { router } from './core/router.js';
import { initLayoutEvents } from './components/common/layout.js';
import { store } from './store/index.js';
import { i18n } from './core/i18n.js';

// Setup Event Delegation on the root container
document.getElementById('root').addEventListener('click', (e) => {
  // Theme Switcher
  const toggleThemeBtn = e.target.closest('[data-action="toggle-theme"]');
  if (toggleThemeBtn) {
    e.preventDefault();
    const newTheme = store.getState().theme === 'default' ? 'dhl' : 'default';
    localStorage.setItem('app_theme', newTheme);
    store.setState({ theme: newTheme });
    return;
  }

  // Global link clicks
  const link = e.target.closest('a[data-link]');
  if (link) {
    e.preventDefault();
    router.navigate(link.getAttribute('href'));
    return;
  }

  // Back button clicks
  const backBtn = e.target.closest('[data-action="back"]');
  if (backBtn) {
    e.preventDefault();
    router.back();
    return;
  }
  
  // Plotter Simulation button
  const plotterBtn = e.target.closest('[data-action="simulate-plotter"]');
  if (plotterBtn) {
    store.setState({ isPlotterScanning: true, scanningZone: 'A구역' });
    setTimeout(() => {
      store.setState({ isPlotterScanning: false, scanningZone: null });
    }, 5000);
    return;
  }

  // Language Menu Toggle
  const langMenu = document.getElementById('lang-menu');
  const toggleBtn = e.target.closest('[data-action="toggle-lang-menu"]');
  const langBtn = e.target.closest('[data-action="set-lang"]');

  if (toggleBtn) {
    e.preventDefault();
    langMenu?.classList.toggle('hidden');
    return;
  }

  // Submenu Toggle
  const toggleSubmenuBtn = e.target.closest('[data-action="toggle-submenu"]');
  if (toggleSubmenuBtn) {
    e.preventDefault();
    const targetId = toggleSubmenuBtn.getAttribute('data-target');
    const targetEl = document.getElementById(targetId);
    if (targetEl) {
      targetEl.classList.toggle('hidden');
      const icon = toggleSubmenuBtn.querySelector('.chevron-icon');
      if (icon) {
        icon.classList.toggle('rotate-180');
      }
    }
    return;
  }

  // Close menu if clicking outside
  if (langMenu && !langBtn) {
    langMenu.classList.add('hidden');
  }

  // Language Switcher
  if (langBtn) {
    const lang = langBtn.getAttribute('data-lang');
    i18n.setLocale(lang);
    return;
  }
});

// Handle Login Form Submit
document.getElementById('root').addEventListener('submit', (e) => {
  const loginForm = e.target.closest('#login-form');
  if (loginForm) {
    e.preventDefault();
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const errorEl = document.getElementById('login-error');
    
    // MVP Mock Authentication
    if (email === 'admin@system.com' && password) {
      errorEl.classList.add('hidden');
      localStorage.setItem('auth_token', 'mock-token');
      store.setState({
        isAuthenticated: true,
        user: { role: 'Admin', email: 'admin@system.com' }
      });
      router.navigate('dashboard');
    } else {
      errorEl.classList.remove('hidden');
    }
  }
});

// Re-render router on language change
i18n.subscribe(() => {
  router.handleRoute();
});

// Theme Initialization
const initTheme = () => {
  const currentTheme = store.getState().theme;
  if (currentTheme === 'dhl') {
    document.body.classList.add('theme-dhl');
  } else {
    document.body.classList.remove('theme-dhl');
  }
};
initTheme();
store.subscribe(initTheme);

// Initialize Layout Events
initLayoutEvents();

// Initialize Router
router.init();
