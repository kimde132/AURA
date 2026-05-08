/**
 * English Dictionary (MVP 기본 언어)
 * ─────────────────────────────────────────────────────────────
 * MVP는 영어만 채움. 한국어는 ko.js에 빈 객체로 두고 Post-MVP에 채움.
 * 키 네임스페이스: domain.subkey 형태 (예: inventory.col.standardQty)
 *
 * 추가 시 ko.js에도 같은 키를 추가해야 함 (현재는 빈 객체라 영어가 fallback).
 */

export default {
  // ─── Common ──────────────────────────────────────────────
  'app.title': 'AURA Inventory',
  'common.loading': 'Loading...',
  'common.empty': 'No data',
  'common.error': 'Something went wrong',
  'common.confirm': 'Confirm',
  'common.cancel': 'Cancel',
  'common.save': 'Save',
  'common.delete': 'Delete',
  'common.edit': 'Edit',
  'common.search': 'Search',
  'common.filter': 'Filter',
  'common.refresh': 'Refresh',
  'common.viewAll': 'View All',
  'common.back': 'Back',
  'common.close': 'Close',
  'common.submit': 'Submit',

  // ─── Header / Top Bar ────────────────────────────────────
  'header.updated': 'Updated',
  'header.lang': 'Language',
  'header.theme': 'Theme',

  // ─── Roles ───────────────────────────────────────────────
  'role.field_manager': 'Field Manager',
  'role.ops_manager':   'Ops Manager',
  'role.super_admin':   'Super Admin',
  'role.ai_monitor':    'AI Monitor',

  // ─── Role 서브타이틀 (Sidebar 브랜드 영역) ──────────────
  'role.subtitle.field_manager': 'Field Inventory Manager',
  'role.subtitle.ops_manager':   'Operations Manager',
  'role.subtitle.super_admin':   'Super Administrator',
  'role.subtitle.ai_monitor':    'AI / System Monitor',

  // ─── Nav / Sidebar ───────────────────────────────────────
  'nav.dashboard': 'Dashboard',
  'nav.inventory': 'Inventory',
  'nav.skuList': 'SKU List',
  'nav.zoneDetail': 'Zone Detail',
  'nav.validity': 'Validity Tracking',
  'nav.alerts': 'Alerts',
  'nav.alertList': 'Alert List',
  'nav.alertSettings': 'Alert Settings',
  'nav.operationalStats': 'Operational Stats',
  'nav.users': 'User Management',
  'nav.companies': 'Company Management',
  'nav.aiConsole': 'AI Monitoring Console',
  'nav.account': 'Account Profile',

  // ─── Auth (00) ───────────────────────────────────────────
  'auth.login.title': 'AURA Inventory',
  'auth.login.subtitle': 'Login to system',
  'auth.login.email': 'Email',
  'auth.login.emailPlaceholder': 'admin@system.com',
  'auth.login.password': 'Password',
  'auth.login.passwordPlaceholder': 'Enter your password',
  'auth.login.submit': 'Sign In',
  'auth.login.error': 'Email or password is incorrect.',
  'auth.login.requestReset': 'Request password reset',
  'auth.reset.title': 'Request password reset',
  'auth.reset.description': 'Enter your email address. An administrator will review the request and provide a temporary password.',
  'auth.reset.submit': 'Submit request',
  'auth.reset.successTitle': 'Password reset request submitted.',
  'auth.reset.successDescription': 'Please contact your administrator for the temporary password.',
  'auth.reset.backToLogin': 'Back to login',

  // ─── Inventory status badges (metric_definitions §5) ────
  'inventory.status.out_of_stock': 'Out of Stock',
  'inventory.status.critical': 'Critical',
  'inventory.status.warning': 'Warning',
  'inventory.status.watch': 'Watch',
  'inventory.status.normal': 'Normal',
  'inventory.status.overstock': 'Overstock',

  // ─── Inventory column headers ────────────────────────────
  'inventory.col.sku': 'SKU',
  'inventory.col.displayName': 'Item',
  'inventory.col.location': 'Location',
  'inventory.col.currentQty': 'Current',
  'inventory.col.standardQty': 'Standard Qty',
  'inventory.col.safetyStock': 'Safety Stock',
  'inventory.col.status': 'Status',
  'inventory.empty': 'No SKUs match the current filter.',
  'inventory.listTitle': 'SKU List',
  'inventory.refillRequest': 'Request Refill',

  // ─── Validity status badges (metric_definitions §10) ────
  'validity.status.expired': 'Expired',
  'validity.status.critical': 'Critical',
  'validity.status.warning': 'Warning',
  'validity.status.normal': 'Normal',

  // ─── Alert status / priority (metric_definitions §7) ────
  'alert.status.pending': 'Pending',
  'alert.status.in_process': 'In Process',
  'alert.status.completed': 'Completed',
  'alert.status.cancelled': 'Cancelled',
  'alert.priority.low': 'Low',
  'alert.priority.medium': 'Medium',
  'alert.priority.high': 'High',
  'alert.priority.critical': 'Critical',

  // ─── 403 / 404 ───────────────────────────────────────────
  'error.forbidden.title': 'Access denied',
  'error.forbidden.description': 'You do not have permission to view this page.',
  'error.notFound.title': 'Page not found',
  'error.notFound.description': 'The page you requested does not exist.',
};
