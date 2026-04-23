import { t } from '../../core/i18n.js';

export function statsAiView() {
  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <!-- Page Header -->
      <div class="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black text-on-surface font-headline tracking-tight">${t('ai.title')}</h2>
          <p class="text-on-surface-variant mt-1 font-medium">${t('ai.subtitle')}</p>
        </div>
        <div class="flex items-center gap-2 px-3 py-1.5 bg-primary/10 text-primary rounded-full text-xs font-black">
          <span class="relative flex h-2 w-2">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary/75 opacity-75"></span>
            <span class="relative inline-flex rounded-full h-2 w-2 bg-primary"></span>
          </span>
          LIVE MONITORING
        </div>
      </div>

      <!-- Top Row: Telemetry Cards (Bento Style) -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <!-- GPU Server -->
        <div class="bg-surface-container-lowest rounded-3xl p-6 shadow-ambient border-l-4 border-primary">
          <div class="flex justify-between items-start mb-4">
            <div class="p-2 bg-primary/10 text-primary rounded-xl">
              <span class="material-symbols-outlined">dns</span>
            </div>
            <span class="text-[10px] font-black bg-error/10 text-error px-2 py-0.5 rounded uppercase">Heavy Load</span>
          </div>
          <h3 class="text-on-surface-variant/70 text-xs font-bold uppercase tracking-widest mb-1">${t('ai.gpu')}</h3>
          <div class="flex items-baseline gap-2 mb-3">
            <span class="text-2xl font-black text-on-surface">89%</span>
            <span class="text-xs text-on-surface-variant/70">Usage</span>
          </div>
          <div class="w-full bg-surface-container-high h-1.5 rounded-full mb-3">
            <div class="bg-primary h-full rounded-full w-[89%]"></div>
          </div>
          <div class="flex justify-between text-[11px] font-medium text-on-surface-variant">
            <span>VRAM Usage</span>
            <span class="text-on-surface font-bold">14.2 / 16 GB</span>
          </div>
        </div>

        <!-- Edge Agent -->
        <div class="bg-surface-container-lowest rounded-3xl p-6 shadow-ambient border-l-4 border-green-500">
          <div class="flex justify-between items-start mb-4">
            <div class="p-2 bg-surface-container-highest text-on-surface-variant rounded-xl">
              <span class="material-symbols-outlined">memory</span>
            </div>
            <span class="text-[10px] font-black bg-green-500/10 text-green-600 px-2 py-0.5 rounded uppercase">${t('ai.optimal')}</span>
          </div>
          <h3 class="text-on-surface-variant/70 text-xs font-bold uppercase tracking-widest mb-1">${t('ai.edge')}</h3>
          <div class="flex items-baseline gap-2 mb-3">
            <span class="text-2xl font-black text-on-surface">20%</span>
            <span class="text-xs text-on-surface-variant/70">CPU Load</span>
          </div>
          <div class="w-full bg-surface-container-high h-1.5 rounded-full mb-3">
            <div class="bg-green-500 h-full rounded-full w-[20%]"></div>
          </div>
          <div class="flex justify-between text-[11px] font-medium text-on-surface-variant">
            <span>Agent Version</span>
            <span class="text-on-surface font-bold">v2.4.1-stable</span>
          </div>
        </div>

        <!-- Network -->
        <div class="bg-surface-container-lowest rounded-3xl p-6 shadow-ambient border-l-4 border-green-500">
          <div class="flex justify-between items-start mb-4">
            <div class="p-2 bg-green-500/10 text-green-600 rounded-xl">
              <span class="material-symbols-outlined">router</span>
            </div>
            <span class="text-[10px] font-black bg-green-500/10 text-green-600 px-2 py-0.5 rounded uppercase">${t('ai.connected')}</span>
          </div>
          <h3 class="text-on-surface-variant/70 text-xs font-bold uppercase tracking-widest mb-1">${t('ai.network')}</h3>
          <div class="space-y-3 mt-4">
            <div class="flex justify-between items-center">
              <span class="text-xs text-on-surface-variant">Latency</span>
              <span class="text-sm font-black text-on-surface">3.1ms</span>
            </div>
            <div class="flex justify-between items-center">
              <span class="text-xs text-on-surface-variant">Topics</span>
              <span class="text-sm font-black text-on-surface">42 Active</span>
            </div>
          </div>
        </div>

        <!-- Cameras -->
        <div class="bg-surface-container-lowest rounded-3xl p-6 shadow-ambient border-l-4 border-error">
          <div class="flex justify-between items-start mb-4">
            <div class="p-2 bg-error/10 text-error rounded-xl">
              <span class="material-symbols-outlined">videocam</span>
            </div>
          </div>
          <h3 class="text-on-surface-variant/70 text-xs font-bold uppercase tracking-widest mb-1">${t('ai.camera')}</h3>
          <div class="space-y-2 mt-4">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-medium text-on-surface-variant">${t('ai.ceilingCam')}</span>
              <span class="px-2 py-0.5 bg-green-500/10 text-green-700 text-[10px] font-black rounded-full">${t('ai.active')}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-medium text-on-surface-variant">OAK-D Pro</span>
              <span class="px-2 py-0.5 bg-green-500/10 text-green-700 text-[10px] font-black rounded-full">${t('ai.active')}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-medium text-on-surface-variant">Lidar Suite</span>
              <span class="px-2 py-0.5 bg-surface-container-high text-on-surface-variant/70 text-[10px] font-black rounded-full">${t('ai.standby')}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Middle Row: Charts & Snapshots -->
      <div class="grid grid-cols-1 lg:grid-cols-10 gap-6">
        <!-- Left: Chart Area (60%) -->
        <div class="lg:col-span-6 bg-surface-container-lowest rounded-3xl p-8 shadow-ambient relative overflow-hidden">
          <div class="flex justify-between items-center mb-8">
            <div>
              <h3 class="text-lg font-black text-on-surface font-headline">${t('ai.latencyFps')}</h3>
              <p class="text-xs text-on-surface-variant/70 font-medium mt-1">${t('ai.latencyDesc')}</p>
            </div>
            <div class="flex gap-2">
              <div class="flex items-center gap-2 px-3 py-1 rounded bg-surface-container-low border border-outline-variant/15">
                <div class="w-2 h-2 rounded-full bg-primary"></div>
                <span class="text-[10px] font-bold text-on-surface-variant uppercase">Latency</span>
              </div>
            </div>
          </div>

          <!-- SVG Chart Simulation -->
          <div class="h-64 w-full relative">
            <!-- Warning Threshold Line -->
            <div class="absolute top-1/4 w-full border-t border-dashed border-error/50 z-10">
              <span class="absolute -top-5 right-0 text-[10px] font-black text-error">THRESHOLD: 50ms</span>
            </div>
            <svg class="w-full h-full" preserveAspectRatio="none" viewBox="0 0 1000 200">
              <path d="M0,150 Q50,140 100,160 T200,130 T300,155 T400,120 T500,145 T600,110 T700,90 T800,125 T900,140 T1000,135" fill="none" stroke="#0034c5" stroke-width="3"></path>
              <path d="M0,150 Q50,140 100,160 T200,130 T300,155 T400,120 T500,145 T600,110 T700,90 T800,125 T900,140 T1000,135 L1000,200 L0,200 Z" fill="url(#chartGradient3)" opacity="0.1"></path>
              <defs>
                <linearGradient id="chartGradient3" x1="0%" x2="0%" y1="0%" y2="100%">
                  <stop offset="0%" style="stop-color:#0034c5;stop-opacity:1"></stop>
                  <stop offset="100%" style="stop-color:#0034c5;stop-opacity:0"></stop>
                </linearGradient>
              </defs>
            </svg>
          </div>

          <!-- Metrics Grid -->
          <div class="grid grid-cols-3 gap-4 mt-8">
            <div class="bg-surface-container-low p-4 rounded-xl border border-outline-variant/10">
              <span class="text-[10px] font-black text-on-surface-variant/70 uppercase block mb-1">${t('ai.yolo')}</span>
              <span class="text-xl font-black text-on-surface">12.4ms</span>
            </div>
            <div class="bg-surface-container-low p-4 rounded-xl border border-outline-variant/10">
              <span class="text-[10px] font-black text-on-surface-variant/70 uppercase block mb-1">${t('ai.ocr')}</span>
              <span class="text-xl font-black text-on-surface">45.8ms</span>
            </div>
            <div class="bg-surface-container-low p-4 rounded-xl border border-outline-variant/10">
              <span class="text-[10px] font-black text-on-surface-variant/70 uppercase block mb-1">${t('ai.network')}</span>
              <span class="text-xl font-black text-on-surface">3.1ms</span>
            </div>
          </div>
        </div>

        <!-- Right: OCR Feed (40%) -->
        <div class="lg:col-span-4 bg-surface-container-lowest rounded-3xl p-8 shadow-ambient border border-outline-variant/15">
          <div class="flex justify-between items-center mb-6">
            <div>
              <h3 class="text-lg font-black text-on-surface font-headline">${t('ai.feedTitle')}</h3>
              <p class="text-xs text-on-surface-variant/70 font-medium mt-1">${t('ai.feedDesc')}</p>
            </div>
            <div class="text-right">
              <span class="text-2xl font-black text-primary">94.5%</span>
              <span class="block text-[10px] font-bold text-on-surface-variant/70">AVG CONFIDENCE</span>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-4">
            <!-- Medicine Box 1 -->
            <div class="group relative overflow-hidden rounded-xl bg-slate-900">
              <img class="w-full h-32 object-cover opacity-80 group-hover:scale-110 transition-transform duration-500" data-alt="Close up of a pharmaceutical box with clear text and bar codes, focus on medical label" src="https://lh3.googleusercontent.com/aida-public/AB6AXuCe_1-m2fig1SazbfaDr-WUGmCa_JntCWGqeVYpQfgLTuHHmZyn3AFGuIIaorKtTd-fKQd3xN1fk2ln0WmaNpV7JetALibCRV3jRRADxazpGxnzEmglHo3PLk_bhLD_K4ahpsVBDAq2IkOCSTwlo1HgfF7gRQ5sCl477o5PSOewt5KTK8v8s2Yi-3IrdHKadhfFJQ3-N7RgJYPYpOAn9BMQcaPe2ScZAAdgPVCstvd4ZJo7bbiK0xL2_A17X2X4zctZC0ETHsarzTM">
              <div class="absolute inset-0 border-2 border-error/50 rounded-xl pointer-events-none"></div>
              <div class="absolute top-2 left-2">
                <span class="bg-error text-on-error text-[9px] font-black px-1.5 py-0.5 rounded uppercase">${t('ai.conf')} 72%</span>
              </div>
            </div>
            <!-- Medicine Box 2 -->
            <div class="group relative overflow-hidden rounded-xl bg-slate-900">
              <img class="w-full h-32 object-cover opacity-80 group-hover:scale-110 transition-transform duration-500" data-alt="A shelf of various pharmaceutical products with labels, professional pharmacy aesthetic" src="https://lh3.googleusercontent.com/aida-public/AB6AXuBtMZassIruwSIl4hWwBmjYEOSwe1xMAC_XRikFg9OzgTZstQWMkKoYWh20Tw7j2MOjq4rZYJNg8iLbRGQ14bAx7IszNdKDc7sj2lJoBZoctJv86ndI7AojpG3THEGflq3iahUyi493z84mr7PFWnlmkmfgyclz0lBtfKmHvNkoiXPLHMfiuWFK9QrOraNv5aJ5XqtHhJa7aOKxg3zzNOQGqP8zJQF-GdXegy0EUiUVGsStosmOXjLjMGfYUAVhLENOfnYnfwhwInw">
              <div class="absolute inset-0 border-2 border-error/50 rounded-xl pointer-events-none"></div>
              <div class="absolute top-2 left-2">
                <span class="bg-error text-on-error text-[9px] font-black px-1.5 py-0.5 rounded uppercase">${t('ai.conf')} 68%</span>
              </div>
            </div>
            <!-- Medicine Box 3 -->
            <div class="group relative overflow-hidden rounded-xl bg-slate-900">
              <img class="w-full h-32 object-cover opacity-80 group-hover:scale-110 transition-transform duration-500" data-alt="Prescription drug bottles on a white background, high contrast, medical imaging" src="https://lh3.googleusercontent.com/aida-public/AB6AXuByH0ZZlX_wOzavl0B0V6lOkauusBoia3i3EZIBw_T5XeiDieIuDpR768fXdAK6V3JkpP8vxTQorgasyEkzK75wqHI_ZM7br_KL1s7U7efXn7B8X-fY8wrKVeGeL_R0eU5I_aeS8oFjdcpNIjdqgoT6h3ujG3uHuwUReMBJhWXFZg0Pspv9NqCV7zPjfeED21mJ6eJ5DA-yV0P49uVMtlP3k_I0_HuaOJSCeEGu3XGQhq5JKmC6E3tbFugGhOhDErAAs2u_kPnBaxM">
              <div class="absolute inset-0 border-2 border-primary/40 rounded-xl pointer-events-none"></div>
              <div class="absolute top-2 left-2">
                <span class="bg-primary text-on-primary text-[9px] font-black px-1.5 py-0.5 rounded uppercase">${t('ai.conf')} 81%</span>
              </div>
            </div>
            <!-- Medicine Box 4 -->
            <div class="group relative overflow-hidden rounded-xl bg-slate-900">
              <img class="w-full h-32 object-cover opacity-80 group-hover:scale-110 transition-transform duration-500" data-alt="Packaged medicines in a logistics warehouse, industrial lighting and motion blur" src="https://lh3.googleusercontent.com/aida-public/AB6AXuAcF1ZSUIlXpLOrxsgKQvMm5RmTCWw6kq_k7yvm6mMVa7Sq64N-a8slSRc3dZKnBrWz5OXASD4QsQEQi_uG7gxgoI2ovXUfKU7vcHlstgvffuWIwG2S_ENa72SbhovY6w-aaX4v8HASDeeJweMEozUZjUtdVePFZ6win8UgMflYhrQqvI3wxOKRTQo5yiCdKe3it0pqj0l1_GlbNNNln8WD2Rqa35cPDRhYZxDSKN1N8TSOmA6lFy8CRgiudLkpwW6Vyk7C2vR0d7w">
              <div class="absolute inset-0 border-2 border-error/50 rounded-xl pointer-events-none"></div>
              <div class="absolute top-2 left-2">
                <span class="bg-error text-on-error text-[9px] font-black px-1.5 py-0.5 rounded uppercase">${t('ai.conf')} 75%</span>
              </div>
            </div>
          </div>
          <button class="w-full mt-6 py-3 rounded-xl border border-outline-variant/20 text-xs font-black text-on-surface-variant hover:bg-surface-container-high transition-colors">${t('ai.viewAllLogs')}</button>
        </div>
      </div>

      <!-- Bottom Row: Performance Log Table -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient overflow-hidden">
        <div class="px-8 py-6 border-b border-outline-variant/10 flex justify-between items-center">
          <h3 class="text-lg font-black text-on-surface font-headline">${t('ai.logTitle')}</h3>
          <div class="flex gap-2">
            <button class="px-3 py-1.5 bg-surface-container-low text-on-surface-variant text-xs font-bold rounded-lg hover:bg-surface-container-high">${t('ai.exportCsv')}</button>
            <button class="px-3 py-1.5 bg-primary text-on-primary text-xs font-bold rounded-lg hover:bg-primary-container shadow-md transition-all active:scale-95">${t('kpi.refresh')}</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse">
            <thead>
              <tr class="bg-surface-container-low/50">
                <th class="px-8 py-4 text-[10px] font-black text-on-surface-variant/70 uppercase tracking-widest">${t('ai.logTimestamp')}</th>
                <th class="px-6 py-4 text-[10px] font-black text-on-surface-variant/70 uppercase tracking-widest">${t('ai.logCategory')}</th>
                <th class="px-6 py-4 text-[10px] font-black text-on-surface-variant/70 uppercase tracking-widest">${t('ai.logEvent')}</th>
                <th class="px-6 py-4 text-[10px] font-black text-on-surface-variant/70 uppercase tracking-widest">${t('ai.logStatus')}</th>
                <th class="px-8 py-4 text-[10px] font-black text-on-surface-variant/70 uppercase tracking-widest">${t('ai.logImpact')}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-outline-variant/10 font-medium text-sm">
              <!-- Row 1 (Critical) -->
              <tr class="hover:bg-surface-container-high/50 transition-colors">
                <td class="px-8 py-4 text-on-surface-variant">2023-10-24 14:22:15</td>
                <td class="px-6 py-4">
                  <span class="flex items-center gap-2">
                    <span class="w-2 h-2 rounded-full bg-error"></span>
                    Hardware
                  </span>
                </td>
                <td class="px-6 py-4 text-on-surface font-bold">카메라 신호 유실 - 노드 #04 (천장 동측)</td>
                <td class="px-6 py-4">
                  <span class="px-2 py-1 bg-error/10 text-error text-[10px] font-black rounded uppercase">CRITICAL</span>
                </td>
                <td class="px-8 py-4 text-error">+ ∞ ms (Offline)</td>
              </tr>
              <!-- Row 2 (Success) -->
              <tr class="hover:bg-surface-container-high/50 transition-colors">
                <td class="px-8 py-4 text-on-surface-variant">2023-10-24 14:22:10</td>
                <td class="px-6 py-4">
                  <span class="flex items-center gap-2">
                    <span class="w-2 h-2 rounded-full bg-green-500"></span>
                    Vision AI
                  </span>
                </td>
                <td class="px-6 py-4 text-on-surface font-bold">Vision 추론 완료 - Rack A-2</td>
                <td class="px-6 py-4">
                  <span class="px-2 py-1 bg-green-500/10 text-green-700 text-[10px] font-black rounded uppercase">SUCCESS</span>
                </td>
                <td class="px-8 py-4 text-green-600">12.2ms</td>
              </tr>
              <!-- Row 3 (Warning) -->
              <tr class="hover:bg-surface-container-high/50 transition-colors">
                <td class="px-8 py-4 text-on-surface-variant">2023-10-24 14:21:55</td>
                <td class="px-6 py-4">
                  <span class="flex items-center gap-2">
                    <span class="w-2 h-2 rounded-full bg-amber-500"></span>
                    Inference Server
                  </span>
                </td>
                <td class="px-6 py-4 text-on-surface font-bold">VRAM 임계치 도달 경고 (85% 상회)</td>
                <td class="px-6 py-4">
                  <span class="px-2 py-1 bg-amber-500/10 text-amber-700 text-[10px] font-black rounded uppercase">WARNING</span>
                </td>
                <td class="px-8 py-4 text-amber-600">+4.5ms (Throttling)</td>
              </tr>
              <!-- Row 4 (Success) -->
              <tr class="hover:bg-surface-container-high/50 transition-colors">
                <td class="px-8 py-4 text-on-surface-variant">2023-10-24 14:21:40</td>
                <td class="px-6 py-4">
                  <span class="flex items-center gap-2">
                    <span class="w-2 h-2 rounded-full bg-blue-500"></span>
                    Network
                  </span>
                </td>
                <td class="px-6 py-4 text-on-surface font-bold">MQTT 브로커 핸드세이크 성공</td>
                <td class="px-6 py-4">
                  <span class="px-2 py-1 bg-green-500/10 text-green-700 text-[10px] font-black rounded uppercase">SUCCESS</span>
                </td>
                <td class="px-8 py-4 text-green-600">0.8ms</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/50 border-t border-outline-variant/10 flex justify-between items-center">
          <span class="text-xs text-on-surface-variant/70 font-bold">Showing 4 of 1,280 events</span>
          <div class="flex gap-1">
            <button class="w-8 h-8 rounded flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high"><span class="material-symbols-outlined text-sm">chevron_left</span></button>
            <button class="w-8 h-8 rounded bg-primary text-on-primary flex items-center justify-center text-xs font-bold shadow-md">1</button>
            <button class="w-8 h-8 rounded flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high text-xs font-bold">2</button>
            <button class="w-8 h-8 rounded flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high text-xs font-bold">3</button>
            <button class="w-8 h-8 rounded flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high"><span class="material-symbols-outlined text-sm">chevron_right</span></button>
          </div>
        </div>
      </div>
    </div>
  `;
}
