import { t } from '../../core/i18n.js';

export function expiryListView() {
  const dummyList = [
    { sku: 'SKU-2051', name: 'Glucose 500ml', expiry: '2024-05-10', confidence: '99%', status: 'expiring' },
    { sku: 'SKU-1002', name: 'Tylenol 500mg', expiry: '2024-05-17', confidence: '75%', status: 'pending' },
    { sku: 'SKU-3099', name: 'Band-aid (L)', expiry: '2025-12-01', confidence: '98%', status: 'normal' },
  ];

  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-right-8 duration-500">
      
      <div class="flex gap-4 mb-6">
         <button class="bg-primary text-on-primary px-4 py-2 rounded-full text-sm font-semibold shadow-ambient">${t('expList.btn.all')} (342)</button>
         <button class="bg-surface-container-lowest text-on-surface-variant hover:bg-surface-container-high px-4 py-2 rounded-full text-sm font-medium transition-colors border border-outline-variant/15">${t('expList.btn.expiring')} (12)</button>
         <button class="bg-surface-container-lowest text-on-surface-variant hover:bg-surface-container-high px-4 py-2 rounded-full text-sm font-medium transition-colors border border-outline-variant/15 flex items-center gap-2">
            ${t('expList.btn.pending')}
            <span class="bg-error text-on-primary text-[10px] px-1.5 py-0.5 rounded-full">1</span>
         </button>
      </div>

      <div class="bg-surface-container-lowest rounded-2xl shadow-ambient overflow-hidden">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-surface-container-low text-xs text-on-surface-variant uppercase tracking-wider">
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('expList.col.skuName')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('expList.col.expiry')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('expList.col.confidence')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15">${t('expList.col.status')}</th>
              <th class="px-6 py-4 font-semibold border-b border-outline-variant/15 text-right">${t('expList.col.manage')}</th>
            </tr>
          </thead>
          <tbody class="text-sm divide-y divide-outline-variant/15">
            ${dummyList.map(item => `
              <tr class="hover:bg-surface-container-low/50 transition-colors">
                <td class="px-6 py-4">
                  <p class="font-bold text-on-surface">${item.name}</p>
                  <p class="text-xs font-mono text-on-surface-variant mt-1">${item.sku}</p>
                </td>
                <td class="px-6 py-4 font-headline font-bold ${item.status === 'expiring' ? 'text-error' : 'text-on-surface'}">${item.expiry}</td>
                <td class="px-6 py-4">
                  <div class="flex items-center gap-2">
                     <div class="w-16 h-1.5 bg-surface-container-highest rounded-full overflow-hidden">
                        <div class="h-full ${parseInt(item.confidence) < 80 ? 'bg-error' : 'bg-primary'}" style="width: ${item.confidence}"></div>
                     </div>
                     <span class="text-xs font-medium text-on-surface-variant">${item.confidence}</span>
                  </div>
                </td>
                <td class="px-6 py-4">
                  ${item.status === 'pending' 
                    ? `<span class="text-xs bg-error-container text-on-error-container px-2 py-1 rounded-md font-semibold">${t('expList.status.pending')}</span>` 
                    : item.status === 'expiring'
                    ? `<span class="text-xs bg-tertiary-fixed/30 text-on-tertiary-fixed-variant px-2 py-1 rounded-md font-semibold">${t('expList.status.expiring')}</span>`
                    : `<span class="text-xs bg-primary-container text-primary px-2 py-1 rounded-md font-semibold">${t('expList.status.normal')}</span>`}
                </td>
                <td class="px-6 py-4 text-right">
                  <button class="text-sm text-primary font-medium hover:underline">${t('expList.manage.edit')}</button>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}
