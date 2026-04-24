import { t } from '../../core/i18n.js';

export function areaDetailView(params) {
  const zone = params.get('zone') || 'A';

  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-right-8 duration-500">
      
      <!-- Top Header Card -->
      <div class="bg-surface-container-lowest rounded-2xl p-8 shadow-ambient flex justify-between items-center border border-outline-variant/10">
        <div>
          <div class="flex items-center gap-3 mb-2">
            <span class="px-2.5 py-1 bg-primary/10 text-primary text-[10px] font-black rounded-lg uppercase tracking-widest">Zone Monitoring</span>
            <h2 class="text-3xl font-black font-headline text-on-surface tracking-tight">${zone}${t('area.title')}</h2>
          </div>
          <p class="text-on-surface-variant font-medium">${t('area.desc')}</p>
        </div>
        <div class="text-right">
          <p class="text-xs font-black text-on-surface-variant/50 uppercase tracking-[0.2em] mb-1">${t('area.lastEvent')}</p>
          <div class="flex items-center gap-2 justify-end">
            <span class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
            <p class="font-headline font-black text-2xl text-primary">${t('area.time2m')}</p>
          </div>
        </div>
      </div>

      <!-- Camera Feeds Row -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
        
        <!-- RGB Camera -->
        <div class="bg-surface-container-lowest rounded-3xl shadow-ambient overflow-hidden flex flex-col border border-outline-variant/15 group">
          <div class="p-5 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-lowest z-10 relative">
            <h3 class="text-base font-black text-on-surface flex items-center gap-3 uppercase tracking-tight">
              <span class="material-symbols-outlined text-primary text-xl">videocam</span>
              ${t('area.detail.rgbCam')}
            </h3>
            <div class="flex items-center gap-2">
              <span class="text-[10px] font-black text-on-surface-variant uppercase tracking-widest mr-2">Live 30fps</span>
              <span class="w-2.5 h-2.5 rounded-full bg-error animate-pulse shadow-[0_0_10px_rgba(239,68,68,0.5)]"></span>
            </div>
          </div>
          <div class="relative w-full aspect-video bg-slate-950">
            <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuAtpXBsTvVuQfK7XwuN-ar8qE1qAI-gDv3NVSl_5LsEwYqHjQkWy48k_Axaoz2WF9eXtIzhMca7C2VOLQjUEm1h4nkqxfLByLoR6HwhGuKCjHgxCohkSw5LUoshTfb2ePmucjvEnNKdPecVhStDBiJXXFSRio0XdYl22phOIMuyzF7jMWFg1Z6Z8-8bvkTjJpaOZpF1D_I7QRPxNeld_ElnjtYgt_zvUFIeJ9p0DAEn7bli-8IX4dXcJRIXZp08slR3JcxUOBO3jyE" alt="RGB Camera Feed" class="w-full h-full object-cover opacity-70 group-hover:opacity-100 transition-all duration-700">
            <div class="absolute inset-0 bg-gradient-to-t from-slate-950/40 to-transparent pointer-events-none"></div>
            
            <div class="absolute top-4 left-4">
              <div class="backdrop-blur-xl bg-white/10 border border-white/20 px-3 py-1.5 rounded-xl shadow-2xl flex items-center gap-2">
                <span class="material-symbols-outlined text-green-400 text-sm font-bold">person_search</span>
                <span class="text-[10px] font-black text-white uppercase tracking-widest">${t('area.detail.rgbStatus')}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Plotter OAK-D Camera -->
        <div class="bg-surface-container-lowest rounded-3xl shadow-ambient overflow-hidden flex flex-col border border-outline-variant/15 group">
          <div class="p-5 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-lowest z-10 relative">
            <h3 class="text-base font-black text-on-surface flex items-center gap-3 uppercase tracking-tight">
              <span class="material-symbols-outlined text-secondary text-xl">precision_manufacturing</span>
              ${t('area.detail.plotterCam')}
            </h3>
            <div class="flex items-center gap-2">
               <span class="text-[10px] font-black text-on-surface-variant uppercase tracking-widest mr-2">Scan Mode</span>
               <span class="w-2.5 h-2.5 rounded-full bg-primary animate-pulse shadow-[0_0_10px_rgba(0,70,255,0.5)]"></span>
            </div>
          </div>
          <div class="relative w-full aspect-video bg-slate-950">
            <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuBtMZassIruwSIl4hWwBmjYEOSwe1xMAC_XRikFg9OzgTZstQWMkKoYWh20Tw7j2MOjq4rZYJNg8iLbRGQ14bAx7IszNdKDc7sj2lJoBZoctJv86ndI7AojpG3THEGflq3iahUyi493z84mr7PFWnlmkmfgyclz0lBtfKmHvNkoiXPLHMfiuWFK9QrOraNv5aJ5XqtHhJa7aOKxg3zzNOQGqP8zJQF-GdXegy0EUiUVGsStosmOXjLjMGfYUAVhLENOfnYnfwhwInw" alt="OAK-D Pro Camera Feed" class="w-full h-full object-cover opacity-70 group-hover:opacity-100 transition-all duration-700">
            <div class="absolute inset-0 bg-gradient-to-t from-slate-950/40 to-transparent pointer-events-none"></div>
            
            <div class="absolute top-4 right-4 text-right">
              <div class="backdrop-blur-xl bg-white/10 border border-white/20 px-3 py-1.5 rounded-xl shadow-2xl flex items-center gap-2">
                <span class="material-symbols-outlined text-primary text-sm font-bold animate-spin" style="animation-duration: 4s;">sync</span>
                <span class="text-[10px] font-black text-white uppercase tracking-widest">${t('area.detail.plotterStatus')}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Bottom Grid Section -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        <!-- Scan Task Queue -->
        <div class="lg:col-span-8 bg-surface-container-lowest rounded-3xl p-8 shadow-ambient border border-outline-variant/15 flex flex-col">
          <div class="flex justify-between items-center mb-8">
            <h3 class="text-xl font-black font-headline text-on-surface uppercase tracking-tight">${t('area.detail.scanQueue')}</h3>
            <button class="p-2 hover:bg-surface-container-low rounded-full transition-colors">
              <span class="material-symbols-outlined text-on-surface-variant">more_vert</span>
            </button>
          </div>
          
          <div class="flex-1 overflow-x-auto">
            <table class="w-full text-left">
              <thead>
                <tr class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-[0.2em] border-b border-outline-variant/10">
                  <th class="pb-4 px-4">${t('area.detail.colTime')}</th>
                  <th class="pb-4 px-4">${t('area.detail.colSection')}</th>
                  <th class="pb-4 px-4">${t('area.detail.colAction')}</th>
                  <th class="pb-4 px-4 text-right">${t('area.detail.colStatus')}</th>
                </tr>
              </thead>
              <tbody class="text-sm">
                <tr class="group hover:bg-surface-container-low transition-colors">
                  <td class="py-5 px-4 font-mono text-[11px] text-on-surface-variant/70">14:20:15</td>
                  <td class="py-5 px-4 font-black text-on-surface">A-102 (Shelf A)</td>
                  <td class="py-5 px-4 font-medium text-on-surface-variant">${t('area.detail.estReplenish')}</td>
                  <td class="py-5 px-4 text-right">
                    <span class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary/10 text-primary text-[10px] font-black uppercase tracking-widest">
                      <span class="w-1.5 h-1.5 rounded-full bg-primary animate-pulse"></span>
                      ${t('area.detail.plotterScanning')}
                    </span>
                  </td>
                </tr>
                <tr class="group hover:bg-surface-container-low transition-colors border-l-4 border-transparent hover:border-amber-500">
                  <td class="py-5 px-4 font-mono text-[11px] text-on-surface-variant/70">14:21:05</td>
                  <td class="py-5 px-4 font-black text-on-surface">B-104 (Shelf B)</td>
                  <td class="py-5 px-4 font-medium text-on-surface-variant">${t('area.detail.estPicking')}</td>
                  <td class="py-5 px-4 text-right">
                    <span class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-surface-container-high text-on-surface-variant text-[10px] font-black uppercase tracking-widest">
                      <span class="w-1.5 h-1.5 rounded-full bg-on-surface-variant/30"></span>
                      ${t('area.detail.plotterWaiting')}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Hardware & Connectivity -->
        <div class="lg:col-span-4 bg-surface-container-lowest rounded-3xl p-8 shadow-ambient border border-outline-variant/15 flex flex-col justify-between">
          <div>
            <h3 class="text-xl font-black font-headline text-on-surface uppercase tracking-tight mb-8">${t('area.detail.hwStatus')}</h3>
            
            <div class="space-y-8">
              <!-- Temperature -->
              <div class="group">
                <div class="flex justify-between items-end mb-3">
                  <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-widest">${t('area.detail.rpiTemp')}</span>
                  <span class="text-lg font-black text-on-surface">52<span class="text-xs ml-0.5 opacity-40">°C</span></span>
                </div>
                <div class="w-full bg-surface-container-low h-2 rounded-full overflow-hidden p-[1px]">
                  <div class="bg-gradient-to-r from-amber-200 to-amber-500 h-full rounded-full shadow-lg transition-all duration-1000" style="width: 52%"></div>
                </div>
              </div>

              <!-- CPU Usage -->
              <div class="group">
                <div class="flex justify-between items-end mb-3">
                  <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-widest">${t('area.detail.rpiCpu')}</span>
                  <span class="text-lg font-black text-on-surface">34<span class="text-xs ml-0.5 opacity-40">%</span></span>
                </div>
                <div class="w-full bg-surface-container-low h-2 rounded-full overflow-hidden p-[1px]">
                  <div class="bg-gradient-to-r from-green-200 to-green-500 h-full rounded-full shadow-lg transition-all duration-1000" style="width: 34%"></div>
                </div>
              </div>

              <!-- Frame Rate -->
              <div class="group">
                <div class="flex justify-between items-end mb-3">
                  <span class="text-[10px] font-black text-on-surface-variant/50 uppercase tracking-widest">${t('area.detail.serverFps')}</span>
                  <span class="text-lg font-black text-on-surface">28 <span class="text-[10px] opacity-40 font-bold">/ 30 FPS</span></span>
                </div>
                <div class="w-full bg-surface-container-low h-2 rounded-full overflow-hidden p-[1px]">
                  <div class="bg-gradient-to-r from-blue-200 to-blue-500 h-full rounded-full shadow-lg transition-all duration-1000" style="width: 93%"></div>
                </div>
              </div>
            </div>
          </div>

          <!-- Active Sensors Summary -->
          <div class="mt-12 p-5 bg-surface-container-low rounded-2xl flex items-center gap-5 border border-outline-variant/10 group hover:bg-surface-container-high transition-all">
            <div class="w-12 h-12 rounded-xl bg-green-500/10 text-green-600 flex items-center justify-center shrink-0 shadow-inner group-hover:scale-110 transition-transform">
              <span class="material-symbols-outlined text-2xl">settings_input_component</span>
            </div>
            <div class="flex-1 overflow-hidden">
              <p class="text-[11px] font-black text-on-surface uppercase truncate">${t('area.detail.sensorName')}</p>
              <p class="text-[10px] text-on-surface-variant font-bold truncate opacity-70">${t('area.detail.sensorStatus')}</p>
            </div>
            <span class="material-symbols-outlined text-green-500 animate-pulse">check_circle</span>
          </div>
        </div>

      </div>
    </div>
  `;
}
