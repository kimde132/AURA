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
| 접근 방식 | **하이브리드** — 95% CSS 변수 치환 + 5% 다크 전용 오버라이드 |
| Bootstrap 처리 | **5.3 dark mode 병행** — `<html data-bs-theme="dark">` 동시 적용 |
| 토큰 재정비 | semantic 이름 체계로 신규 정의 (`--surface-*`, `--text-*`, `--border-*`, `--accent-*`). 기존 `--aura-*`는 alias로 유지 후 점진 deprecation |
| 모드 단수 | **2단 토글** (light / dark). 켜고/끄는 단순 버튼 |
| 첫 사용자 기본값 | **light** (회귀 0, 현행 유지) |
| 영속화 | `localStorage['aura-theme']`, lang 토글과 동일 패턴 |
| 깜빡임 방지 | `index.html <head>` 인라인 사전 적용 스크립트 |
| TopBar 다크 처리 | **C안 — 다크 그레이 surface + 빨간 하단선 유지**. 라이트는 노랑 그대로 |
| Chart.js | 테마 변경 이벤트 구독하여 `Chart.defaults.color` 동적 갱신 |

### 채택 이유 (3줄)

- 시간 무제한 조건에서 **장기 유지보수 비용 최소화**가 최선. 변수 치환은 초기 비용은 크지만 색 1개 바꾸려 라이트·다크 두 곳 동기화하는 부채를 발생시키지 않음.
- Bootstrap 컴포넌트 클래스 사용이 569회로 광범위 — 5.3 dark mode 병행 시 modal/form-control/table/pagination/badge가 **추가 작업 없이 자동 다크화**되어 가성비 압도적.
- 모드 단수는 단순 버튼(키고/끄기) 요구에 맞춰 2단 채택. `system` 자동 모드는 의도적으로 제외 (UX 단순성 우선).

---

## 2. 현황 측정 (작성 시점 기준)

| 항목 | 수치 |
|---|---|
| `index.css` 총 줄 수 | 5,497 |
| 색상 hex 리터럴 총 개수 | 417 |
| `var(--aura-*)` 사용 횟수 | 302 (변수화 완료분) |
| 흰색 하드코딩 `#fff` (background + color) | 약 82 |
| 회색·파스텔 하드코딩 (`#f8f9fa`, `#f1f3f5`, `#fafbfc`, `#fff4d6` …) | 약 60 |
| 의미 색 hex (status / severity / chart) | 약 40~50 |
| Bootstrap 컴포넌트 클래스 사용 (40개 컴포넌트 파일) | 569회 |

**해석**: 변수화는 절반 진행됨(302/417). 잔여 작업은 흰/회색·status hex의 토큰 치환에 집중. Bootstrap 의존도가 매우 높아 5.3 dark mode 병행이 비용 대비 가장 큰 효과.

---

## 3. 디자인 토큰 카탈로그

### 3.1 토큰 명명 규약

| 카테고리 | 접두어 | 역할 |
|---|---|---|
| Surface | `--surface-*` | 표면 (페이지 / 카드 / 모달 / hover) |
| Text | `--text-*` | 텍스트 (본문 / 보조 / muted / 강조 위) |
| Border | `--border-*` | 보더 (subtle / strong / focus) |
| Accent (Brand) | `--accent-*` | DHL 브랜드 — 빨강·노랑 |
| Status (Inventory) | `--status-*` | 6단계 재고 상태 (기존 유지) |
| Validity | `--validity-*` | 유효기간 상태 (기존 유지) |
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
| `--border-focus` | `var(--accent-primary)` | `var(--accent-primary)` | input focus ring |
| `--accent-primary` | `#d40511` | `#ef3340` | DHL Red — 다크에선 명도 ↑ (가독성) |
| `--accent-primary-soft` | `rgba(212,5,17,.10)` | `rgba(239,51,64,.18)` | 강조 hover 배경 |
| `--accent-warning` | `#ffcc00` | `#ffcc00` | DHL Yellow — 액센트로만 유지 (배경 면적엔 제한) |
| `--accent-warning-soft` | `rgba(255,204,0,.95)` | `rgba(255,204,0,.18)` | TopBar 라이트 / 다크 분기 |

### 3.3 Status / Validity 다크 변형

원칙: hue 유지, 다크에선 채도 약 10% ↓ / 명도 약 5% ↑. 6단계 식별 가능성 유지.

