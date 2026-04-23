import { t } from '../../core/i18n.js';

export function motionAnalysisView() {
  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <div class="flex justify-between items-end">
        <div>
          <h2 class="text-3xl font-black font-headline text-on-surface tracking-tight">${t('motion.title')}</h2>
          <p class="text-on-surface-variant font-medium mt-1">${t('motion.subtitle')}</p>
        </div>
        <div class="flex gap-3">
          <button class="px-4 py-2 bg-surface-container-lowest border border-outline-variant/15 text-on-surface-variant rounded-full text-xs font-bold flex items-center gap-2 hover:bg-surface-container-low transition-all active:scale-95">
            <span class="material-symbols-outlined text-sm">download</span> ${t('motion.export')}
          </button>
          <button class="px-4 py-2 bg-primary text-white rounded-full text-xs font-bold flex items-center gap-2 hover:shadow-lg active:scale-95 transition-all">
            <span class="material-symbols-outlined text-sm">videocam</span> ${t('motion.live')}
          </button>
        </div>
      </div>

      <!-- Metric Cards -->
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
        <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border-l-4 border-primary transition-all hover:translate-y-[-2px]">
          <div class="flex items-center justify-between mb-4">
            <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em]">${t('motion.kpi.interaction')}</span>
            <span class="material-symbols-outlined text-primary">touch_app</span>
          </div>
          <div class="flex items-baseline gap-2">
            <h4 class="text-3xl font-black text-on-surface">842</h4>
            <span class="text-xs font-bold text-green-500">+12%</span>
          </div>
          <p class="text-[11px] text-on-surface-variant mt-2">${t('motion.kpi.interactionDesc')}</p>
        </div>

        <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border-l-4 border-error transition-all hover:translate-y-[-2px]">
          <div class="flex items-center justify-between mb-4">
            <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em]">${t('motion.kpi.anomalies')}</span>
            <span class="material-symbols-outlined text-error">warning</span>
          </div>
          <div class="flex items-baseline gap-2">
            <h4 class="text-3xl font-black text-error">12</h4>
            <span class="text-[10px] bg-error-container text-on-error-container px-2 py-0.5 rounded font-black">CRITICAL</span>
          </div>
          <p class="text-[11px] text-on-surface-variant mt-2">${t('motion.kpi.anomaliesDesc')}</p>
        </div>

        <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border-l-4 border-secondary transition-all hover:translate-y-[-2px]">
          <div class="flex items-center justify-between mb-4">
            <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em]">${t('motion.kpi.dwell')}</span>
            <span class="material-symbols-outlined text-secondary">timer</span>
          </div>
          <div class="flex items-baseline gap-2">
            <h4 class="text-3xl font-black text-on-surface">3m 45s</h4>
            <span class="text-[10px] bg-surface-container-high text-on-surface-variant px-2 py-0.5 rounded font-black">NORMAL</span>
          </div>
          <p class="text-[11px] text-on-surface-variant mt-2">${t('motion.kpi.dwellDesc')}</p>
        </div>

        <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border-l-4 border-on-surface transition-all hover:translate-y-[-2px]">
          <div class="flex items-center justify-between mb-4">
            <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em]">${t('motion.kpi.unauthorized')}</span>
            <span class="material-symbols-outlined text-on-surface">lock_open</span>
          </div>
          <div class="flex items-baseline gap-2">
            <h4 class="text-3xl font-black text-on-surface">2</h4>
            <span class="text-[10px] bg-error-container text-on-error-container px-2 py-0.5 rounded font-black">ALERT</span>
          </div>
          <p class="text-[11px] text-on-surface-variant mt-2">${t('motion.kpi.unauthorizedDesc')}</p>
        </div>
      </div>

      <!-- Main Analysis Row -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <!-- Pose Analysis -->
        <div class="bg-surface-container-lowest rounded-3xl p-8 shadow-ambient flex flex-col h-[500px]">
          <div class="flex justify-between items-center mb-6">
            <div class="flex items-center gap-3">
              <span class="w-2.5 h-2.5 bg-error rounded-full animate-pulse shadow-[0_0_10px_rgba(239,68,68,0.5)]"></span>
              <h3 class="text-lg font-black font-headline">${t('motion.pose.title')}</h3>
            </div>
            <a class="text-[10px] font-black text-primary uppercase tracking-widest hover:underline" href="#">${t('motion.pose.viewAll')}</a>
          </div>
          
          <div class="flex-1 flex flex-col min-h-0">
            <div class="relative rounded-2xl overflow-hidden bg-slate-950 aspect-video mb-6 border border-outline-variant/10 group shadow-lg">
              <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuAtpXBsTvVuQfK7XwuN-ar8qE1qAI-gDv3NVSl_5LsEwYqHjQkWy48k_Axaoz2WF9eXtIzhMca7C2VOLQjUEm1h4nkqxfLByLoR6HwhGuKCjHgxCohkSw5LUoshTfb2ePmucjvEnNKdPecVhStDBiJXXFSRio0XdYl22phOIMuyzF7jMWFg1Z6Z8-8bvkTjJpaOZpF1D_I7QRPxNeld_ElnjtYgt_zvUFIeJ9p0DAEn7bli-8IX4dXcJRIXZp08slR3JcxUOBO3jyE" class="w-full h-full object-cover opacity-60">
              
              <!-- Skeleton Sim -->
              <svg class="absolute inset-0 w-full h-full" viewBox="0 0 400 225">
                <g class="animate-in fade-in duration-700">
                  <circle cx="180" cy="110" fill="#22c55e" r="3" />
                  <line x1="180" y1="110" x2="180" y2="150" stroke="#22c55e" stroke-width="2" />
                  <line x1="180" y1="120" x2="160" y2="140" stroke="#22c55e" stroke-width="2" />
                  <line x1="180" y1="120" x2="200" y2="140" stroke="#22c55e" stroke-width="2" />
                  <line x1="180" y1="150" x2="165" y2="190" stroke="#22c55e" stroke-width="2" />
                  <line x1="180" y1="150" x2="195" y2="190" stroke="#22c55e" stroke-width="2" />
                  <text x="180" y="100" fill="#22c55e" font-size="7" font-weight="900" text-anchor="middle" class="font-mono">WORKER_ID: 1042</text>
                  <rect x="150" y="90" width="60" height="110" fill="none" stroke="#22c55e" stroke-width="1" stroke-dasharray="4" />
                </g>
              </svg>

              <div class="absolute top-4 left-4 bg-slate-900/60 backdrop-blur px-3 py-1.5 rounded-lg text-[10px] font-black text-white flex items-center gap-2 uppercase tracking-widest">
                <span class="material-symbols-outlined text-xs">videocam</span> CAM_SOUTH_04
              </div>
            </div>

            <div class="flex-1 overflow-y-auto space-y-3 pr-2 scrollbar-hide">
              <div class="flex items-center gap-4 p-4 bg-surface-container-low rounded-2xl border border-outline-variant/5">
                <span class="text-[10px] font-bold text-on-surface-variant/50 font-mono">14:02:45</span>
                <span class="px-2 py-0.5 bg-primary/10 text-primary rounded text-[9px] font-black uppercase tracking-widest">REACH</span>
                <span class="text-sm font-bold text-on-surface">Worker 1042: Interaction with Shelf B-12</span>
              </div>
              <div class="flex items-center gap-4 p-4 bg-surface-container-low rounded-2xl border border-outline-variant/5">
                <span class="text-[10px] font-bold text-on-surface-variant/50 font-mono">14:03:12</span>
                <span class="px-2 py-0.5 bg-surface-container-highest text-on-surface-variant rounded text-[9px] font-black uppercase tracking-widest">WALK</span>
                <span class="text-sm font-bold text-on-surface">Worker 1042: Moving to Zone C</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Anomaly Alerts -->
        <div class="bg-surface-container-lowest rounded-3xl p-8 shadow-ambient flex flex-col h-[500px]">
          <div class="flex justify-between items-center mb-6">
            <h3 class="text-lg font-black font-headline">${t('motion.alerts.title')}</h3>
            <a class="text-[10px] font-black text-primary uppercase tracking-widest hover:underline" href="#">${t('motion.alerts.viewAll')}</a>
          </div>
          
          <div class="flex-1 overflow-x-auto">
            <table class="w-full text-left">
              <thead>
                <tr class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em] border-b border-outline-variant/10">
                  <th class="pb-4 px-2">Time</th>
                  <th class="pb-4 px-2">Type</th>
                  <th class="pb-4 px-2">Zone</th>
                  <th class="pb-4 px-2 text-right">Status</th>
                </tr>
              </thead>
              <tbody class="text-sm">
                <tr class="hover:bg-surface-container-low transition-colors group">
                  <td class="py-5 px-2 font-mono text-[11px] text-on-surface-variant/60">13:45:22</td>
                  <td class="py-5 px-2 font-black text-on-surface">Overstay</td>
                  <td class="py-5 px-2 font-medium">High-Value Cage A</td>
                  <td class="py-5 px-2 text-right">
                    <span class="px-2 py-1 bg-error-container text-on-error-container rounded text-[9px] font-black uppercase">CRITICAL</span>
                  </td>
                </tr>
                <tr class="hover:bg-surface-container-low transition-colors group">
                  <td class="py-5 px-2 font-mono text-[11px] text-on-surface-variant/60">13:41:09</td>
                  <td class="py-5 px-2 font-black text-on-surface">Unauthorized</td>
                  <td class="py-5 px-2 font-medium">Hazardous Material R4</td>
                  <td class="py-5 px-2 text-right">
                    <span class="px-2 py-1 bg-error-container text-on-error-container rounded text-[9px] font-black uppercase">CRITICAL</span>
                  </td>
                </tr>
                <tr class="hover:bg-surface-container-low transition-colors group border-l-4 border-amber-500">
                  <td class="py-5 px-2 font-mono text-[11px] text-on-surface-variant/60">13:28:55</td>
                  <td class="py-5 px-2 font-black text-on-surface">Rapid Motion</td>
                  <td class="py-5 px-2 font-medium">Packing Station 08</td>
                  <td class="py-5 px-2 text-right">
                    <span class="px-2 py-1 bg-amber-100 text-amber-700 rounded text-[9px] font-black uppercase">WARNING</span>
                  </td>
                </tr>
                <tr class="hover:bg-surface-container-low transition-colors group border-l-4 border-amber-500">
                  <td class="py-5 px-2 font-mono text-[11px] text-on-surface-variant/60">13:15:30</td>
                  <td class="py-5 px-2 font-black text-on-surface">Erratic Pathing</td>
                  <td class="py-5 px-2 font-medium">Loading Dock West</td>
                  <td class="py-5 px-2 text-right">
                    <span class="px-2 py-1 bg-amber-100 text-amber-700 rounded text-[9px] font-black uppercase">WARNING</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Bottom Visualization Row -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <!-- Heatmap -->
        <div class="bg-surface-container-lowest rounded-3xl p-8 shadow-ambient h-[400px] flex flex-col">
          <h3 class="text-lg font-black font-headline mb-6">${t('motion.heatmap.title')}</h3>
          <div class="flex-1 relative bg-surface-container-low rounded-3xl p-6 overflow-hidden border border-outline-variant/5">
            <div class="grid grid-cols-6 grid-rows-4 h-full gap-2">
              ${Array.from({ length: 24 }).map((_, i) => {
                const intensity = [2, 5, 12, 18, 22].includes(i) ? 'bg-primary/80 shadow-[0_0_20px_rgba(0,70,255,0.4)] text-white' : 
                                  [1, 3, 4, 7, 10, 15].includes(i) ? 'bg-primary/30 text-primary/60' : 'bg-primary/5 text-primary/20';
                return `<div class="${intensity} rounded-xl flex items-center justify-center text-[9px] font-black uppercase tracking-tighter">${intensity.includes('80') ? 'HOT' : ''}</div>`;
              }).join('')}
            </div>
            <div class="absolute bottom-10 left-10 bg-white/90 backdrop-blur p-4 rounded-2xl shadow-xl border border-outline-variant/10">
              <div class="flex items-center gap-3 mb-2">
                <div class="w-2.5 h-2.5 rounded-full bg-primary shadow-[0_0_8px_rgba(0,70,255,0.4)]"></div>
                <span class="text-[10px] font-black text-on-surface uppercase tracking-widest">Highest Density</span>
              </div>
              <div class="flex items-center gap-3">
                <div class="w-2.5 h-2.5 rounded-full bg-primary/20"></div>
                <span class="text-[10px] font-black text-on-surface-variant uppercase tracking-widest">Low Traffic</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Dwell Time Distribution -->
        <div class="bg-surface-container-lowest rounded-3xl p-8 shadow-ambient h-[400px] flex flex-col">
          <h3 class="text-lg font-black font-headline mb-6">${t('motion.dwell.title')}</h3>
          <div class="flex-1 flex flex-col items-center justify-center px-4">
            <svg class="w-full h-full max-h-[180px]" viewBox="0 0 400 200">
              <line x1="20" y1="180" x2="380" y2="180" stroke="currentColor" class="text-outline-variant/30" stroke-width="1" />
              <text x="20" y="195" fill="currentColor" class="text-on-surface-variant/40" font-size="9" font-weight="900" class="font-mono">0M</text>
              <text x="200" y="195" fill="currentColor" class="text-on-surface-variant/40" font-size="9" font-weight="900" text-anchor="middle" class="font-mono">4M (AVG)</text>
              <text x="380" y="195" fill="currentColor" class="text-on-surface-variant/40" font-size="9" font-weight="900" text-anchor="end" class="font-mono">15M+</text>
              
              <path d="M 20,180 Q 110,180 200,40 T 380,180" fill="none" stroke="currentColor" class="text-primary" stroke-width="3" />
              <path d="M 20,180 Q 110,180 200,40 T 380,180 L 380,180 L 20,180 Z" fill="currentColor" class="text-primary/5" />
              
              <circle cx="340" cy="165" fill="#ef4444" r="5" class="animate-pulse" />
              <circle cx="365" cy="175" fill="#ef4444" r="4" />
              <line x1="340" y1="165" x2="340" y2="110" stroke="#ef4444" stroke-width="1" stroke-dasharray="3" />
              <text x="340" y="100" fill="#ef4444" font-size="9" font-weight="900" text-anchor="middle" class="uppercase tracking-widest">Outliers Detected</text>
            </svg>

            <div class="mt-8 flex justify-between w-full">
              <div class="text-center flex-1">
                <p class="text-[9px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em] mb-1">${t('motion.dwell.normal')}</p>
                <p class="text-xl font-black text-on-surface font-headline">2m - 6m</p>
              </div>
              <div class="w-[1px] h-10 bg-outline-variant/10"></div>
              <div class="text-center flex-1">
                <p class="text-[9px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em] mb-1">${t('motion.dwell.peak')}</p>
                <p class="text-xl font-black text-on-surface font-headline">3.8m</p>
              </div>
              <div class="w-[1px] h-10 bg-outline-variant/10"></div>
              <div class="text-center flex-1">
                <p class="text-[9px] font-black text-error uppercase tracking-[0.2em] mb-1">${t('motion.dwell.threshold')}</p>
                <p class="text-xl font-black text-error font-headline">10m+</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
}
