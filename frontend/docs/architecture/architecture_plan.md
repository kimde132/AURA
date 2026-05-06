# Frontend 아키텍처 계획서 (계층 분리 + Mock-First)

> **버전 표기에 대해**: 본 문서는 현시점 진행 중인 두 번째 아키텍처 반복(내부적으로 "v2"라 부르는) 기준으로 작성되었습니다. 다만 폴더/파일 경로에는 버전 prefix를 사용하지 않고 그대로 `src/`, `docs/`를 사용합니다. 이전 프로토타입은 `src-v1/`로 동결되어 있고, 그 스냅샷은 `docs/V1/implementation_snapshot.md`에 남아 있습니다.
>
> **문서 목적**: 백엔드 API가 준비되기 전에 UI를 먼저 만들 수 있도록, **Mock 데이터로 동작하다가 API 한 줄 교체로 실서비스에 연결**되는 4계층 구조를 설계한다.
>
> **핵심 원칙**: UI 컴포넌트와 Store는 API의 존재 여부를 모른다. 오직 `api/*.js`만이 데이터 출처(Mock vs 실 API)를 알고 있다.

---

## 1. 확정된 기술 스택

[명세서](../../../docs/requirements_spec_v5_20260421.md)와 추가 회의 결과 반영.

| 분류 | 선택 | 근거 |
|---|---|---|
| 프론트엔드 언어 | **Vanilla JS (ESM)** | 명세서 §2 기술 스택 + 페이먼트 인앱 명세서 정합성 |
| CSS 프레임워크 | **Bootstrap 5** | 페이먼트 인앱 명세서 정합성 |
| 차트 라이브러리 (MVP) | **Chart.js 단일 채택** | 멘토 권장 + MVP 차트 요구사항 100% 커버 + 번들 70KB. 자세한 근거는 [chart_strategy.md](chart_strategy.md) §4 |
| 차트 라이브러리 (Post-MVP) | 미선정 (D3.js vs ECharts) | Heatmap, Zoomable Icicle 같은 비표준 시각화가 실제 필요해질 때 한 페이지에 한해 추가 |
| 빌드 도구 | Vite 6 | 기존 V1 인프라 유지 |
| HTTP | 순수 `fetch` 래퍼 (`core/http.js`) | 외부 의존 없음, 0kb 추가 |
| 실시간 통신 | Socket.io 클라이언트 | 명세서: MongoDB Change Stream → Socket.io Push |
| 상태관리 | 자체 Pub/Sub 팩토리 (`core/createStore.js`) | V1의 검증된 패턴 발전형. Vanilla JS 정합성 |
| 라우팅 | 자체 해시 라우터 (V1 이식) | Vanilla JS 정합성 |
| i18n | 자체 사전 (V1 이식). **MVP는 영어만** 채움, 한국어는 추후 회의 결정 (모듈 자체는 유지) | 외부 의존 없음 + 보일러플레이트 비용 < 후행 마이그레이션 비용 |
| 테마 | **DHL 단일 테마**. Bootstrap 변수 오버라이드 안 함. default 등 변형은 Post-MVP 검토 | 일정 우선 |

### 1.1 차트 라이브러리 결정 근거 (Chart.js 채택, ECharts 미채택)

| 비교 항목 | Chart.js | ECharts |
|---|---|---|
| 번들 크기 | ~70KB | ~500KB+ (custom build로 ~150KB) |
| MVP 차트 요구사항 (KPI bar, line trend, top N, FPS 시계열) | ✅ 충분 | ✅ 충분 (오버킬) |
| Heatmap / Sunburst 등 비표준 차트 | ❌ 미지원 | ✅ |
| 멘토 권장 | ✅ "Chart.js만 써도 충분, 바닐라 JS와 궁합 좋음" | – |
| 학습 곡선 | 낮음 (1시간) | 중간~높음 |

MVP 차트 요구사항을 [chart_strategy.md §2](chart_strategy.md)에서 11 와이어프레임 기준 매핑한 결과, **모든 MVP 차트가 Chart.js 표준 9종으로 커버**된다. Heatmap이나 Zoomable Icicle 같은 비표준 시각화는 모두 Post-MVP 후보 영역.

**명세서(ECharts 명시) deviation 사유**: 명세서 표기는 가이드성 (멘토님도 강제 아님 명시). MVP 일정(이번 주 마감) + 실제 차트 요구사항 분석 결과 Chart.js로 충분하다는 객관적 판단. Post-MVP 단계에서 비표준 시각화가 실제 필요해지면 그 한 페이지에 한해 D3 또는 ECharts 추가 가능.

### 1.2 신호등 + Blinking 패턴 (멘토 핵심 아이디어 반영)

멘토님이 회의에서 추천한 **"계층 구조에서 숨은 위험을 노출하는 UX"** (상위 메뉴는 정상색이지만 하위에 critical이 있으면 빨간 점이 깜빡)는 D3.js 도입 없이 다음 패턴으로 구현한다:

