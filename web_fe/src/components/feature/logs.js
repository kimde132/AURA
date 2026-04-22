import { t } from '../../core/i18n.js';

export function logsView() {
  const logs = [
    { type: 'AI_INFERENCE', msg: 'A Zone Sec-2 OCR failed (Confidence < 50%)', time: '10:42:15', level: 'warn' },
    { type: 'HARDWARE', msg: 'Plotter Camera M1 Move complete', time: '10:41:00', level: 'info' },
    { type: 'SYSTEM', msg: 'Redis cache synced', time: '10:40:05', level: 'info' },
    { type: 'INVENTORY', msg: 'SKU-1002 stock manual adjustment (Admin)', time: '10:35:12', level: 'info' },
    { type: 'HARDWARE', msg: 'MQTT broker connection delayed (520ms)', time: '10:12:00', level: 'error' },
  ];

  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <h2 class="text-2xl font-bold font-headline text-on-surface">${t('logs.title')}</h2>
      
      <div class="bg-surface-container-lowest rounded-2xl shadow-ambient p-6">
        <div class="flex gap-4 mb-6">
           <input type="text" placeholder="${t('logs.search')}" class="bg-surface-container-low border-none outline-none ring-1 ring-outline-variant/15 px-4 py-2 rounded-lg text-sm w-full md:w-96 focus:ring-primary/50 transition-shadow">
           <select class="bg-surface-container-low border-none outline-none ring-1 ring-outline-variant/15 px-4 py-2 rounded-lg text-sm text-on-surface font-medium cursor-pointer">
              <option>${t('logs.filter.all')}</option>
              <option>${t('logs.filter.stock')}</option>
              <option>${t('logs.filter.ai')}</option>
              <option>${t('logs.filter.hw')}</option>
           </select>
        </div>

        <div class="space-y-2 font-mono text-sm">
          ${logs.map(log => `
            <div class="flex flex-col md:flex-row md:items-center gap-2 md:gap-4 p-3 rounded-lg hover:bg-surface-container-low transition-colors border border-transparent hover:border-outline-variant/15">
               <span class="w-20 text-on-surface-variant text-xs">${log.time}</span>
               <span class="w-28 px-2 py-1 rounded text-[10px] font-bold uppercase text-center
                  ${log.level === 'warn' ? 'bg-[#FFF3CD] text-[#856404]' : 
                    log.level === 'error' ? 'bg-[#F8D7DA] text-[#721C24]' : 
                    'bg-[#D1ECF1] text-[#0C5460]'}">
                 ${log.type}
               </span>
               <span class="flex-1 ${log.level === 'error' ? 'text-error' : 'text-on-surface'}">${log.msg}</span>
            </div>
          `).join('')}
        </div>
      </div>
    </div>
  `;
}
