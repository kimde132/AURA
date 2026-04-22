const dictionaries = {
  ko: {
    // Layout
    'app.title': 'AI Vision Control',
    'nav.dashboard': '메인 대시보드',
    'nav.inventory': '통합 재고 관리',
    'nav.expiryTracking': '유통기한 추적',
    'nav.plotterQueue': '플로터 작업 관제',
    'nav.stats': '통계 및 모니터링',
    'nav.statsComprehensive': '종합 운영 통계',
    'nav.statsKpi': 'KPI 및 효율 분석',
    'nav.statsAi': 'AI 및 시스템 성능',
    'nav.logs': '시스템 로그',
    'user.role': 'Admin User',
    'user.email': 'admin@system.com',
    'topbar.plotterBtn': '플로터 이동 시뮬레이션',
    'topbar.location': '물류센터 A동',
    'lang.ko': '한국어',
    'lang.en': 'English',

    // Login
    'login.title': 'AI 비전 재고 관리',
    'login.subtitle': '관리자 시스템에 로그인하세요',
    'login.email': '이메일 주소',
    'login.emailPlaceholder': 'admin@system.com',
    'login.password': '비밀번호',
    'login.passwordPlaceholder': '비밀번호를 입력하세요',
    'login.submit': '로그인',
    'login.error': '잘못된 자격 증명입니다.',

    // Dashboard
    'dashboard.kpi.accuracy': '전체 재고 정확도',
    'dashboard.kpi.fefo': 'FEFO 준수율',
    'dashboard.kpi.expiry': '유통기한 임박',
    'dashboard.kpi.events': '금일 접근 이벤트',
    'dashboard.kpi.trend.caution': '주의',
    'dashboard.kpi.unit.count': '건',
    'dashboard.kpi.unit.times': '회',
    'dashboard.area.title': '구역별 이벤트 현황',
    'dashboard.area.viewAll': '전체 보기',
    'dashboard.area.active': '활발',
    'dashboard.area.normal': '보통',
    'dashboard.alerts.title': '최근 알림',
    'dashboard.alerts.stockWarning': '재고 부족 경고',
    'dashboard.alerts.stockDesc': 'A-1 선반 아스피린 재고 5개 미만',
    'dashboard.alerts.time10m': '10분 전',
    'dashboard.alerts.plotterDone': '플로터 작업 완료',
    'dashboard.alerts.plotterDesc': 'C구역 유통기한 전수 조사 완료',
    'dashboard.alerts.time1h': '1시간 전',

    // Inventory
    'inventory.title': '통합 재고 현황',
    'inventory.search': 'SKU 또는 품목명 검색',
    'inventory.filter': '필터',
    'inventory.listTitle': '전체 재고 목록',
    'inventory.plotterWait': '플로터 스캔 대기 중...',
    'inventory.col.sku': 'SKU',
    'inventory.col.name': '품목명',
    'inventory.col.zone': '구역',
    'inventory.col.qty': '현재 재고',
    'inventory.col.safeQty': '안전 재고',
    'inventory.col.status': '상태',
    'inventory.status.short': '부족',
    'inventory.status.normal': '정상',

    // Area Detail
    'area.title': '구역 상세 분석',
    'area.desc': '현재 활발한 피킹 및 보충 작업이 감지되고 있습니다.',
    'area.lastEvent': '최근 이벤트 감지',
    'area.time2m': '2분 전',
    'area.section.title': '선반 (Section) 상태',
    'area.section.short': '재고부족',
    'area.section.normal': '정상',
    'area.logs.title': '최근 접근 로그',
    'area.logs.enter': '객체 탐지 (진입)',
    'area.logs.enterDesc': 'Sec-2 앞 체류 (12초)',
    'area.logs.stockChange': '재고 변동 감지',

    // Expiry Tracking
    'expiry.title': '유통기한 추적 및 FEFO',
    'expiry.viewAll': '전체 상세 보기',
    'expiry.fefoRate': 'FEFO 준수율 (최근 7일)',
    'expiry.expiringTitle': '만료 임박(30일 이내) 목록 Top 3',
    'expiry.discard': '즉시 폐기 필요',

    // Expiry List
    'expList.btn.all': '전체',
    'expList.btn.expiring': '만료 임박',
    'expList.btn.pending': '검토 대기',
    'expList.col.skuName': 'SKU / 품목명',
    'expList.col.expiry': '인식 유통기한',
    'expList.col.confidence': 'OCR 신뢰도',
    'expList.col.status': '상태',
    'expList.col.manage': '관리',
    'expList.status.expiring': '만료 임박',
    'expList.status.pending': '검토 대기 (Low Confidence)',
    'expList.status.normal': '정상',
    'expList.manage.edit': '수정',

    // Logs
    'logs.title': '시스템 로그',
    'logs.search': '로그 내용 검색',
    'logs.filter.all': '전체 카테고리',
    'logs.filter.stock': '재고 변동',
    'logs.filter.ai': 'AI 성능',
    'logs.filter.hw': '하드웨어 상태',
  },
  en: {
    // Layout
    'app.title': 'AI Vision Control',
    'nav.dashboard': 'Dashboard',
    'nav.inventory': 'Inventory',
    'nav.expiryTracking': 'Expiry Tracking',
    'nav.plotterQueue': 'Plotter Queue',
    'nav.stats': 'Stats & Monitoring',
    'nav.statsComprehensive': 'Comprehensive Stats',
    'nav.statsKpi': 'KPI & Efficiency',
    'nav.statsAi': 'AI & Performance',
    'nav.logs': 'System Logs',
    'user.role': 'Admin User',
    'user.email': 'admin@system.com',
    'topbar.plotterBtn': 'Simulate Plotter',
    'topbar.location': 'Warehouse A',
    'lang.ko': '한국어',
    'lang.en': 'English',

    // Login
    'login.title': 'AI Vision Inventory',
    'login.subtitle': 'Login to the admin system',
    'login.email': 'Email Address',
    'login.emailPlaceholder': 'admin@system.com',
    'login.password': 'Password',
    'login.passwordPlaceholder': 'Enter your password',
    'login.submit': 'Sign In',
    'login.error': 'Invalid credentials.',

    // Dashboard
    'dashboard.kpi.accuracy': 'Total Inventory Accuracy',
    'dashboard.kpi.fefo': 'FEFO Compliance Rate',
    'dashboard.kpi.expiry': 'Expiring Soon',
    'dashboard.kpi.events': 'Today Access Events',
    'dashboard.kpi.trend.caution': 'Caution',
    'dashboard.kpi.unit.count': ' items',
    'dashboard.kpi.unit.times': ' times',
    'dashboard.area.title': 'Events by Area',
    'dashboard.area.viewAll': 'View All',
    'dashboard.area.active': 'Active',
    'dashboard.area.normal': 'Normal',
    'dashboard.alerts.title': 'Recent Alerts',
    'dashboard.alerts.stockWarning': 'Low Stock Warning',
    'dashboard.alerts.stockDesc': 'A-1 Shelf Aspirin less than 5',
    'dashboard.alerts.time10m': '10 mins ago',
    'dashboard.alerts.plotterDone': 'Plotter Task Done',
    'dashboard.alerts.plotterDesc': 'Area C expiry scan completed',
    'dashboard.alerts.time1h': '1 hour ago',

    // Inventory
    'inventory.title': 'Integrated Inventory',
    'inventory.search': 'Search SKU or Name',
    'inventory.filter': 'Filter',
    'inventory.listTitle': 'All Inventory List',
    'inventory.plotterWait': 'Waiting for Plotter Scan...',
    'inventory.col.sku': 'SKU',
    'inventory.col.name': 'Product Name',
    'inventory.col.zone': 'Zone',
    'inventory.col.qty': 'Current Qty',
    'inventory.col.safeQty': 'Safe Qty',
    'inventory.col.status': 'Status',
    'inventory.status.short': 'Shortage',
    'inventory.status.normal': 'Normal',

    // Area Detail
    'area.title': 'Area Detail Analysis',
    'area.desc': 'Active picking and restock operations detected.',
    'area.lastEvent': 'Last Event Detected',
    'area.time2m': '2 mins ago',
    'area.section.title': 'Section Status',
    'area.section.short': 'Shortage',
    'area.section.normal': 'Normal',
    'area.logs.title': 'Recent Access Logs',
    'area.logs.enter': 'Object Detected (Entry)',
    'area.logs.enterDesc': 'Dwelling at Sec-2 (12s)',
    'area.logs.stockChange': 'Stock Change Detected',

    // Expiry Tracking
    'expiry.title': 'Expiry Tracking & FEFO',
    'expiry.viewAll': 'View Full Details',
    'expiry.fefoRate': 'FEFO Rate (Last 7 days)',
    'expiry.expiringTitle': 'Top 3 Expiring (Within 30 days)',
    'expiry.discard': 'Immediate discard required',

    // Expiry List
    'expList.btn.all': 'All',
    'expList.btn.expiring': 'Expiring Soon',
    'expList.btn.pending': 'Pending Review',
    'expList.col.skuName': 'SKU / Name',
    'expList.col.expiry': 'Recognized Expiry',
    'expList.col.confidence': 'OCR Confidence',
    'expList.col.status': 'Status',
    'expList.col.manage': 'Manage',
    'expList.status.expiring': 'Expiring Soon',
    'expList.status.pending': 'Pending Review (Low Conf.)',
    'expList.status.normal': 'Normal',
    'expList.manage.edit': 'Edit',

    // Logs
    'logs.title': 'System Logs',
    'logs.search': 'Search logs',
    'logs.filter.all': 'All Categories',
    'logs.filter.stock': 'Stock Changes',
    'logs.filter.ai': 'AI Performance',
    'logs.filter.hw': 'Hardware Status',
  }
};

class I18n {
  constructor() {
    this.locale = localStorage.getItem('app_lang') || 'ko';
    this.listeners = [];
  }

  setLocale(lang) {
    if (dictionaries[lang]) {
      this.locale = lang;
      localStorage.setItem('app_lang', lang);
      this.notify();
    }
  }

  t(key) {
    const dict = dictionaries[this.locale];
    if (!dict) return key;
    return dict[key] || key;
  }

  subscribe(listener) {
    this.listeners.push(listener);
    return () => {
      this.listeners = this.listeners.filter(l => l !== listener);
    };
  }

  notify() {
    this.listeners.forEach(listener => listener(this.locale));
  }
}

export const i18n = new I18n();
export const t = (key) => i18n.t(key);
