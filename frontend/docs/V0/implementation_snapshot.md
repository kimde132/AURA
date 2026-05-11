# Frontend V1 구현 스냅샷 (2026-05-03 기준)

> 이 문서는 Bootstrap 기반 V2 재구현에 앞서, **Tailwind CSS 기반 V1 프로토타입**의 폴더 구조, 기술 스택, 인프라, 페이지 구현 상태를 동결(freeze)해 둔 참조용 스냅샷입니다.
>
> V1 코드 자체는 정리/삭제될 예정이므로, V2에서 재사용할 로직과 화면 설계 의도를 잃지 않도록 본 문서를 기준 자료로 사용합니다.

---

## 1. 한 줄 요약

- **단계**: 정적 프로토타입 (UI 셸 완성, 백엔드 연동 0%, 모든 데이터는 컴포넌트 내부 하드코딩)
- **빌드**: Vite 6 SPA, 자체 해시 라우터 + Pub/Sub 스토어 + ko/en i18n
- **스타일**: Tailwind CSS 4 + 커스텀 디자인 토큰(`default` / `dhl` 두 테마)
- **화면**: 11개 라우트 등록 + 1개 미등록 컴포넌트(`plotter-queue`)

---

## 2. 폴더 구조

```
frontend/
├── docs/                           # 설계 문서 (와이어프레임 / IA / 데이터 명세)
│   ├── V1/                         # ← 본 스냅샷 + 구버전 명세
│   ├── screens_wireframe/          # PNG 와이어프레임 11종
│   ├── role_based_ia.md
│   ├── page_feature_outline.md
│   ├── page_layout_outline.md
│   ├── page_data_requirements.md (+ checklist)
│   ├── pending_design_decisions.md
│   ├── implementation_status.md
│   └── data_specification.md
├── public/images/wireframes/       # default / dhl 두 테마 와이어프레임 미러링
├── src/
│   ├── main.js                     # 진입점 + 전역 이벤트 위임 (theme/lang/login/sidebar 등)
│   ├── index.css                   # Tailwind 4 진입 + 커스텀 토큰 정의
│   ├── core/
│   │   ├── router.js               # 해시 기반 SPA 라우터 + 인증 가드 + 쿼리파람
│   │   └── i18n.js                 # ko/en 단일 파일 사전 (~500줄)
│   ├── store/index.js              # 단일 인스턴스 Pub/Sub 스토어
│   ├── components/
│   │   ├── common/layout.js        # Sidebar + TopBar + 알림 드롭다운
│   │   └── feature/                # 13개 화면 컴포넌트
│   └── utils/utils.ts
├── package.json
├── vite.config.js
├── tsconfig.json
├── capture.cjs                     # Puppeteer 기반 화면 캡처 자동화
├── test_theme.cjs                  # 테마 토글 시각 검증 스크립트
└── .env.example
```

---

## 3. 기술 스택 / 라이브러리

### 3.1 런타임 / 빌드
| 분류 | 항목 | 버전 | 용도 |
|---|---|---|---|
| 빌드 | Vite | ^6.2.0 | 개발 서버(`vite --port=3000`) + 프로덕션 번들 |
| 모듈 | ESM (`"type": "module"`) | – | 모든 소스가 ESM |
| 타입 | TypeScript 설정 | – | `tsconfig.json` 존재하나 실사용은 `utils/utils.ts` 1개뿐 |

### 3.2 UI / 스타일링
| 항목 | 버전 | 비고 |
|---|---|---|
| Tailwind CSS | ^4.1.14 | `@tailwindcss/vite` 플러그인 사용 |
| `clsx`, `tailwind-merge` | ^2.1.1 / ^3.5.0 | 조건부 클래스 머지 (현 코드에서는 활용 미미) |
| Material Symbols | (CDN) | `<span class="material-symbols-outlined">` 형태로 직접 사용 |
| autoprefixer | ^10.4.21 | PostCSS 호환용 |

### 3.3 부가 의존성 (현재 미사용 또는 보조용)
| 항목 | 역할 |
|---|---|
| `express` ^4.21.2 | (구) 정적 서빙용으로 추정, 현재 진입점 없음 |
| `puppeteer` ^24.42.0 | `capture.cjs` / `test_theme.cjs` 스크립트 자동화 |
| `@google/genai` ^1.29.0 | (잔재) 사용처 없음 — V2에서 제거 후보 |
| `dotenv` ^17.2.3 | 캡처 스크립트용 |

