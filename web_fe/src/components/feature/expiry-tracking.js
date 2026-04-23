import { t } from '../../core/i18n.js';

export function expiryTrackingView() {
  const expiringTop3 = [
    { sku: 'SKU-2051', name: 'Glucose 500ml', expiry: '2024-05-10', dday: 15, status: 'critical' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', expiry: '2024-05-17', dday: 22, status: 'warning' },
    { sku: 'SKU-3099', name: 'Band-aid (L)', expiry: '2024-05-25', dday: 30, status: 'warning' },
  ];

  const fullList = [
    { sku: 'SKU-2051', name: 'Glucose 500ml', expiry: '2024-05-10', confidence: '99%', status: 'expiring' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', expiry: '2024-05-17', confidence: '75%', status: 'pending' },
    { sku: 'SKU-3099', name: 'Band-aid (L)', expiry: '2024-05-25', confidence: '98%', status: 'expiring' },
    { sku: 'SKU-4022', name: 'Aspirin 100mg', expiry: '2025-10-12', confidence: '96%', status: 'normal' },
    { sku: 'SKU-5011', name: 'Vitamin C', expiry: '2025-12-01', confidence: '94%', status: 'normal' },
  ];

  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Top Stats Section -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- FEFO Rate Card -->
        <div class="bg-surface-container-lowest p-8 rounded-3xl shadow-ambient border border-outline-variant/10 flex flex-col justify-between">
          <div>
            <p class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-widest mb-4">${t('expiry.fefoRate')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-5xl font-black headline text-primary">96.2%</span>
              <span class="text-xs font-bold text-green-600">▲ 1.2%</span>
            </div>
          </div>
          <div class="mt-8 h-2 bg-surface-container-low rounded-full overflow-hidden">
            <div class="bg-primary h-full w-[96.2%] rounded-full"></div>
          </div>
        </div>

        <!-- Expiring Top 3 (Simplified) -->
        <div class="lg:col-span-2 bg-surface-container-lowest p-8 rounded-3xl shadow-ambient border border-outline-variant/10">
          <h3 class="text-lg font-black font-headline text-on-surface uppercase tracking-tight mb-6">${t('expiry.expiringTitle')}</h3>
          <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
            ${expiringTop3.map(item => `
              <div class="p-4 rounded-2xl bg-surface-container-low border border-outline-variant/10 hover:border-error/30 transition-all group">
                <p class="text-[10px] font-black text-on-surface-variant/50 mb-1">${item.sku}</p>
                <p class="font-bold text-on-surface truncate mb-3">${item.name}</p>
                <div class="flex justify-between items-end">
                   <span class="text-sm font-black text-error">D-${item.dday}</span>
                   <span class="text-[10px] font-bold text-on-surface-variant/40">${item.expiry}</span>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      </div>

      <!-- Integrated Expiry List Section -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/10 overflow-hidden">
        <div class="px-8 py-6 border-b border-outline-variant/10 flex flex-col md:flex-row justify-between items-center gap-4 bg-surface-container-lowest/50">
           <div class="flex items-center gap-3">
             <span class="w-1 h-6 bg-primary rounded-full"></span>
             <span class="text-lg font-black headline text-on-surface uppercase tracking-tight">${t('expiry.title')} ${t('expList.btn.all')}</span>
           </div>
           
           <!-- Filters -->
           <div class="flex gap-2 p-1 bg-surface-container-low rounded-xl border border-outline-variant/10">
             <button class="px-4 py-1.5 bg-surface-container-lowest shadow-sm rounded-lg text-xs font-black text-primary uppercase tracking-widest">${t('expList.btn.all')}</button>
             <button class="px-4 py-1.5 text-xs font-bold text-on-surface-variant hover:text-primary transition-colors uppercase tracking-widest">${t('expList.btn.expiring')}</button>
             <button class="px-4 py-1.5 text-xs font-bold text-on-surface-variant hover:text-primary transition-colors uppercase tracking-widest">${t('expList.btn.pending')}</button>
           </div>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left">
            <thead>
              <tr class="bg-surface-container-low/30 text-[10px] text-on-surface-variant/60 uppercase tracking-[0.2em] font-black border-b border-outline-variant/10">
                <th class="px-8 py-5">${t('expList.col.skuName')}</th>
                <th class="px-8 py-5">${t('expList.col.expiry')}</th>
                <th class="px-8 py-5">${t('expList.col.confidence')}</th>
                <th class="px-8 py-5 text-right">${t('expList.col.status')}</th>
                <th class="px-8 py-5 text-right">${t('expList.col.manage')}</th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/5">
              ${fullList.map(item => `
                <tr class="group hover:bg-surface-container-low/50 transition-all">
                  <td class="px-8 py-5">
                    <div class="font-black text-on-surface">${item.name}</div>
                    <div class="text-[10px] font-bold text-on-surface-variant/40 mt-0.5">${item.sku}</div>
                  </td>
                  <td class="px-8 py-5 font-black headline ${item.status === 'expiring' ? 'text-error' : 'text-on-surface'}">${item.expiry}</td>
                  <td class="px-8 py-5">
                    <div class="flex items-center gap-3">
                       <div class="w-20 h-1.5 bg-surface-container-low rounded-full overflow-hidden">
                          <div class="h-full ${parseInt(item.confidence) < 80 ? 'bg-error' : 'bg-primary'}" style="width: ${item.confidence}"></div>
                       </div>
                       <span class="text-[10px] font-black text-on-surface-variant">${item.confidence}</span>
                    </div>
                  </td>
                  <td class="px-8 py-5 text-right">
                    ${item.status === 'pending' 
                      ? `<span class="text-[10px] bg-error-container text-on-error-container px-3 py-1 rounded-full font-black uppercase tracking-widest">${t('expList.status.pending')}</span>` 
                      : item.status === 'expiring'
                      ? `<span class="text-[10px] bg-tertiary-fixed/30 text-on-tertiary-fixed-variant px-3 py-1 rounded-full font-black uppercase tracking-widest">${t('expList.status.expiring')}</span>`
                      : `<span class="text-[10px] bg-primary/10 text-primary px-3 py-1 rounded-full font-black uppercase tracking-widest">${t('expList.status.normal')}</span>`}
                  </td>
                  <td class="px-8 py-5 text-right">
                    <button class="w-8 h-8 rounded-full hover:bg-primary/10 hover:text-primary text-on-surface-variant/40 transition-all flex items-center justify-center">
                      <span class="material-symbols-outlined text-lg">edit_square</span>
                    </button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/30 border-t border-outline-variant/10 text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest">
           System suggests FEFO prioritization for expiring items
        </div>
      </div>
    </div>
  `;
}
