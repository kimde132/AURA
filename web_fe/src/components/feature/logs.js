import { t } from '../../core/i18n.js';

export function logsView() {
  const logs = [
    { type: 'AI', msg: 'A Zone Sec-2 OCR failed (Confidence < 50%)', time: '14:42:15', level: 'error', category: 'ai' },
    { type: 'HW', msg: 'Plotter Camera M1 Move complete', time: '14:41:00', level: 'info', category: 'hw' },
    { type: 'SYS', msg: 'Redis cache synced successfully', time: '14:40:05', level: 'info', category: 'sys' },
    { type: 'STK', msg: 'SKU-1002 stock manual adjustment (Admin)', time: '14:35:12', level: 'info', category: 'stock' },
    { type: 'HW', msg: 'MQTT broker connection delayed (520ms)', time: '14:12:00', level: 'warn', category: 'hw' },
    { type: 'AI', msg: 'Anomaly detection model updated to v2.4', time: '13:55:20', level: 'info', category: 'ai' },
    { type: 'STK', msg: 'Critical low stock alert: SKU-2051', time: '13:42:11', level: 'error', category: 'stock' },
  ];

  const getIcon = (cat) => {
    switch(cat) {
      case 'ai': return 'psychology';
      case 'hw': return 'settings_input_component';
      case 'sys': return 'dns';
      case 'stock': return 'inventory_2';
      default: return 'info';
    }
  };

  return `
    <div class="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Page Header -->
      <div class="flex flex-col md:flex-row justify-between items-end gap-6">
        <div>
          <h2 class="text-3xl font-black font-headline text-on-surface tracking-tight">${t('logs.title')}</h2>
          <div class="flex items-center gap-4 mt-2">
            <span class="flex items-center gap-1.5 text-[10px] font-black text-error uppercase tracking-widest">
              <span class="w-1.5 h-1.5 rounded-full bg-error animate-pulse"></span>
              2 Errors Today
            </span>
            <span class="flex items-center gap-1.5 text-[10px] font-black text-amber-500 uppercase tracking-widest">
              <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
              1 Warning
            </span>
          </div>
        </div>
        <div class="flex gap-3">
          <button class="bg-surface-container-lowest text-primary border border-primary/20 px-5 py-2.5 rounded-xl text-sm font-black hover:bg-primary/5 transition-all flex items-center gap-2 uppercase tracking-widest">
            <span class="material-symbols-outlined text-base">download</span>
            ${t('ai.exportCsv')}
          </button>
        </div>
      </div>

      <!-- Advanced Filter Bar -->
      <div class="bg-surface-container-lowest p-6 rounded-3xl shadow-ambient border border-outline-variant/10 flex flex-wrap items-center gap-4">
        <div class="relative flex-1 min-w-[300px] group">
          <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant/40 group-focus-within:text-primary transition-colors">search</span>
          <input type="text" placeholder="${t('logs.search')}" class="w-full bg-surface-container-low border border-transparent outline-none px-12 py-3 rounded-2xl text-sm focus:bg-surface-container-lowest focus:border-primary/30 focus:ring-4 focus:ring-primary/5 transition-all font-medium">
        </div>
        
        <div class="flex gap-3">
          <select class="bg-surface-container-low border border-transparent outline-none px-5 py-3 rounded-2xl text-xs font-black text-on-surface-variant uppercase tracking-widest cursor-pointer hover:bg-surface-container-high transition-colors focus:border-primary/30">
            <option>${t('logs.filter.all')}</option>
            <option>${t('logs.filter.stock')}</option>
            <option>${t('logs.filter.ai')}</option>
            <option>${t('logs.filter.hw')}</option>
          </select>
          
          <select class="bg-surface-container-low border border-transparent outline-none px-5 py-3 rounded-2xl text-xs font-black text-on-surface-variant uppercase tracking-widest cursor-pointer hover:bg-surface-container-high transition-colors focus:border-primary/30">
            <option>All Severity</option>
            <option class="text-error">Error</option>
            <option class="text-amber-500">Warning</option>
            <option class="text-primary">Info</option>
          </select>
        </div>
      </div>

      <!-- Unified Log List -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/10 overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-left border-spacing-0">
            <thead>
              <tr class="bg-surface-container-low/30 text-[10px] text-on-surface-variant/60 uppercase tracking-[0.2em] font-black border-b border-outline-variant/10">
                <th class="px-8 py-5 w-32">${t('ai.logTimestamp')}</th>
                <th class="px-8 py-5 w-32">${t('ai.logCategory')}</th>
                <th class="px-8 py-5">${t('ai.logEvent')}</th>
                <th class="px-8 py-5 text-right w-32">${t('ai.logStatus')}</th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/5 font-medium">
              ${logs.map(log => {
                const isError = log.level === 'error';
                const isWarn = log.level === 'warn';
                
                return `
                  <tr class="group hover:bg-surface-container-low/50 transition-all ${isError ? 'bg-error/5' : ''}">
                    <td class="px-8 py-5 font-mono text-[11px] text-on-surface-variant/60">${log.time}</td>
                    <td class="px-8 py-5">
                      <div class="flex items-center gap-2.5">
                        <span class="material-symbols-outlined text-lg ${isError ? 'text-error' : isWarn ? 'text-amber-500' : 'text-primary'} opacity-70">
                          ${getIcon(log.category)}
                        </span>
                        <span class="text-[10px] font-black text-on-surface uppercase tracking-widest">${log.type}</span>
                      </div>
                    </td>
                    <td class="px-8 py-5">
                      <div class="text-on-surface font-bold leading-relaxed">${log.msg}</div>
                      <div class="text-[10px] font-medium text-on-surface-variant/40 mt-1 uppercase tracking-tighter">Event ID: LOG-${Math.floor(Math.random()*10000)}</div>
                    </td>
                    <td class="px-8 py-5 text-right">
                      ${isError 
                        ? `<span class="text-[9px] bg-error text-on-error px-2.5 py-1 rounded font-black uppercase tracking-widest shadow-sm shadow-error/20">Error</span>` 
                        : isWarn
                        ? `<span class="text-[9px] bg-amber-500 text-white px-2.5 py-1 rounded font-black uppercase tracking-widest">Warn</span>`
                        : `<span class="text-[9px] bg-primary/10 text-primary px-2.5 py-1 rounded font-black uppercase tracking-widest">Info</span>`}
                    </td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/30 border-t border-outline-variant/10 text-[10px] font-black text-on-surface-variant/40 uppercase tracking-widest">
           Viewing last 100 system events
        </div>
      </div>

    </div>
  `;
}
