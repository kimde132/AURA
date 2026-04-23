import { t } from '../../core/i18n.js';

export function statsKpiView() {
  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <!-- Header Section -->
      <div class="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black font-headline tracking-tight text-on-surface">${t('kpi.title')}</h2>
          <p class="text-on-surface-variant mt-1 text-sm">${t('kpi.subtitle')}</p>
        </div>
        <div class="flex items-center bg-surface-container-lowest shadow-ambient border border-outline-variant/15 p-1 rounded-lg">
          <button class="px-4 py-1.5 text-xs font-bold text-on-surface-variant hover:text-primary transition-colors">${t('kpi.day')}</button>
          <button class="px-4 py-1.5 text-xs font-bold text-on-surface-variant hover:text-primary transition-colors">${t('kpi.week')}</button>
          <button class="px-4 py-1.5 text-xs font-bold bg-primary text-on-primary rounded shadow-sm">${t('kpi.month')}</button>
        </div>
      </div>

      <!-- Section 1: KPI Widgets (Bento Style) -->
      <div class="grid grid-cols-1 md:grid-cols-4 gap-6">
        <!-- Accuracy Widget -->
        <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 p-6 rounded-xl relative overflow-hidden group">
          <div class="absolute top-0 right-0 w-32 h-32 bg-primary/5 rounded-full -mr-16 -mt-16 blur-3xl opacity-50"></div>
          <div class="relative z-10">
            <div class="flex justify-between items-start">
              <p class="text-on-surface-variant text-xs font-medium uppercase tracking-wider">${t('kpi.accuracy')}</p>
              <span class="material-symbols-outlined text-primary">verified</span>
            </div>
            <h3 class="text-3xl font-black text-on-surface mt-2">98.5%</h3>
            <div class="mt-4 flex items-center">
              <span class="bg-green-600/10 text-green-600 text-[10px] font-bold px-2 py-1 rounded border border-green-600/20">${t('kpi.targetAchieved')}</span>
            </div>
          </div>
        </div>

        <!-- FEFO Widget -->
        <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 p-6 rounded-xl relative overflow-hidden group">
          <div class="relative z-10">
            <div class="flex justify-between items-start">
              <p class="text-on-surface-variant text-xs font-medium uppercase tracking-wider">${t('kpi.fefo')}</p>
              <span class="material-symbols-outlined text-primary">update</span>
            </div>
            <h3 class="text-3xl font-black text-on-surface mt-2">96.2%</h3>
            <div class="mt-4 flex items-center text-green-600">
              <span class="material-symbols-outlined text-sm font-bold">trending_up</span>
              <span class="text-[11px] font-bold ml-1">${t('kpi.fefoUp')}</span>
            </div>
          </div>
        </div>

        <!-- Efficiency Widget -->
        <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 p-6 rounded-xl relative overflow-hidden group">
          <div class="relative z-10">
            <div class="flex justify-between items-start">
              <p class="text-on-surface-variant text-xs font-medium uppercase tracking-wider">${t('kpi.efficiency')}</p>
              <span class="material-symbols-outlined text-primary">query_stats</span>
            </div>
            <h3 class="text-3xl font-black text-on-surface mt-2">34%</h3>
            <p class="text-[10px] text-on-surface-variant/70 mt-4">${t('kpi.efficiencyDesc')}</p>
          </div>
        </div>

        <!-- Latency Widget -->
        <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 p-6 rounded-xl relative overflow-hidden group">
          <div class="relative z-10">
            <div class="flex justify-between items-start">
              <p class="text-on-surface-variant text-xs font-medium uppercase tracking-wider">${t('kpi.latency')}</p>
              <span class="material-symbols-outlined text-primary">speed</span>
            </div>
            <h3 class="text-3xl font-black text-on-surface mt-2">150<span class="text-sm ml-1 font-normal text-on-surface-variant">ms</span></h3>
            <p class="text-[10px] text-on-surface-variant/70 mt-4 italic">${t('kpi.latencyDesc')}</p>
          </div>
        </div>
      </div>

      <!-- Section 2: Main Chart Area -->
      <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 rounded-xl p-8">
        <div class="flex items-center justify-between mb-8">
          <div>
            <h4 class="text-lg font-bold text-on-surface">${t('kpi.trendTitle')}</h4>
            <p class="text-on-surface-variant text-xs mt-1">${t('kpi.trendDesc')}</p>
          </div>
          <div class="flex items-center space-x-4">
            <div class="flex items-center">
              <div class="w-3 h-1 bg-primary mr-2"></div>
              <span class="text-[10px] text-on-surface-variant">${t('kpi.currentAcc')}</span>
            </div>
            <div class="flex items-center">
              <div class="w-3 h-0 border-t-2 border-dashed border-error mr-2"></div>
              <span class="text-[10px] text-on-surface-variant">${t('kpi.targetAcc')}</span>
            </div>
          </div>
        </div>
        <div class="h-64 relative">
          <!-- Svg Chart Placeholder -->
          <svg class="w-full h-full overflow-visible" viewbox="0 0 1000 200">
            <!-- Horizontal dashed target line -->
            <line stroke="#ba1a1a" stroke-dasharray="4,4" stroke-width="1" x1="0" x2="1000" y1="50" y2="50"></line>
            <!-- Area Chart Gradient -->
            <defs>
              <lineargradient id="chartGradient2" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stop-color="#0034c5" stop-opacity="0.1"></stop>
                <stop offset="100%" stop-color="#0034c5" stop-opacity="0"></stop>
              </lineargradient>
            </defs>
            <path d="M0 100 Q 100 80, 200 60 T 400 45 T 600 55 T 800 40 T 1000 48 L 1000 200 L 0 200 Z" fill="url(#chartGradient2)"></path>
            <path d="M0 100 Q 100 80, 200 60 T 400 45 T 600 55 T 800 40 T 1000 48" fill="none" stroke="#0034c5" stroke-width="3"></path>
            <!-- Grid Lines -->
            <line stroke="rgba(0,0,0,0.03)" stroke-width="1" x1="0" x2="1000" y1="150" y2="150"></line>
            <line stroke="rgba(0,0,0,0.03)" stroke-width="1" x1="0" x2="1000" y1="100" y2="100"></line>
          </svg>
          <!-- Y-axis Labels -->
          <div class="absolute left-[-2rem] top-0 bottom-0 flex flex-col justify-between text-[9px] text-on-surface-variant/70 font-bold py-2">
            <span>100%</span>
            <span>98%</span>
            <span>96%</span>
            <span>94%</span>
          </div>
          <!-- X-axis Labels -->
          <div class="flex justify-between text-[10px] text-on-surface-variant/70 mt-4 px-2">
            <span>WEEK 01</span>
            <span>WEEK 02</span>
            <span>WEEK 03</span>
            <span>WEEK 04</span>
          </div>
        </div>
      </div>

      <!-- Section 3: ROI Report -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
        <!-- Left: Stock Out Rate -->
        <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 rounded-xl p-6">
          <h5 class="text-sm font-bold text-on-surface mb-6">${t('kpi.roiTitle')}</h5>
          <div class="flex items-end space-x-12 h-40 pt-4 border-b border-outline-variant/15">
            <div class="flex-1 flex flex-col items-center justify-end group">
              <div class="flex space-x-1 w-full justify-center">
                <div class="w-6 bg-surface-container-highest h-28 rounded-t"></div>
                <div class="w-6 bg-primary h-16 rounded-t"></div>
              </div>
              <span class="text-[10px] text-on-surface-variant/70 mt-3">Zone A</span>
            </div>
            <div class="flex-1 flex flex-col items-center justify-end group">
              <div class="flex space-x-1 w-full justify-center">
                <div class="w-6 bg-surface-container-highest h-32 rounded-t"></div>
                <div class="w-6 bg-primary h-20 rounded-t"></div>
              </div>
              <span class="text-[10px] text-on-surface-variant/70 mt-3">Zone B</span>
            </div>
            <div class="flex-1 flex flex-col items-center justify-end group">
              <div class="flex space-x-1 w-full justify-center">
                <div class="w-6 bg-surface-container-highest h-24 rounded-t"></div>
                <div class="w-6 bg-primary h-12 rounded-t"></div>
              </div>
              <span class="text-[10px] text-on-surface-variant/70 mt-3">Zone C</span>
            </div>
          </div>
          <div class="mt-4 flex justify-center space-x-4">
            <div class="flex items-center">
              <div class="w-2 h-2 bg-surface-container-highest rounded-sm mr-2"></div>
              <span class="text-[9px] text-on-surface-variant/70 uppercase tracking-tighter">Before (Manual)</span>
            </div>
            <div class="flex items-center">
              <div class="w-2 h-2 bg-primary rounded-sm mr-2"></div>
              <span class="text-[9px] text-on-surface-variant/70 uppercase tracking-tighter">After (Nexus AI)</span>
            </div>
          </div>
        </div>

        <!-- Right: Refill Omission Rate -->
        <div class="bg-surface-container-lowest shadow-ambient border border-outline-variant/15 rounded-xl p-6">
          <h5 class="text-sm font-bold text-on-surface mb-6">${t('kpi.omissionTitle')}</h5>
          <div class="flex items-center space-x-8">
            <div class="flex-1">
              <div class="space-y-4">
                <div class="space-y-1">
                  <div class="flex justify-between text-[10px] text-on-surface-variant mb-1">
                    <span>Manual Operations</span>
                    <span>12.4%</span>
                  </div>
                  <div class="w-full bg-surface-container-low h-1.5 rounded-full overflow-hidden">
                    <div class="bg-on-surface-variant/50 h-full w-[12.4%]"></div>
                  </div>
                </div>
                <div class="space-y-1">
                  <div class="flex justify-between text-[10px] text-on-surface-variant mb-1">
                    <span>Nexus AI Orchestration</span>
                    <span class="text-primary font-bold">1.2%</span>
                  </div>
                  <div class="w-full bg-surface-container-low h-1.5 rounded-full overflow-hidden">
                    <div class="bg-primary h-full w-[1.2%]"></div>
                  </div>
                </div>
              </div>
              <div class="mt-8 p-4 bg-primary/5 rounded-lg border border-primary/10">
                <p class="text-primary text-[11px] font-bold">Insight:</p>
                <p class="text-on-surface-variant text-[10px] leading-relaxed mt-1">
                  ${t('kpi.insight')}
                </p>
              </div>
            </div>
            <div class="w-24 h-24 flex-shrink-0 flex items-center justify-center rounded-full border-4 border-primary/20 relative">
              <div class="absolute inset-0 border-t-4 border-primary rounded-full animate-spin" style="animation-duration: 3s;"></div>
              <div class="text-center">
                <p class="text-xs font-black text-on-surface">90%</p>
                <p class="text-[8px] text-primary font-bold">Improved</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Footer Meta Info -->
      <div class="flex items-center justify-between pt-8 border-t border-outline-variant/15">
        <p class="text-[10px] text-on-surface-variant/70 tracking-wider">LAST DATA SYNC: 2023-11-24 14:30:22 (UTC+9)</p>
        <div class="flex space-x-2">
          <button class="bg-surface-container-lowest border border-outline-variant/20 hover:bg-surface-container-low text-on-surface-variant text-[10px] font-bold px-4 py-2 rounded transition-colors uppercase tracking-widest flex items-center shadow-sm">
            <span class="material-symbols-outlined text-sm mr-2">download</span> ${t('kpi.export')}
          </button>
          <button class="bg-primary hover:bg-primary/90 text-on-primary text-[10px] font-bold px-4 py-2 rounded transition-colors uppercase tracking-widest flex items-center shadow-lg shadow-primary/20">
            <span class="material-symbols-outlined text-sm mr-2">refresh</span> ${t('kpi.refresh')}
          </button>
        </div>
      </div>
    </div>
  `;
}
