import { store } from '../../store/index.js';
import { t } from '../../core/i18n.js';

export function plotterQueueView() {
  const currentTask = {
    id: 'PLT-20261022-01',
    zone: 'A Zone / Sec-1',
    type: '재고 실사 (Inventory Check)',
    status: '진행중 (In Progress)',
    progress: 68,
    startTime: '11:20:00',
    estEndTime: '11:45:00',
  };

  const queue = [
    { id: 'PLT-20261022-02', zone: 'C Zone / Sec-3', type: '유통기한 스캔', status: '대기중', reqTime: '11:25' },
    { id: 'PLT-20261022-03', zone: 'B Zone / Sec-2', type: '재고 실사', status: '대기중', reqTime: '11:30' },
    { id: 'PLT-20261022-04', zone: 'A Zone / Sec-4', type: '특이상황 점검', status: '대기중', reqTime: '11:35' },
  ];

  const renderQueueRows = () => queue.map(q => `
    <tr class="border-b border-outline-variant/10 hover:bg-surface-container-high transition-colors">
      <td class="py-4 px-4 font-medium text-on-surface">${q.id}</td>
      <td class="py-4 px-4 text-on-surface-variant">${q.zone}</td>
      <td class="py-4 px-4 text-on-surface-variant">${q.type}</td>
      <td class="py-4 px-4">
        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-surface-container-highest text-on-surface-variant border border-outline-variant/20">
          ${q.status}
        </span>
      </td>
      <td class="py-4 px-4 text-on-surface-variant text-right">${q.reqTime}</td>
    </tr>
  `).join('');

  return `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      <!-- Current Task -->
      <div class="bg-surface-container-lowest rounded-2xl p-6 shadow-ambient relative overflow-hidden">
        <div class="absolute left-0 top-0 bottom-0 w-1 bg-primary"></div>
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div class="flex-1">
            <div class="flex items-center gap-3 mb-2">
              <span class="inline-flex items-center px-2.5 py-1 rounded-md text-xs font-bold bg-primary/10 text-primary uppercase tracking-wider">
                ${t('plotter.currentTask')}
              </span>
              <span class="text-sm font-medium text-on-surface-variant">${currentTask.id}</span>
            </div>
            <h2 class="text-2xl font-bold font-headline text-on-surface">${currentTask.type}</h2>
            <p class="text-on-surface-variant mt-1 flex items-center gap-2">
              <span class="material-symbols-outlined text-sm">location_on</span> ${currentTask.zone}
            </p>
          </div>
          
          <div class="w-full md:w-1/2 bg-surface-container-low p-5 rounded-xl">
            <div class="flex justify-between text-sm mb-2">
              <span class="font-medium text-on-surface">${t('plotter.progress')}</span>
              <span class="font-bold text-primary">${currentTask.progress}%</span>
            </div>
            <div class="w-full bg-surface-container-highest rounded-full h-2.5 mb-4 overflow-hidden">
              <div class="bg-primary h-2.5 rounded-full transition-all duration-1000" style="width: ${currentTask.progress}%"></div>
            </div>
            <div class="flex justify-between text-xs text-on-surface-variant">
              <span>${t('plotter.start')}: ${currentTask.startTime}</span>
              <span>${t('plotter.end')}: ${currentTask.estEndTime}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Queue List -->
      <div class="bg-surface-container-lowest rounded-2xl shadow-ambient overflow-hidden">
        <div class="p-6 border-b border-outline-variant/10 flex justify-between items-center">
          <h3 class="text-lg font-bold font-headline text-on-surface">${t('plotter.queueList')}</h3>
          <button class="text-sm bg-primary text-on-primary px-4 py-2 rounded-lg font-medium hover:bg-primary/90 transition-colors">
            ${t('plotter.newTask')}
          </button>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="text-xs text-on-surface-variant uppercase bg-surface-container-low/50">
              <tr>
                <th scope="col" class="py-3 px-4 font-semibold">${t('plotter.taskId')}</th>
                <th scope="col" class="py-3 px-4 font-semibold">${t('plotter.zone')}</th>
                <th scope="col" class="py-3 px-4 font-semibold">${t('plotter.type')}</th>
                <th scope="col" class="py-3 px-4 font-semibold">${t('plotter.status')}</th>
                <th scope="col" class="py-3 px-4 font-semibold text-right">${t('plotter.reqTime')}</th>
              </tr>
            </thead>
            <tbody>
              ${renderQueueRows()}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}
