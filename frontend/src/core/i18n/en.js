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

  // ─── 06 Alert Settings ──────────────────────────────────
  'alertSettings.title': 'Alert Settings',
  'alertSettings.subtitle': 'Manage SKU standard quantities and configure alert rules.',
  'alertSettings.loading': 'Loading settings…',
  'alertSettings.errorTitle': 'Failed to load alert settings.',
  'alertSettings.errorUnknown': 'Unknown error',

  'alertSettings.thresholds.title': 'Stock Thresholds',
  'alertSettings.thresholds.col.sku': 'SKU',
  'alertSettings.thresholds.col.productName': 'Product Name',
  'alertSettings.thresholds.col.currentQty': 'Current Qty',
  'alertSettings.thresholds.col.standardQty': 'Standard Qty',
  'alertSettings.thresholds.col.triggerRule': 'Trigger Rule',
  'alertSettings.thresholds.belowStandard': 'Below standard',
  'alertSettings.thresholds.triggerHint': 'SKU-level alert_when — Post-MVP (configurable after backend agreement)',
  'alertSettings.thresholds.empty': 'No SKU thresholds configured.',

  'alertSettings.rules.title': 'Alert Rules Configuration',
  'alertSettings.rules.actionLabel': 'Action:',
  'alertSettings.rules.actionHint': 'Post-MVP — configurable after backend agreement',
  'alertSettings.rules.empty': 'No alert rules configured.',
  'alertSettings.rules.threshold': 'Threshold',

  'alertSettings.rules.stock_shortage.title': 'Stock Shortage',
  'alertSettings.rules.stock_shortage.desc': 'Triggers high-priority notification when any monitored SKU falls below its defined standard quantity.',
  'alertSettings.rules.stock_shortage.unit': '% of Standard',

  'alertSettings.rules.validity_risk.title': 'Validity Risk',
  'alertSettings.rules.validity_risk.desc': 'Alerts when items approach their expiration or recalibration date.',
  'alertSettings.rules.validity_risk.unit': 'days before expiry',

  'alertSettings.rules.device_issue.title': 'Device Issue',
  'alertSettings.rules.device_issue.desc': 'Detects offline scanning nodes or AI camera feed interruptions.',
  'alertSettings.rules.device_issue.unit': 'minutes offline',

  'alertSettings.rules.abnormal_access.title': 'Abnormal Access',
  'alertSettings.rules.abnormal_access.desc': 'Detects unauthorized access attempts or access patterns outside expected operating hours.',
  'alertSettings.rules.abnormal_access.unit': 'events',

  'alertSettings.action.push_notification': 'Push Notification',
  'alertSettings.action.dashboard_banner': 'Dashboard Banner',
  'alertSettings.action.daily_report_email': 'Daily Report Email',
  'alertSettings.action.sms_alert_ops_lead': 'SMS Alert (Ops Lead)',
  'alertSettings.action.log_only': 'Log Only',
  'alertSettings.action.notify_security': 'Notify Security',

  'alertSettings.footer.thresholdOne': '{n} threshold',
  'alertSettings.footer.thresholdOther': '{n} thresholds',
  'alertSettings.footer.ruleOne': '{n} rule',
  'alertSettings.footer.ruleOther': '{n} rules',
  'alertSettings.footer.unsavedPrefix': 'Unsaved changes — ',
  'alertSettings.footer.allSaved': 'All changes saved.',
  'alertSettings.footer.saveFailedPrefix': 'Save failed: ',
  'alertSettings.footer.reset': 'Reset to Defaults',
  'alertSettings.footer.save': 'Save Settings',
  'alertSettings.footer.saving': 'Saving…',

  // ─── 403 / 404 ───────────────────────────────────────────
  'error.forbidden.title': 'Access denied',
  'error.forbidden.description': 'You do not have permission to view this page.',
  'error.notFound.title': 'Page not found',
  'error.notFound.description': 'The page you requested does not exist.',
};
