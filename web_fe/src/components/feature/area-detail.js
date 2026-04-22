import { t } from '../../core/i18n.js';

export function areaDetailView(params) {
  const zone = params.get('zone') || 'A';
  
  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-right-8 duration-500">
      
      <div class="bg-surface-container-lowest rounded-2xl p-8 shadow-ambient flex justify-between items-center">
        <div>
          <h2 class="text-3xl font-bold font-headline text-on-surface mb-2">${zone} ${t('area.title')}</h2>
          <p class="text-on-surface-variant">${t('area.desc')}</p>
        </div>
        <div class="text-right">
          <p class="text-sm text-on-surface-variant mb-1">${t('area.lastEvent')}</p>
          <p class="font-headline font-bold text-2xl text-primary">${t('area.time2m')}</p>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div class="bg-surface-container-lowest rounded-2xl p-6 shadow-ambient min-h-[300px]">
          <h3 class="text-lg font-bold font-headline text-on-surface mb-4">${t('area.section.title')}</h3>
          <div class="grid grid-cols-3 gap-4">
            ${[1,2,3,4,5,6].map(i => `
              <div class="aspect-square bg-surface-container-low rounded-xl flex flex-col items-center justify-center p-4 border border-outline-variant/15 hover:border-primary/50 transition-colors cursor-pointer">
                <span class="font-bold text-on-surface">Sec-${i}</span>
                <span class="text-xs mt-2 ${i === 2 ? 'bg-error/10 text-error' : 'bg-primary/10 text-primary'} px-2 py-1 rounded-md font-medium">
                  ${i === 2 ? t('area.section.short') : t('area.section.normal')}
                </span>
              </div>
            `).join('')}
          </div>
        </div>
        <div class="bg-surface-container-lowest rounded-2xl p-6 shadow-ambient">
          <h3 class="text-lg font-bold font-headline text-on-surface mb-4">${t('area.logs.title')}</h3>
          <ul class="space-y-4">
            <li class="flex justify-between items-center">
              <div>
                <p class="text-sm font-semibold text-on-surface">${t('area.logs.enter')}</p>
                <p class="text-xs text-on-surface-variant mt-1">${t('area.logs.enterDesc')}</p>
              </div>
              <span class="text-xs text-on-surface-variant">10:42:15</span>
            </li>
            <li class="flex justify-between items-center">
              <div>
                <p class="text-sm font-semibold text-on-surface">${t('area.logs.stockChange')}</p>
                <p class="text-xs text-on-surface-variant mt-1">SKU-1002 (45 -> 42)</p>
              </div>
              <span class="text-xs text-on-surface-variant">10:42:27</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  `;
}
