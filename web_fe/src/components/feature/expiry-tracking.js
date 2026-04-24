import { t } from '../../core/i18n.js';

export function expiryTrackingView() {
  const expiringTop3 = [
    { sku: 'SKU-2051', name: 'Glucose 500ml IV Solution (Bag)', expiry: '2024-05-10', dday: 15, status: 'critical' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg Extra Strength Caplets', expiry: '2024-05-17', dday: 22, status: 'warning' },
    { sku: 'SKU-3099', name: 'Band-aid Adhesive Bandages (Large)', expiry: '2024-05-25', dday: 30, status: 'warning' },
  ];

  const fullList = [
    { sku: 'SKU-2051', name: 'Glucose 500ml', expiry: '2024-05-10', confidence: '99%', status: 'expiring' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', expiry: '2024-05-17', confidence: '75%', status: 'pending' },
    { sku: 'SKU-3099', name: 'Band-aid (L)', expiry: '2024-05-25', confidence: '98%', status: 'expiring' },
    { sku: 'SKU-4022', name: 'Aspirin 100mg', expiry: '2025-10-12', confidence: '96%', status: 'normal' },
    { sku: 'SKU-5011', name: 'Vitamin C', expiry: '2025-12-01', confidence: '94%', status: 'normal' },
  ];

  return `
    <div class="space-y-6 md:space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Top Stats Section -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- FEFO Rate Card -->
        <div class="bg-surface-container-lowest p-6 md:p-8 rounded-3xl shadow-ambient border border-outline-variant/5 flex flex-col justify-between group">
          <div>
            <p class="text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest mb-6">${t('expiry.fefoRate')}</p>
            <div class="flex items-baseline gap-3">
              <span class="text-4xl md:text-5xl font-black headline text-primary tracking-tighter">96.2%</span>
              <span class="text-[11px] font-black text-green-600 bg-green-50 px-2 py-0.5 rounded-full border border-green-100">▲ 1.2%</span>
            </div>
          </div>
          <div class="mt-8">
             <div class="flex justify-between text-[10px] font-black text-on-surface-variant/30 uppercase tracking-widest mb-2">
                <span>Current Performance</span>
                <span>Target 98%</span>
             </div>
             <div class="h-2 bg-surface-container-low rounded-full overflow-hidden shadow-inner">
               <div class="bg-primary h-full w-[96.2%] rounded-full shadow-[0_0_10px_rgba(42,92,255,0.3)] transition-all duration-1000"></div>
             </div>
          </div>
        </div>

        <!-- Expiring Top 3 (Simplified) -->
        <div class="lg:col-span-2 bg-surface-container-lowest p-6 md:p-8 rounded-3xl shadow-ambient border border-outline-variant/5">
          <div class="flex items-center gap-3 mb-8">
            <span class="w-1.5 h-6 bg-error rounded-full"></span>
            <h3 class="text-lg font-black font-headline text-on-surface uppercase tracking-tight">${t('expiry.expiringTitle')}</h3>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
            ${expiringTop3.map(item => `
              <div class="p-5 rounded-2xl bg-surface-container-low/50 border border-outline-variant/5 hover:border-error/20 transition-all group cursor-pointer">
                <p class="text-[10px] font-black text-on-surface-variant/30 mb-2 uppercase tracking-tighter">${item.sku}</p>
                <p class="text-sm font-black text-on-surface truncate-multiline mb-4 h-10 group-hover:text-error transition-colors" title="${item.name}">${item.name}</p>
                <div class="flex justify-between items-end pt-4 border-t border-outline-variant/5">
                   <span class="text-base font-black text-error headline tracking-tighter">D-${item.dday}</span>
                   <span class="text-[10px] font-bold text-on-surface-variant/40 font-mono">${item.expiry}</span>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      </div>

      <!-- Integrated Expiry List Section -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/5 overflow-hidden">
        <div class="px-6 md:px-8 py-5 md:py-6 border-b border-outline-variant/5 flex flex-col xl:flex-row justify-between items-start xl:items-center gap-6 bg-surface-container-lowest/50">
           <div class="flex items-center gap-3">
             <span class="w-1 h-6 bg-primary rounded-full"></span>
             <span class="text-base md:text-lg font-black headline text-on-surface uppercase tracking-tight">${t('expiry.title')} ${t('expList.btn.all')}</span>
           </div>
           
           <!-- Filters -->
           <div class="flex flex-wrap gap-2 p-1.5 bg-surface-container-low rounded-2xl border border-outline-variant/5 w-full xl:w-auto">
             <button class="flex-1 xl:flex-none px-5 py-2 bg-surface-container-lowest shadow-lg shadow-on-surface/5 rounded-xl text-[10px] font-black text-primary uppercase tracking-widest border border-primary/5 transition-all">${t('expList.btn.all')}</button>
             <button class="flex-1 xl:flex-none px-5 py-2 text-[10px] font-black text-on-surface-variant/60 hover:text-primary transition-all uppercase tracking-widest">${t('expList.btn.expiring')}</button>
             <button class="flex-1 xl:flex-none px-5 py-2 text-[10px] font-black text-on-surface-variant/60 hover:text-primary transition-all uppercase tracking-widest">${t('expList.btn.pending')}</button>
           </div>
        </div>

        <div class="overflow-x-auto no-scrollbar">
          <table class="w-full text-left border-spacing-0">
            <thead>
              <tr class="bg-surface-container-low/30 text-[10px] text-on-surface-variant/40 uppercase tracking-[0.2em] font-black border-b border-outline-variant/5">
                <th class="px-6 md:px-8 py-5 min-w-[200px]">${t('expList.col.skuName')}</th>
                <th class="px-6 md:px-8 py-5 whitespace-nowrap">${t('expList.col.expiry')}</th>
                <th class="px-6 md:px-8 py-5 min-w-[150px]">${t('expList.col.confidence')}</th>
                <th class="px-6 md:px-8 py-5 text-right whitespace-nowrap">${t('expList.col.status')}</th>
                <th class="px-6 md:px-8 py-5 text-right"></th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/5 font-medium">
              ${fullList.map(item => `
                <tr class="group hover:bg-surface-container-low/50 transition-all">
                  <td class="px-6 md:px-8 py-5">
                    <div class="font-black text-on-surface truncate pr-2">${item.name}</div>
                    <div class="text-[10px] font-black text-on-surface-variant/30 mt-1 uppercase tracking-tighter font-mono">${item.sku}</div>
                  </td>
                  <td class="px-6 md:px-8 py-5 font-black headline tracking-tighter ${item.status === 'expiring' ? 'text-error animate-pulse' : 'text-on-surface'}">${item.expiry}</td>
                  <td class="px-6 md:px-8 py-5">
                    <div class="flex items-center gap-4">
                       <div class="w-24 h-1.5 bg-surface-container-low rounded-full overflow-hidden shadow-inner">
                          <div class="h-full ${parseInt(item.confidence) < 80 ? 'bg-error' : 'bg-primary'} transition-all duration-700" style="width: ${item.confidence}"></div>
                       </div>
                       <span class="text-[10px] font-black text-on-surface-variant/60 font-mono">${item.confidence}</span>
                    </div>
                  </td>
                  <td class="px-6 md:px-8 py-5 text-right">
                    ${item.status === 'pending' 
                      ? `<span class="text-[9px] bg-error-container text-on-error-container px-3 py-1.5 rounded-lg font-black uppercase tracking-widest whitespace-nowrap shadow-sm shadow-error/10">${t('expList.status.pending')}</span>` 
                      : item.status === 'expiring'
                      ? `<span class="text-[9px] bg-tertiary-fixed/20 text-on-tertiary-fixed-variant px-3 py-1.5 rounded-lg font-black uppercase tracking-widest whitespace-nowrap">${t('expList.status.expiring')}</span>`
                      : `<span class="text-[9px] bg-primary/10 text-primary px-3 py-1.5 rounded-lg font-black uppercase tracking-widest whitespace-nowrap">${t('expList.status.normal')}</span>`}
                  </td>
                  <td class="px-6 md:px-8 py-5 text-right">
                    <button class="w-9 h-9 rounded-xl hover:bg-primary/10 hover:text-primary text-on-surface-variant/30 transition-all flex items-center justify-center border border-transparent hover:border-primary/10">
                      <span class="material-symbols-outlined text-lg">edit_square</span>
                    </button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/30 border-t border-outline-variant/5 text-[10px] font-black text-on-surface-variant/30 uppercase tracking-widest">
           System suggests FEFO prioritization for expiring items
        </div>
      </div>
    </div>
  `;
}
