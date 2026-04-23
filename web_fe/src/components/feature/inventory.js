import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

export function inventoryView() {
  const dummyData = [
    { sku: 'SKU-1001', name: 'Amoxicillin 250mg Capsules (100ct)', qty: 120, safeQty: 50, zone: 'A', section: 'Sec-1', consumption: 450, lastUpdate: '10:45', trend: 'up' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg Extra Strength Caplets (50ct)', qty: 45, safeQty: 100, zone: 'A', section: 'Sec-3', consumption: 890, lastUpdate: '14:21', trend: 'down' },
    { sku: 'SKU-1003', name: 'Epinephrine Auto-Injector 0.3mg', qty: 8, safeQty: 10, zone: 'B', section: 'Sec-2', consumption: 12, lastUpdate: '09:30', trend: 'down' },
    { sku: 'SKU-1004', name: 'Normal Saline 1L IV Bag (Standard)', qty: 300, safeQty: 200, zone: 'C', section: 'Sec-4', consumption: 1200, lastUpdate: '11:15', trend: 'stable' },
  ];

  const totalSku = dummyData.length;
  const totalQty = dummyData.reduce((acc, curr) => acc + curr.qty, 0);
  const underStock = dummyData.filter(d => d.qty < d.safeQty).length;

  return `
    <div class="space-y-6 md:space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Top Header & Search -->
      <div class="flex flex-col lg:flex-row justify-between items-start lg:items-end gap-6">
        <div class="max-w-full">
          <h2 class="text-2xl md:text-3xl font-black font-headline text-on-surface tracking-tight truncate">${t('inventory.title')}</h2>
          <p class="text-on-surface-variant/60 mt-1 font-bold text-xs md:text-sm uppercase tracking-widest truncate">${t('inventory.listTitle')}</p>
        </div>
        <div class="flex flex-col sm:flex-row gap-3 w-full lg:w-auto">
          <div class="relative group flex-1 sm:flex-none">
            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant/30 group-focus-within:text-primary transition-colors text-lg">search</span>
            <input type="text" placeholder="${t('inventory.search')}" class="bg-surface-container-lowest border border-outline-variant/10 outline-none px-12 py-3 rounded-2xl text-sm w-full sm:w-72 focus:ring-4 focus:ring-primary/5 focus:border-primary/30 transition-all font-medium">
          </div>
          <button class="bg-surface-container-lowest text-on-surface-variant/60 border border-outline-variant/10 px-6 py-3 rounded-2xl text-[11px] font-black uppercase tracking-widest hover:bg-surface-container-high hover:text-on-surface transition-all flex items-center justify-center gap-2">
            <span class="material-symbols-outlined text-base">filter_list</span>
            ${t('inventory.filter')}
          </button>
        </div>
      </div>

      <!-- Hero Cards & Distribution -->
      <div class="grid grid-cols-1 xl:grid-cols-12 gap-6">
        
        <!-- Stats Summary (Bento Boxes) -->
        <div class="xl:col-span-8 grid grid-cols-1 sm:grid-cols-3 gap-6">
          <div class="bg-surface-container-lowest p-6 md:p-8 rounded-3xl shadow-ambient border border-outline-variant/5 relative overflow-hidden group">
            <div class="absolute top-0 right-0 w-24 h-24 bg-primary/5 rounded-full -mr-12 -mt-12 group-hover:scale-150 transition-transform duration-700"></div>
            <p class="text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest mb-6">${t('inventory.summary.totalSku')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-4xl md:text-5xl font-black headline text-on-surface tracking-tighter">${totalSku}</span>
              <span class="text-[11px] font-black text-on-surface-variant/40 uppercase tracking-widest">${t('inventory.summary.types')}</span>
            </div>
            <div class="mt-6 flex items-center gap-2 text-[10px] font-black text-green-600 uppercase tracking-widest bg-green-50 w-fit px-2.5 py-1 rounded-full border border-green-100">
              <span class="material-symbols-outlined text-xs">trending_up</span>
              <span>${t('inventory.summary.skuTrend')}</span>
            </div>
          </div>

          <div class="bg-surface-container-lowest p-6 md:p-8 rounded-3xl shadow-ambient border border-outline-variant/5 relative overflow-hidden group">
            <p class="text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest mb-6">${t('inventory.summary.totalQty')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-4xl md:text-5xl font-black headline text-on-surface tracking-tighter">${totalQty.toLocaleString()}</span>
              <span class="text-[11px] font-black text-on-surface-variant/40 uppercase tracking-widest">${t('inventory.summary.units')}</span>
            </div>
            <div class="mt-6 flex items-center gap-2 text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest bg-surface-container-low w-fit px-2.5 py-1 rounded-full">
              <span class="material-symbols-outlined text-xs">history</span>
              <span>${t('inventory.summary.lastUpdate')}</span>
            </div>
          </div>

          <div class="bg-surface-container-lowest p-6 md:p-8 rounded-3xl shadow-ambient border-l-4 border-error relative overflow-hidden group">
            <p class="text-[10px] font-black text-error/40 uppercase tracking-widest mb-6">${t('inventory.summary.underStock')}</p>
            <div class="flex items-baseline gap-2">
              <span class="text-4xl md:text-5xl font-black headline text-error tracking-tighter">${underStock}</span>
              <span class="text-[11px] font-black text-error/40 uppercase tracking-widest">${t('inventory.summary.alerts')}</span>
            </div>
            <div class="mt-6 flex items-center gap-2 text-[10px] font-black text-error animate-pulse uppercase tracking-widest bg-error/5 w-fit px-2.5 py-1 rounded-full border border-error/10">
              <span class="material-symbols-outlined text-xs">warning</span>
              <span>${t('inventory.summary.actionReq')}</span>
            </div>
          </div>
        </div>

        <!-- Distribution Chart (Donut Simulation) -->
        <div class="xl:col-span-4 bg-surface-container-lowest p-6 md:p-8 rounded-3xl shadow-ambient border border-outline-variant/5 flex items-center gap-8">
          <div class="relative w-28 h-28 md:w-32 md:h-32 flex-shrink-0">
            <svg viewBox="0 0 36 36" class="w-full h-full transform -rotate-90 filter drop-shadow-sm">
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-surface-container-low" stroke-width="4"></circle>
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-primary" stroke-width="4" stroke-dasharray="60, 100" stroke-linecap="round"></circle>
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-secondary" stroke-width="4" stroke-dasharray="25, 100" stroke-dashoffset="-60" stroke-linecap="round"></circle>
              <circle cx="18" cy="18" r="16" fill="none" class="stroke-tertiary" stroke-width="4" stroke-dasharray="15, 100" stroke-dashoffset="-85" stroke-linecap="round"></circle>
            </svg>
            <div class="absolute inset-0 flex flex-col items-center justify-center">
              <span class="text-lg font-black headline text-on-surface">3</span>
              <span class="text-[8px] font-black text-on-surface-variant/40 uppercase tracking-widest">Zones</span>
            </div>
          </div>
          <div class="space-y-3 flex-1 min-w-0">
            <div class="flex items-center justify-between text-[10px] font-black uppercase tracking-widest">
              <div class="flex items-center gap-2 min-w-0 truncate"><span class="w-1.5 h-1.5 rounded-full bg-primary flex-shrink-0"></span><span class="text-on-surface-variant truncate">Zone A</span></div>
              <span class="text-on-surface font-mono ml-2">60%</span>
            </div>
            <div class="flex items-center justify-between text-[10px] font-black uppercase tracking-widest">
              <div class="flex items-center gap-2 min-w-0 truncate"><span class="w-1.5 h-1.5 rounded-full bg-secondary flex-shrink-0"></span><span class="text-on-surface-variant truncate">Zone B</span></div>
              <span class="text-on-surface font-mono ml-2">25%</span>
            </div>
            <div class="flex items-center justify-between text-[10px] font-black uppercase tracking-widest">
              <div class="flex items-center gap-2 min-w-0 truncate"><span class="w-1.5 h-1.5 rounded-full bg-tertiary flex-shrink-0"></span><span class="text-on-surface-variant truncate">Zone C</span></div>
              <span class="text-on-surface font-mono ml-2">15%</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Inventory Table -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/5 overflow-hidden">
        <div class="px-6 md:px-8 py-5 md:py-6 border-b border-outline-variant/5 flex flex-wrap justify-between items-center gap-4 bg-surface-container-lowest/50">
           <div class="flex items-center gap-3">
             <span class="w-1 h-6 bg-primary rounded-full"></span>
             <span class="text-base md:text-lg font-black headline text-on-surface uppercase tracking-tight">${t('inventory.table.title')}</span>
           </div>
           <span id="plotter-badge" class="${store.getState().isPlotterScanning ? '' : 'hidden'} flex items-center gap-2 text-[9px] font-black bg-tertiary-fixed/20 text-on-tertiary-fixed-variant px-4 py-2 rounded-full animate-pulse border border-tertiary/10">
             <span class="material-symbols-outlined text-sm">precision_manufacturing</span>
             ${t('inventory.plotterWait')}
           </span>
        </div>
        
        <!-- Responsive Wrapper for Table -->
        <div class="overflow-x-auto no-scrollbar">
          <table class="w-full text-left border-spacing-0">
            <thead>
              <tr class="bg-surface-container-low/50 text-[10px] text-on-surface-variant/40 uppercase tracking-[0.2em] font-black border-b border-outline-variant/5">
                <th class="px-6 md:px-8 py-5 whitespace-nowrap">${t('inventory.col.sku')}</th>
                <th class="px-6 md:px-8 py-5 min-w-[200px]">${t('inventory.col.name')}</th>
                <th class="px-6 md:px-8 py-5 whitespace-nowrap">${t('inventory.col.zone')}</th>
                <th class="px-6 md:px-8 py-5 text-right whitespace-nowrap">${t('inventory.col.qty')}</th>
                <th class="px-6 md:px-8 py-5 text-right whitespace-nowrap">${t('inventory.col.shortage')}</th>
                <th class="px-6 md:px-8 py-5 text-center whitespace-nowrap">${t('inventory.col.trend')}</th>
                <th class="px-6 md:px-8 py-5 text-right whitespace-nowrap">${t('inventory.col.status')}</th>
                <th class="px-6 md:px-8 py-5"></th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/5 font-medium">
              ${dummyData.map(item => {
                const shortage = Math.max(0, item.safeQty - item.qty);
                const isCritical = item.qty < item.safeQty;
                return `
                  <tr class="group hover:bg-surface-container-low/50 transition-all ${isCritical ? 'bg-error/5' : ''}">
                    <td class="px-6 md:px-8 py-5 font-mono text-[11px] text-on-surface-variant/40">${item.sku}</td>
                    <td class="px-6 md:px-8 py-5">
                      <div class="font-black text-on-surface truncate-multiline leading-tight" title="${item.name}">${item.name}</div>
                      <div class="text-[10px] font-bold text-on-surface-variant/30 mt-1 uppercase tracking-tighter">${item.section}</div>
                    </td>
                    <td class="px-6 md:px-8 py-5">
                      <span class="px-2.5 py-1 bg-surface-container-high rounded-lg text-[10px] font-black text-on-surface-variant/60 uppercase tracking-widest">${item.zone}</span>
                    </td>
                    <td class="px-6 md:px-8 py-5 font-black headline text-right text-lg md:text-xl tracking-tighter ${isCritical ? 'text-error' : 'text-on-surface'}">${item.qty}</td>
                    <td class="px-6 md:px-8 py-5 text-right">
                      ${shortage > 0 
                        ? `<span class="font-black headline text-error animate-pulse">-${shortage}</span>` 
                        : `<span class="text-on-surface-variant/10 font-black">-</span>`}
                    </td>
                    <td class="px-6 md:px-8 py-5 text-center">
                      ${item.trend === 'up' ? '<span class="material-symbols-outlined text-green-500 text-lg font-black">trending_up</span>' : 
                        item.trend === 'down' ? '<span class="material-symbols-outlined text-error text-lg font-black">trending_down</span>' : 
                        '<span class="material-symbols-outlined text-on-surface-variant/10 text-lg">trending_flat</span>'}
                    </td>
                    <td class="px-6 md:px-8 py-5 text-right">
                      ${isCritical 
                        ? `<span class="text-[9px] bg-error text-on-error px-3 py-1 rounded-full font-black uppercase tracking-widest shadow-lg shadow-error/20 whitespace-nowrap">${t('inventory.status.short')}</span>` 
                        : `<span class="text-[9px] bg-primary/10 text-primary px-3 py-1 rounded-full font-black uppercase tracking-widest whitespace-nowrap">${t('inventory.status.normal')}</span>`}
                    </td>
                    <td class="px-6 md:px-8 py-5 text-right">
                      <button class="w-9 h-9 rounded-xl hover:bg-primary/10 hover:text-primary text-on-surface-variant/30 transition-all flex items-center justify-center border border-transparent hover:border-primary/10">
                        <span class="material-symbols-outlined text-xl">tune</span>
                      </button>
                    </td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/30 border-t border-outline-variant/5 text-[10px] font-black text-on-surface-variant/30 uppercase tracking-widest">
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