### 3.4 백엔드 / 외부 통신
- **API 호출 코드 0건** — `fetch`/`axios`/`XHR` 사용처 없음
- `.env.example`에 base URL 등 정의 없음
- 모든 데이터는 각 feature 컴포넌트 내부에 하드코딩된 더미 상수

---

## 4. 인프라 / 동작 구조

### 4.1 진입 흐름
```
index.html (#root)
  └─ src/main.js
      ├─ store 초기화 (localStorage에서 theme/auth_token 복원)
      ├─ i18n 초기화 (localStorage에서 lang 복원, 기본 ko)
      ├─ document#root에 click/submit 위임 리스너 부착
      ├─ initLayoutEvents() (사이드바 토글, 알림 드롭다운)
      └─ router.init() → handleRoute()
```

### 4.2 라우팅 (`src/core/router.js`)
- **해시 기반 SPA 라우터** (`#dashboard`, `#area-detail?zone=A` 등)
- `routes` 객체에 페이지별 `titleKey`, `render`, `depth`, `parent` 메타데이터 저장
- **인증 가드**: 미로그인 → `login`, 로그인된 상태에서 `login` 접근 → `dashboard`
- **쿼리 파라미터**: `URLSearchParams`로 파싱하여 `render(params)`에 전달
- 페이지에 `init` 함수가 있으면 `setTimeout(0)`으로 후처리 호출

### 4.3 상태 관리 (`src/store/index.js`)
- 단일 `Store` 인스턴스, Pub/Sub 패턴
- 관리 필드: `isPlotterScanning`, `scanningZone`, `theme`, `isAuthenticated`, `user`, `notifications`
- `localStorage` 영속: `app_theme`, `app_lang`, `auth_token`

### 4.4 i18n (`src/core/i18n.js`)
- ko/en 사전이 단일 파일에 인라인 (~500줄)
- `i18n.setLocale(lang)` → `notify()` → router가 `handleRoute()` 재실행으로 전체 리렌더
- `t(key)` 헬퍼로 컴포넌트에서 호출

### 4.5 테마
- `default` / `dhl` 토글 → `<body>`에 `theme-dhl` 클래스 추가/제거
- 와이어프레임도 두 테마별로 `public/images/wireframes/{default,dhl}/` 분리 보관

### 4.6 렌더링 모델
- **무프레임워크 / Template Literal 기반**: 각 view 함수가 HTML 문자열을 반환 → `root.innerHTML = ...`로 전체 교체
- 부분 리렌더링 메커니즘 없음 (state 변경 시 라우트 재호출로 전체 다시 그림)
- 이벤트는 `document#root`에 위임 + `data-action` 속성으로 분기

### 4.7 인증
- **Mock 인증만 존재**: `admin@system.com` + 임의 password → `localStorage.setItem('auth_token', 'mock-token')`
- 토큰 검증, 만료, refresh 로직 없음

---

## 5. 페이지별 구현 현황

| # | 라우트 | 파일 (라인) | 깊이 | UI | 더미 데이터 | 동적 상호작용 | API |
|---|---|---|---|---|---|---|---|
| 1 | `login` | `feature/login.js` (71) | 0 | ✅ | – | mock 인증 폼 | ❌ |
| 2 | `dashboard` | `feature/dashboard.js` (216) | 1 | ✅ | ✅ KPI/알림/구역 카드 | Before/After 모달 | ❌ |
| 3 | `inventory` | `feature/inventory.js` (183) | 1 | ✅ | ✅ 4건 SKU | `currentFilters` 변수만 선언, 핸들러 미구현 | ❌ |
| 4 | `expiry-tracking` | `feature/expiry-tracking.js` (130) | 1 | ✅ | ✅ | 정적 | ❌ |
| 5 | `motion-analysis` | `feature/motion-analysis.js` (245) | 1 | ✅ | ✅ | 정적 | ❌ |
| 6 | `motion-analysis-logs` | `feature/motion-analysis-logs.js` (78) | 2 | ✅ | ✅ | – | ❌ |
| 7 | `stats-comprehensive` | `feature/stats-comprehensive.js` (237) | 1 | ✅ | ✅ | – | ❌ |
| 8 | `stats-kpi` | `feature/stats-kpi.js` (226) | 1 | ✅ | ✅ | – | ❌ |
| 9 | `stats-ai` | `feature/stats-ai.js` (312) | 1 | ✅ | ✅ | – | ❌ |
| 10 | `area-detail` | `feature/area-detail.js` (188) | 2 | ✅ | ✅ zone 파라미터 수신 | – | ❌ |
| 11 | `logs` | `feature/logs.js` (126) | 1 | ✅ | ✅ | 카테고리 필터 UI만 | ❌ |
| – | (미등록) `plotter-queue` | `feature/plotter-queue.js` (98) | – | ⚠️ 작성됨, 라우터 등록 안됨 | ✅ | – | ❌ |