- **데이터 계산**: `scopeStatusStore` (derived store) — `alertsStore` + `zoneStore` + `inventoryStore` 데이터를 합쳐 계층(고객사 > 지점 > 창고 > Zone > Section)별 상태(`status`, `hasNestedAlert`, `alertCount`)를 자동 계산
- **시각화**: Bootstrap badge + CSS `@keyframes blink` 애니메이션 (10줄 미만의 CSS, `prefers-reduced-motion` 대응 포함)
- **위치**: 사이드바의 ScopeSelector / 워크하우스 메뉴 옆

**이 패턴의 가치**: 멘토님이 칭찬할 "숨은 위험 찾기" UX를 D3.js 없이 구현하면서, **데이터 계산 로직은 정식 store 계층(`scopeStatusStore`)에 들어가므로**, Post-MVP에서 D3.js 트리 시각화로 업그레이드할 때 **store 코드를 그대로 재사용**할 수 있다. 즉 MVP에 데이터 인프라를 깔아두고 Post-MVP에 시각적 강화만 추가하는 구조.

상세 데이터 모델 / CSS / 사이드바 통합 코드 / 멘토 발표 멘트는 [chart_strategy.md §6~§9](chart_strategy.md) 참조.

### 1.3 명명 일관성 (validity 통일)

`expiry`와 `validity`가 혼재했었으나 **모든 계층에서 `validity`로 통일**한다 (와이어프레임 파일명 `07_validity_tracking.png` 기준). Phase 0 진입 시 일괄 적용:
- `components/validity/` (이미 적용됨)
- `mocks/validityMock.js`
- `api/validityApi.js`
- `store/validityStore.js`
- `constants/alertTypes.js` 의 `validity` (이미 적용됨)

단, **함수명에서 동작을 표현하는 영단어**(`fetchExpiringList`, `confirmOcr` 등)는 의미가 더 명확한 표현이므로 그대로 유지한다. 폴더/파일/타입 명명만 `validity`로 정리.

---

## 2. 4계층 의존성 다이어그램

```
┌─────────────────────────────────────────────────────────┐
│  [Layer 4] components/ — UI                              │
│  · DOM 렌더링, 사용자 입력 처리                          │
│  · store만 import. api/mocks 직접 참조 금지              │
└──────────────────────┬──────────────────────────────────┘
                       │ subscribe / dispatch
                       ▼
┌─────────────────────────────────────────────────────────┐
│  [Layer 3] store/ — 상태 관리                            │
│  · 도메인별 Store, 액션(action) 정의                     │
│  · api만 import. mocks 직접 참조 금지                    │
└──────────────────────┬──────────────────────────────────┘
                       │ await fetchXxx()
                       ▼
┌─────────────────────────────────────────────────────────┐
│  [Layer 2] api/ — 데이터 게이트웨이 ★유일한 교체 지점★  │
│  · 비동기 함수 (fetchXxx, createXxx ...)                 │
│  · 실 API 호출 코드는 주석으로 보존                      │
│  · 현재는 mocks/ 의 데이터를 Promise로 감싸 반환         │
└──────────────────────┬──────────────────────────────────┘
                       │ import (현재만)
                       ▼
┌─────────────────────────────────────────────────────────┐
│  [Layer 1] mocks/ — 가짜 데이터                          │
│  · 순수 JS 상수/팩토리 함수                              │
│  · API 응답 스키마와 동일한 형태                         │
└─────────────────────────────────────────────────────────┘
```

### 2.1 절대 규칙

| Layer | import 허용 | import 금지 |
|---|---|---|
| `components/` | `store/`, `core/`, `utils/` | `api/`, `mocks/` |
| `store/` | `api/`, `core/` | `mocks/`, `components/` |
| `api/` | `mocks/` (임시), `core/http` | `store/`, `components/` |
| `mocks/` | (없음) | 모든 상위 계층 |

### 2.2 API 교체 시점에 일어나는 일

```
Before (Mock):                    After (실 API):
─────────────────                ───────────────────
api/inventoryApi.js              api/inventoryApi.js
  └ return mockData              └ return await http.get('/api/v1/inventory')

components/InventoryList.js      components/InventoryList.js
  └ 변경 없음 ✅                 └ 변경 없음 ✅

store/inventoryStore.js          store/inventoryStore.js
  └ 변경 없음 ✅                 └ 변경 없음 ✅

mocks/inventoryMock.js           mocks/inventoryMock.js
  └ 보존 (테스트/오프라인 데모용) └ 보존 ✅
```

---

## 3. 페이지 ↔ 컴포넌트 ↔ 데이터 도메인 매핑

