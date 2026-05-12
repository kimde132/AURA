/**
 * Routes — v2 페이지 카탈로그 (22 라우트)
 * ─────────────────────────────────────────────────────────────
 * docs/role_based_ia.md §3·§4 IA와 1:1 매핑.
 * 자세한 설계: docs/architecture/architecture_plan.md §5.7
 *
 * - 동적 import로 lazy load (정적 import 금지)
 * - requiresRoles로 RBAC 가드 ('*' = 4 role 공통)
 * - requiresScope는 Post-MVP plug-in 자리 (MVP 미검사 → null)
 * - path 파라미터는 query string 방식 (#/users/detail?id=...)
 */

import { ROLE } from './roles.js';

const FIELD_OPS = [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER];
const OPS_SUPER = [ROLE.OPS_MANAGER, ROLE.SUPER_ADMIN];

// Phase 7 demo 한정 — admin 시드 계정(super_admin)이 dashboard 진입 가능하도록 임시 허용.
// 추후 field_manager 시드 계정 추가 + super_admin이 회사 대시보드를 봐도 되는지 정책 결정 후 분화.
// 정책 분화 시 본 상수 제거하고 /dashboard requiresRoles를 FIELD_OPS로 복귀하거나 별도 super_admin 대시보드 신설.
const DASHBOARD_ROLES_DEMO = [ROLE.FIELD_MANAGER, ROLE.OPS_MANAGER, ROLE.SUPER_ADMIN];

export const routes = {
  // ─── 00 Auth ──────────────────────────────────────────
  '/login': {
    component: () => import('../components/auth/LoginPage.js'),
    requiresAuth: false, requiresRoles: null, requiresScope: null, layout: 'blank',
  },
  '/password-reset': {
    component: () => import('../components/auth/PasswordResetPage.js'),
    requiresAuth: false, requiresRoles: null, requiresScope: null, layout: 'blank',
  },

  // ─── 01 Dashboard ─────────────────────────────────────
  '/dashboard': {
    component: () => import('../components/dashboard/DashboardPage.js'),
    requiresAuth: true, requiresRoles: DASHBOARD_ROLES_DEMO, requiresScope: null, layout: 'app',
  },

  // ─── 02 Inventory - SKU ───────────────────────────────
  '/inventory/skus': {
    component: () => import('../components/inventory/SkuListPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },
  // 사용 형태: #/inventory/sku-detail?id=SKU-001
  '/inventory/sku-detail': {
    component: () => import('../components/inventory/SkuDetailPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },

  // ─── 03 Zone / Section ────────────────────────────────
  '/zone': {
    component: () => import('../components/zone/ZoneOverviewPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },
  // #/zone/detail?id=zone-A
  '/zone/detail': {
    component: () => import('../components/zone/ZoneDetailPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },
  // #/zone/section?zone=zone-A&id=sec-A1
  '/zone/section': {
    component: () => import('../components/zone/SectionDetailPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },

  // ─── 04 Validity / 05 Alerts / 06 Alert Settings ──────
  '/validity': {
    component: () => import('../components/validity/ValidityListPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },
  '/alerts': {
    component: () => import('../components/alerts/AlertListPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },
  '/alerts/settings': {
    component: () => import('../components/alertSettings/AlertSettingsPage.js'),
    requiresAuth: true, requiresRoles: FIELD_OPS, requiresScope: null, layout: 'app',
  },

  // ─── 07 Operational Stats — ops_manager 전용 ────────
  '/operational-stats': {
    component: () => import('../components/operationalStats/OperationalStatsPage.js'),
    requiresAuth: true, requiresRoles: [ROLE.OPS_MANAGER], requiresScope: null, layout: 'app',
  },

  // ─── 08 AI Monitoring Console — ai_monitor 전용 ─────
  '/ai-console': {
    component: () => import('../components/aiMonitoring/AiMonitoringEntry.js'),
    requiresAuth: true, requiresRoles: [ROLE.AI_MONITOR], requiresScope: null, layout: 'app',
  },

  // ─── 09 Account Profile — 4 role 공통 ───────────────
  '/account': {
    component: () => import('../components/account/AccountProfilePage.js'),
    requiresAuth: true, requiresRoles: ['*'], requiresScope: null, layout: 'app',
  },

  // ─── 10 User Management — ops_manager + super_admin ──
  // scopeLevels: ['customer'] — 회사 내 직원 단위라 TopBar에 customer만 표시
  '/users': {
    component: () => import('../components/users/UserListPage.js'),
    requiresAuth: true, requiresRoles: OPS_SUPER, requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },
  '/users/invite': {
    component: () => import('../components/users/InviteUserPage.js'),
    requiresAuth: true, requiresRoles: OPS_SUPER, requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },
  // #/users/detail?id=user-001
  '/users/detail': {
    component: () => import('../components/users/UserDetailPage.js'),
    requiresAuth: true, requiresRoles: OPS_SUPER, requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },
  // #/users/permissions?id=user-001
  '/users/permissions': {
    component: () => import('../components/users/PermissionAssignmentPage.js'),
    requiresAuth: true, requiresRoles: OPS_SUPER, requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },

  // ─── 11 Company Management — super_admin 전용 ──────
  // scopeLevels: ['customer'] — 회사 자체를 관리하는 페이지
  '/companies': {
    component: () => import('../components/companies/CompanyListPage.js'),
    requiresAuth: true, requiresRoles: [ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },
  // #/companies/scopes?id=company-001
  '/companies/scopes': {
    component: () => import('../components/companies/CompanyScopePage.js'),
    requiresAuth: true, requiresRoles: [ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },
  // #/companies/operators?id=company-001
  '/companies/operators': {
    component: () => import('../components/companies/OperatorAssignmentPage.js'),
    requiresAuth: true, requiresRoles: [ROLE.SUPER_ADMIN], requiresScope: null, layout: 'app',
    scopeLevels: ['customer'],
  },

  // ─── 시스템 ────────────────────────────────────────
  '/403': {
    component: () => import('../components/common/ForbiddenPage.js'),
    requiresAuth: false, requiresRoles: null, requiresScope: null, layout: 'blank',
  },
  '/404': {
    component: () => import('../components/common/NotFoundPage.js'),
    requiresAuth: false, requiresRoles: null, requiresScope: null, layout: 'blank',
  },
};
