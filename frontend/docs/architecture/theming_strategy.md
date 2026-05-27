# Theming Strategy — Light / Dark

AURA 프론트엔드의 테마 시스템 설계·작업 절차·사용 가이드 단일 문서.
챕터 ⑦(결정서)이 권위 있는 출처이며, 그 외 챕터는 결정 사항을 풀어 설명합니다.

---

## 목차

1. [결정 요약](#1-결정-요약)
2. [현황 측정](#2-현황-측정)
3. [디자인 토큰 카탈로그](#3-디자인-토큰-카탈로그)
4. [Bootstrap 5.3 통합 정책](#4-bootstrap-53-통합-정책)
5. [작업 단계 (단계 0~9)](#5-작업-단계-단계-09)
6. [사용 가이드 (개발자 실전)](#6-사용-가이드-개발자-실전)
7. [결정서 (ADR-style)](#7-결정서-adr-style)
8. [FAQ / 트러블슈팅](#8-faq--트러블슈팅)

---

## 1. 결정 요약

| 항목 | 결정 |
|---|---|
| 접근 방식 | **하이브리드** — CSS 변수 치환(주) + 다크 전용 컴포넌트 override(보조) |
| Bootstrap 처리 | **5.3 dark mode 병행** — `<html data-bs-theme="dark">` 동시 적용 |
| 토큰 재정비 | semantic 이름 체계 (`--surface-*`, `--text-*`, `--border-*`, `--accent-*`, `--tint-*`). 기존 `--aura-*`는 단계 9에서 제거 |
| 모드 단수 | **2단 토글** (light / dark). 켜고/끄는 단순 버튼 |
| 첫 사용자 기본값 | **light** (회귀 0, 현행 유지) |
| 영속화 | `localStorage['aura.theme']`, lang 토글과 동일 패턴 |
| 깜빡임 방지 | `index.html <head>` 인라인 사전 적용 스크립트 |
| TopBar 다크 처리 | **C안** — 다크 그레이 surface + 빨간 하단선 유지. 라이트는 노랑 그대로 |
| 다크 빨강 채도 | **-25 보정** (`#ef3340` → `#d24852`). 검정 배경 위 강채도 완화 (BK 2026-05-27) |
| status / validity 다크 변형 | hue 유지, 채도 -25 통일 (정합성 + 6단계 식별성 유지) |
| Chart.js | `Chart.defaults.color/borderColor` 동적 갱신 + 페이지 헬퍼 theme 분기 |
| 컴포넌트 override | 라이트 의미색 rgba(α 0.04~0.08)가 다크에서 안 보이는 영역은 `[data-theme="dark"]` 블록에서 셀렉터 단위로 보정 |

### 채택 이유 (3줄)

- 시간 무제한 조건에서 **장기 유지보수 비용 최소화**가 최선. 변수 치환은 초기 비용은 크지만 색 1개 바꾸려 라이트·다크 두 곳 동기화하는 부채를 발생시키지 않음.
- Bootstrap 컴포넌트 클래스 사용이 569회로 광범위 — 5.3 dark mode 병행 시 modal/form-control/table/pagination/badge가 **추가 작업 없이 자동 다크화**되어 가성비 압도적.
- 모드 단수는 단순 버튼(키고/끄기) 요구에 맞춰 2단 채택. `system` 자동 모드는 의도적으로 제외 (UX 단순성 우선).

---

## 2. 현황 측정

### 2.1 작업 전 (2026-05-27 도입 시점)

| 항목 | 수치 |
|---|---|
| `index.css` 총 줄 수 | 5,497 |
| 색상 hex 리터럴 총 개수 | 417 |
| `var(--aura-*)` 사용 횟수 | 302 (변수화 완료분) |
| 흰색 하드코딩 `#fff` (background + color) | 약 82 |
| 회색·파스텔 하드코딩 (`#f8f9fa`, `#f1f3f5`, `#fafbfc`, `#fff4d6` …) | 약 60 |
| 의미 색 hex (status / severity / chart) | 약 40~50 |
| Bootstrap 컴포넌트 클래스 사용 (40개 컴포넌트 파일) | 569회 |

### 2.2 작업 후 (묶음 A/B/C 완료, 단계 9 진행 전)

| 항목 | 결과 |
|---|---|
| 신규 semantic 토큰 사용처 | 125+ (Surface/Text/Border/Accent/TopBar) |
| 신규 tint 토큰 사용처 | 14 (warning/danger/success/info/neutral/danger-hover) |
| divider hex (`#eceef1` `#edf0f2` `#f1f3f5` `#eef0f2` `#e5e7eb` `#d8dbe0`) 사용처 | **0** (`var(--border-subtle)` 일괄 치환) |
| 강조 tint hex 사용처 | **0** (tint 토큰 일괄 치환) |
| JS inline style hex | **0** (PermissionNotice 의도된 어두운 toast 제외) |
| `[data-theme="dark"]` 컴포넌트 override 셀렉터 | 약 80+ (status text 4 그룹 + section-tile + alert-modal-header + scan-chip 등) |
| Chart.js theme 분기 헬퍼 | 3페이지 (Dashboard / SkuDetail / OperationalStats) |

---

## 3. 디자인 토큰 카탈로그

### 3.1 토큰 명명 규약

| 카테고리 | 접두어 | 역할 |
|---|---|---|
| Surface | `--surface-*` | 표면 (페이지 / 카드 / 모달 / hover) |
| Text | `--text-*` | 텍스트 (본문 / 보조 / muted / 강조 위) |
| Border | `--border-*` | 보더 (subtle / strong / focus) |
| Accent (Brand) | `--accent-*` | DHL 브랜드 — 빨강·노랑 |
| Tint (Alert/Note) | `--tint-*` | 강조 알림 카드/노트/chip 배경 (warning/danger/success/info/neutral) |
| Status (Inventory) | `--status-*` | 6단계 재고 상태 |
| Validity | `--validity-*` | 유효기간 상태 |
| TopBar 전용 | `--topbar-*` | 노란 헤더 (라이트) ↔ 다크 헤더 분기 |

**원칙**
- 의미 기반 이름 사용 (`--surface-card`는 OK, `--surface-1`/`--gray-200`은 금지).
- 같은 토큰이 라이트·다크 두 값을 갖는다. 컴포넌트 CSS는 토큰 한 번만 참조.
- 컴포넌트별 전용 토큰은 만들지 않는다. 예외: TopBar처럼 브랜드 색 분기가 강제되는 경우만.

### 3.2 토큰 값 표 (라이트 / 다크)

| 토큰 | Light | Dark | 사용처 |
|---|---|---|---|
| `--surface-page` | `#fbfbfb` | `#0f1115` | `body` 배경 |
| `--surface-card` | `#ffffff` | `#1a1d23` | 카드, 모달, sidebar |
| `--surface-elevated` | `#f4f4f4` | `#252830` | dropdown, popover, tooltip |
| `--surface-sunken` | `#f8f9fa` | `#0a0c10` | table `thead`, 부드러운 배경 영역 |
| `--surface-hover` | `#f1f3f5` | `#2d3038` | row hover, button hover |
| `--text-primary` | `#191c1e` | `#e6e8eb` | 본문 |
| `--text-secondary` | `#40484c` | `#b8bdc4` | label, 보조 텍스트 |
| `--text-muted` | `rgba(25,28,30,.6)` | `rgba(230,232,235,.6)` | 부가/덧붙임 정보 |
| `--text-on-accent` | `#ffffff` | `#ffffff` | 빨강·녹색·노랑 배지 위 텍스트 |
| `--border-subtle` | `rgba(25,28,30,.15)` | `rgba(230,232,235,.12)` | 카드 보더, divider |
| `--border-strong` | `rgba(25,28,30,.25)` | `rgba(230,232,235,.2)` | input 보더 |
| `--accent-primary` | `#d40511` | **`#d24852`** | DHL Red — 다크에선 채도 -25 (BK 2026-05-27) |
| `--accent-primary-soft` | `rgba(212,5,17,.10)` | `rgba(210,72,82,.18)` | 강조 hover 배경 |
| `--accent-warning` | `#ffcc00` | `#ffcc00` | DHL Yellow — 작은 액센트(아이콘/뱃지)만 사용. 큰 면적은 §6.3 헬퍼 참고 |
| `--accent-warning-soft` | `rgba(255,204,0,.95)` | `rgba(255,204,0,.18)` | TopBar 라이트 / 다크 분기 |
| `--tint-warning` | `#fff4d6` | `rgba(255,204,0,0.10)` | 노란 알림 카드 |
| `--tint-danger` | `#fdeaea` | `rgba(210,72,82,0.12)` | 빨간 경고 카드, validity hold row |
| `--tint-danger-hover` | `#fbdcdc` | `rgba(210,72,82,0.20)` | hold row hover |
| `--tint-success` | `#e9f7ef` | `rgba(106,188,131,0.12)` | 녹색 성공 노트 |
| `--tint-info` | `#eef4ff` | `rgba(94,143,214,0.12)` | 파란 정보 노트 |
| `--tint-neutral` | `#eef2f7` | `#252830` | 회색 강조 chip (≈ surface-elevated 다크) |

### 3.3 Status / Validity 다크 변형

원칙: hue 유지, **채도 -25 통일** (BK 2026-05-27 보정). 검정 배경 위 강채도 완화 + 인접 단계 hue 차이로 식별성 유지.

| 토큰 | Light | Dark (채도 -25) |
|---|---|---|
| `--status-out-of-stock` | `#d40511` | `#d24852` (accent-primary 와 통일) |
| `--status-critical` | `#ef4444` | `#dc7d7d` |
| `--status-warning` | `#f59e0b` | `#d6a83f` |
| `--status-watch` | `#fbbf24` | `#dcc468` |
| `--status-normal` | `#22c55e` | `#6abc83` |
| `--status-overstock` | `#6f42c1` | `#9c8acc` |
| `--validity-expired` | `#6b7280` | `#9ca3af` (무채색 — 유지) |
| `--validity-critical` | `#f97316` | `#d68b53` |
| `--validity-warning` | `#fbbf24` | `#dcc468` (status-watch 와 동일) |
| `--validity-normal` | `#22c55e` | `#6abc83` (status-normal 과 동일) |

### 3.4 TopBar 전용 토큰

| 토큰 | Light | Dark | 비고 |
|---|---|---|---|
| `--topbar-bg` | `rgba(255,204,0,.95)` (DHL Yellow) | `#1a1d23` (Dark Gray) | 결정 ⑦.C 참조 |
| `--topbar-text` | `#191c1e` | `#e6e8eb` | |
| `--topbar-accent-line` | `var(--accent-primary)` | `var(--accent-primary)` | 빨간 3px 하단선. `--accent-primary` 참조로 다크 보정 빨강 자동 정합 (BK 2026-05-27) |

### 3.5 다크 모드 컴포넌트 override (`[data-theme="dark"]` 블록)

`[data-theme="dark"]` 안에 별도 셀렉터 단위 override를 정의. 이유: 라이트의 의미색 rgba(α 0.04~0.08) 또는 진한 hex(`#15803d`, `#b45309` 등)가 검정 배경 위에서 안 보이는 부분을 보정. 토큰화하기엔 컴포넌트 특화여서 별도 override가 더 명확.

**범주**:
- Zone Detail **section-tile-*** 5종: α 0.04 → 0.18, border 강화
- **Alert chip active** (warning/info/danger): α 0.06~0.08 → 0.18
- **Alert modal header tint** (4종): α 0.05~0.07 → 0.12
- **Section detail alert item** (critical/warning): bg + border + 텍스트 밝은 색
- **Validity hold badge** / **SKU validity lot tag**: surface-elevated 배경 + 보조 텍스트
- **Status text 색 그룹별 묶음**: success(`#8be9a5`) / warning(`#ecc88a`) / info(`#9bc1f3`) / danger(`#f8b4b9`) — 약 35+ 셀렉터
- **password-reset-success-icon / alert-settings-banner / alert-settings-rule-card.is-dirty** 강조 박스
- **Neutral 요소**: section-detail-scan-chip, op-stats-kpi-sitewide, alert-settings-trigger-readonly icon, toggle-slider off

### 3.6 기존 `--aura-*` alias 매핑 (단계 9 deprecation 완료)

원래 별도 토큰으로 alias 유지 후 점진 제거를 계획했으나, 묶음 C 완료 후 단계 9에서 **일괄 제거 완료**. 아래 매핑은 history 기록.

| 기존 (`--aura-*`) | 신규 (`--*`) |
|---|---|
| `--aura-surface-low` | `--surface-page` |
| `--aura-surface-high` | `--surface-elevated` |
| `--aura-surface-highest` | `--surface-hover` |
| `--aura-text` | `--text-primary` |
| `--aura-text-variant` | `--text-secondary` |
| `--aura-text-muted` | `--text-muted` |
| `--aura-outline` | `--border-subtle` |
| `--aura-dhl-red` | `--accent-primary` |
| `--aura-dhl-red-soft` | `--accent-primary-soft` |
| `--aura-dhl-yellow` | `--accent-warning` |
| `--aura-dhl-yellow-soft` | `--accent-warning-soft` |

---

## 4. Bootstrap 5.3 통합 정책

### 4.1 활성화

```html
<html data-theme="dark" data-bs-theme="dark">
```

두 속성을 함께 토글. `data-bs-theme`는 Bootstrap 5.3의 200여 개 `--bs-*` 변수를 다크 값으로 자동 재정의 → `.btn` `.card` `.table` `.form-control` `.form-select` `.modal` `.dropdown-menu` `.pagination` `.input-group` `.list-group` `.alert` `.accordion` `.offcanvas` `.toast` `.nav-tabs` 등 즉시 다크화.

### 4.2 톤 정합 — AURA 토큰을 Bootstrap 변수에 정렬

`:root` 와 `[data-theme="dark"]` 블록 각각에서 Bootstrap 변수를 AURA 토큰으로 매핑:

| Bootstrap 변수 | AURA 토큰 매핑 |
|---|---|
| `--bs-body-bg` | `var(--surface-page)` |
| `--bs-body-color` | `var(--text-primary)` |
| `--bs-border-color` | `var(--border-subtle)` |
| `--bs-secondary-bg` | `var(--surface-elevated)` |
| `--bs-tertiary-bg` | `var(--surface-sunken)` |
| `--bs-emphasis-color` | `var(--text-primary)` |
| `--bs-secondary-color` | `var(--text-secondary)` |

이를 통해 Bootstrap 컴포넌트와 AURA 커스텀 컴포넌트가 **같은 surface 스케일**을 공유 → 시각적 패치워크 회피.

### 4.3 의미 색은 그대로 둠

`.btn-primary`, `.bg-danger`, `.text-success` 등 Bootstrap 의미 색은 다크에서도 그대로 사용 (브랜드/상태 의미 보존). AURA의 status/validity 토큰과 별도 채널.

---

## 5. 작업 단계 (단계 0~9)

각 단계는 "작업 → 검증" 쌍.

### 단계 0 — 디자인 토큰 카탈로그 확정 ✅

- 작업: 토큰 명명·라이트/다크 값 표 작성. (본 문서 §3)
- 검증: BK 컨펌. (완료)

### 단계 1 — `index.css` 변수 재구성 ✅

- 작업
  - `:root` 블록에 새 토큰 정의 + Bootstrap 변수 매핑.
  - `[data-theme="dark"]` 블록 추가, 다크 값 정의.
  - 기존 `--aura-*` 변수는 alias로 유지 (단계 9까지).
- 검증
  - 라이트 모드 회귀 0 (alias가 동일 값 반환).
  - DevTools에서 `<html data-theme="dark">` 수동 적용 시 body 배경이 다크로 바뀜.

### 단계 2 — 흰색·회색 하드코딩 치환 ✅

- 작업: `#fff` 82회, `#f8f9fa` `#f1f3f5` `#fafbfc` 등 약 200군데 → surface 토큰 치환.
- 검증: 라이트 모드 시각 회귀 0. 다크 모드 카드/모달 어두워짐.

### 단계 3 — Status / Validity 다크 변형 적용 ✅

- 작업: `[data-theme="dark"]` 블록에 §3.3 변형 값 추가. (BK 2026-05-27 채도 -25 통일)
- 검증: 6단계 status 배지가 다크 배경 위에서 식별 가능.

### 단계 4 — TopBar 다크 분기 ✅

- 작업: TopBar CSS 토큰화 (`--topbar-bg`, `--topbar-text`, `--topbar-accent-line`).
- 검증: 다크 모드에서 TopBar 어두운 그레이 + 빨간 선만 유지. accent-line은 `var(--accent-primary)` 참조로 다크 보정 빨강 자동 정합.

### 단계 5 — 테마 스토어 + 영속화 + 깜빡임 방지 ✅

- 작업
  - `appStore.setTheme(theme)` 추가 (`'light' | 'dark'`).
  - `localStorage['aura.theme']` 읽기/저장.
  - `document.documentElement`에 `data-theme` + `data-bs-theme` 양쪽 설정.
  - `index.html <head>` 인라인 스크립트로 mount 전 사전 적용.
- 검증: 새로고침 시 깜빡임 없음. 선택 모드 유지.

### 단계 6 — TopBar 토글 핸들러 실호출 교체 ✅

- 작업: placeholder `console.log` → `appStore.setTheme(...)` 호출. 아이콘 동적 (`dark_mode` ↔ `light_mode`).
- 검증: 클릭 즉시 전환. 아이콘 변경. 새로고침 후 유지.

### 단계 7 — Chart.js 테마 정합 ✅

- 작업
  - `ChartCanvas.js` 에 `applyChartDefaults(theme)` 추가 + `appStore.subscribe`로 theme 변경 감지.
  - 각 차트 페이지(Dashboard / SkuDetail / OperationalStats) 헬퍼 함수에 theme 분기 추가.
  - Chart 그리드 `color: '#f1f3f5'` 하드코딩 제거 → `Chart.defaults.borderColor` 자동 정합.
- 검증: 다크 모드에서 차트 라벨/축이 밝은 색, 데이터셋 색이 다크 톤으로 차분.

### 단계 8 — 페이지별 시각 회귀 점검 ✅ (묶음 C로 집중 진행)

BK 토글 후 발견된 잔여를 라운드별로 점진 보정:

| 라운드 | 내용 |
|---|---|
| C-1 | 다크 빨강 채도 -25 보정 (`#ef3340` → `#d24852`) |
| C-2 | status/validity 8개 일괄 보정 (채도 -25 통일) |
| C-3 | Chart 데이터셋 색 헬퍼 theme 분기 (Dashboard datalabel / SkuDetail trend overlay plugin / OperationalStats 도넛+FEFO+Consumption + Dashboard 노랑) |
| C-4 | tint 토큰 6개 + 14곳 치환 + divider 9곳 + JS inline 5곳 |
| C-5 | Zone Detail section-tile + Validity hold badge + Alert chip/modal-header + Section detail alert item 다크 override |
| C-6 | Status text 4그룹 (success/warning/info/danger) 묶음 override (약 35 셀렉터) |
| C-7 (크로스 체크) | divider hex 4종 추가 누락 (`#f1f3f5` 등 약 20곳) + status text 누락 셀렉터 23개 추가 + neutral 요소 4개 |

- 검증: 20+ 페이지를 다크 모드로 둘러봄. 잔여 항목은 §5 마지막에 기록.

### 단계 9 — alias 제거 ✅ (BK 컨펌 2026-05-27)

- 작업: 기존 `--aura-*` 변수 사용처(313회)를 신규 토큰으로 일괄 치환 후 alias 정의 삭제.
- 검증: 사용처 grep 0건. 라이트 모드 회귀 0.

### 페이지 시각 회귀 체크리스트

- [x] Dashboard
- [x] SKU List
- [x] SKU Detail
- [x] Zone Overview / Detail / Section Detail
- [x] Validity List / Modal
- [x] Alert List / Detail Modal / Alert Center
- [x] Operational Stats / Report
- [x] Users / Companies / Account
- [x] Login / 403 / 404 / Session Expired
- [x] Modal 다수 (Adjust Stock, New Inbound, Refill Request, Snapshot 등)
- [ ] Sim Page (Three.js scene 자체는 라이트=다크 동일 다크 톤, 의도된 디자인. PlotterScene.js `setClearColor(0x1a1d22)`)
- [ ] PermissionNotice toast (의도된 어두운 박스, 양 모드 동일)

---

## 6. 사용 가이드 (개발자 실전)

### 6.1 새 컴포넌트 작성 시 Do / Don't

**Do**
- 모든 색은 토큰으로: `background: var(--surface-card);`
- Bootstrap 클래스를 사용할 땐 의미 클래스 우선 (`.bg-danger`, `.text-success`).
- 카드/모달은 `--surface-card`, 그 위에 떠 있는 dropdown/popover는 `--surface-elevated`.
- 강조 알림 카드(warning/danger/success/info) 배경은 `var(--tint-*)`.

**Don't**
- ❌ hex 리터럴 직접 사용 (`background: #fff;`, `color: #15803d;`).
- ❌ 흰색/검정 하드코딩 (`color: white;`, `color: black;`).
- ❌ 다크 모드용 셀렉터를 컴포넌트마다 별도 작성. 토큰만 쓰면 자동 분기됨.
- ❌ 라이트 진한 의미색 텍스트(`#15803d`, `#b45309` 등)를 그대로 사용 — 다크에서 안 보임.

### 6.2 테마 토글 사용법

```js
import { appStore } from '@/store/appStore.js';

// 현재 테마 읽기
const { theme } = appStore.getState();   // 'light' | 'dark'

// 변경
appStore.setTheme('dark');

// 변경 구독 (Chart.js 등에서 사용)
const unsub = appStore.subscribe((state) => {
  // state.theme 활용
});
```

UI에서는 TopBar 우측 다크모드 버튼 클릭으로 토글. localStorage 키는 `aura.theme`.

### 6.3 Chart.js 페이지 패턴

페이지의 데이터셋 색 헬퍼에 theme 분기 추가:

```js
function getDhlYellow() {
  // Top Movement 막대 (큰 면적) — 다크에선 채도 -25 보정.
  // 작은 아이콘 액센트는 var(--accent-warning) 그대로 사용 (#ffcc00 brand 유지).
  return appStore.getState().theme === 'dark' ? '#caa83b' : '#ffcc00';
}
```

ChartCanvas 가 `theme` 변경 감지 시 `chart.data = data()` 재호출 → 헬퍼가 다시 호출되어 새 색 반영. canvas plugin 안에서는 매 그리기마다 fillStyle/strokeStyle 새로 set → 자동 정합.

```js
// canvas plugin 예
afterDatasetsDraw(chart, _args, opts) {
  const isDark = appStore.getState().theme === 'dark';
  ctx.fillStyle = isDark ? '#b8bdc4' : '#40484c';
  // ...
}
```

### 6.4 디버깅 — 다크에서 안 어두워지는 컴포넌트 찾기

1. DevTools에서 해당 요소 선택.
2. Computed → `background-color` / `color` 값 확인.
3. 값이 `rgb(255, 255, 255)` 같은 절대값이면 → 토큰 미사용. 토큰으로 치환.
4. 값이 진한 의미색 (예: `rgb(21, 128, 61)` 녹색) 이면 → 다크 배경 위에서 안 보일 수 있음. `[data-theme="dark"]` 블록에서 그 셀렉터의 color override 추가.
5. 값이 정상인데도 안 어두워지면 → `!important` 또는 더 깊은 셀렉터가 덮고 있음. specificity 확인.

---

## 7. 결정서 (ADR-style)

### 7.1 Context

AURA MVP는 단일 라이트 테마(DHL)로 출시되었고, TopBar에는 다크모드 토글 placeholder만 존재. `index.css`는 5,497줄, 색상 hex 417개 중 302개가 `--aura-*` 변수화. 흰색 하드코딩 82회 + 회색·파스텔 60회 잔존. Bootstrap 5.3.3 import 569회 사용. 시연 종료 후 정식 다크모드 도입 시점에 "장기 유지보수 자산화"를 우선 가치로 결정.

### 7.2 Decision

**하이브리드(CSS 변수 치환 주 + 다크 컴포넌트 override 보조) + Bootstrap 5.3 dark mode 병행 + semantic 토큰 재정비**.

세부:
1. 토큰 명명 체계를 의미 기반(`--surface-*`, `--text-*`, `--border-*`, `--accent-*`, `--tint-*`)으로 재정비.
2. `<html data-theme="dark" data-bs-theme="dark">` 동시 적용으로 Bootstrap 컴포넌트 자동 다크화.
3. AURA 토큰을 Bootstrap `--bs-*` 변수에 매핑하여 톤 정합.
4. 라이트/다크 2단 토글, 기본값 light, localStorage 영속화.
5. TopBar는 라이트=노랑, 다크=다크 그레이 + 빨간 하단선 (C안).
6. 다크 빨강은 채도 -25 (`#ef3340` → `#d24852`). status/validity 6+4 토큰도 같은 규칙으로 통일.
7. 라이트 의미색 rgba/hex가 다크에서 안 보이는 부분은 `[data-theme="dark"]` 컴포넌트 override로 보정 (status text 4그룹 묶음, tint 6 토큰, divider 일괄 치환 등).
8. Chart.js는 `Chart.defaults` 동적 갱신 + 페이지 헬퍼 theme 분기.
9. 단계 9에서 `--aura-*` alias 일괄 제거 (사용처 신규 토큰으로 치환).

### 7.3 Considered Alternatives

| 대안 | 요약 | 기각 사유 |
|---|---|---|
| A. CSS 변수 다크 오버라이드만 (Bootstrap dark OFF) | `[data-theme="dark"]` 블록 한 번에 모든 셀렉터 덮어쓰기 | Bootstrap modal/form-control/table이 흰 배경으로 잔존 → "흉내 다크". 569회 사용분이 모두 어색하게 떠다님 |
| B. CSS 변수 치환 + Bootstrap dark 병행 (semantic 토큰 재정비 없이) | 기존 `--aura-*` 이름 그대로 라이트/다크 두 값 부여 | 토큰 이름이 라이트 값을 암시(`-low`, `-high`)하여 다크 값과 의미 어긋남. 향후 혼란 |
| C. 풀 디자인 시스템 재정비 (light/dark/system 3단 + tokens.json + Storybook) | 디자인 토큰 파일 분리, Storybook 추가 | 도구 도입 비용 큼. 본 프로젝트 규모에 과잉 |
| D. 변수 치환 없이 dark 전용 오버라이드만 | 라이트 코드 무손상 | **두 진실** 발생. 향후 색 1개 바꿀 때 라이트·다크 동기화 부담 |
| E. system 자동 모드 포함 (3단) | OS `prefers-color-scheme` 감지 | 토글 UI가 3-state로 복잡. BK가 "키고/끄는 단순 버튼" 명시 → 의도적 제외 |
| F. TopBar 노랑 유지 (라이트=다크 동일) | 브랜드 정체성 100% | 강채도 노랑이 다크 배경 위에서 시각 부담. 다크모드 도입 목적(눈 피로 감소) 반감 |
| G. TopBar 어두운 머스타드 노랑 | hue 유지, 채도 ↓ | DHL 공식 브랜드 가이드(PMS 1235 고정) 위반 소지. 색 선정 디자인 비용 |
| H. 다크 빨강 명도만 ↓ (`#c1262f` 등) | 어두운 진한 빨강 | 다크 배경에서 가독성 손실. brand red는 darken보다 desaturate가 정석 |

### 7.4 Rationale

- **변수 치환의 손익분기점**: "다크에서 색 1개 바꾸는 두 번째 작업"이 발생하는 순간 오버라이드 방식은 라이트·다크 동기화 부담을 발생시킴. 본 프로젝트는 향후 1년 이상 유지 예정 → 변수 치환의 초기 비용을 회수하고도 남음.
- **Bootstrap dark 병행 가성비**: 569회 사용분이 한 줄 추가(`data-bs-theme="dark"`)로 자동 다크화.
- **semantic 토큰 재정비**: 본 작업 외에는 변수명을 일괄 변경할 자연스러운 기회가 다시 오지 않음. 도입 시점에 한 번에 정리.
- **2단 토글**: BK 명시 요청. 사용자가 모드 결정에 인지 부하를 들이지 않게 함.
- **TopBar C안**: 사이드바 로고가 DHL 브랜드를 계속 노출하므로 TopBar 노랑이 빠져도 브랜드 인지 손실 제한적.
- **채도 -25 보정**: BK 토글 검증 후 발견. 검정 배경 위 강채도(채도 85%+)는 시각 부담. 채도만 낮추고 hue/명도 유지 = brand 인식 유지 + 가독성 ↑ 동시 달성.
- **Status text 그룹 묶음 override**: 셀렉터별 분기보다 success/warning/info/danger 4그룹 묶음 셀렉터가 명료 + 추가 셀렉터 발견 시 그룹에 한 줄 추가만으로 정합.

### 7.5 Consequences

**얻는 것**
- 단일 진실(토큰)으로 라이트·다크 자동 정합. 향후 색 변경 1곳 수정.
- Bootstrap 569회 사용분 자동 다크화.
- 추가 테마(예: high-contrast) 도입 시 토큰 값만 1세트 추가하면 됨.
- 디자인 의도가 토큰 이름에 드러나 코드 가독성 ↑.
- tint 토큰 도입으로 알림 카드/노트/chip 일관 정합.

**감수하는 것**
- 단계 2 약 200군데, 단계 8(묶음 C) 약 120+ 보정 = 총 320+ 변경점. PR diff 큼.
- `system` 자동 모드 미지원 — OS 설정 변경 시 사용자가 수동 토글 필요.
- DHL 노란 TopBar가 다크 모드에선 사라져 브랜드 인상 다소 약화 (사이드바 로고로 보완).
- 다크 컴포넌트 override가 80+ 셀렉터에 분산 — 추후 신규 의미색 추가 시 dark 블록에도 추가 필요 (FAQ §8 디버깅 절차 활용).

### 7.6 Open Questions

(없음 — 묶음 C 완료 시점에 모두 결정됨)

---

## 8. FAQ / 트러블슈팅

**Q. Bootstrap의 `.bg-danger`, `.btn-primary` 등 의미 색은 왜 다크에서 안 바뀌나요?**
A. 의도된 동작. 의미 색(빨강=위험, 녹색=성공)은 양 모드에서 의미가 동일해야 하므로 그대로 유지됩니다.

**Q. 다크 모드에서 카드가 여전히 흰색입니다.**
A. 해당 카드 CSS가 hex 리터럴(`#fff`)을 직접 쓰고 있을 가능성. DevTools → Computed → `background-color` 확인 후 `var(--surface-card)`로 치환. §6.4 참고.

**Q. DHL 노란색이 다크 모드에선 왜 사라졌나요?**
A. 결정 ⑦.C 참조. 강채도 노랑이 다크 배경 위에서 눈 피로를 유발하여 다크 모드 본연의 가치(야간/장시간 사용)와 충돌. 사이드바 로고가 브랜드 인지를 계속 담당하며, TopBar의 빨간 하단선이 양 모드에서 시그니처를 유지.

**Q. `--accent-warning`(노랑) 토큰은 다크에서도 같은 값인데, 다크에서 사용해도 되나요?**
A. **작은 면적(아이콘, 뱃지, focus ring)만 OK**. **큰 배경 면적엔 금지**. 큰 면적 강조가 필요하면 `--accent-warning-soft`(다크에선 투명도 0.18) 또는 §6.3 패턴(Dashboard 노랑 헬퍼 theme 분기) 사용.

**Q. tint 토큰은 언제 쓰나요?**
A. 알림 카드/노트/chip 등 강조 배경. 예: `.new-inbound-note-warning { background: var(--tint-warning); }`. 라이트=파스텔, 다크=hue 보존 반투명. text 색은 라이트는 진한 의미색(예: `#b88300`)을 그대로 두고 다크 override 그룹에 셀렉터 추가.

**Q. 다크 모드에서 status 텍스트가 안 보입니다.**
A. 라이트 진한 의미 색(예: `#15803d` 녹색, `#b45309` 주황)이 다크 배경 위에서 검정에 가까워져 안 보임. `[data-theme="dark"]` 블록의 success/warning/info/danger 4그룹 중 해당 셀렉터 추가. §3.5 참조.

**Q. 새 페이지에서 Chart.js를 쓰는데 다크 모드 적용이 안 됩니다.**
A. §6.3 패턴 적용 누락. 페이지 헬퍼에 `appStore.getState().theme === 'dark' ? darkHex : lightHex` 분기 추가. ChartCanvas 가 theme 변경 시 자동 재호출.

**Q. system 모드(OS 자동 감지)는 안 만드나요?**
A. 현 시점에선 의도적으로 제외 (결정서 §7.3 E). 향후 사용자 요청이 명확해지면 별도 ADR로 도입 가능.

**Q. Three.js 씬(SimPage)도 다크 처리되나요?**
A. `PlotterScene.js`의 `setClearColor(0x1a1d22)` = 양 모드 동일 다크 톤 (의도된 디자인). 추가 처리 불필요.

**Q. PermissionNotice toast 박스가 라이트 모드에서 어두운 회색이에요. 이상한가요?**
A. 의도된 디자인. 라이트=다크 양 모드 어두운 toast로 일관. 토큰화 안 함.

**Q. 컴포넌트 JS 안에 inline style hex를 써도 되나요?**
A. **금지**. inline style은 `style="color: var(--text-muted);"` 형식으로 CSS 변수 직접 사용 가능 (브라우저 표준). 헬퍼 함수 또는 CSS 클래스로 옮기는 게 더 정석.

---

**문서 버전**: 2026-05-27 v2 (묶음 A/B/C 완료 + 단계 9 alias 제거 컨펌 반영).