> 도메인 분할 기준을 **현재 docs의 11개 와이어프레임 페이지**에 맞추어 재정렬했다.
>
> - **컴포넌트 폴더**는 페이지 단위로 1:1에 가깝게 분할 (단, 같은 도메인의 list/detail/section drill-down은 한 폴더에 묶음)
> - **Store/API/Mock**은 데이터 도메인 단위로 분할 (페이지 간 데이터 공유 시 중복 방지)

### 3.1 11개 와이어프레임 ↔ 컴포넌트 폴더

| # | 와이어프레임 파일 | 컴포넌트 폴더 | 페이지 컴포넌트 |
|---|---|---|---|
| 01 | `01_dashboard.png` | `dashboard/` | `DashboardPage.js` |
| 02 | `02_inventory_sku_list.png` | `inventory/` | `InventoryListPage.js` |
| 03 | `03_inventory_sku_detail.png` | `inventory/` | `SkuDetailPage.js` |
| 04 | `04_zone_overview_all_zones.png` | `zone/` | `ZoneOverviewPage.js` |
| 05 | `05_zone_detail_zone_a.png` | `zone/` | `ZoneDetailPage.js` |
| 06 | `06_section_detail_sec1.png` | `zone/` | `SectionDetailPage.js` |
| 07 | `07_validity_tracking.png` | `validity/` | `ValidityListPage.js` |
| 08 | `08_alert_list.png` | `alerts/` | `AlertListPage.js` |
| 09 | `09_alert_settings.png` | `alertSettings/` | `AlertSettingsPage.js` |
| 10 | `10_operational_stats.png` | `operationalStats/` | `OperationalStatsPage.js` |
| 11 | `11_ai_monitoring_console.png` | `aiMonitoring/` | `AiConsolePage.js` |

추가로 와이어프레임에는 없지만 IA에 정의된 페이지:
- `auth/LoginPage.js` (공통)
- `auth/PasswordResetPage.js` (공통)
- `account/AccountListPage.js`, `account/PermissionEditor.js` (슈퍼 어드민)

### 3.2 데이터 도메인 ↔ Store/API/Mock

| 도메인 | 사용 페이지 | 주요 API 함수 (계획) | 실시간 push |
|---|---|---|---|
| **app** (cross-cutting) | 모든 페이지 | – (currentUser, scope, theme, lang) | – |
| **auth** | LoginPage | `login`, `logout`, `getMe` | – |
| **dashboard** | DashboardPage | `fetchDashboardSummary` (Inbound/Outbound/Validity/Capacity 카드 한 번에) | – (각 도메인 store가 자체 push) |
| **inventory** | InventoryListPage, SkuDetailPage, Dashboard StockWatchlist | `fetchInventoryList`, `fetchSkuDetail`, `fetchSkuTrend`, `fetchSkuHistory`, `requestReplenish` | qty 변동 |
| **zone** | ZoneOverviewPage, ZoneDetailPage, SectionDetailPage, AiConsolePage(부분) | `fetchZoneList`, `fetchZoneLayout`, `fetchSectionDetail`, `fetchSectionEvents` | section qty / event 발생 |
| **validity** | ValidityListPage, Dashboard Validity 카드 | `fetchExpiringList`, `fetchFefoMetrics`, `confirmOcr`, `updateExpiryManual` | OCR 결과 push |
| **alerts** | AlertListPage, Dashboard 최근 알림 | `fetchAlertList`, `fetchAlertDetail`, `acknowledgeAlert`, `resolveAlert` | 신규 alert push ✓ |
| **alertSettings** | AlertSettingsPage | `fetchAlertSettings`, `updateAlertSettings` | – |
| **operationalStats** | OperationalStatsPage | `fetchTopSkuList`, `fetchDepletionMetrics`, `fetchRequestList`, `submitPurchaseOrder`, `generateReport` | – |
| **aiMonitoring** | AiConsolePage (단일 페이지지만 5개 데이터 군집 보유) | `fetchAiMetrics`, `fetchHardwareTelemetry`, `fetchScanProgress`, `fetchSystemLogs`, `fetchFailureCases` | telemetry / scan 진행 push ✓ |
| **account** | AccountListPage, PermissionEditor | `fetchAccounts`, `createAccount`, `updateAccount`, `updatePermission` | – |
| **notification** | (cross-cutting Socket.io router) | – | 모든 push 라우팅 |

> ⚠️ **이전 계획 대비 변경점**: `aiPerformance` + `systemLogs`로 분리했던 것을 **`aiMonitoring`으로 통합**. AI Monitoring Console이 단일 페이지에서 모델 성능 / 하드웨어 telemetry / 스캔 진행 / 시스템 로그 / 실패 데이터 5개 군집을 모두 다루기 때문 (와이어프레임 11번 참조). 다만 함수 단위는 군집별로 분리해서, 향후 페이지가 분할될 경우 store도 분할로 대응할 수 있도록 한다.

---

## 4. 제안 폴더 구조

