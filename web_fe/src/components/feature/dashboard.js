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
    <div class="bg-surface-container-lowest p-6 rounded-2xl shadow-ambient">
      <p class="text-sm text-on-surface-variant mb-2">${kpi.label}</p>
      <div class="flex items-end gap-3">
        <h3 class="text-4xl font-extrabold font-headline text-on-surface">${kpi.value}</h3>
        <span class="text-sm font-semibold ${kpi.trend.startsWith('+') ? 'text-green-600' : kpi.trend === t('dashboard.kpi.trend.caution') ? 'text-error' : 'text-on-surface-variant'} mb-1">${kpi.trend}</span>
      </div>
    </div>
  `).join('');

  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        ${renderKpiCards()}
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="lg:col-span-2 bg-surface-container-lowest rounded-2xl p-6 shadow-ambient">
          <div class="flex items-center justify-between mb-6">
            <h2 class="text-lg font-bold font-headline text-on-surface">${t('dashboard.area.title')}</h2>
            <button class="text-sm text-primary font-medium">${t('dashboard.area.viewAll')}</button>
          </div>
          <div class="grid grid-cols-2 gap-4">
            <a href="#area-detail?zone=A" data-link class="block bg-surface-container-low p-5 rounded-xl hover:bg-surface-container-high transition-colors cursor-pointer group">
              <div class="flex justify-between items-center mb-4">
                <h3 class="font-bold text-on-surface">A Zone</h3>
                <span class="text-xs bg-primary/10 text-primary px-2 py-1 rounded-md">${t('dashboard.area.active')}</span>
              </div>
              <p class="text-3xl font-headline font-bold text-on-surface group-hover:text-primary transition-colors">342<span class="text-sm font-body font-normal text-on-surface-variant">${t('dashboard.kpi.unit.times')}</span></p>
            </a>
            <a href="#area-detail?zone=B" data-link class="block bg-surface-container-low p-5 rounded-xl hover:bg-surface-container-high transition-colors cursor-pointer group">
              <div class="flex justify-between items-center mb-4">
                <h3 class="font-bold text-on-surface">B Zone</h3>
                <span class="text-xs bg-surface-container-highest text-on-surface-variant px-2 py-1 rounded-md">${t('dashboard.area.normal')}</span>
              </div>
              <p class="text-3xl font-headline font-bold text-on-surface group-hover:text-primary transition-colors">128<span class="text-sm font-body font-normal text-on-surface-variant">${t('dashboard.kpi.unit.times')}</span></p>
            </a>
          </div>
        </div>

        <div class="bg-surface-container-lowest rounded-2xl p-6 shadow-ambient">
           <h2 class="text-lg font-bold font-headline text-on-surface mb-6">${t('dashboard.alerts.title')}</h2>
           <div class="space-y-4">
              <div class="flex gap-4 items-start">
                <div class="w-2 h-2 rounded-full bg-error mt-2"></div>
                <div>
                  <p class="text-sm font-semibold text-on-surface">${t('dashboard.alerts.stockWarning')}</p>
                  <p class="text-xs text-on-surface-variant mt-1">${t('dashboard.alerts.stockDesc')}</p>
                  <p class="text-xs text-on-surface-variant/70 mt-1">${t('dashboard.alerts.time10m')}</p>
                </div>
              </div>
              <div class="flex gap-4 items-start">
                <div class="w-2 h-2 rounded-full bg-primary mt-2"></div>
                <div>
                  <p class="text-sm font-semibold text-on-surface">${t('dashboard.alerts.plotterDone')}</p>
                  <p class="text-xs text-on-surface-variant mt-1">${t('dashboard.alerts.plotterDesc')}</p>
                  <p class="text-xs text-on-surface-variant/70 mt-1">${t('dashboard.alerts.time1h')}</p>
                </div>
              </div>
           </div>
        </div>
      </div>

      <!-- Snapshot Comparison Section -->
      <div class="bg-surface-container-lowest rounded-2xl p-6 shadow-ambient border border-outline-variant/10">
         <h2 class="text-lg font-bold font-headline text-on-surface mb-6">${t('dashboard.event.title')}</h2>
         <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div class="grid grid-cols-2 gap-4">
              <!-- Before -->
              <div class="space-y-2">
                <div class="flex justify-between items-center">
                  <p class="text-[10px] font-black text-on-surface-variant uppercase tracking-widest">${t('dashboard.event.before')}</p>
                  <span class="text-[9px] font-bold text-on-surface-variant/60">14:20:12</span>
                </div>
                <div class="relative rounded-xl overflow-hidden aspect-video bg-slate-900 border border-outline-variant/15 shadow-sm">
                  <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuDtMZassIruwSIl4hWwBmjYEOSwe1xMAC_XRikFg9OzgTZstQWMkKoYWh20Tw7j2MOjq4rZYJNg8iLbRGQ14bAx7IszNdKDc7sj2lJoBZoctJv86ndI7AojpG3THEGflq3iahUyi493z84mr7PFWnlmkmfgyclz0lBtfKmHvNkoiXPLHMfiuWFK9QrOraNv5aJ5XqtHhJa7aOKxg3zzNOQGqP8zJQF-GdXegy0EUiUVGsStosmOXjLjMGfYUAVhLENOfnYnfwhwInw" class="w-full h-full object-cover opacity-80">
                </div>
              </div>
              <!-- After -->
              <div class="space-y-2">
                <div class="flex justify-between items-center">
                  <p class="text-[10px] font-black text-on-surface-variant uppercase tracking-widest">${t('dashboard.event.after')}</p>
                  <span class="text-[9px] font-bold text-on-surface-variant/60">14:21:45</span>
                </div>
                <div class="relative rounded-xl overflow-hidden aspect-video bg-slate-900 border border-outline-variant/15 shadow-sm">
                  <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuCe_1-m2fig1SazbfaDr-WUGmCa_JntCWGqeVYpQfgLTuHHmZyn3AFGuIIaorKtTd-fKQd3xN1fk2ln0WmaNpV7JetALibCRV3jRRADxazpGxnzEmglHo3PLk_bhLD_K4ahpsVBDAq2IkOCSTwlo1HgfF7gRQ5sCl477o5PSOewt5KTK8v8s2Yi-3IrdHKadhfFJQ3-N7RgJYPYpOAn9BMQcaPe2ScZAAdgPVCstvd4ZJo7bbiK0xL2_A17X2X4zctZC0ETHsarzTM" class="w-full h-full object-cover opacity-80">
                  <div class="absolute inset-0 flex items-center justify-center">
                     <div class="bg-error/90 text-on-error px-3 py-1 rounded-full text-[10px] font-black shadow-lg animate-pulse ring-4 ring-error/20">-2 Units</div>
                  </div>
                </div>
              </div>
            </div>

            <div class="flex flex-col justify-center">
               <div class="bg-surface-container-low rounded-2xl p-5 border border-outline-variant/10">
                  <div class="flex justify-between items-center mb-4 pb-4 border-b border-outline-variant/10">
                     <div class="flex items-center gap-2">
                        <span class="material-symbols-outlined text-primary text-sm">location_on</span>
                        <span class="text-xs font-black text-on-surface uppercase tracking-widest">A Zone / Sec-3</span>
                     </div>
                     <span class="px-2 py-0.5 bg-primary/10 text-primary text-[10px] font-black rounded uppercase">${t('area.detail.estPicking')}</span>
                  </div>
                  
                  <div class="space-y-4">
                     <div class="flex items-center justify-between">
                        <div>
                           <p class="text-xs font-bold text-on-surface">Tylenol 500mg</p>
                           <p class="text-[10px] text-on-surface-variant font-mono">SKU-1002</p>
                        </div>
                        <div class="text-right">
                           <div class="flex items-center gap-2 justify-end">
                              <span class="text-xs text-on-surface-variant line-through">12</span>
                              <span class="material-symbols-outlined text-xs text-on-surface-variant">arrow_forward</span>
                              <span class="text-sm font-black text-error">10</span>
                           </div>
                           <p class="text-[10px] font-black text-error/80 mt-0.5">-2 ${t('dashboard.kpi.unit.count')}</p>
                        </div>
                     </div>
                  </div>

                  <button class="w-full mt-6 py-2.5 rounded-lg bg-surface-container-highest text-on-surface text-[10px] font-black uppercase tracking-widest hover:bg-surface-container-high transition-colors">
                     ${t('ai.viewAllLogs')}
                  </button>
               </div>
            </div>
         </div>
      </div>
    </div>
  `;
}
