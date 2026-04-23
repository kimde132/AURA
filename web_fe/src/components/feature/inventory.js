import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

export function inventoryView() {
  const dummyData = [
    { sku: 'SKU-1001', name: 'Amoxicillin 250mg', qty: 120, safeQty: 50, zone: 'A', section: 'Sec-1', consumption: 450, lastUpdate: '10:45', trend: 'up' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', qty: 45, safeQty: 100, zone: 'A', section: 'Sec-3', consumption: 890, lastUpdate: '14:21', trend: 'down' },
    { sku: 'SKU-1003', name: 'Epinephrine Injection', qty: 8, safeQty: 10, zone: 'B', section: 'Sec-2', consumption: 12, lastUpdate: '09:30', trend: 'down' },
    { sku: 'SKU-1004', name: 'Saline 1L', qty: 300, safeQty: 200, zone: 'C', section: 'Sec-4', consumption: 1200, lastUpdate: '11:15', trend: 'stable' },
  ];

  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <div class="flex justify-between items-center">
        <h2 class="text-2xl font-bold font-headline text-on-surface">${t('inventory.title')}</h2>
        <div class="flex gap-3">
          <input type="text" placeholder="${t('inventory.search')}" class="bg-surface-container-lowest border-none outline-none ring-1 ring-outline-variant/15 px-4 py-2 rounded-lg text-sm w-64 focus:ring-primary/50 transition-shadow">
          <button class="bg-surface-container-lowest text-on-surface px-4 py-2 rounded-lg text-sm font-medium hover:bg-surface-container-high transition-colors">${t('inventory.filter')}</button>
        </div>
      </div>

      <div class="bg-surface-container-lowest rounded-2xl shadow-ambient overflow-hidden">
        <div class="px-6 py-4 bg-surface-container-lowest/50 flex justify-between items-center">
           <span class="text-sm font-semibold text-on-surface">${t('inventory.listTitle')}</span>
           <span id="plotter-badge" class="${store.getState().isPlotterScanning ? '' : 'hidden'} text-xs font-bold bg-tertiary-fixed/30 text-on-tertiary-fixed-variant px-3 py-1.5 rounded-full animate-pulse">
             ${t('inventory.plotterWait')}
           </span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container-low text-[10px] text-on-surface-variant uppercase tracking-widest font-black">
                <th class="px-6 py-4 border-b border-outline-variant/15">${t('inventory.col.sku')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15">${t('inventory.col.name')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15">${t('inventory.col.zone')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15">${t('inventory.col.section')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15 text-right">${t('inventory.col.qty')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15 text-right">${t('inventory.col.shortage')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15 text-right">${t('inventory.col.monthlyCons')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15 text-center">${t('inventory.col.trend')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15 text-right">${t('inventory.col.lastUpdate')}</th>
                <th class="px-6 py-4 border-b border-outline-variant/15">${t('inventory.col.status')}</th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/15 font-medium">
              ${dummyData.map(item => {
                const shortage = Math.max(0, item.safeQty - item.qty);
                return `
                  <tr class="hover:bg-surface-container-low/50 transition-colors">
                    <td class="px-6 py-4 font-mono text-[11px] text-on-surface-variant">${item.sku}</td>
                    <td class="px-6 py-4 text-on-surface font-bold">${item.name}</td>
                    <td class="px-6 py-4 text-on-surface-variant">${item.zone}</td>
                    <td class="px-6 py-4"><span class="px-2 py-0.5 bg-surface-container-high rounded text-[10px] font-black text-on-surface-variant uppercase">${item.section}</span></td>
                    <td class="px-6 py-4 font-headline font-bold text-right ${item.qty < item.safeQty ? 'text-error' : 'text-on-surface'}">${item.qty}</td>
                    <td class="px-6 py-4 font-headline font-bold text-right ${shortage > 0 ? 'text-error animate-pulse' : 'text-on-surface-variant/40'}">${shortage}</td>
                    <td class="px-6 py-4 font-headline text-right text-on-surface-variant">${item.consumption}</td>
                    <td class="px-6 py-4 text-center">
                      ${item.trend === 'up' ? '<span class="material-symbols-outlined text-green-500 text-sm font-black">trending_up</span>' : 
                        item.trend === 'down' ? '<span class="material-symbols-outlined text-error text-sm font-black">trending_down</span>' : 
                        '<span class="material-symbols-outlined text-on-surface-variant/40 text-sm">trending_flat</span>'}
                    </td>
                    <td class="px-6 py-4 text-right text-[11px] font-bold text-on-surface-variant/60">${item.lastUpdate}</td>
                    <td class="px-6 py-4">
                      ${item.qty < item.safeQty 
                        ? `<span class="text-[10px] bg-error-container text-on-error-container px-2 py-0.5 rounded font-black uppercase tracking-wider">${t('inventory.status.short')}</span>` 
                        : `<span class="text-[10px] bg-primary-container text-primary px-2 py-0.5 rounded font-black uppercase tracking-wider">${t('inventory.status.normal')}</span>`}
                    </td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

// Attach logic after render
inventoryView.init = () => {
  const badge = document.getElementById('plotter-badge');
  if(!badge) return;
  // Cleanup old listeners if needed (in a real app), here we just subscribe
  store.subscribe((state) => {
    if (state.isPlotterScanning) {
      badge.classList.remove('hidden');
    } else {
      badge.classList.add('hidden');
    }
  });
};
