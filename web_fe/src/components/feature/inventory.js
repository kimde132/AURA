import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

export function inventoryView() {
  const dummyData = [
    { sku: 'SKU-1001', name: 'Amoxicillin 250mg', qty: 120, safeQty: 50, zone: 'A', section: 'Sec-1', consumption: 450, lastUpdate: '10:45', trend: 'up' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', qty: 45, safeQty: 100, zone: 'A', section: 'Sec-3', consumption: 890, lastUpdate: '14:21', trend: 'down' },
    { sku: 'SKU-1003', name: 'Epinephrine Injection', qty: 8, safeQty: 10, zone: 'B', section: 'Sec-2', consumption: 12, lastUpdate: '09:30', trend: 'down' },
    { sku: 'SKU-1004', name: 'Saline 1L', qty: 300, safeQty: 200, zone: 'C', section: 'Sec-4', consumption: 1200, lastUpdate: '11:15', trend: 'stable' },
  ];

  const totalSku = dummyData.length;
  const totalQty = dummyData.reduce((acc, curr) => acc + curr.qty, 0);
  const underStock = dummyData.filter(d => d.qty < d.safeQty).length;

  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Top Header & Search -->
      <div class="flex flex-col md:flex-row justify-between items-end gap-6">
        <div>
          <h2 class="text-3xl font-black font-headline text-on-surface tracking-tight">${t('inventory.title')}</h2>
          <p class="text-on-surface-variant mt-1 font-medium">${t('inventory.listTitle')}</p>
        </div>
        <div class="flex gap-3">
          <div class="relative group">
            <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant/40 group-focus-within:text-primary transition-colors">search</span>
            <input type="text" placeholder="${t('inventory.search')}" class="bg-surface-container-lowest border border-outline-variant/15 outline-none px-10 py-2.5 rounded-xl text-sm w-72 focus:ring-4 focus:ring-primary/10 focus:border-primary transition-all">
          </div>
          <button class="bg-surface-container-lowest text-on-surface-variant border border-outline-variant/15 px-5 py-2.5 rounded-xl text-sm font-bold hover:bg-surface-container-high transition-all flex items-center gap-2">
            <span class="material-symbols-outlined text-sm">filter_list</span>
            ${t('inventory.filter')}
          </button>
        </div>
      </div>

      <!-- Hero Cards & Distribution -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        <!-- Stats Summary (Bento Boxes) -->
        <div class="lg:col-span-8 grid grid-cols-1 sm:grid-cols-3 gap-6">
          <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border border-outline-variant/10 relative overflow-hidden group">
            <div class="absolute top-0 right-0 w-24 h-24 bg-primary/5 rounded-full -mr-12 -mt-12 group-hover:scale-150 transition-transform duration-700"></div>
            <p class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-widest mb-4">${t('inventory.summary.totalSku')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-4xl font-black headline text-on-surface">${totalSku}</span>
              <span class="text-xs font-bold text-on-surface-variant/40">${t('inventory.summary.types')}</span>
            </div>
            <div class="mt-4 flex items-center gap-2 text-[10px] font-bold text-green-600">
              <span class="material-symbols-outlined text-xs">trending_up</span>
              <span>${t('inventory.summary.skuTrend')}</span>
            </div>
          </div>

          <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border border-outline-variant/10 relative overflow-hidden group">
            <p class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-widest mb-4">${t('inventory.summary.totalQty')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-4xl font-black headline text-on-surface">${totalQty.toLocaleString()}</span>
              <span class="text-xs font-bold text-on-surface-variant/40">${t('inventory.summary.units')}</span>
            </div>
            <div class="mt-4 flex items-center gap-2 text-[10px] font-bold text-slate-400">
              <span class="material-symbols-outlined text-xs">history</span>
              <span>${t('inventory.summary.lastUpdate')}</span>
            </div>
          </div>

          <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border-l-4 border-error relative overflow-hidden group">
            <p class="text-[10px] font-black text-error/60 uppercase tracking-widest mb-4">${t('inventory.summary.underStock')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-4xl font-black headline text-error">${underStock}</span>
              <span class="text-xs font-bold text-error/40">${t('inventory.summary.alerts')}</span>
            </div>
            <div class="mt-4 flex items-center gap-2 text-[10px] font-black text-error animate-pulse">
              <span class="material-symbols-outlined text-xs">warning</span>
              <span>${t('inventory.summary.actionReq')}</span>
            </div>
          </div>
        </div>

        <!-- Distribution Chart (Donut Simulation) -->
        <div class="lg:col-span-4 bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border border-outline-variant/10 flex items-center gap-6">
          <div class="relative w-32 h-32 flex-shrink-0">
            <svg viewBox="0 0 36 36" class="w-full h-full transform -rotate-90">
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-surface-container-low" stroke-width="4"></circle>
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-primary" stroke-width="4" stroke-dasharray="60, 100" stroke-linecap="round"></circle>
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-secondary" stroke-width="4" stroke-dasharray="25, 100" stroke-dashoffset="-60" stroke-linecap="round"></circle>
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-tertiary" stroke-width="4" stroke-dasharray="15, 100" stroke-dashoffset="-85" stroke-linecap="round"></circle>
            </svg>
            <div class="absolute inset-0 flex flex-col items-center justify-center">
              <span class="text-lg font-black headline text-on-surface">3 Zones</span>
            </div>
          </div>
          <div class="space-y-2 flex-1">
            <div class="flex items-center justify-between text-[10px] font-bold">
              <div class="flex items-center gap-2"><span class="w-2 h-2 rounded-full bg-primary"></span><span class="text-on-surface-variant">Zone A</span></div>
              <span class="text-on-surface">60%</span>
            </div>
            <div class="flex items-center justify-between text-[10px] font-bold">
              <div class="flex items-center gap-2"><span class="w-2 h-2 rounded-full bg-secondary"></span><span class="text-on-surface-variant">Zone B</span></div>
              <span class="text-on-surface">25%</span>
            </div>
            <div class="flex items-center justify-between text-[10px] font-bold">
              <div class="flex items-center gap-2"><span class="w-2 h-2 rounded-full bg-tertiary"></span><span class="text-on-surface-variant">Zone C</span></div>
              <span class="text-on-surface">15%</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Inventory Table -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/10 overflow-hidden">
        <div class="px-8 py-6 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-lowest/50">
           <div class="flex items-center gap-3">
             <span class="w-1 h-6 bg-primary rounded-full"></span>
             <span class="text-lg font-black headline text-on-surface uppercase tracking-tight">${t('inventory.table.title')}</span>
           </div>
           <span id="plotter-badge" class="${store.getState().isPlotterScanning ? '' : 'hidden'} flex items-center gap-2 text-[10px] font-black bg-tertiary-fixed/30 text-on-tertiary-fixed-variant px-4 py-2 rounded-full animate-pulse border border-tertiary/20">
             <span class="material-symbols-outlined text-sm">precision_manufacturing</span>
             ${t('inventory.plotterWait')}
           </span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left">
            <thead>
              <tr class="bg-surface-container-low/50 text-[10px] text-on-surface-variant/60 uppercase tracking-[0.2em] font-black border-b border-outline-variant/10">
                <th class="px-8 py-5">${t('inventory.col.sku')}</th>
                <th class="px-8 py-5">${t('inventory.col.name')}</th>
                <th class="px-8 py-5">${t('inventory.col.zone')}</th>
                <th class="px-8 py-5 text-right">${t('inventory.col.qty')}</th>
                <th class="px-8 py-5 text-right">${t('inventory.col.shortage')}</th>
                <th class="px-8 py-5 text-center">${t('inventory.col.trend')}</th>
                <th class="px-8 py-5 text-right">${t('inventory.col.lastUpdate')}</th>
                <th class="px-8 py-5 text-right">${t('inventory.col.status')}</th>
                <th class="px-8 py-5"></th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/5">
              ${dummyData.map(item => {
                const shortage = Math.max(0, item.safeQty - item.qty);
                const isCritical = item.qty < item.safeQty;
                return `
                  <tr class="group hover:bg-surface-container-low/50 transition-all ${isCritical ? 'bg-error/5' : ''}">
                    <td class="px-8 py-5 font-mono text-[11px] text-on-surface-variant/70">${item.sku}</td>
                    <td class="px-8 py-5">
                      <div class="font-black text-on-surface">${item.name}</div>
                      <div class="text-[10px] font-bold text-on-surface-variant/40 mt-0.5">${item.section}</div>
                    </td>
                    <td class="px-8 py-5">
                      <span class="px-2.5 py-1 bg-surface-container-high rounded-lg text-[10px] font-black text-on-surface-variant uppercase tracking-widest">${item.zone}</span>
                    </td>
                    <td class="px-8 py-5 font-black headline text-right text-lg ${isCritical ? 'text-error' : 'text-on-surface'}">${item.qty}</td>
                    <td class="px-8 py-5 text-right">
                      ${shortage > 0 
                        ? `<span class="font-black headline text-error animate-pulse">-${shortage}</span>` 
                        : `<span class="text-on-surface-variant/20 font-black">-</span>`}
                    </td>
                    <td class="px-8 py-5 text-center">
                      ${item.trend === 'up' ? '<span class="material-symbols-outlined text-green-500 text-base font-black">trending_up</span>' : 
                        item.trend === 'down' ? '<span class="material-symbols-outlined text-error text-base font-black">trending_down</span>' : 
                        '<span class="material-symbols-outlined text-on-surface-variant/20 text-base">trending_flat</span>'}
                    </td>
                    <td class="px-8 py-5 text-right text-[11px] font-black text-on-surface-variant/40 uppercase tracking-tighter">${item.lastUpdate}</td>
                    <td class="px-8 py-5 text-right">
                      ${isCritical 
                        ? `<span class="text-[10px] bg-error text-on-error px-3 py-1 rounded-full font-black uppercase tracking-widest shadow-lg shadow-error/20">${t('inventory.status.short')}</span>` 
                        : `<span class="text-[10px] bg-primary/10 text-primary px-3 py-1 rounded-full font-black uppercase tracking-widest">${t('inventory.status.normal')}</span>`}
                    </td>
                    <td class="px-8 py-5 text-right">
                      <button class="w-8 h-8 rounded-full hover:bg-primary/10 hover:text-primary text-on-surface-variant/40 transition-all flex items-center justify-center">
                        <span class="material-symbols-outlined text-xl">tune</span>
                      </button>
                    </td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/30 border-t border-outline-variant/10 text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest">
           ${t('inventory.table.subtitle').replace('{count}', dummyData.length)}
        </div>
      </div>
    </div>
  `;
}

inventoryView.init = () => {
  const badge = document.getElementById('plotter-badge');
  if(!badge) return;
  store.subscribe((state) => {
    if (state.isPlotterScanning) {
      badge.classList.remove('hidden');
    } else {
      badge.classList.add('hidden');
    }
  });
};
