import { t } from '../../core/i18n.js';

export function expiryTrackingView() {
  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div class="flex justify-between items-center">
        <h2 class="text-2xl font-bold font-headline text-on-surface">${t('expiry.title')}</h2>
        <a href="#expiry-list" data-link class="bg-surface-container-lowest text-on-surface px-4 py-2 rounded-lg text-sm font-medium hover:bg-surface-container-high ring-1 ring-outline-variant/15 transition-all">${t('expiry.viewAll')}</a>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div class="bg-surface-container-lowest rounded-2xl p-6 shadow-ambient flex flex-col justify-center items-center">
          <h3 class="text-sm font-semibold text-on-surface-variant mb-4 w-full text-left">${t('expiry.fefoRate')}</h3>
          <div class="relative w-40 h-40">
            <!-- Simple CSS Circular Progress representation -->
            <svg class="w-full h-full transform -rotate-90" viewBox="0 0 36 36">
              <path class="text-surface-container-high" stroke-width="3" stroke="currentColor" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
              <path class="text-primary" stroke-dasharray="98.5, 100" stroke-width="3" stroke-linecap="round" stroke="currentColor" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
            </svg>
            <div class="absolute inset-0 flex flex-col items-center justify-center">
              <span class="text-3xl font-bold font-headline text-on-surface">98.5%</span>
            </div>
          </div>
        </div>

        <div class="md:col-span-2 bg-surface-container-lowest rounded-2xl p-6 shadow-ambient">
          <h3 class="text-sm font-semibold text-on-surface-variant mb-4">${t('expiry.expiringTitle')}</h3>
          <div class="space-y-3">
             <div class="flex justify-between items-center p-3 bg-error-container/50 rounded-lg">
                <div class="flex flex-col">
                  <span class="font-bold text-on-surface">SKU-2051</span>
                  <span class="text-xs text-on-surface-variant">B Zone Sec-1</span>
                </div>
                <div class="text-right">
                  <span class="font-headline font-bold text-error">D-5</span>
                  <p class="text-xs text-on-error-container font-medium mt-1">${t('expiry.discard')}</p>
                </div>
             </div>
             <div class="flex justify-between items-center p-3 bg-tertiary-fixed/30 rounded-lg">
                <div class="flex flex-col">
                  <span class="font-bold text-on-surface">SKU-1002</span>
                  <span class="text-xs text-on-surface-variant">A Zone Sec-3</span>
                </div>
                <div class="text-right">
                  <span class="font-headline font-bold text-on-tertiary-fixed-variant">D-12</span>
                </div>
             </div>
          </div>
        </div>
      </div>
    </div>
  `;
}