| 토큰 | Light | Dark |
|---|---|---|
| `--status-out-of-stock` | `#d40511` | `#ef3340` |
| `--status-critical` | `#ef4444` | `#f87171` |
| `--status-warning` | `#f59e0b` | `#fbbf24` |
| `--status-watch` | `#fbbf24` | `#fcd34d` |
| `--status-normal` | `#22c55e` | `#4ade80` |
| `--status-overstock` | `#6f42c1` | `#a78bfa` |
| `--validity-expired` | `#6b7280` | `#9ca3af` |
| `--validity-critical` | `#f97316` | `#fb923c` |
| `--validity-warning` | `#fbbf24` | `#fcd34d` |
| `--validity-normal` | `#22c55e` | `#4ade80` |

### 3.4 TopBar 전용 토큰 (라이트=노랑, 다크=다크 그레이)

| 토큰 | Light | Dark | 비고 |
|---|---|---|---|
| `--topbar-bg` | `rgba(255,204,0,.95)` (DHL Yellow) | `#1a1d23` (Dark Gray) | 결정 ⑦.C 참조 |
| `--topbar-text` | `#191c1e` | `#e6e8eb` | |
| `--topbar-accent-line` | `#d40511` | `#d40511` | 3px 빨간 하단선, 양 모드 동일 |

### 3.5 기존 `--aura-*` 변수 alias 매핑 (deprecation 계획)

기존 변수는 새 토큰의 alias로 1회성 정의. 코드 점진 치환 후 alias 제거.

| 기존 (`--aura-*`) | 신규 (`--*`) |
|---|---|
| `--aura-surface-low` | → `--surface-page` |
| `--aura-surface-high` | → `--surface-elevated` |
| `--aura-surface-highest` | → `--surface-hover` |
| `--aura-text` | → `--text-primary` |
| `--aura-text-variant` | → `--text-secondary` |
| `--aura-text-muted` | → `--text-muted` |
| `--aura-outline` | → `--border-subtle` |
| `--aura-dhl-red` | → `--accent-primary` |
| `--aura-dhl-red-soft` | → `--accent-primary-soft` |
| `--aura-dhl-yellow` | → `--accent-warning` |
| `--aura-dhl-yellow-soft` | → `--accent-warning-soft` |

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

각 단계는 "작업 → 검증" 쌍. 단계 완료 시 본 문서의 체크박스를 갱신.

### 단계 0 — 디자인 토큰 카탈로그 확정 ✅ (본 문서 §3)

- 작업: 토큰 명명·라이트/다크 값 표 작성.
- 검증: BK 컨펌. (완료)

### 단계 1 — `index.css` 변수 재구성 ⬜

- 작업
  - `:root` 블록에 새 토큰 정의.
  - `[data-theme="dark"]` 블록 추가, 다크 값 정의.
  - 기존 `--aura-*` 변수는 alias로 유지 (`--aura-surface-low: var(--surface-page);` 형식).
  - Bootstrap 변수 매핑 블록 추가 (§4.2 표).
- 검증
  - 라이트 모드에서 모든 페이지 픽셀 회귀 0 (alias가 동일 값 반환).
  - DevTools에서 `<html data-theme="dark">` 수동 적용 시 body 배경이 다크로 바뀌는지 확인.

### 단계 2 — 흰색·회색 하드코딩 치환 ⬜

- 작업: `index.css` 내 `#fff`, `#f8f9fa`, `#f1f3f5`, `#fafbfc` 등을 적절한 토큰으로 치환 (약 200군데).
- 분류 기준
  - 카드/모달 배경 → `--surface-card`
  - dropdown/popover → `--surface-elevated`
  - table thead, 부드러운 영역 → `--surface-sunken`
  - hover state → `--surface-hover`
- 검증: 라이트 모드 시각 회귀 0. 다크 모드 카드/모달이 어두워짐.

### 단계 3 — Status / Validity 다크 변형 적용 ⬜

- 작업: `[data-theme="dark"]` 블록에 §3.3 변형 값 추가.
- 검증: 6단계 status 배지가 다크 배경 위에서 식별 가능 (인접 단계와 구분 OK).

### 단계 4 — TopBar 다크 분기 ⬜

- 작업
  - TopBar CSS를 `--topbar-bg`, `--topbar-text`, `--topbar-accent-line` 토큰으로 전환.
  - 라이트=노랑, 다크=`#1a1d23`. 빨간 하단선은 양 모드 동일.
- 검증: 다크 모드에서 TopBar가 어두운 그레이 + 빨간 선만 유지. 텍스트 가독성 OK.

### 단계 5 — 테마 스토어 + 영속화 + 깜빡임 방지 ⬜