```
frontend/src/
├── main.js                       # 진입점 (이벤트 위임 + 초기화)
├── index.css                     # Bootstrap import + 테마 변수
├── core/                         # 프레임워크 비종속 인프라
│   ├── router.js                 # 해시 라우터 (V1에서 이식)
│   ├── i18n.js                   # ko/en 사전 (V1에서 이식)
│   ├── http.js                   # ★신규★ fetch 래퍼 (baseURL/interceptor)
│   ├── socket.js                 # ★신규★ Socket.io 클라이언트 래퍼
│   └── createStore.js            # ★신규★ Pub/Sub 스토어 팩토리
├── mocks/                        # ★신규 계층★
│   ├── inventoryMock.js
│   ├── dashboardMock.js
│   ├── zoneMock.js
│   ├── validityMock.js
│   ├── alertsMock.js
│   ├── alertSettingsMock.js
│   ├── operationalStatsMock.js
│   ├── aiMonitoringMock.js
│   ├── accountMock.js
│   ├── authMock.js
│   └── userMock.js               # 로그인 유저 / 권한 / scope
├── api/                          # ★신규 계층★
│   ├── inventoryApi.js
│   ├── dashboardApi.js
│   ├── zoneApi.js
│   ├── validityApi.js
│   ├── alertsApi.js
│   ├── alertSettingsApi.js
│   ├── operationalStatsApi.js
│   ├── aiMonitoringApi.js
│   ├── accountApi.js
│   └── authApi.js
├── store/                        # 도메인별 분리
│   ├── appStore.js               # theme, lang, scope, currentUser (cross-cutting)
│   ├── inventoryStore.js
│   ├── dashboardStore.js
│   ├── zoneStore.js
│   ├── validityStore.js
│   ├── alertsStore.js
│   ├── alertSettingsStore.js
│   ├── operationalStatsStore.js
│   ├── aiMonitoringStore.js
│   ├── accountStore.js
│   ├── notificationStore.js      # 실시간 알림 (Socket.io 구독, 다른 store에 fan-out)
│   └── scopeStatusStore.js       # ★신규★ alerts/zone/inventory를 합쳐 계층별 상태 derive (Blinking 뱃지용)
├── components/
│   ├── common/
│   │   ├── Layout.js
│   │   ├── Sidebar.js
│   │   ├── TopBar.js
│   │   ├── ScopeSelector.js      # customer/branch/warehouse/zone
│   │   ├── NotificationBell.js
│   │   ├── DataTable.js
│   │   ├── EmptyState.js
│   │   ├── LoadingSpinner.js
│   │   ├── Modal.js              # Bootstrap Modal 래퍼
│   │   └── ChartCanvas.js        # Chart.js 인스턴스 lifecycle 래퍼
│   ├── auth/
│   │   ├── LoginPage.js
│   │   └── PasswordResetPage.js
│   ├── dashboard/                # 와이어프레임 01
│   │   ├── DashboardPage.js
│   │   ├── KpiCardInbound.js
│   │   ├── KpiCardOutbound.js
│   │   ├── KpiCardValidity.js
│   │   ├── KpiCardCapacity.js
│   │   └── StockWatchlist.js
│   ├── inventory/                # 와이어프레임 02, 03
│   │   ├── InventoryListPage.js
│   │   ├── InventoryFilterBar.js
│   │   ├── SkuRow.js
│   │   ├── SkuDetailPage.js
│   │   ├── SkuTrendChart.js
│   │   └── ReplenishRequestForm.js
│   ├── zone/                     # 와이어프레임 04, 05, 06
│   │   ├── ZoneOverviewPage.js
│   │   ├── ZoneDetailPage.js
│   │   ├── ZoneLayout2D.js
│   │   ├── SectionCard.js
│   │   └── SectionDetailPage.js
│   ├── validity/                   # 와이어프레임 07
│   │   ├── ValidityListPage.js
│   │   ├── ValidityRow.js
│   │   ├── OcrReviewModal.js
│   │   └── ManualValidityEditForm.js
│   ├── alerts/                   # 와이어프레임 08
│   │   ├── AlertListPage.js
│   │   ├── AlertRow.js
│   │   └── AlertDetailModal.js
│   ├── alertSettings/            # 와이어프레임 09
│   │   ├── AlertSettingsPage.js
│   │   ├── ShortageThresholdForm.js
│   │   ├── ValidityThresholdForm.js
│   │   ├── DeviceThresholdForm.js
│   │   └── AbnormalThresholdForm.js
│   ├── operationalStats/         # 와이어프레임 10
│   │   ├── OperationalStatsPage.js
│   │   ├── TopSkuList.js         # in/out/shortage/expiry 4종 재사용
│   │   ├── DepletionChart.js
│   │   ├── RequestList.js
│   │   ├── PurchaseOrderForm.js  # MVP: placeholder
│   │   └── ReportGenerator.js
│   ├── aiMonitoring/             # 와이어프레임 11 (5개 패널 한 화면)
│   │   ├── AiConsolePage.js
│   │   ├── ModelMetricsPanel.js
│   │   ├── HardwareTelemetryPanel.js
│   │   ├── ScanProgressPanel.js
│   │   ├── SystemLogsPanel.js
│   │   └── FailureReviewPanel.js
│   └── account/
│       ├── AccountListPage.js
│       ├── AccountForm.js
│       └── PermissionEditor.js
├── utils/
│   ├── format.js                 # 날짜/숫자/통화 포맷터
│   ├── validators.js
│   └── classNames.js             # Bootstrap 클래스 조합 헬퍼
└── constants/
    ├── routes.js                 # 라우트 키 상수
    ├── alertTypes.js             # shortage/validity/device/abnormal
    └── statusEnums.js            # pending/in_process/completed/cancelled
```

