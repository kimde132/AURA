import { routes } from '../../core/router.js';
import { t, i18n } from '../../core/i18n.js';

const icons = {
  dashboard: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"></path></svg>`,
  inventory: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"></path></svg>`,
  expiry: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
  logs: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`,
  back: `<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 19l-7-7m0 0l7-7m-7 7h18"></path></svg>`,
  globe: `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9"></path></svg>`,
  plotter: `<span class="material-symbols-outlined text-[20px]">precision_manufacturing</span>`,
  stats: `<span class="material-symbols-outlined text-[20px]">analytics</span>`
};

function renderSidebar(currentPath) {
  const menuItems = [
    { id: 'dashboard', icon: icons.dashboard, label: t('nav.dashboard') },
    { id: 'inventory', icon: icons.inventory, label: t('nav.inventory') },
    { id: 'expiry-tracking', icon: icons.expiry, label: t('nav.expiryTracking') },
    { id: 'plotter-queue', icon: icons.plotter, label: t('nav.plotterQueue') },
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
          <div data-action="toggle-submenu" data-target="submenu-${item.id}" class="cursor-pointer flex items-center justify-between px-3 py-2 rounded-lg ${isActiveGroup ? 'bg-primary/5 text-primary' : 'text-on-surface-variant hover:bg-surface-container-high'} font-medium transition-colors">
            <div class="flex items-center gap-3">
              ${item.icon}
              <span>${item.label}</span>
            </div>
            <span class="chevron-icon material-symbols-outlined text-sm transition-transform duration-300 ${isActiveGroup ? 'rotate-180' : ''}">expand_more</span>
          </div>
          <div id="submenu-${item.id}" class="pl-11 pr-2 py-1 space-y-1 overflow-hidden transition-all duration-300 ${isActiveGroup ? '' : 'hidden'}">
            ${item.children.map(child => `
              <a href="#${child.id}" data-link class="block py-2 text-sm transition-colors ${currentPath === child.id ? 'text-primary font-bold' : 'text-on-surface-variant hover:text-primary'}">${child.label}</a>
            `).join('')}
          </div>
        </div>
      `;
    }
    
    return `
      <a href="#${item.id}" data-link class="flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${currentPath === item.id || (routes[currentPath]?.parent === item.id) ? 'bg-primary/10 text-primary font-medium' : 'text-on-surface-variant hover:bg-surface-container-high'}">
        ${item.icon}
        <span>${item.label}</span>
      </a>
    `;
  }).join('');

  return `
    <aside class="fixed left-0 top-0 w-[240px] h-screen bg-surface-container-lowest flex flex-col z-40">
      <div class="h-16 flex items-center px-6">
        <span class="text-lg font-bold font-headline text-on-surface tracking-tight">${t('app.title')}</span>
      </div>
      <nav class="flex-1 px-4 py-4 space-y-1">
        ${renderNav(menuItems)}
      </nav>
      <div class="p-4 border-t border-outline-variant/15">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">
            A
          </div>
          <div class="flex-1 overflow-hidden">
            <p class="text-sm font-medium text-on-surface truncate">${t('user.role')}</p>
            <p class="text-xs text-on-surface-variant truncate">${t('user.email')}</p>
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
    <header class="h-16 fixed top-0 right-0 left-[240px] bg-surface-container-lowest/80 backdrop-blur-md z-30 flex items-center justify-between px-10 transition-all">
      <div class="flex items-center gap-4">
        ${isDepth2 ? `
          <button data-action="back" class="p-2 hover:bg-surface-container-high rounded-full transition-colors text-on-surface-variant">
            ${icons.back}
          </button>
          <div class="flex items-center text-sm font-medium text-on-surface-variant">
            <a href="#${routeInfo.parent}" data-link class="hover:text-primary transition-colors">${parentTitle}</a>
            <span class="mx-2 text-outline-variant/30">/</span>
            <span class="text-on-surface font-semibold">${t(routeInfo.titleKey)}</span>
          </div>
        ` : `
          <h1 class="text-xl font-bold font-headline text-on-surface">${t(routeInfo.titleKey)}</h1>
        `}
      </div>
      <div class="flex items-center gap-4">

         <span class="text-sm text-on-surface-variant font-medium hidden md:inline-block">${t('topbar.location')}</span>
         
         <button data-action="toggle-theme" title="${t('topbar.theme')}" class="flex items-center justify-center w-8 h-8 rounded-full bg-surface-container-high hover:bg-surface-container-highest transition-colors text-on-surface-variant">
            <span class="material-symbols-outlined text-[20px]">palette</span>
         </button>

         <div class="relative">
            <button data-action="toggle-lang-menu" class="flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface transition-colors">
              ${icons.globe} ${currentLang.toUpperCase()}
            </button>
            <div id="lang-menu" class="absolute right-0 top-full mt-2 w-24 bg-surface-container-lowest shadow-ambient border border-outline-variant/15 rounded-lg py-1 hidden">
               <button data-action="set-lang" data-lang="ko" class="w-full text-left px-3 py-1.5 text-sm hover:bg-surface-container-low transition-colors ${currentLang === 'ko' ? 'text-primary font-bold' : 'text-on-surface'}">${t('lang.ko')}</button>
               <button data-action="set-lang" data-lang="en" class="w-full text-left px-3 py-1.5 text-sm hover:bg-surface-container-low transition-colors ${currentLang === 'en' ? 'text-primary font-bold' : 'text-on-surface'}">${t('lang.en')}</button>
            </div>
         </div>
      </div>
    </header>
  `;
}

export function renderLayout(routeInfo, currentPath, params) {
  // Execute view render function
  const viewHtml = routeInfo.render(params);

  if (currentPath === 'login') {
    return `
      <div class="min-h-screen bg-surface-container-lowest text-on-surface selection:bg-primary/10 selection:text-primary">
        ${viewHtml}
      </div>
    `;
  }

  return `
    <div class="flex min-h-screen bg-surface-container-low text-on-surface selection:bg-primary/10 selection:text-primary">
      ${renderSidebar(currentPath)}
      <main class="flex-1 ml-[240px] flex flex-col min-h-screen">
        ${renderTopBar(routeInfo)}
        <div class="pt-24 px-10 pb-12 overflow-y-auto">
          ${viewHtml}
        </div>
      </main>
    </div>
  `;
}