- 작업
  - `appStore.setTheme(theme)` 추가 (`'light' | 'dark'`).
  - `localStorage['aura-theme']` 읽기/저장.
  - `document.documentElement`에 `data-theme` + `data-bs-theme` 양쪽 설정.
  - `index.html <head>` 안 인라인 스크립트로 mount 전 사전 적용:
    ```html
    <script>
      (function(){
        var t = localStorage.getItem('aura-theme') || 'light';
        document.documentElement.setAttribute('data-theme', t);
        document.documentElement.setAttribute('data-bs-theme', t);
      })();
    </script>
    ```
- 검증: 새로고침 시 깜빡임 없음. 선택 모드 유지.

### 단계 6 — TopBar 토글 핸들러 실호출 교체 ⬜

- 작업: [TopBar.js:288-292](frontend/src/components/common/Layout/TopBar.js#L288-L292)의 placeholder `console.log`를 `appStore.setTheme(...)` 호출로 교체. 아이콘 동적 변경 (`dark_mode` ↔ `light_mode`).
- 검증: 클릭 즉시 전환. 아이콘 변경. 새로고침 후 유지.

### 단계 7 — Chart.js 테마 정합 ⬜

- 작업
  - `appStore.subscribe`로 테마 변경 감지.
  - `Chart.defaults.color`, `Chart.defaults.borderColor` 동적 갱신.
  - 마운트된 모든 차트 instance에 `chart.update()` 트리거.
- 영향 페이지: Dashboard(Top Movement), SkuDetail, OperationalStats, ZoneDetail 등 차트 사용 페이지.
- 검증: 다크 모드에서 차트 라벨/축이 밝은 색으로 보임.

### 단계 8 — 페이지별 시각 회귀 점검 ⬜

20+ 페이지를 다크 모드로 한 번씩 둘러보고 깨진 부분 보정.

체크리스트
- [ ] Dashboard
- [ ] SKU List
- [ ] SKU Detail
- [ ] Zone Overview / Detail / Section Detail
- [ ] Validity List / Modal
- [ ] Alert List / Detail Modal / Alert Center
- [ ] Operational Stats / Report
- [ ] Sim Page (Three.js scene 배경 별도 — PlotterScene.js)
- [ ] Users / Companies / Account
- [ ] Login / 403 / 404 / Session Expired
- [ ] Modal 다수 (Adjust Stock, New Inbound, Refill Request, Snapshot 등)

### 단계 9 — alias 제거 (선택, deprecation 완료 후) ⬜

- 작업: 기존 `--aura-*` 사용처를 grep으로 확인 후 모두 신규 토큰으로 치환되었으면 alias 정의 삭제.
- 검증: 사용처 0. 라이트 모드 회귀 0.

---

## 6. 사용 가이드 (개발자 실전)

### 6.1 새 컴포넌트 작성 시 Do / Don't

**Do**
- 모든 색은 토큰으로: `background: var(--surface-card);`
- Bootstrap 클래스를 사용할 땐 의미 클래스 우선 (`.bg-danger`, `.text-success`).
- 카드/모달은 `--surface-card`, 그 위에 떠 있는 dropdown/popover는 `--surface-elevated`.

**Don't**
- ❌ hex 리터럴 직접 사용 (`background: #fff;`).
- ❌ 흰색/검정 하드코딩 (`color: white;`, `color: black;`).
- ❌ 다크 모드용 셀렉터를 컴포넌트마다 별도 작성 (`[data-theme="dark"] .my-card { ... }`). 토큰만 쓰면 자동 분기됨.
- ❌ 컴포넌트별 전용 토큰 추가 (기존 surface 스케일로 충분).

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

UI에서는 TopBar 우측 다크모드 버튼 클릭으로 토글. localStorage 키는 `aura-theme`.

### 6.3 Chart.js 페이지 패턴

```js
import { Chart } from 'chart.js';
import { appStore } from '@/store/appStore.js';

function applyChartTheme() {
  const isDark = appStore.getState().theme === 'dark';
  Chart.defaults.color       = isDark ? '#e6e8eb' : '#191c1e';
  Chart.defaults.borderColor = isDark ? 'rgba(230,232,235,.12)' : 'rgba(25,28,30,.15)';
  // 마운트된 차트 인스턴스가 있다면 update()
}

// 페이지 mount 시
applyChartTheme();
const unsub = appStore.subscribe(applyChartTheme);
// unmount 시 unsub() 호출
```

### 6.4 디버깅 — 다크에서 안 어두워지는 컴포넌트 찾기

1. DevTools에서 해당 요소 선택.
2. Computed → `background-color` / `color` 값 확인.
3. 값이 `rgb(255, 255, 255)` 같은 절대값이면 → 토큰 미사용. 토큰으로 치환.
4. 값이 정상인데도 안 어두워지면 → `!important` 또는 더 깊은 셀렉터가 덮고 있음. specificity 확인.

---

## 7. 결정서 (ADR-style)

### 7.1 Context

AURA MVP는 단일 라이트 테마(DHL)로 출시되었고, TopBar에는 다크모드 토글 placeholder만 존재 ([TopBar.js:234](frontend/src/components/common/Layout/TopBar.js#L234)). `index.css`는 5,497줄, 색상 hex 417개 중 302개가 `--aura-*` 변수화되어 있으나 흰색 하드코딩 82회 + 회색·파스텔 60회가 잔존. Bootstrap 5.3.3이 import되어 있고 569회 사용. 시연 종료 후 정식 다크모드 도입 시점에 "장기 유지보수 자산화"를 우선 가치로 결정.

### 7.2 Decision

**하이브리드(95% 변수 치환 + 5% 다크 전용 오버라이드) + Bootstrap 5.3 dark mode 병행 + semantic 토큰 재정비**.

세부:
1. 토큰 명명 체계를 의미 기반(`--surface-*`, `--text-*`, `--border-*`, `--accent-*`)으로 재정비. 기존 `--aura-*`는 alias로 유지 후 점진 deprecation.
2. `<html data-theme="dark" data-bs-theme="dark">` 동시 적용으로 Bootstrap 컴포넌트 자동 다크화.
3. AURA 토큰을 Bootstrap `--bs-*` 변수에 매핑하여 톤 정합.
4. 라이트/다크 2단 토글, 기본값 light, localStorage 영속화.
5. TopBar는 라이트=노랑, 다크=다크 그레이 + 빨간 하단선 (C안).

### 7.3 Considered Alternatives

| 대안 | 요약 | 기각 사유 |
|---|---|---|
| A. CSS 변수 다크 오버라이드만 (Bootstrap dark OFF) | `[data-theme="dark"]` 블록 한 번에 모든 셀렉터 덮어쓰기 | Bootstrap modal/form-control/table이 흰 배경으로 잔존 → "흉내 다크". 569회 사용분이 모두 어색하게 떠다님 |
| B. CSS 변수 치환 + Bootstrap dark 병행 (semantic 토큰 재정비 없이) | 기존 `--aura-*` 이름 그대로 라이트/다크 두 값 부여 | 토큰 이름이 라이트 값을 암시(`-low`, `-high`)하여 다크 값과 의미 어긋남. 향후 혼란 |
| C. 풀 디자인 시스템 재정비 (light/dark/system 3단 + tokens.json + Storybook) | 디자인 토큰 파일 분리, Storybook 추가 | 도구 도입 비용 큼. 본 프로젝트 규모에 과잉 |
| D. 변수 치환 없이 dark 전용 오버라이드만 | 라이트 코드 무손상 | **두 진실** 발생. 향후 색 1개 바꿀 때 라이트·다크 동기화 부담. 신규 컴포넌트마다 다크 추가 강제 |
| E. system 자동 모드 포함 (3단) | OS `prefers-color-scheme` 감지 | 토글 UI가 3-state로 복잡. BK가 "키고/끄는 단순 버튼" 명시 → 의도적 제외 |
| F. TopBar 노랑 유지 (라이트=다크 동일) | 브랜드 정체성 100% | 강채도 노랑이 다크 배경 위에서 시각 부담. 다크모드 도입 목적(눈 피로 감소) 반감 |
| G. TopBar 어두운 머스타드 노랑 | hue 유지, 채도 ↓ | DHL 공식 브랜드 가이드(PMS 1235 고정) 위반 소지. 색 선정 디자인 비용 |

### 7.4 Rationale

- **변수 치환의 손익분기점**: "다크에서 색 1개 바꾸는 두 번째 작업"이 발생하는 순간 오버라이드 방식은 라이트·다크 동기화 부담을 발생시킴. 본 프로젝트는 향후 1년 이상 유지 예정 → 변수 치환의 초기 비용을 회수하고도 남음.
- **Bootstrap dark 병행 가성비**: 569회 사용분이 한 줄 추가(`data-bs-theme="dark"`)로 자동 다크화. 안 켜는 경우 modal/form-control이 라이트로 남아 다크 페이지 위에 흰 사각형이 떠다니는 결과 — 사실상 안 켤 이유가 없음.
- **semantic 토큰 재정비**: 본 작업 외에는 변수명을 일괄 변경할 자연스러운 기회가 다시 오지 않음. 도입 시점에 한 번에 정리.
- **2단 토글**: BK 명시 요청. 사용자가 모드 결정에 인지 부하를 들이지 않게 함. system 모드는 향후 사용자 요청이 명확해지면 별도 ADR로 도입 가능.
- **TopBar C안**: 사이드바 로고가 DHL 브랜드를 계속 노출하므로 TopBar 노랑이 빠져도 브랜드 인지 손실 제한적. 빨간 하단선이 양 모드 시그니처로 통일.

### 7.5 Consequences

**얻는 것**
- 단일 진실(토큰)으로 라이트·다크 자동 정합. 향후 색 변경 1곳 수정.
- Bootstrap 569회 사용분 자동 다크화.
- 추가 테마(예: high-contrast) 도입 시 토큰 값만 1세트 추가하면 됨.
- 디자인 의도가 토큰 이름에 드러나 코드 가독성 ↑.

**감수하는 것**
- 단계 2(흰색·회색 토큰 치환) 약 200군데 작업, diff 큼. PR 리뷰 부담.
- 단계 8(페이지별 시각 회귀) 20+ 페이지 점검 필요.
- `system` 자동 모드 미지원 — OS 설정 변경 시 사용자가 수동 토글 필요.
- DHL 노란 TopBar가 다크 모드에선 사라져 브랜드 인상 다소 약화 (사이드바 로고로 보완).

### 7.6 Open Questions

(없음 — 본 작성 시점에 모두 결정됨)

---

## 8. FAQ / 트러블슈팅

**Q. Bootstrap의 `.bg-danger`, `.btn-primary` 등 의미 색은 왜 다크에서 안 바뀌나요?**
A. 의도된 동작입니다. 의미 색(빨강=위험, 녹색=성공)은 양 모드에서 의미가 동일해야 하므로 그대로 유지됩니다. 다크 배경 위에서도 충분히 식별 가능합니다.

**Q. 다크 모드에서 카드가 여전히 흰색입니다.**
A. 해당 카드 CSS가 hex 리터럴(`#fff`)을 직접 쓰고 있을 가능성이 높습니다. DevTools → Computed → `background-color` 확인 후 `var(--surface-card)`로 치환하세요. §6.4 디버깅 절차 참고.

**Q. DHL 노란색이 다크 모드에선 왜 사라졌나요?**
A. 결정 ⑦.C 참조. 강채도 노랑이 다크 배경 위에서 눈 피로를 유발하여 다크 모드 본연의 가치(야간/장시간 사용)와 충돌합니다. 사이드바 로고가 브랜드 인지를 계속 담당하며, TopBar의 빨간 하단선이 양 모드에서 시그니처를 유지합니다.

**Q. `--accent-warning`(노랑) 토큰은 다크에서도 같은 값인데, 다크에서 사용해도 되나요?**
A. 액센트(작은 면적: 아이콘, 뱃지, focus ring)로는 OK. **큰 배경 면적엔 금지**. 큰 면적 강조가 필요하면 `--accent-warning-soft`(다크에선 투명도 0.18)를 사용하세요.

**Q. 새 페이지에서 Chart.js를 쓰는데 다크 모드 적용이 안 됩니다.**
A. §6.3 패턴 적용 누락. 페이지 mount 시 `applyChartTheme()` 호출 + `appStore.subscribe`로 변경 구독해야 합니다.

**Q. 알림 토스트가 다크에서 가독성이 떨어집니다.**
A. `.aura-toast`의 `background: #fff`가 토큰 치환 누락된 케이스일 수 있음. 단계 2 작업 시 우선 확인 대상.

**Q. system 모드(OS 자동 감지)는 안 만드나요?**
A. 현 시점에선 의도적으로 제외 (결정서 §7.3 E 참조). 향후 사용자 요청이 명확해지면 별도 ADR로 도입 가능.

**Q. Three.js 씬(SimPage)도 다크 처리되나요?**
A. CSS 토큰과 무관한 3D scene 배경이므로 별도 처리 필요. PlotterScene.js의 `scene.background` 색을 테마 변경에 맞춰 동적 갱신해야 함 (단계 8 점검 대상).

---

**문서 버전**: 2026-05-27 초안. 단계 1~9 진행 시 본 문서의 체크박스 갱신.