---

## 5. 핵심 인프라 코드 스케치

### 5.1 `core/http.js` — fetch 래퍼

```js
// API 한 곳에서만 baseURL, 헤더, 에러 처리를 관리한다.
// 실 API 전환 시 import.meta.env.VITE_API_BASE_URL 만 채우면 동작한다.
const BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function request(path, { method = 'GET', body, headers = {} } = {}) {
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(localStorage.getItem('auth_token')
        ? { Authorization: `Bearer ${localStorage.getItem('auth_token')}` }
        : {}),
      ...headers,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new HttpError(res.status, await res.text());
  return res.json();
}

export const http = {
  get: (p) => request(p),
  post: (p, b) => request(p, { method: 'POST', body: b }),
  put: (p, b) => request(p, { method: 'PUT', body: b }),
  del: (p) => request(p, { method: 'DELETE' }),
};

class HttpError extends Error {
  constructor(status, msg) { super(msg); this.status = status; }
}
```

### 5.2 `core/createStore.js` — Pub/Sub 팩토리

```js
// V1의 단일 Store를 도메인별로 인스턴스화 가능하도록 팩토리화.
export function createStore(initialState) {
  let state = initialState;
  const listeners = new Set();
  return {
    getState: () => state,
    setState: (patch) => {
      state = { ...state, ...patch };
      listeners.forEach((l) => l(state));
    },
    subscribe: (l) => { listeners.add(l); return () => listeners.delete(l); },
  };
}
```

### 5.3 `core/socket.js` — 실시간 push (스텁)

```js
// 현재는 stub. 실제 Socket.io 연결 시 주석 해제만 하면 된다.
export const socket = {
  on: (_event, _handler) => {/* TODO: io().on(event, handler) */},
  off: (_event, _handler) => {},
  emit: (_event, _payload) => {},
};
```

### 5.4 `components/common/ChartCanvas.js` — Chart.js lifecycle 래퍼

```js
// Chart.js 인스턴스의 생성/업데이트/destroy를 컴포넌트 lifecycle에 묶는다.
// 페이지 이탈 시 destroy() 하지 않으면 메모리 누수가 발생한다.
import { Chart, registerables } from 'chart.js';
Chart.register(...registerables);

export function mountChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return null;
  const instance = new Chart(canvas, config);
  return {
    update: (newData) => {
      instance.data = newData;
      instance.update();
    },
    setOptions: (newConfig) => {
      Object.assign(instance.config, newConfig);
      instance.update();
    },
    destroy: () => instance.destroy(),
  };
}
```

> Chart.js는 ECharts와 달리 자체적으로 ResizeObserver를 부착하므로 `window.resize` 핸들러를 따로 달 필요가 없다.

---

## 6. Inventory 보일러플레이트 (4파일 미리보기)

### 6.1 `src/mocks/inventoryMock.js`

```js
/**
 * Inventory Mock 데이터
 * ─────────────────────────────────────────────────────────────
 * · 역할: 백엔드 API가 없는 동안 화면 개발에 사용하는 가짜 데이터.
 * · 형태: 실 API 응답과 동일한 스키마(JSON)로 작성한다.
 *         스키마 출처: docs/page_data_requirements.md §4 Inventory
 * · 주의: 이 파일은 api/inventoryApi.js에서만 import한다.
 *         components/, store/는 절대 직접 참조하지 않는다.
 */
export const mockInventoryList = [
  {
    skuId: 'SKU-1001',
    name: 'Amoxicillin 250mg Capsules (100ct)',
    displayName: '아목시실린 250mg 캡슐',
    currentQty: 120,
    safeQty: 50,
    status: 'normal',                 // normal | warning | critical
    location: { zoneId: 'A', zoneName: 'Zone A', sectionId: 'A-01', sectionName: 'Sec-1', locationLabel: 'A-01' },
    lastUpdatedAt: '2026-05-03T10:45:00+09:00',
    relatedAlertCount: 0,
  },
  {
    skuId: 'SKU-1002',
    name: 'Tylenol 500mg Extra Strength (50ct)',
    displayName: '타이레놀 500mg',
    currentQty: 45,
    safeQty: 100,
    status: 'critical',
    location: { zoneId: 'A', zoneName: 'Zone A', sectionId: 'A-03', sectionName: 'Sec-3', locationLabel: 'A-03' },
    lastUpdatedAt: '2026-05-03T14:21:00+09:00',
    relatedAlertCount: 2,
  },
  {
    skuId: 'SKU-1003',
    name: 'Epinephrine Auto-Injector 0.3mg',
    displayName: '에피네프린 자가주사',
    currentQty: 8,
    safeQty: 10,
    status: 'warning',
    location: { zoneId: 'B', zoneName: 'Zone B', sectionId: 'B-02', sectionName: 'Sec-2', locationLabel: 'B-02' },
    lastUpdatedAt: '2026-05-03T09:30:00+09:00',
    relatedAlertCount: 1,
  },
];
```

