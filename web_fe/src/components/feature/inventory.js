import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

let currentFilters = {
    search: '',
    zone: 'ALL'
};

const dummyData = [
    { sku: 'SKU-1001', name: 'Amoxicillin 250mg Capsules (100ct)', qty: 120, safeQty: 50, zone: 'A', section: 'Sec-1', consumption: 450, lastUpdate: '10:45', trend: 'up' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg Extra Strength Caplets (50ct)', qty: 45, safeQty: 100, zone: 'A', section: 'Sec-3', consumption: 890, lastUpdate: '14:21', trend: 'down' },
    { sku: 'SKU-1003', name: 'Epinephrine Auto-Injector 0.3mg', qty: 8, safeQty: 10, zone: 'B', section: 'Sec-2', consumption: 12, lastUpdate: '09:30', trend: 'down' },
    { sku: 'SKU-1004', name: 'Normal Saline 1L IV Bag (Standard)', qty: 300, safeQty: 200, zone: 'C', section: 'Sec-4', consumption: 1200, lastUpdate: '11:15', trend: 'stable' },
];

function renderTableRows(data) {
    if (data.length === 0) {
        return `
            <tr>
                <td colspan="8" class="px-8 py-20 text-center">
                    <span class="material-symbols-outlined text-on-surface-variant/10 text-5xl mb-4">search_off</span>
                    <p class="text-[10px] font-black text-on-surface-variant/30 uppercase tracking-[0.2em]">No matching inventory items found</p>
                </td>
            </tr>
        `;
    }

    return data.map(item => {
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
    }).join('');
}

export function inventoryView() {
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
            <input id="inventory-search" type="text" placeholder="${t('inventory.search')}" class="bg-surface-container-lowest border border-outline-variant/10 outline-none px-12 py-3 rounded-2xl text-sm w-full sm:w-72 focus:ring-4 focus:ring-primary/5 focus:border-primary/30 transition-all font-medium">
          </div>
          <div class="relative">
            <button id="inventory-filter-btn" class="bg-surface-container-lowest text-on-surface-variant/60 border border-outline-variant/10 px-6 py-3 rounded-2xl text-[11px] font-black uppercase tracking-widest hover:bg-surface-container-high hover:text-on-surface transition-all flex items-center justify-center gap-2">
              <span class="material-symbols-outlined text-base">filter_list</span>
              ${t('inventory.filter')}
            </button>
            <div id="inventory-filter-menu" class="absolute right-0 top-full mt-2 w-48 bg-surface-container-lowest shadow-2xl border border-outline-variant/15 rounded-2xl py-2 hidden z-10">
               <button data-zone="ALL" class="w-full text-left px-4 py-2.5 text-[10px] font-black uppercase tracking-widest hover:bg-primary/5 transition-colors text-primary border-l-4 border-primary">All Zones</button>
               <button data-zone="A" class="w-full text-left px-4 py-2.5 text-[10px] font-black uppercase tracking-widest hover:bg-primary/5 transition-colors text-on-surface-variant">Zone A</button>
               <button data-zone="B" class="w-full text-left px-4 py-2.5 text-[10px] font-black uppercase tracking-widest hover:bg-primary/5 transition-colors text-on-surface-variant">Zone B</button>
               <button data-zone="C" class="w-full text-left px-4 py-2.5 text-[10px] font-black uppercase tracking-widest hover:bg-primary/5 transition-colors text-on-surface-variant">Zone C</button>
            </div>
          </div>
        </div>
      </div>

      <!-- Hero Cards & Distribution (Omitted for brevity, keeping the main table) -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/5 overflow-hidden">
        <div class="px-6 md:px-8 py-5 md:py-6 border-b border-outline-variant/5 flex flex-wrap justify-between items-center gap-4 bg-surface-container-lowest/50">
           <div class="flex items-center gap-3">
             <span class="w-1 h-6 bg-primary rounded-full"></span>
             <span class="text-base md:text-lg font-black headline text-on-surface uppercase tracking-tight">${t('inventory.table.title')}</span>
           </div>
        </div>
        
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
            <tbody id="inventory-tbody" class="text-sm divide-y divide-outline-variant/5 font-medium">
              ${renderTableRows(dummyData)}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

inventoryView.init = () => {
    const searchInput = document.getElementById('inventory-search');
    const filterBtn = document.getElementById('inventory-filter-btn');
    const filterMenu = document.getElementById('inventory-filter-menu');
    const tbody = document.getElementById('inventory-tbody');

    const updateTable = () => {
        const filteredData = dummyData.filter(item => {
            const matchesSearch = item.name.toLowerCase().includes(currentFilters.search.toLowerCase()) || 
                                item.sku.toLowerCase().includes(currentFilters.search.toLowerCase());
            const matchesZone = currentFilters.zone === 'ALL' || item.zone === currentFilters.zone;
            return matchesSearch && matchesZone;
        });
        tbody.innerHTML = renderTableRows(filteredData);
    };

    searchInput?.addEventListener('input', (e) => {
        currentFilters.search = e.target.value;
        updateTable();
    });

    filterBtn?.addEventListener('click', () => {
        filterMenu?.classList.toggle('hidden');
    });

    filterMenu?.addEventListener('click', (e) => {
        const zoneBtn = e.target.closest('[data-zone]');
        if (zoneBtn) {
            currentFilters.zone = zoneBtn.getAttribute('data-zone');
            
            // Update UI
            filterMenu.querySelectorAll('button').forEach(btn => {
                btn.classList.remove('text-primary', 'border-l-4', 'border-primary');
                btn.classList.add('text-on-surface-variant');
            });
            zoneBtn.classList.add('text-primary', 'border-l-4', 'border-primary');
            zoneBtn.classList.remove('text-on-surface-variant');
            
            filterMenu.classList.add('hidden');
            updateTable();
        }
    });

    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
        if (filterMenu && !filterBtn.contains(e.target) && !filterMenu.contains(e.target)) {
            filterMenu.classList.add('hidden');
        }
    });
};
