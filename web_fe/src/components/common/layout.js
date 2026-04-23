import { routes } from '../../core/router.js';
import { t, i18n } from '../../core/i18n.js';

const icons = {
  dashboard: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"></path></svg>`,
  inventory: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"></path></svg>`,
  expiry: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
  logs: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`,
  back: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18"></path></svg>`,
  globe: `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9"></path></svg>`,
  motion: `<span class="material-symbols-outlined text-[20px]">accessibility_new</span>`,
  stats: `<span class="material-symbols-outlined text-[20px]">analytics</span>`,
  menu: `<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16m-7 6h7"></path></svg>`,
};

function renderSidebar(currentPath) {
  const menuItems = [
    { id: 'dashboard', icon: icons.dashboard, label: t('nav.dashboard') },
    { id: 'inventory', icon: icons.inventory, label: t('nav.inventory') },
    { id: 'expiry-tracking', icon: icons.expiry, label: t('nav.expiryTracking') },
    { id: 'motion-analysis', icon: icons.motion, label: t('nav.motionAnalysis') },
    { id: 'stats', icon: icons.stats, label: t('nav.stats'), children: [
        { id: 'stats-comprehensive', label: t('nav.statsComprehensive') },
        { id: 'stats-kpi', label: t('nav.statsKpi') },
        { id: 'stats-ai', label: t('nav.statsAi') }
    ]},
    { id: 'logs', icon: icons.logs, label: t('nav.logs') },
  ];

  const renderNav = (items) => items.map(item => {
    if (item.children) {
      const isActiveGroup = item.children.some(child => currentPath === child.id || routes[currentPath]?.parent === 'stats');
      return `
        <div class="space-y-1">
          <div data-action="toggle-submenu" data-target="submenu-${item.id}" class="cursor-pointer flex items-center justify-between px-3 py-2.5 rounded-xl ${isActiveGroup ? 'bg-primary/5 text-primary' : 'text-on-surface-variant hover:bg-surface-container-high'} font-bold text-sm transition-all">
            <div class="flex items-center gap-3">
              ${item.icon}
              <span class="tracking-tight">${item.label}</span>
            </div>
            <span class="chevron-icon material-symbols-outlined text-sm transition-transform duration-300 ${isActiveGroup ? 'rotate-180' : ''}">expand_more</span>
          </div>
          <div id="submenu-${item.id}" class="pl-11 pr-2 py-1 space-y-1 overflow-hidden transition-all duration-300 ${isActiveGroup ? '' : 'hidden'}">
            ${item.children.map(child => `
              <a href="#${child.id}" data-link class="block py-2 text-[13px] transition-colors ${currentPath === child.id ? 'text-primary font-black' : 'text-on-surface-variant hover:text-primary font-medium'}">${child.label}</a>
            `).join('')}
          </div>
        </div>
      `;
    }
    
    return `
      <a href="#${item.id}" data-link class="flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all text-sm ${currentPath === item.id || (routes[currentPath]?.parent === item.id) ? 'bg-primary text-on-primary font-black shadow-lg shadow-primary/20' : 'text-on-surface-variant hover:bg-surface-container-high font-bold'}">
        ${item.icon}
        <span class="tracking-tight">${item.label}</span>
      </a>
    `;
  }).join('');

  return `
    <!-- Mobile Sidebar Overlay -->
    <div id="sidebar-overlay" data-action="close-sidebar" class="fixed inset-0 bg-on-surface/20 backdrop-blur-sm z-30 opacity-0 pointer-events-none transition-opacity md:hidden"></div>

    <aside id="sidebar" class="fixed left-0 top-0 w-[260px] h-screen bg-surface-container-lowest flex flex-col z-40 -translate-x-full md:translate-x-0 transition-transform duration-300 ease-out border-r border-outline-variant/10">
      <div class="h-20 flex items-center px-8">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
             <span class="material-symbols-outlined text-white text-lg font-black">deployed_code</span>
          </div>
          <span class="text-xl font-black font-headline text-on-surface tracking-tighter uppercase">Nexus<span class="text-primary">Cobalt</span></span>
        </div>
      </div>
      <nav class="flex-1 px-4 py-6 space-y-2 overflow-y-auto no-scrollbar">
        ${renderNav(menuItems)}
      </nav>
      <div class="p-6 bg-surface-container-low/30 mt-auto border-t border-outline-variant/5">
        <div class="flex items-center gap-4">
          <div class="w-10 h-10 rounded-2xl bg-primary/10 flex items-center justify-center text-primary font-black shadow-inner border border-primary/5">
            A
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-xs font-black text-on-surface truncate uppercase tracking-widest">${t('user.role')}</p>
            <p class="text-[10px] text-on-surface-variant/60 truncate font-bold font-mono">${t('user.email')}</p>
          </div>
        </div>
      </div>
    </aside>
  `;
}

