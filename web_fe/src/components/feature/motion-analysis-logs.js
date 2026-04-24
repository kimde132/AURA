import { t } from '../../core/i18n.js';

export function motionAnalysisLogsView() {
  const mockLogs = [
    { id: 'M-101', type: 'NORMAL', zone: 'A Zone', worker: 'Worker_01', activity: 'Picking', time: '14:25:32', confidence: '98%' },
    { id: 'M-102', type: 'WARN', zone: 'B Zone', worker: 'Worker_03', activity: 'Staying too long', time: '14:22:10', confidence: '82%' },
    { id: 'M-103', type: 'NORMAL', zone: 'A Zone', worker: 'Worker_01', activity: 'Moving', time: '14:20:05', confidence: '95%' },
    { id: 'M-104', type: 'CRITICAL', zone: 'C Zone', worker: 'Unknown', activity: 'Unauthorized Access', time: '14:15:44', confidence: '70%' },
  ];

  return `
    <div class="space-y-6 md:space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Header Section -->
      <div class="flex flex-col md:flex-row justify-between items-start md:items-end gap-6">
        <div>
          <h2 class="text-2xl md:text-3xl font-black font-headline text-on-surface tracking-tight uppercase">${t('nav.motionAnalysis')} Logs</h2>
          <p class="text-on-surface-variant/40 mt-1 font-black text-[10px] uppercase tracking-[0.2em]">Worker activity and pose detection audit logs</p>
        </div>
        <div class="flex gap-2 p-1.5 bg-surface-container-low rounded-2xl border border-outline-variant/5 w-full md:w-auto">
          <button class="flex-1 md:flex-none px-6 py-2 bg-surface-container-lowest shadow-lg shadow-on-surface/5 rounded-xl text-[10px] font-black text-primary uppercase tracking-widest border border-primary/5 transition-all">Today</button>
          <button class="flex-1 md:flex-none px-6 py-2 text-[10px] font-black text-on-surface-variant/60 hover:text-primary transition-all uppercase tracking-widest">Weekly</button>
        </div>
      </div>

      <!-- Logs Table -->
      <div class="bg-surface-container-lowest rounded-3xl shadow-ambient border border-outline-variant/5 overflow-hidden">
        <div class="overflow-x-auto no-scrollbar">
          <table class="w-full text-left border-spacing-0">
            <thead>
              <tr class="bg-surface-container-low/30 text-[10px] text-on-surface-variant/40 uppercase tracking-[0.2em] font-black border-b border-outline-variant/5">
                <th class="px-6 md:px-8 py-5">Log ID</th>
                <th class="px-6 md:px-8 py-5">Zone / Worker</th>
                <th class="px-6 md:px-8 py-5">Activity</th>
                <th class="px-6 md:px-8 py-5 text-center">Confidence</th>
                <th class="px-6 md:px-8 py-5 text-right">Timestamp</th>
                <th class="px-6 md:px-8 py-5"></th>
              </tr>
            </thead>
            <tbody class="text-sm divide-y divide-outline-variant/5 font-medium">
              ${mockLogs.map(log => `
                <tr class="group hover:bg-surface-container-low/50 transition-all">
                  <td class="px-6 md:px-8 py-5">
                    <span class="text-[10px] font-black text-on-surface-variant/40 font-mono">${log.id}</span>
                  </td>
                  <td class="px-6 md:px-8 py-5">
                    <div class="font-black text-on-surface uppercase tracking-tight">${log.zone}</div>
                    <div class="text-[10px] font-bold text-on-surface-variant/40 mt-1">${log.worker}</div>
                  </td>
                  <td class="px-6 md:px-8 py-5">
                    <div class="flex items-center gap-2">
                      <span class="w-1.5 h-1.5 rounded-full ${log.type === 'CRITICAL' ? 'bg-error' : log.type === 'WARN' ? 'bg-tertiary' : 'bg-green-500'}"></span>
                      <span class="font-bold text-on-surface-variant">${log.activity}</span>
                    </div>
                  </td>
                  <td class="px-6 md:px-8 py-5 text-center">
                    <span class="text-[10px] font-black font-mono text-on-surface-variant/60 bg-surface-container-high px-2 py-1 rounded-md border border-outline-variant/5">${log.confidence}</span>
                  </td>
                  <td class="px-6 md:px-8 py-5 text-right font-mono text-xs font-bold text-on-surface-variant/40">
                    ${log.time}
                  </td>
                  <td class="px-6 md:px-8 py-5 text-right">
                    <button class="w-8 h-8 rounded-xl hover:bg-primary/10 hover:text-primary text-on-surface-variant/20 transition-all flex items-center justify-center">
                      <span class="material-symbols-outlined text-lg">visibility</span>
                    </button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
        <div class="px-8 py-4 bg-surface-container-low/30 border-t border-outline-variant/5 text-[10px] font-black text-on-surface-variant/30 uppercase tracking-widest">
           Viewing recent motion analysis events
        </div>
      </div>
    </div>
  `;
}
