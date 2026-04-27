import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

export function dashboardView() {
  const kpis = [
    { label: t('dashboard.kpi.accuracy'), value: '99.8%', trend: '+0.2%' },
    { label: t('dashboard.kpi.fefo'), value: '98.5%', trend: '-0.1%' },
    { label: t('dashboard.kpi.expiry'), value: '12' + t('dashboard.kpi.unit.count'), trend: t('dashboard.kpi.trend.caution') },
    { label: t('dashboard.kpi.events'), value: '1,240' + t('dashboard.kpi.unit.times'), trend: '' }
  ];

  const renderKpiCards = () => kpis.map(kpi => `
    <div class="bg-surface-container-lowest p-5 md:p-6 rounded-2xl shadow-ambient border border-outline-variant/5">
      <p class="text-[10px] sm:text-xs md:text-sm text-on-surface-variant/60 font-black uppercase tracking-wider mb-2 truncate">${kpi.label}</p>
      <div class="flex items-end justify-between gap-2">
        <h3 class="text-3xl md:text-4xl font-black font-headline text-on-surface tracking-tight">${kpi.value}</h3>
        <span class="text-[10px] md:text-xs font-black ${kpi.trend.startsWith('+') ? 'text-green-600' : kpi.trend === t('dashboard.kpi.trend.caution') ? 'text-error animate-pulse' : 'text-on-surface-variant/40'} mb-1 whitespace-nowrap">${kpi.trend}</span>
      </div>
    </div>
  `).join('');

  return `
    <div class="space-y-6 md:space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Top KPI Grid -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">
        ${renderKpiCards()}
      </div>

      <!-- Analysis Section -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="lg:col-span-2 bg-surface-container-lowest rounded-3xl p-6 md:p-8 shadow-ambient border border-outline-variant/5">
          <div class="flex items-center justify-between mb-8">
            <div class="flex items-center gap-3">
               <span class="w-1.5 h-6 bg-primary rounded-full"></span>
               <h2 class="text-lg md:text-xl font-black font-headline text-on-surface uppercase tracking-tight">${t('dashboard.area.title')}</h2>
            </div>
            <!-- View All Button Removed -->
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <a href="#area-detail?zone=A" data-link class="block bg-surface-container-low/50 p-6 rounded-2xl hover:bg-surface-container-high transition-all border border-transparent hover:border-primary/20 group">
              <div class="flex justify-between items-center mb-6">
                <h3 class="font-black text-on-surface-variant/60 text-xs uppercase tracking-widest">A Zone</h3>
                <span class="text-[9px] font-black bg-primary text-on-primary px-2.5 py-1 rounded-full uppercase tracking-widest shadow-sm shadow-primary/20">${t('dashboard.area.active')}</span>
              </div>
              <p class="text-4xl font-headline font-black text-on-surface group-hover:text-primary transition-colors tracking-tighter">342<span class="text-xs font-body font-bold text-on-surface-variant/40 ml-1 uppercase">${t('dashboard.kpi.unit.times')}</span></p>
            </a>
            <a href="#area-detail?zone=B" data-link class="block bg-surface-container-low/50 p-6 rounded-2xl hover:bg-surface-container-high transition-all border border-transparent hover:border-outline-variant/20 group">
              <div class="flex justify-between items-center mb-6">
                <h3 class="font-black text-on-surface-variant/60 text-xs uppercase tracking-widest">B Zone</h3>
                <span class="text-[9px] font-black bg-surface-container-highest text-on-surface-variant/60 px-2.5 py-1 rounded-full uppercase tracking-widest">${t('dashboard.area.normal')}</span>
              </div>
              <p class="text-4xl font-headline font-black text-on-surface group-hover:text-primary transition-colors tracking-tighter">128<span class="text-xs font-body font-bold text-on-surface-variant/40 ml-1 uppercase">${t('dashboard.kpi.unit.times')}</span></p>
            </a>
          </div>
        </div>

        <div class="bg-surface-container-lowest rounded-3xl p-6 md:p-8 shadow-ambient border border-outline-variant/5">
           <h2 class="text-lg font-black font-headline text-on-surface uppercase tracking-tight mb-8">${t('dashboard.alerts.title')}</h2>
           <div class="space-y-6">
              <div class="flex gap-5 items-start group">
                <div class="w-1.5 h-1.5 rounded-full bg-error mt-2 shadow-[0_0_10px_rgba(239,68,68,0.5)]"></div>
                <div class="flex-1">
                  <p class="text-sm font-black text-on-surface leading-none">${t('dashboard.alerts.stockWarning')}</p>
                  <p class="text-[11px] text-on-surface-variant/60 mt-2 font-medium leading-relaxed truncate-multiline">${t('dashboard.alerts.stockDesc')}</p>
                  <p class="text-[10px] font-black text-error/50 mt-2 uppercase tracking-tighter">${t('dashboard.alerts.time10m')}</p>
                </div>
              </div>
              <div class="flex gap-5 items-start group">
                <div class="w-1.5 h-1.5 rounded-full bg-primary mt-2 shadow-[0_0_10px_rgba(42,92,255,0.5)]"></div>
                <div class="flex-1">
                  <p class="text-sm font-black text-on-surface leading-none">${t('dashboard.alerts.plotterDone')}</p>
                  <p class="text-[11px] text-on-surface-variant/60 mt-2 font-medium leading-relaxed truncate-multiline">${t('dashboard.alerts.plotterDesc')}</p>
                  <p class="text-[10px] font-black text-primary/50 mt-2 uppercase tracking-tighter">${t('dashboard.alerts.time1h')}</p>
                </div>
              </div>
           </div>
        </div>
      </div>

      <!-- Snapshot Comparison Section -->
      <div class="bg-surface-container-lowest rounded-3xl p-6 md:p-8 shadow-ambient border border-outline-variant/5">
         <div class="flex items-center gap-3 mb-8">
            <span class="w-1.5 h-6 bg-tertiary-fixed text-on-tertiary-fixed-variant rounded-full flex items-center justify-center font-black text-[10px]">!</span>
            <h2 class="text-lg md:text-xl font-black font-headline text-on-surface uppercase tracking-tight">${t('dashboard.event.title')}</h2>
         </div>
         <div class="grid grid-cols-1 xl:grid-cols-2 gap-10">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <!-- Before -->
              <div class="space-y-3">
                <div class="flex justify-between items-center">
                  <p class="text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest">${t('dashboard.event.before')}</p>
                  <span class="text-[9px] font-bold text-on-surface-variant/40 font-mono tracking-tighter">14:20:12</span>
                </div>
                <div class="relative rounded-2xl overflow-hidden aspect-video bg-slate-900 border border-outline-variant/10 shadow-inner group">
                  <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuDtMZassIruwSIl4hWwBmjYEOSwe1xMAC_XRikFg9OzgTZstQWMkKoYWh20Tw7j2MOjq4rZYJNg8iLbRGQ14bAx7IszNdKDc7sj2lJoBZoctJv86ndI7AojpG3THEGflq3iahUyi493z84mr7PFWnlmkmfgyclz0lBtfKmHvNkoiXPLHMfiuWFK9QrOraNv5aJ5XqtHhJa7aOKxg3zzNOQGqP8zJQF-GdXegy0EUiUVGsStosmOXjLjMGfYUAVhLENOfnYnfwhwInw" class="w-full h-full object-cover opacity-70 group-hover:scale-110 transition-transform duration-1000">
                </div>
              </div>
              <!-- After -->
              <div class="space-y-3">
                <div class="flex justify-between items-center">
                  <p class="text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest">${t('dashboard.event.after')}</p>
                  <span class="text-[9px] font-bold text-on-surface-variant/40 font-mono tracking-tighter">14:21:45</span>
                </div>
                <div class="relative rounded-2xl overflow-hidden aspect-video bg-slate-900 border border-outline-variant/10 shadow-inner group">
                  <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuCe_1-m2fig1SazbfaDr-WUGmCa_JntCWGqeVYpQfgLTuHHmZyn3AFGuIIaorKtTd-fKQd3xN1fk2ln0WmaNpV7JetALibCRV3jRRADxazpGxnzEmglHo3PLk_bhLD_K4ahpsVBDAq2IkOCSTwlo1HgfF7gRQ5sCl477o5PSOewt5KTK8v8s2Yi-3IrdHKadhfFJQ3-N7RgJYPYpOAn9BMQcaPe2ScZAAdgPVCstvd4ZJo7bbiK0xL2_A17X2X4zctZC0ETHsarzTM" class="w-full h-full object-cover opacity-70 group-hover:scale-110 transition-transform duration-1000">
                  <div class="absolute inset-0 flex items-center justify-center pointer-events-none">
                     <div class="bg-error/90 text-on-error px-4 py-1.5 rounded-full text-[10px] font-black shadow-2xl shadow-error/40 animate-bounce ring-4 ring-error/20">-2 Units</div>
                  </div>
                </div>
              </div>
            </div>

            <div class="flex flex-col justify-center">
               <div class="bg-surface-container-low/50 rounded-3xl p-6 md:p-8 border border-outline-variant/10 relative overflow-hidden group">
                  <div class="absolute top-0 right-0 w-32 h-32 bg-primary/5 rounded-full -mr-16 -mt-16 transition-transform duration-700 group-hover:scale-150"></div>
                  
                  <div class="flex flex-wrap justify-between items-center gap-4 mb-8 pb-6 border-b border-outline-variant/10 relative z-10">
                     <div class="flex items-center gap-3">
                        <span class="material-symbols-outlined text-primary text-xl">location_on</span>
                        <span class="text-[11px] font-black text-on-surface uppercase tracking-widest">A Zone / Section-3</span>
                     </div>
                     <span class="px-3 py-1 bg-primary/10 text-primary text-[9px] font-black rounded-full uppercase tracking-widest border border-primary/10 shadow-sm">${t('area.detail.estPicking')}</span>
                  </div>
                  
                  <div class="space-y-6 relative z-10">
                     <div class="flex items-center justify-between gap-4">
                        <div class="min-w-0">
                           <p class="text-sm md:text-base font-black text-on-surface truncate pr-2">Tylenol 500mg Extra Strength</p>
                           <p class="text-[10px] text-on-surface-variant/40 font-black mt-1 uppercase tracking-tighter font-mono">SKU ID: 100204-TR</p>
                        </div>
                        <div class="text-right flex-shrink-0">
                           <div class="flex items-center gap-2 justify-end mb-1">
                              <span class="text-xs font-bold text-on-surface-variant/40 line-through">12</span>
                              <span class="material-symbols-outlined text-xs text-on-surface-variant/20">trending_flat</span>
                              <span class="text-lg font-black text-error headline tracking-tighter">10</span>
                           </div>
                           <p class="text-[10px] font-black text-error/60 uppercase tracking-widest">-2 ${t('dashboard.kpi.unit.count')}</p>
                        </div>
                     </div>
                  </div>

                  <button data-action="open-log-modal" class="w-full mt-10 py-3.5 rounded-2xl bg-surface-container-highest/50 text-on-surface-variant text-[10px] font-black uppercase tracking-widest hover:bg-primary hover:text-on-primary hover:shadow-lg hover:shadow-primary/20 transition-all border border-outline-variant/10 hover:border-transparent">
                     ${t('ai.viewAllLogs')}
                  </button>
               </div>
            </div>
         </div>
      </div>

      <!-- Log Modal -->
      <div id="log-modal" class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-on-surface/40 backdrop-blur-sm opacity-0 pointer-events-none transition-all duration-300">
         <div class="bg-surface-container-lowest w-full max-w-2xl rounded-3xl shadow-2xl border border-outline-variant/10 overflow-hidden scale-95 transition-transform duration-300">
            <div class="px-8 py-6 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-low/30">
               <div class="flex items-center gap-3">
                  <span class="material-symbols-outlined text-primary">history</span>
                  <h3 class="text-lg font-black font-headline text-on-surface uppercase tracking-tight">${t('ai.viewAllLogs')}</h3>
               </div>
               <button data-action="close-log-modal" class="w-8 h-8 rounded-full hover:bg-surface-container-high transition-colors flex items-center justify-center text-on-surface-variant">
                  <span class="material-symbols-outlined">close</span>
               </button>
            </div>
            <div class="p-8 max-h-[60vh] overflow-y-auto no-scrollbar space-y-4">
               <!-- Mock Log Items -->
               ${[1, 2, 3, 4, 5].map(i => `
                  <div class="flex gap-4 p-4 rounded-2xl bg-surface-container-low/50 border border-outline-variant/5">
                     <div class="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center text-primary flex-shrink-0">
                        <span class="material-symbols-outlined text-lg">inventory_2</span>
                     </div>
                     <div class="flex-1 min-w-0">
                        <div class="flex justify-between items-start mb-1">
                           <p class="text-sm font-black text-on-surface truncate">Tylenol 500mg Picking Detected</p>
                           <span class="text-[9px] font-bold text-on-surface-variant/40 font-mono">14:2${i}:12</span>
                        </div>
                        <p class="text-[11px] text-on-surface-variant/60 font-medium">Quantity changed from 12 to 10 in Section-3 (Zone A)</p>
                     </div>
                  </div>
               `).join('')}
            </div>
            <div class="p-6 bg-surface-container-low/30 border-t border-outline-variant/10 flex justify-end">
               <a href="#motion-analysis-logs" data-link data-action="close-log-modal" class="text-[10px] font-black text-primary uppercase tracking-widest hover:underline decoration-2 underline-offset-4">
                  Go to Motion Analysis Logs →
               </a>
            </div>
         </div>
      </div>
    </div>
  `;
}

dashboardView.init = () => {
    const root = document.getElementById('root');
    const modal = document.getElementById('log-modal');
    const modalContent = modal?.querySelector('div');

    const openModal = () => {
        modal.classList.remove('opacity-0', 'pointer-events-none');
        modalContent.classList.remove('scale-95');
        modalContent.classList.add('scale-100');
    };

    const closeModal = () => {
        modal.classList.add('opacity-0', 'pointer-events-none');
        modalContent.classList.remove('scale-100');
        modalContent.classList.add('scale-95');
    };

    root.addEventListener('click', (e) => {
        if (e.target.closest('[data-action="open-log-modal"]')) {
            openModal();
        }
        if (e.target.closest('[data-action="close-log-modal"]') || (modal && e.target === modal)) {
            closeModal();
        }
    });
};
