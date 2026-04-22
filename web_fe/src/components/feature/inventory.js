import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

export function inventoryView() {
  const dummyData = [
    { sku: 'SKU-1001', name: 'Amoxicillin 250mg', qty: 120, safeQty: 50, zone: 'A' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', qty: 45, safeQty: 100, zone: 'A' },
    { sku: 'SKU-1003', name: 'Epinephrine Injection', qty: 8, safeQty: 10, zone: 'B' },
    { sku: 'SKU-1004', name: 'Saline 1L', qty: 300, safeQty: 200, zone: 'C' },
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
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-surface-container-low text-xs text-on-surface-variant uppercase tracking-wider">
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('inventory.col.sku')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('inventory.col.name')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('inventory.col.zone')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15 text-right">${t('inventory.col.qty')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15 text-right">${t('inventory.col.safeQty')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('inventory.col.status')}</th>
            </tr>
          </thead>
          <tbody class="text-sm divide-y divide-outline-variant/15">
            ${dummyData.map(item => `
              <tr class="hover:bg-surface-container-low/50 transition-colors">
                <td class="px-6 py-4 font-mono text-on-surface-variant">${item.sku}</td>
                <td class="px-6 py-4 font-medium text-on-surface">${item.name}</td>
                <td class="px-6 py-4 text-on-surface-variant">${item.zone}</td>
                <td class="px-6 py-4 font-headline font-bold text-right ${item.qty < item.safeQty ? 'text-error' : 'text-on-surface'}">${item.qty}</td>
                <td class="px-6 py-4 font-headline text-right text-on-surface-variant">${item.safeQty}</td>
                <td class="px-6 py-4">
                  ${item.qty < item.safeQty 
                    ? `<span class="text-xs bg-error-container text-on-error-container px-2 py-1 rounded-md font-semibold">${t('inventory.status.short')}</span>` 
                    : `<span class="text-xs bg-primary-container text-primary px-2 py-1 rounded-md font-semibold">${t('inventory.status.normal')}</span>`}
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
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
