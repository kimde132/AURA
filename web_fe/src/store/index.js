/**
 * Simple Global State Management using Pub/Sub
 */
class Store {
  constructor() {
    this.state = {
      isPlotterScanning: false, // 플로터 대기 상태 (Stale Data 방어)
      scanningZone: null,
      theme: localStorage.getItem('app_theme') || 'default',
      isAuthenticated: localStorage.getItem('auth_token') === 'mock-token',
      user: localStorage.getItem('auth_token') ? { role: 'Admin', email: 'admin@system.com' } : null,
      notifications: [
        { id: 1, type: 'inventory', message: 'Stock Low: Tylenol 500mg', time: '5m ago', read: false },
        { id: 2, type: 'ai', message: 'Unauthorized access detected in Zone C', time: '12m ago', read: false }
      ],
    };
    this.listeners = [];
  }

  getState() {
    return this.state;
  }

  setState(newState) {
    this.state = { ...this.state, ...newState };
    this.notify();
  }

  subscribe(listener) {
    this.listeners.push(listener);
    return () => {
      this.listeners = this.listeners.filter(l => l !== listener);
    };
  }

  notify() {
    this.listeners.forEach(listener => listener(this.state));
  }
}

export const store = new Store();