### 6.2 `src/api/inventoryApi.js`

```js
/**
 * Inventory API 게이트웨이
 * ─────────────────────────────────────────────────────────────
 * · 역할: store와 외부 데이터(Mock or 실 API) 사이의 유일한 경계.
 * · 교체 방법: 실 백엔드 배포 시 [REAL] 블록 주석을 풀고 [MOCK] 블록을 주석 처리한다.
 *             함수 시그니처와 반환 스키마는 절대 변경하지 않는다.
 * · 비동기 보장: Mock도 Promise로 감싸 실 API와 호출 형태를 동일하게 맞춘다.
 */

// import { http } from '../core/http.js';                  // [REAL] 사용 시 주석 해제
import { mockInventoryList } from '../mocks/inventoryMock.js'; // [MOCK]

const MOCK_DELAY_MS = 200; // 실제 네트워크 지연 시뮬레이션

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * SKU 재고 목록 조회
 * @param {{ warehouseId?: string, zoneIds?: string[], searchQuery?: string, sortKey?: string }} params
 * @returns {Promise<Array<InventoryItem>>}
 */
export async function fetchInventoryList(params = {}) {
  // ────────────────────────────────────────────────────────────
  // [REAL] 백엔드 API 연동 시 아래 블록만 활성화한다.
  // ────────────────────────────────────────────────────────────
  // const query = new URLSearchParams(
  //   Object.entries(params).filter(([, v]) => v != null && v !== '')
  // ).toString();
  // return http.get(`/api/v1/inventory${query ? `?${query}` : ''}`);

  // ────────────────────────────────────────────────────────────
  // [MOCK] 백엔드 API가 없는 동안 임시로 사용한다.
  // ────────────────────────────────────────────────────────────
  await delay(MOCK_DELAY_MS);
  let data = [...mockInventoryList];
  if (params.searchQuery) {
    const q = params.searchQuery.toLowerCase();
    data = data.filter(
      (item) => item.skuId.toLowerCase().includes(q) || item.name.toLowerCase().includes(q),
    );
  }
  if (params.zoneIds?.length) {
    data = data.filter((item) => params.zoneIds.includes(item.location.zoneId));
  }
  return data;
}
```

### 6.3 `src/store/inventoryStore.js`

```js
/**
 * Inventory Store
 * ─────────────────────────────────────────────────────────────
 * · 역할: Inventory 도메인의 상태와 변경 액션을 관리한다.
 * · 의존: api/inventoryApi.js 만 import. mocks 직접 참조 금지.
 * · 사용: 컴포넌트는 inventoryStore.subscribe(render) 로 자동 리렌더한다.
 */
import { createStore } from '../core/createStore.js';
import { fetchInventoryList } from '../api/inventoryApi.js';

const store = createStore({
  list: [],
  isLoading: false,
  error: null,
  filters: { searchQuery: '', zoneIds: [], sortKey: 'skuId' },
  selectedSkuIds: [],
});

/**
 * 액션: 재고 목록을 API에서 가져와 state에 저장한다.
 * 실패 시 error 필드에 메시지를 담는다.
 */
async function loadInventoryList() {
  store.setState({ isLoading: true, error: null });
  try {
    const list = await fetchInventoryList(store.getState().filters);
    store.setState({ list, isLoading: false });
  } catch (err) {
    store.setState({ isLoading: false, error: err.message ?? 'Failed to load inventory' });
  }
}

function setFilter(patch) {
  store.setState({ filters: { ...store.getState().filters, ...patch } });
}

function toggleSelect(skuId) {
  const current = store.getState().selectedSkuIds;
  const next = current.includes(skuId)
    ? current.filter((id) => id !== skuId)
    : [...current, skuId];
  store.setState({ selectedSkuIds: next });
}

export const inventoryStore = {
  subscribe: store.subscribe,
  getState: store.getState,
  // actions
  loadInventoryList,
  setFilter,
  toggleSelect,
};
```