function renderTopBar(routeInfo) {
  const isDepth2 = routeInfo.depth === 2;
  const parentTitle = isDepth2 && routes[routeInfo.parent] ? t(routes[routeInfo.parent].titleKey) : '';
  const currentLang = i18n.locale;

  return `
    <header id="top-bar" class="h-16 md:h-20 fixed top-0 right-0 left-0 md:left-[260px] bg-surface-container-lowest/80 backdrop-blur-xl z-30 flex items-center justify-between px-4 md:px-10 transition-all border-b border-outline-variant/10">
      <div class="flex items-center gap-4">
        <!-- Hamburger Menu Button (Mobile) -->
        <button data-action="toggle-sidebar" class="md:hidden p-2 hover:bg-surface-container-high rounded-xl transition-colors text-on-surface-variant">
          ${icons.menu}
        </button>

        ${isDepth2 ? `
          <button data-action="back" class="p-2 hover:bg-surface-container-high rounded-xl transition-colors text-on-surface-variant flex-shrink-0">
            ${icons.back}
          </button>
          <div class="flex items-center text-[10px] md:text-sm font-black uppercase tracking-widest text-on-surface-variant/40 overflow-hidden">
            <a href="#${routeInfo.parent}" data-link class="hover:text-primary transition-colors whitespace-nowrap">${parentTitle}</a>
            <span class="mx-2 text-outline-variant/30 font-thin">|</span>
            <span class="text-on-surface font-black truncate">${t(routeInfo.titleKey)}</span>
          </div>
        ` : `
          <h1 class="text-base sm:text-lg md:text-xl font-black font-headline text-on-surface uppercase tracking-tight whitespace-nowrap overflow-hidden text-ellipsis">${t(routeInfo.titleKey)}</h1>
        `}
      </div>
      
      <div class="flex items-center gap-2 md:gap-4">
         <span class="text-[10px] text-on-surface-variant/40 font-black uppercase tracking-widest hidden lg:inline-block border-l border-outline-variant/20 pl-6">${t('topbar.location')}</span>
         
         <button data-action="toggle-theme" title="${t('topbar.theme')}" class="flex items-center justify-center w-9 h-9 rounded-xl bg-surface-container-high hover:bg-surface-container-highest transition-all text-on-surface-variant">
            <span class="material-symbols-outlined text-[18px]">palette</span>
         </button>

         <div class="relative">
            <button data-action="toggle-lang-menu" class="flex items-center gap-2 px-3 py-1.5 bg-surface-container-low rounded-xl text-[10px] font-black text-on-surface-variant hover:text-primary transition-all uppercase tracking-widest border border-transparent hover:border-primary/20">
              <span class="material-symbols-outlined text-[14px]">language</span>
              ${currentLang}
            </button>
            <div id="lang-menu" class="absolute right-0 top-full mt-3 w-32 bg-surface-container-lowest shadow-ambient border border-outline-variant/15 rounded-2xl py-2 hidden overflow-hidden">
               <button data-action="set-lang" data-lang="ko" class="w-full text-left px-4 py-2.5 text-[10px] font-black uppercase tracking-widest hover:bg-primary/5 transition-colors ${currentLang === 'ko' ? 'text-primary' : 'text-on-surface'}">${t('lang.ko')}</button>
               <button data-action="set-lang" data-lang="en" class="w-full text-left px-4 py-2.5 text-[10px] font-black uppercase tracking-widest hover:bg-primary/5 transition-colors ${currentLang === 'en' ? 'text-primary' : 'text-on-surface'}">${t('lang.en')}</button>
            </div>
         </div>
      </div>
    </header>
  `;
}

export function renderLayout(routeInfo, currentPath, params) {
  const viewHtml = routeInfo.render(params);

  if (currentPath === 'login') {
    return `
      <div class="min-h-screen bg-surface-container-lowest text-on-surface selection:bg-primary/10 selection:text-primary">
        ${viewHtml}
      </div>
    `;
  }

  return `
    <div id="layout-root" class="flex min-h-screen bg-surface-container-low text-on-surface selection:bg-primary/10 selection:text-primary transition-all duration-300">
      ${renderSidebar(currentPath)}
      <main class="flex-1 md:ml-[260px] flex flex-col min-h-screen transition-all duration-300">
        ${renderTopBar(routeInfo)}
        <div class="pt-20 md:pt-28 px-4 md:px-10 pb-12 overflow-y-auto">
          ${viewHtml}
        </div>
      </main>
    </div>
  `;
}

// Sidebar toggle logic to be added in main.js
export function initLayoutEvents() {
    const layoutRoot = document.getElementById('layout-root');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');

    document.addEventListener('click', (e) => {
        const toggleBtn = e.target.closest('[data-action="toggle-sidebar"]');
        const closeBtn = e.target.closest('[data-action="close-sidebar"]');
        
        if (toggleBtn) {
            sidebar.classList.remove('-translate-x-full');
            overlay.classList.remove('opacity-0', 'pointer-events-none');
            layoutRoot.classList.add('sidebar-active');
        }
        
        if (closeBtn || (sidebar && !sidebar.contains(e.target) && !toggleBtn)) {
            if (sidebar) sidebar.classList.add('-translate-x-full');
            if (overlay) overlay.classList.add('opacity-0', 'pointer-events-none');
            if (layoutRoot) layoutRoot.classList.remove('sidebar-active');
        }
    });
}
