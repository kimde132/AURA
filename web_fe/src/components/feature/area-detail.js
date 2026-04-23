import { t } from '../../core/i18n.js';

export function areaDetailView(params) {
  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-right-8 duration-500">
      
      <!-- Top Section: Camera Feeds -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
        
        <!-- RGB Camera -->
        <div class="bg-surface-container-lowest rounded-2xl shadow-ambient overflow-hidden flex flex-col border border-outline-variant/15">
          <div class="p-4 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-lowest z-10 relative">
            <h3 class="text-base font-bold text-on-surface flex items-center gap-2">
              <span class="material-symbols-outlined text-primary text-xl">videocam</span>
              ${t('area.detail.rgbCam')}
            </h3>
            <span class="w-3 h-3 rounded-full bg-error shadow-[0_0_8px_rgba(186,26,26,0.8)] animate-pulse border-2 border-surface-container-lowest"></span>
          </div>
          <div class="relative w-full aspect-[16/10] sm:aspect-video bg-slate-900 group">
            <img src="/images/rgb_camera.png" alt="RGB Camera Feed" class="w-full h-full object-cover opacity-90 group-hover:opacity-100 transition-opacity">
            <div class="absolute inset-0 border-[3px] border-transparent group-hover:border-primary/20 transition-colors pointer-events-none"></div>
            <!-- Overlay Label -->
            <div class="absolute top-4 left-4">
              <div class="backdrop-blur-md bg-white/80 dark:bg-black/60 border border-white/40 dark:border-white/10 px-3 py-1.5 rounded-lg shadow-lg flex items-center gap-2">
                <span class="material-symbols-outlined text-error text-sm font-bold">person</span>
                <span class="text-xs font-bold text-on-surface">${t('area.detail.rgbStatus')}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Plotter OAK-D Camera -->
        <div class="bg-surface-container-lowest rounded-2xl shadow-ambient overflow-hidden flex flex-col border border-outline-variant/15">
          <div class="p-4 border-b border-outline-variant/10 flex justify-between items-center bg-surface-container-lowest z-10 relative">
            <h3 class="text-base font-bold text-on-surface flex items-center gap-2">
              <span class="material-symbols-outlined text-secondary text-xl">precision_manufacturing</span>
              ${t('area.detail.plotterCam')}
            </h3>
            <span class="w-3 h-3 rounded-full bg-primary shadow-[0_0_8px_rgba(0,52,197,0.8)] animate-pulse border-2 border-surface-container-lowest"></span>
          </div>
          <div class="relative w-full aspect-[16/10] sm:aspect-video bg-slate-900 group">
            <img src="/images/plotter_camera.png" alt="OAK-D Pro Camera Feed" class="w-full h-full object-cover opacity-90 group-hover:opacity-100 transition-opacity">
            <div class="absolute inset-0 border-[3px] border-transparent group-hover:border-secondary/20 transition-colors pointer-events-none"></div>
            <!-- Overlay Label -->
            <div class="absolute top-4 right-4">
              <div class="backdrop-blur-md bg-white/80 dark:bg-black/60 border border-white/40 dark:border-white/10 px-3 py-1.5 rounded-lg shadow-lg flex items-center gap-2">
                <span class="material-symbols-outlined text-primary text-sm font-bold animate-spin" style="animation-duration: 3s;">sync</span>
                <span class="text-xs font-bold text-on-surface">${t('area.detail.plotterStatus')}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Bottom Section: Queue & Hardware -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        <!-- Queue Table -->
        <div class="lg:col-span-7 bg-surface-container-lowest rounded-2xl p-6 shadow-ambient border border-outline-variant/15">
          <h3 class="text-lg font-bold font-headline text-on-surface mb-6">${t('area.detail.scanQueue')}</h3>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-sm">
              <thead>
                <tr class="bg-surface-container-low text-on-surface-variant font-bold border-y border-outline-variant/15">
                  <th class="py-3 px-4 text-xs tracking-wider">${t('area.detail.colTime')}</th>
                  <th class="py-3 px-4 text-xs tracking-wider">${t('area.detail.colSection')}</th>
                  <th class="py-3 px-4 text-xs tracking-wider">${t('area.detail.colAction')}</th>
                  <th class="py-3 px-4 text-xs tracking-wider">${t('area.detail.colStatus')}</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-outline-variant/10">
                <tr class="hover:bg-surface-container-low/50 transition-colors">
                  <td class="py-4 px-4 text-on-surface font-medium">14:20:15</td>
                  <td class="py-4 px-4 text-on-surface-variant">A-102</td>
                  <td class="py-4 px-4 text-on-surface-variant">${t('area.detail.estReplenish')}</td>
                  <td class="py-4 px-4">
                    <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-primary/10 text-primary text-[11px] font-bold">
                      <span class="w-1.5 h-1.5 rounded-full bg-primary"></span>
                      ${t('area.detail.plotterScanning')}
                    </span>
                  </td>
                </tr>
                <tr class="hover:bg-surface-container-low/50 transition-colors">
                  <td class="py-4 px-4 text-on-surface font-medium">14:21:05</td>
                  <td class="py-4 px-4 text-on-surface-variant">B-104</td>
                  <td class="py-4 px-4 text-on-surface-variant">${t('area.detail.estPicking')}</td>
                  <td class="py-4 px-4">
                    <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-700 text-[11px] font-bold">
                      <span class="w-1.5 h-1.5 rounded-full bg-amber-600"></span>
                      ${t('area.detail.plotterWaiting')}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Hardware Status -->
        <div class="lg:col-span-5 bg-surface-container-lowest rounded-2xl p-6 shadow-ambient flex flex-col justify-between border border-outline-variant/15">
          <div>
            <h3 class="text-lg font-bold font-headline text-on-surface mb-8">${t('area.detail.hwStatus')}</h3>
            
            <div class="space-y-6">
              <!-- Rpi Temp -->
              <div>
                <div class="flex justify-between text-sm font-bold text-on-surface mb-2">
                  <span>${t('area.detail.rpiTemp')}</span>
                  <span>52°C</span>
                </div>
                <div class="w-full bg-surface-container-high h-2.5 rounded-full overflow-hidden">
                  <div class="bg-[#5c3a21] h-full w-[52%]"></div>
                </div>
              </div>

              <!-- Rpi CPU Usage -->
              <div>
                <div class="flex justify-between text-sm font-bold text-on-surface mb-2">
                  <span>${t('area.detail.rpiCpu')}</span>
                  <span>34%</span>
                </div>
                <div class="w-full bg-surface-container-high h-2.5 rounded-full overflow-hidden">
                  <div class="bg-[#4ade80] h-full w-[34%]"></div>
                </div>
              </div>

              <!-- Server FPS -->
              <div>
                <div class="flex justify-between text-sm font-bold text-on-surface mb-2">
                  <span>${t('area.detail.serverFps')}</span>
                  <span>28 / 30 fps</span>
                </div>
                <div class="w-full bg-surface-container-high h-2.5 rounded-full overflow-hidden">
                  <div class="bg-[#1e3a8a] h-full w-[93%]"></div>
                </div>
              </div>
            </div>
          </div>

          <!-- Sensor Status Box -->
          <div class="mt-8 bg-surface-container-low p-4 rounded-xl flex items-center gap-4">
            <div class="w-10 h-10 rounded-lg bg-[#4ade80]/10 text-[#22c55e] flex items-center justify-center shrink-0">
              <span class="material-symbols-outlined">settings_input_component</span>
            </div>
            <div>
              <p class="text-sm font-bold text-on-surface">${t('area.detail.sensorName')}</p>
              <p class="text-xs text-on-surface-variant">${t('area.detail.sensorStatus')}</p>
            </div>
          </div>
        </div>

      </div>
    </div>
  `;
}