### 설계 대비 미구현 항목
- **Alerts 전용 페이지** — TopBar 드롭다운으로만 노출
- **Account / Permission 관리**
- **Inventory SKU 상세, Section 상세** (와이어프레임에는 존재)

---

## 6. 공통 기능 / 레이아웃 (가장 재사용도 높은 부분)

`src/components/common/layout.js` (245줄)에 집약. **V2에서도 핵심 인터랙션 로직과 정보구조는 그대로 가져갈 가치가 큼.**

| 기능 | 위치 | 비고 |
|---|---|---|
| Sidebar 메뉴 (6 그룹, Stats 서브메뉴) | `renderSidebar()` | 활성 강조, 서브메뉴 expand/collapse |
| TopBar (제목/breadcrumb/뒤로가기) | `renderTopBar()` | depth=2일 때 breadcrumb |
| 알림 드롭다운 (unread badge, mark all read) | `renderTopBar()` + `initLayoutEvents()` | store와 양방향 연동 |
| 테마 토글 버튼 | TopBar | `data-action="toggle-theme"` |
| 언어 토글 (ko/en 메뉴) | TopBar | `data-action="toggle-lang-menu"` |
| 모바일 사이드바 오버레이 + 토글 | `initLayoutEvents()` | `md:` 분기점 768px |
| 인증 가드 | `core/router.js` | – |
| 플로터 시뮬레이션 (5초 스캔 플래그) | `main.js` | – |

---

## 7. V2 마이그레이션을 위한 자산 분류

| 자산 | V2에서의 처리 권장 | 이유 |
|---|---|---|
| `core/router.js` | **그대로 이식 가능** | 프레임워크 비종속, Bootstrap과 무관 |
| `core/i18n.js` | **그대로 이식 가능** | 사전 데이터만 그대로 가져오기 |
| `store/index.js` | **그대로 이식 가능** | Pub/Sub 코드는 스타일과 독립 |
| `main.js` 이벤트 위임 구조 | **구조 유지, 셀렉터/클래스만 수정** | `data-action` 패턴 그대로 활용 |
| `components/common/layout.js` | **로직 유지, HTML/클래스 전면 재작성** | Tailwind utility → Bootstrap 컴포넌트 |
| `components/feature/*.js` | **HTML 전면 재작성, 더미 데이터/i18n 키만 추출 재사용** | 모든 줄에 Tailwind 클래스 박혀 있음 |
| `index.css` 디자인 토큰 | **재정의 필요** | Bootstrap의 CSS 변수/SCSS 변수 체계로 변환 |
| `default` / `dhl` 두 테마 시스템 | **유지** | Bootstrap 변수 오버라이드 + body class 토글 |
| `public/images/wireframes/` | **유지** | 디자인 레퍼런스 |
| `docs/` 전체 | **유지** | 설계서 / 와이어프레임 / IA |
| `@google/genai`, `express` 의존성 | **제거** | 사용처 없음 |
| `puppeteer` + `capture.cjs` | **유지 (선택)** | 회귀 시각 검증 자동화 |
| `clsx`, `tailwind-merge` | **제거** | Bootstrap에선 불필요 |

---

## 8. V1 스냅샷 동결 시점

- **날짜**: 2026-05-03
- **브랜치**: `feature/fe-layout-setup`
- **마지막 커밋**: `91d6334 docs: 와이어프레임 이미지 기반 화면 설계 문서 작성`
- **번들 빌드 검증 여부**: 본 스냅샷 시점에 별도 빌드/실행 검증은 수행하지 않음 (코드 정적 분석 기반)
