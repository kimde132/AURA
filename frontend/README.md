# AURA Inventory — Frontend

병원·물류창고 환경의 AI 비전 기반 지능형 재고 자율 운영 시스템의 웹 대시보드.
Vanilla JS SPA 로, 카메라 스캔 결과를 실시간 push 받아 SKU 현황·유통기한(FEFO)·운영 통계를 시각화합니다.

루트 프로젝트 개요는 [상위 README](../README.md) 참조.

---

## 기술 스택

| 분류 | 사용 |
|---|---|
| 빌드 | Vite 6 |
| 코어 | Vanilla JS (모듈), ES2022 |
| UI | Bootstrap 5.3, Material Symbols, Chart.js 4 |
| 실시간 | Socket.io Client 4 |
| 기타 | html2pdf.js, clsx, Popper |

---

## 프로젝트 구조

```text
frontend/
├─ src/
│  ├─ main.js                ← 진입점 (router init)
│  ├─ index.css              ← 전역 CSS (Bootstrap override + 컴포넌트 CSS)
│  ├─ api/                   ← 도메인 API 어댑터 (mock ↔ 실 BE 분기)
│  ├─ components/            ← 페이지·모달·공통 컴포넌트
│  │  ├─ auth/               ← 로그인 / 비밀번호 리셋
│  │  ├─ common/             ← Layout (Sidebar/TopBar) · AlertCenter
│  │  ├─ dashboard/          ← 01 대시보드
│  │  ├─ inventory/          ← 02 SKU 목록 / 상세 / 입고 / 보충
│  │  ├─ zone/               ← 03 Zone / Section Detail / SnapshotModal
│  │  ├─ validity/           ← 04 유통기한 추적
│  │  ├─ operationalStats/   ← 05 운영 통계 + 리포트 PDF
│  │  ├─ alerts/             ← 06 알림 목록
│  │  ├─ alertSettings/      ← 07 알림 설정
│  │  ├─ users/              ← 08 사용자 관리 (super_admin/ops)
│  │  └─ account/            ← 09 내 계정 / 비밀번호 변경
│  ├─ constants/             ← 라우트 / 메뉴 / 역할 / 색상
│  ├─ core/                  ← router · http · i18n · socket · createStore · format · normalize
│  ├─ mocks/                 ← 도메인별 mock 데이터 (실 BE 응답 envelope 미러)
│  ├─ store/                 ← 도메인 store (createStore 패턴, Zustand-like)
│  └─ utils/                 ← statusDisplay · alertDisplay · forecast 등
├─ docs/                     ← 설계·명세·아키텍처·와이어프레임 (인덱스: docs/README.md)
├─ .env.example              ← 환경 변수 템플릿
├─ index.html
└─ package.json
```

---

## 실행 방법

### 요구사항

- Node 20+ / npm 10+
- 모던 브라우저 (Chromium 계열 권장)

### 첫 실행

```bash
cd frontend
npm install
cp .env.example .env.local   # 필요 시 값 수정
npm run dev                  # http://localhost:3000
```

### 스크립트

| 명령 | 설명 |
|---|---|
| `npm run dev` | 개발 서버 (port 3000, host 0.0.0.0). HMR 지원 |
| `npm run build` | 운영 빌드 → `dist/` 산출 |
| `npm run preview` | `dist/` 산출물 로컬 미리보기 |
| `npm run clean` | `dist/` 제거 |

---

## 환경 변수 (.env.example)

| 변수 | 기본 | 설명 |
|---|---|---|
| `VITE_USE_MOCK` | `true` | `'false'` 가 아니면 mock 모드. dev 안전 기본값. 운영 빌드는 `.env.production` 에 `false` 박을 것 |
| `VITE_API_BASE_URL` | `https://k14s302.p.ssafy.io/api/v1` | 실 API base. mock 모드에선 무시 |

`.env.local` 은 git 추적 제외 (`.env.example` 만 추적).

---

## 모드 분기 — Mock vs 실 BE

| 모드 | 토글 | 동작 |
|---|---|---|
| **Mock (기본)** | `VITE_USE_MOCK=true` (또는 미설정) | `src/mocks/*` 의 시드 데이터로 동작. DB seed 무관 시연 가능. 실 BE 응답 envelope 미러 |
| **실 BE** | `VITE_USE_MOCK=false` | `VITE_API_BASE_URL` 로 실 호출. Accept-Language 헤더로 lang 협상, 401/403 자동 로그아웃 |

일부 도메인은 BE 미준비로 강제 mock 유지 (`*_BACKEND_READY=false` 가드).

---

## 시연 계정 (Mock 모드)

| Username | Password | Role | 메뉴 노출 |
|---|---|---|---|
| `admin` | `Admin1234!` | Super Admin | 전체 |
| `ops` | `Ops1234!` | Operations Manager | 운영 전체 + 사용자 관리 |
| `field` | `Field1234!` | Field Manager | 본인 zone 한정, 알림설정 제외 |
| `ai` | `Ai1234!` | AI Monitor | AI 모니터링 전용 진입 |

실 BE 모드에선 별도 username/password 발급 필요 (시연용은 사전 공유).

---

## 주요 문서

| 문서 | 설명 |
|---|---|
| [docs/README.md](docs/README.md) | docs 인덱스 (3카테고리: progress/specs/architecture) |
| [docs/architecture/architecture_plan.md](docs/architecture/architecture_plan.md) | 전체 아키텍처 (router·store·socket·http) |
| [docs/architecture/api_connection_plan.md](docs/architecture/api_connection_plan.md) | API 어댑터 패턴 · snake↔camel · mock 분기 |
| [docs/architecture/socket_io_guide.md](docs/architecture/socket_io_guide.md) | inventory_update / alert 실시간 push 흐름 |
| [docs/specs/role_based_ia.md](docs/specs/role_based_ia.md) | 4-role IA, 메뉴/페이지 접근 매트릭스 |
| [docs/specs/page_feature_outline.md](docs/specs/page_feature_outline.md) | 페이지별 기능·흐름 |
| [docs/specs/page_layout_outline.md](docs/specs/page_layout_outline.md) | 페이지별 UI 블록 |
| [docs/wireframes/](docs/wireframes/) | v2 와이어프레임 PNG |

---

## 패턴 요약

- **Router**: hash 기반 (`#/path?query`) · RBAC 가드 (`canAccess`) · 동적 import 코드 분할
- **Store**: `createStore` (Zustand-like) — 도메인별 단일 store, lang race-defense 적용
- **API 어댑터**: `src/api/*Api.js` 가 mock/실 BE 분기 흡수 → 컴포넌트는 store 만 구독
- **Socket**: `subscribeInventoryRefetch` debounce, lang 토글 시 자동 재요청
- **i18n**: `t(key)` / `tf(key, params)` — `core/i18n/{ko,en}.js` 사전, 미존재 시 영어 fallback
- **모달**: `mount/open/close/unmount` 라이프사이클 패턴 일관

---

## 팀

| 파트 | 담당 |
|---|---|
| 프론트엔드 | 김보경 |

상세 분담은 루트 README 의 "참여 파트" 참조.