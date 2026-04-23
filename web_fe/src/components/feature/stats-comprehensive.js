import { t } from '../../core/i18n.js';

export function statsComprehensiveView() {
  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- KPI Cards Grid -->
      <div class="grid grid-cols-1 md:grid-cols-5 gap-6">
        <div class="bg-surface-container-lowest p-6 rounded-xl border-l-4 border-primary transition-all hover:scale-[1.02] cursor-pointer">
          <p class="text-xs font-semibold text-secondary mb-2">${t('comp.aiAcc')}</p>
          <div class="flex items-end gap-2">
            <span class="text-2xl font-black headline text-primary">97.5%</span>
            <span class="text-xs text-green-600 font-bold mb-1">▲ 0.4%</span>
          </div>
        </div>
        <div class="bg-surface-container-lowest p-6 rounded-xl border-l-4 border-primary transition-all hover:scale-[1.02] cursor-pointer">
          <p class="text-xs font-semibold text-secondary mb-2">${t('comp.invAcc')}</p>
          <div class="flex items-end gap-2">
            <span class="text-2xl font-black headline text-primary">98.2%</span>
            <span class="text-xs text-green-600 font-bold mb-1">▲ 1.2%</span>
          </div>
        </div>
        <div class="bg-surface-container-lowest p-6 rounded-xl border-l-4 border-primary transition-all hover:scale-[1.02] cursor-pointer">
          <p class="text-xs font-semibold text-secondary mb-2">${t('comp.fefo')}</p>
          <div class="flex items-end gap-2">
            <span class="text-2xl font-black headline text-primary">95%</span>
            <span class="text-xs text-slate-400 font-bold mb-1">-</span>
          </div>
        </div>
        <div class="bg-surface-container-lowest p-6 rounded-xl border-l-4 border-primary transition-all hover:scale-[1.02] cursor-pointer">
          <p class="text-xs font-semibold text-secondary mb-2">${t('comp.soldOut')}</p>
          <div class="flex items-end gap-2">
            <span class="text-2xl font-black headline text-primary">142</span>
            <span class="text-xs text-primary font-bold mb-1">Live</span>
          </div>
        </div>
        <div class="bg-surface-container-lowest p-6 rounded-xl border-l-4 border-tertiary transition-all hover:scale-[1.02] cursor-pointer">
          <p class="text-xs font-semibold text-secondary mb-2">${t('comp.latency')}</p>
          <div class="flex items-end gap-2">
            <span class="text-2xl font-black headline text-tertiary">12ms</span>
            <span class="text-xs text-tertiary font-bold mb-1">Stable</span>
          </div>
        </div>
      </div>

      <!-- Mid Section: Chart and Notifications -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <!-- Combo Chart Area -->
        <div class="lg:col-span-8 bg-surface-container-lowest p-8 rounded-xl min-h-[400px] flex flex-col">
          <div class="flex justify-between items-center mb-8">
            <h3 class="text-lg font-bold headline flex items-center gap-2">
              <span class="w-1 h-6 bg-primary rounded-full"></span>
              ${t('comp.detailStats')}
            </h3>
            <div class="flex gap-2">
              <span class="px-3 py-1 bg-surface-container-low text-[10px] font-bold rounded uppercase">Daily</span>
              <span class="px-3 py-1 bg-primary text-white text-[10px] font-bold rounded uppercase">Weekly</span>
            </div>
          </div>
          <div class="flex-1 bg-surface-container-low/30 rounded-lg relative overflow-hidden flex items-end justify-between px-10 pb-8 gap-4">
            <!-- Simulated Combo Chart -->
            <div class="w-12 bg-primary-container h-[60%] rounded-t-sm relative group">
              <div class="absolute -top-10 left-1/2 -translate-x-1/2 opacity-0 group-hover:opacity-100 bg-on-background text-white text-[10px] py-1 px-2 rounded transition-opacity">780</div>
            </div>
            <div class="w-12 bg-primary-container h-[45%] rounded-t-sm relative"></div>
            <div class="w-12 bg-primary-container h-[85%] rounded-t-sm relative"></div>
            <div class="w-12 bg-primary-container h-[65%] rounded-t-sm relative"></div>
            <div class="w-12 bg-primary-container h-[95%] rounded-t-sm relative"></div>
            <div class="w-12 bg-primary-container h-[40%] rounded-t-sm relative"></div>
            <div class="w-12 bg-primary h-[70%] rounded-t-sm relative border-t-4 border-white"></div>
            <!-- Line Overlay Path Simulation -->
            <svg class="absolute inset-0 w-full h-full pointer-events-none opacity-40" preserveAspectRatio="none">
              <path d="M 0 300 Q 200 150 400 250 T 800 100 T 1200 200" fill="none" stroke="#0034c5" stroke-width="3"></path>
            </svg>
          </div>
        </div>

        <!-- Notifications List -->
        <div class="lg:col-span-4 bg-surface-container-lowest p-8 rounded-xl">
          <h3 class="text-lg font-bold headline mb-6 flex items-center gap-2">
            <span class="w-1 h-6 bg-primary rounded-full"></span>
            ${t('comp.alerts')}
          </h3>
          <div class="space-y-4">
            <div class="flex gap-4 p-4 rounded-lg bg-error-container/20 group hover:bg-error-container/40 transition-colors">
              <span class="material-symbols-outlined text-tertiary">videocam_off</span>
              <div>
                <p class="text-sm font-bold text-tertiary">Camera disconnected</p>
                <p class="text-xs text-on-surface-variant">Zone B-4 section monitor offline. Signal lost.</p>
                <p class="text-[10px] text-slate-400 mt-1">2 mins ago</p>
              </div>
            </div>
            <div class="flex gap-4 p-4 rounded-lg bg-surface-container-low group hover:bg-surface-container transition-colors border-l-4 border-primary">
              <span class="material-symbols-outlined text-primary">analytics</span>
              <div>
                <p class="text-sm font-bold text-on-surface">Anomaly detected</p>
                <p class="text-xs text-on-surface-variant">Unusual worker motion pattern in Zone A-2.</p>
                <p class="text-[10px] text-slate-400 mt-1">15 mins ago</p>
              </div>
            </div>
            <div class="flex gap-4 p-4 rounded-lg bg-surface-container-low group hover:bg-surface-container transition-colors">
              <span class="material-symbols-outlined text-secondary">inventory</span>
              <div>
                <p class="text-sm font-bold text-on-surface">Low stock warning</p>
                <p class="text-xs text-on-surface-variant">SKU-9042 reach reorder point (15 units left).</p>
                <p class="text-[10px] text-slate-400 mt-1">1 hour ago</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Bottom Section: Floorplan and Analysis -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <!-- 2D Warehouse Floorplan -->
        <div class="lg:col-span-7 bg-surface-container-lowest p-8 rounded-xl h-[500px] flex flex-col">
          <div class="flex justify-between items-center mb-6">
            <h3 class="text-lg font-bold headline flex items-center gap-2">
              <span class="w-1 h-6 bg-primary rounded-full"></span>
              ${t('comp.heatmap')}
            </h3>
            <div class="flex items-center gap-4">
              <div class="flex items-center gap-1">
                <div class="w-3 h-3 bg-primary rounded-sm"></div>
                <span class="text-[10px] font-bold text-slate-500">HIGH</span>
              </div>
              <div class="flex items-center gap-1">
                <div class="w-3 h-3 bg-primary-fixed-dim rounded-sm"></div>
                <span class="text-[10px] font-bold text-slate-500">LOW</span>
              </div>
            </div>
          </div>
          <div class="flex-1 bg-slate-900 rounded-lg p-6 relative overflow-hidden">
            <!-- Grid Lines -->
            <div class="absolute inset-0 grid grid-cols-6 grid-rows-4 opacity-10 pointer-events-none">
              <div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-b border-white"></div>
              <div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-b border-white"></div>
              <div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-r border-b border-white"></div><div class="border-b border-white"></div>
              <div class="border-r border-white"></div><div class="border-r border-white"></div><div class="border-r border-white"></div><div class="border-r border-white"></div><div class="border-r border-white"></div><div></div>
            </div>
            <!-- Warehouse Blueprint Zones -->
            <div class="relative w-full h-full gap-4"><div class="grid grid-cols-2 grid-rows-2 gap-4 w-full h-full">
              <!-- ZONE A -->
              <div class="bg-primary/40 rounded border border-primary/60 p-4 flex flex-col justify-between hover:bg-primary/60 cursor-pointer transition-colors">
                <span class="text-[10px] text-white/80 font-bold">ZONE A</span>
                <div class="bg-primary text-white text-[10px] font-black w-fit px-2 py-0.5 rounded">82% Density</div>
              </div>
              <!-- SECTION 1 (Zone D position) -->
              <div class="bg-primary/20 rounded border border-white/20 p-4 flex flex-col justify-between hover:bg-primary/30 cursor-pointer transition-colors">
                <span class="text-[10px] text-white/60 font-bold">SECTION 1</span>
                <div class="flex gap-2">
                  <div class="bg-primary/60 px-2 py-1 rounded text-[10px] text-white font-bold">ACTIVE</div>
                  <div class="bg-white/10 px-2 py-1 rounded text-[10px] text-white/80 font-bold">8 WORKERS</div>
                </div>
              </div>
              <!-- ZONE C -->
              <div class="bg-primary/10 rounded border border-white/10 p-4 flex flex-col justify-between hover:bg-primary/20 cursor-pointer transition-colors">
                <span class="text-[10px] text-white/40 font-bold">ZONE C</span>
                <div class="bg-slate-700 text-white text-[10px] font-black w-fit px-2 py-0.5 rounded">12%</div>
              </div>
              <!-- ZONE B -->
              <div class="bg-primary/80 rounded border border-primary p-4 flex flex-col justify-between shadow-[0_0_20px_rgba(0,70,255,0.3)] hover:bg-primary transition-colors cursor-pointer">
                <span class="text-[10px] text-white font-black">ZONE B (HOTSPOT)</span>
                <div class="flex justify-between items-end">
                  <div class="text-white">
                    <p class="text-[10px] font-bold opacity-80">AVG Dwell</p>
                    <p class="text-xl font-black">42m</p>
                  </div>
                  <span class="material-symbols-outlined text-white animate-pulse">warning</span>
                </div>
              </div>
            </div></div>
          </div>
        </div>
        <!-- Analysis Table -->
        <div class="lg:col-span-5 bg-surface-container-lowest p-8 rounded-xl h-[500px] flex flex-col">
          <h3 class="text-lg font-bold headline mb-6 flex items-center gap-2">
            <span class="w-1 h-6 bg-primary rounded-full"></span>
            ${t('comp.anomalies')}
          </h3>
          <div class="flex-1 overflow-auto">
            <table class="w-full text-left">
              <thead class="border-b border-slate-100">
                <tr>
                  <th class="pb-4 text-[10px] font-black text-slate-400 uppercase tracking-widest">Zone ID</th>
                  <th class="pb-4 text-[10px] font-black text-slate-400 uppercase tracking-widest">Metric</th>
                  <th class="pb-4 text-[10px] font-black text-slate-400 uppercase tracking-widest">Status</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-50">
                <tr class="group hover:bg-slate-50 transition-colors">
                  <td class="py-4 text-sm font-bold">ZONE B</td>
                  <td class="py-4 text-xs text-slate-600">Congestion Overflow</td>
                  <td class="py-4">
                    <span class="px-2 py-1 bg-error-container text-tertiary text-[10px] font-black rounded">CRITICAL</span>
                  </td>
                </tr>
                <tr class="group hover:bg-slate-50 transition-colors">
                  <td class="py-4 text-sm font-bold">SECTION 1</td>
                  <td class="py-4 text-xs text-slate-600">Motion Anomaly</td>
                  <td class="py-4">
                    <span class="px-2 py-1 bg-surface-container-high text-primary text-[10px] font-black rounded">INVESTIGATE</span>
                  </td>
                </tr>
                <tr class="group hover:bg-slate-50 transition-colors">
                  <td class="py-4 text-sm font-bold">ZONE A</td>
                  <td class="py-4 text-xs text-slate-600">Throughput Delay</td>
                  <td class="py-4">
                    <span class="px-2 py-1 bg-surface-container-low text-secondary text-[10px] font-black rounded">NORMAL</span>
                  </td>
                </tr>
                <tr class="group hover:bg-slate-50 transition-colors">
                  <td class="py-4 text-sm font-bold">ZONE C</td>
                  <td class="py-4 text-xs text-slate-600">Idle Warning</td>
                  <td class="py-4">
                    <span class="px-2 py-1 bg-surface-container-low text-secondary text-[10px] font-black rounded">NORMAL</span>
                  </td>
                </tr>
                <tr class="group hover:bg-slate-50 transition-colors">
                  <td class="py-4 text-sm font-bold">ZONE B-4</td>
                  <td class="py-4 text-xs text-slate-600">Signal Lost</td>
                  <td class="py-4">
                    <span class="px-2 py-1 bg-slate-200 text-slate-500 text-[10px] font-black rounded">OFFLINE</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <button class="mt-6 w-full py-4 bg-primary text-white font-bold rounded-lg flex items-center justify-center gap-2 hover:bg-primary-container transition-all active:scale-[0.98]">
            ${t('comp.viewLogs')}
            <span class="material-symbols-outlined text-sm">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>
  `;
}