### 6.4 `src/components/inventory/InventoryListPage.js`

```js
/**
 * Inventory List Page (UI)
 * ─────────────────────────────────────────────────────────────
 * · 역할: store 데이터를 렌더링하고, 사용자 입력을 store 액션으로 위임한다.
 * · 금지: 이 파일에서 fetch/axios/mock import 절대 금지.
 *         store.loadInventoryList() 만 호출한다.
 * · UI 마크업은 Bootstrap 5 클래스를 사용한다.
 */
import { inventoryStore } from '../../store/inventoryStore.js';
import { t } from '../../core/i18n.js';

let unsubscribe = null;

export function inventoryListView() {
  const { list, isLoading, error } = inventoryStore.getState();

  if (isLoading && list.length === 0) {
    return `<div class="text-center py-5"><div class="spinner-border" role="status"></div></div>`;
  }
  if (error) {
    return `<div class="alert alert-danger">${error}</div>`;
  }
  if (list.length === 0) {
    return `<div class="alert alert-secondary text-center">${t('inventory.empty')}</div>`;
  }

  return `
    <div class="card shadow-sm">
      <div class="card-header d-flex justify-content-between align-items-center">
        <h5 class="mb-0">${t('inventory.listTitle')}</h5>
        <span class="badge bg-secondary">${list.length}</span>
      </div>
      <div class="table-responsive">
        <table class="table table-hover mb-0">
          <thead class="table-light">
            <tr>
              <th>${t('inventory.col.sku')}</th>
              <th>${t('inventory.col.name')}</th>
              <th>${t('inventory.col.zone')}</th>
              <th class="text-end">${t('inventory.col.qty')}</th>
              <th class="text-end">${t('inventory.col.safeQty')}</th>
              <th>${t('inventory.col.status')}</th>
            </tr>
          </thead>
          <tbody>
            ${list.map(renderRow).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function renderRow(item) {
  const badgeClass = {
    normal: 'bg-success',
    warning: 'bg-warning text-dark',
    critical: 'bg-danger',
  }[item.status] ?? 'bg-secondary';
  return `
    <tr>
      <td><code>${item.skuId}</code></td>
      <td>${item.name}</td>
      <td><span class="badge bg-light text-dark">${item.location.zoneName}</span></td>
      <td class="text-end fw-bold">${item.currentQty}</td>
      <td class="text-end text-muted">${item.safeQty}</td>
      <td><span class="badge ${badgeClass}">${t(`inventory.status.${item.status}`)}</span></td>
    </tr>
  `;
}

// 라우터가 페이지 진입 후 호출. 데이터 로드 + 자동 리렌더 구독.
inventoryListView.init = () => {
  inventoryStore.loadInventoryList();
  unsubscribe = inventoryStore.subscribe(() => {
    const root = document.getElementById('view-root');
    if (root) root.innerHTML = inventoryListView();
  });
};

// 라우터가 페이지 이탈 시 호출. 메모리 누수 방지.
inventoryListView.destroy = () => {
  unsubscribe?.();
  unsubscribe = null;
};
```

---

## 7. 보일러플레이트가 보장하는 것 (체크리스트)

- [x] **컴포넌트는 mock도, fetch도 모른다** — `inventoryStore`만 import
- [x] **store는 mock을 모른다** — `fetchInventoryList`만 호출
- [x] **api 함수 시그니처가 실 API와 동일** — `fetchInventoryList(params)` → `Promise<Array>`
- [x] **실 API 전환은 `api/*.js`의 주석 토글 1회**로 완료
- [x] **Mock도 비동기** — Promise + delay로 실제 네트워크 지연 시뮬레이션
- [x] **로딩/에러 상태 표준화** — 모든 store가 `isLoading`, `error` 필드 보유
- [x] **메모리 누수 방지** — 페이지 이탈 시 unsubscribe + Chart.js `destroy()`

---

## 8. 단계적 구현 로드맵 (제안)

| Phase | 범위 | 산출물 | 예상 소요 |
|---|---|---|---|
| **0. 의존성 정리** | package.json에서 사용하지 않는 의존성을 정리. `bootstrap`, `@popperjs/core`, `chart.js`, `socket.io-client` 추가 | 깨끗한 package.json | 10분 |
| **1. 인프라 셸** | `core/http.js`, `core/createStore.js`, `core/socket.js`, `core/router.js`(V1 이식), `core/i18n.js`(V1 이식) | dev 서버 기동 가능한 빈 셸 | 1시간 |
| **2. 공통 레이아웃** | `components/common/Layout.js`, `Sidebar.js`, `TopBar.js`, `appStore.js` (Bootstrap으로 재작성) | 사이드바·탑바·테마·언어 토글 동작 | 2~3시간 |
| **3. Inventory 1도메인 완주** | mock → api → store → page 4파일 + 라우팅 연결 (본 §6 코드 그대로) | 첫 화면 mock 데이터로 동작 | 1~2시간 |
| **4. 도메인 확장** | 같은 패턴으로 dashboard, zone, validity, alerts ... 순차 추가 | 도메인당 4파일씩 추가 | 도메인당 2~4시간 |
| **5. 차트 도입 + Blinking 뱃지** | `components/common/ChartCanvas.js` (Chart.js 래퍼) + `store/scopeStatusStore.js` 활성화 + Sidebar Blinking 뱃지 통합 + Dashboard/OperationalStats/AiMonitoring 차트 적용 | 시각화 + 신호등 검증 | 4~5시간 |
| **6. 실시간 연동 준비** | `core/socket.js` Socket.io 활성화, notificationStore에서 alerts/qty/scan push 구독 | 실시간 업데이트 검증 | 2시간 |
| **7. 실 API 전환** | 도메인별로 `api/*.js`의 [REAL]/[MOCK] 블록 토글 | 실서버 연동 완료 | 도메인당 5분 |

---

## 9. 결정 필요 사항 (사용자 확인 요청)

| # | 항목 | 상태 | 결정값 / 미확정 사항 |
|---|---|---|---|
| 1 | 프론트엔드 언어 | ✅ 확정 | Vanilla JS |
| 2 | CSS 프레임워크 | ✅ 확정 | Bootstrap 5 |
| 3 | 차트 라이브러리 (MVP) | ✅ 확정 | **Chart.js 단일** |
| 4 | HTTP | ✅ 확정 | 순수 fetch 래퍼 |
| 5 | 실시간 통신 | ✅ 확정 | Socket.io 클라이언트 |
| 6 | 도메인 분할 기준 | ✅ 확정 | 11 페이지 + 데이터 도메인 hybrid |
| 7 | Blinking 뱃지 패턴 | ✅ 확정 | CSS + `scopeStatusStore` derived state |
| 8 | i18n 진행 방식 | ✅ 확정 | 모듈 유지, 영어만 채움 (한국어 deferred) |
| 9 | 테마 시스템 | ✅ 확정 (보류 결정) | DHL 단일. 변형은 Post-MVP 검토 |
| 10 | 명명 일관성 (expiry/validity) | ✅ 확정 | 모든 계층 `validity`로 통일 |
| 11 | **2D Zone Layout 구현 방식** | ❓ 미확정 | 순수 SVG vs Konva.js — Phase 4 zone 도메인 진입 시 결정 |
| 12 | **Mock 지연시간** | 🟡 임시 | 200ms 일괄 (제안값). UX 위화감 시 조정 |
| 13 | **Post-MVP 시각화 라이브러리** | ❓ 미확정 | D3.js vs ECharts. 비표준 시각화 실수요 확인 후 결정 |
| 14 | **로드맵 우선순위** | 🟡 제안 | Phase 0~3 순서대로 (사용자 확인 필요) |

---

## 10. 본 계획서 승인 후 진행 절차

1. 위 §9의 미확정 항목(#7~#11)에 답변
2. 본 문서를 작업 기준선으로 동결 (이후 변경은 §11 변경 이력에 기록)
3. Phase 0 → 1 → 2 → 3 순으로 코드 작성 시작
4. Phase 3에서 본 §6의 4파일 코드를 실제 파일로 생성하여 첫 동작 검증
5. 검증 통과 후 다른 도메인으로 확장

---

## 11. 변경 이력

| 일자 | 변경 내용 | 작성자 |
|---|---|---|
| 2026-05-02 | 초안 작성 (계층 분리 / Mock-First 패턴 / Inventory 보일러플레이트) | Claude (assistant) |
| 2026-05-03 | 기술 스택 확정 (Vanilla JS / Bootstrap / ECharts 단일), 도메인 분할을 11 와이어프레임 페이지 기준으로 재정렬, AI Monitoring Console 통합(`aiPerformance` + `systemLogs` → `aiMonitoring`), `ChartCanvas` 추가, v2 prefix 제거 | Claude (assistant) |
| 2026-05-03 (오후) | **차트 라이브러리 ECharts → Chart.js 변경** (멘토 권장 + 번들 7배 절감 + MVP 차트 요구사항 100% 커버. 자세한 근거는 [chart_strategy.md](chart_strategy.md)), **Blinking 뱃지 패턴 + `scopeStatusStore` 추가** (멘토 핵심 아이디어를 D3.js 없이 구현, Post-MVP 업그레이드 시 store 재사용), **i18n 결정** (모듈 유지 + 영어만 채움, 한국어 deferred), **테마 결정** (DHL 단일, 변형 deferred), **expiry → validity 명명 통일** (모든 계층), `ChartCanvas`를 Chart.js 버전으로 교체, §9 결정 표 정리 | Claude (assistant) |
