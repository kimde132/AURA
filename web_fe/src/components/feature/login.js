import { t } from '../../core/i18n.js';
import { store } from '../../store/index.js';

export function loginView() {
  return `
    <div class="min-h-screen w-full flex items-center justify-center bg-surface-container-lowest animate-in fade-in duration-500 relative overflow-hidden">
      
      <!-- Decorative background elements -->
      <div class="absolute top-0 left-0 w-full h-full overflow-hidden pointer-events-none">
        <div class="absolute -top-[20%] -right-[10%] w-[50%] h-[50%] bg-primary/5 rounded-full blur-[100px]"></div>
        <div class="absolute -bottom-[20%] -left-[10%] w-[50%] h-[50%] bg-primary/10 rounded-full blur-[120px]"></div>
      </div>

      <div class="w-full max-w-md relative z-10">
        <div class="bg-surface-container-low/50 backdrop-blur-xl border border-outline-variant/20 rounded-3xl p-10 shadow-ambient">
          <div class="text-center mb-10">
            <div class="w-16 h-16 bg-primary/10 rounded-2xl flex items-center justify-center mx-auto mb-6">
              <span class="material-symbols-outlined text-primary text-3xl">local_shipping</span>
            </div>
            <h1 class="text-3xl font-bold font-headline text-on-surface tracking-tight mb-2">${t('login.title')}</h1>
            <p class="text-on-surface-variant">${t('login.subtitle')}</p>
          </div>

          <form id="login-form" class="space-y-6">
            <div class="space-y-2">
              <label for="email" class="block text-sm font-medium text-on-surface">${t('login.email')}</label>
              <div class="relative">
                <span class="absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant material-symbols-outlined text-[20px]">mail</span>
                <input 
                  type="email" 
                  id="email" 
                  required
                  placeholder="${t('login.emailPlaceholder')}"
                  class="w-full h-12 pl-11 pr-4 bg-surface-container-lowest border border-outline-variant/30 rounded-xl text-on-surface focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary transition-all placeholder:text-on-surface-variant/50"
                />
              </div>
            </div>

            <div class="space-y-2">
              <label for="password" class="block text-sm font-medium text-on-surface">${t('login.password')}</label>
              <div class="relative">
                <span class="absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant material-symbols-outlined text-[20px]">lock</span>
                <input 
                  type="password" 
                  id="password" 
                  required
                  placeholder="${t('login.passwordPlaceholder')}"
                  class="w-full h-12 pl-11 pr-4 bg-surface-container-lowest border border-outline-variant/30 rounded-xl text-on-surface focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary transition-all placeholder:text-on-surface-variant/50"
                />
              </div>
            </div>

            <div id="login-error" class="hidden p-3 bg-error/10 border border-error/20 rounded-lg text-sm text-error flex items-center gap-2">
              <span class="material-symbols-outlined text-[18px]">error</span>
              <span>${t('login.error')}</span>
            </div>

            <button 
              type="submit" 
              class="w-full h-12 bg-primary text-on-primary rounded-xl font-bold font-headline hover:opacity-90 transition-opacity flex items-center justify-center gap-2"
            >
              <span>${t('login.submit')}</span>
              <span class="material-symbols-outlined text-[20px]">arrow_forward</span>
            </button>
          </form>
          
        </div>
      </div>
    </div>
  `;
}
