# 발표용 랜딩 페이지 계획서

> **명세 외 발표용 부가물.** 고객(SSAFY 연동 문서)·팀 기능명세(`specs/page_feature_outline.md`·페이지 카탈로그 00–11) 어디에도 포함되지 않은 계약 외 산출물입니다. 명세 산출물(대시보드 SPA)과 빌드·코드·문서 경로가 모두 분리됩니다.
>
> 관련 결정 기록: [`bk_agent_working.md` §78](../bk_agent_working.md)

## 0. 메타

| 항목 | 값 |
|---|---|
| 상태 | 계획 (코드 미착수) |
| 작성일 | 2026-05-23 |
| 권위 계층 | 명세 외 (발표용 단독 트랙) |
| 작업 범위 | 프론트엔드 단독 (백엔드 요청 0건) |
| 예상 일정 | 1~2일 |

## 1. 목적과 비목적

### 1.1 목적
- AURA 서비스 외부 소개·도입 문의 진입점 (발표·시연·링크 공유)
- 단일 전환 행동: 도입 문의 (mailto)

### 1.2 비목적
- 가입·로그인 경로 아님 (대시보드는 별도 진입점)
- SEO·마케팅 최적화 PoC 단계 후순위 (단 OG 메타 최소 포함은 L-4에서 포함 결정)
- ~~다국어 (단일 한국어)~~ → L-3에서 한국어 + 영문 토글로 변경 (2026-05-23)
- 도입 문의 폼·서버 저장·이메일 발송 등 백엔드 처리

## 2. 명세 권위 구분

| 권위 계층 | 랜딩 포함 여부 | 비고 |
|---|---|---|
| 고객 (SSAFY 연동 문서) | ❌ | 2026-05-23 grep 확인 |
| 팀 기능명세 (`specs/page_feature_outline.md`·페이지 카탈로그 00–11) | ❌ | 페이지 ID 미할당 |
| 본 계획서 | ✅ | 발표용 부가물 단독 트랙 |

### 2.1 격리 4중 전략

| 축 | 격리 방식 |
|---|---|
| 디렉터리 | `frontend/landing/` (대시보드 `src/`와 분리) |
| 빌드 | 별도 Vite multi-page input → `dist/landing.html` 산출물 자체 분리 |
| 코드 | `src/`(router · main.js · components) **0줄 수정** |
| 문서 | `frontend/docs/presentation/` 하 단독 정리 (`specs/`·`architecture/` 미혼입) |

## 3. 라우팅·백엔드 의존성

| 계층 | 필요 | 비고 |
|---|---|---|
| 백엔드 라우트 (FastAPI) | ❌ | API 호출 0건. mailto는 브라우저가 처리 |
| 프론트 SPA 라우트 (해시 라우터) | ❌ | 별도 Vite 진입점이라 `main.js`·router 미경유 |
| 정적 호스트 매핑 (기본) | ❌ | `도메인/landing.html` 그대로 서빙 (vite preview·nginx·S3 등 표준 정적 호스트) |
| 정적 호스트 매핑 (선택) | ⚠ | `도메인/landing` `.html` 숨김이나 `/` 루트 매핑 시 호스트 rewrite 1줄 (인프라 작업) |

발표용 기본은 `도메인/landing.html`로 충분. 호스트 설정 무수정.

## 4. 사용자 흐름

```
방문자 (광고·링크·직접 URL)
  └ landing.html 진입
      ├ Hero 가치 제안 → CTA [도입 문의] (mailto)
      ├ 스크롤 → Problem → How it works → Features → Use Cases (탭)
      └ 페이지 끝 CTA 재노출 / Footer (연락처)
```

## 5. IA · 섹션 사양

### 5.1 상단 sticky 앵커 내비

```
[ AURA 로고 ]   문제 · 작동 원리 · 기능 · 적용 사례    [ 도입 문의 ]
```

- 스크롤 시 현재 섹션 자동 하이라이트 (IntersectionObserver)
- 클릭 시 부드러운 스크롤 (CSS `scroll-behavior: smooth`)
- 모바일에선 햄버거 토글로 접힘

### 5.2 섹션 사양

| # | 섹션 ID | 카피 방향 | 콘텐츠 출처 | 애니메이션 | 탭 |
|---|---|---|---|---|---|
| 1 | hero | "사람이 꺼내가도 재고가 자동으로 맞춰지는 시스템" + `[도입 문의]` mailto | `README.md` 1–4행 | 페이드인 | — |
| 2 | problem | 수기 재고 오차 / 유통기한 누락 / 실사 인건비 (3-카드) | 신규 카피 | 스크롤 리빌 | — |
| 3 | how | 현장→클라우드 흐름 다이어그램 | `README.md` "시스템 개요" | 단계 순차 리빌 | — |
| 4 | features | 실시간 선반 감지 · FEFO · 권한별 대시보드 · 이상 접근 알림 (4-카드) | `specs/role_based_ia.md` §6 | 카드 stagger | — |
| 5 | use-cases | 병원 ↔ 물류창고 시나리오 | `README.md` 도입부 | 리빌 | ✅ 섹션 내 탭 |
| 6 | cta-footer | 도입 문의 재노출 · 팀 연락처 | — | — | — |

### 5.3 적용 사례 섹션 내부 탭

```
[ 병원 ]   [ 물류창고 ]      ← 탭 헤더 (한 번에 하나 노출)

병원 탭 활성 시:
  - 약품·소모품 자동 추적
  - OCR 유통기한 판독
  - FEFO 강제

물류창고 탭 활성 시:
  - 대량 입출고 자동 반영
  - Zone/Section 공간 추적
  - 이상 접근 감지
```

- 탭 전환은 CSS class toggle (Bootstrap nav-tabs 또는 자체 구현, 라이브러리 0)
- 페이지 자체 탭 분리는 비채택 (원페이지 서사 붕괴 방지)

## 6. 기술 사양

### 6.1 파일 구조

```
frontend/
├── index.html                (대시보드 — 무변경)
├── vite.config.js             (input 2개로 일부 추가)
├── landing.html               (랜딩 진입점, main.js 미import)
├── landing/
│   ├── landing.js             (스크롤 옵저버 + 탭 토글, 단일 파일)
│   └── landing.css            (랜딩 전용 스타일, Bootstrap 위에 얹음)
└── public/
    └── landing/               (L-7 사진 자산 — 빌드 시 dist/landing/로 복사)
        └── README.md          (명명 규칙·사양)
```

### 6.2 빌드 설정 (착수 시)

`vite.config.js` 변경 핵심 (실 코드는 착수 시 확정):

```js
build: {
  rollupOptions: {
    input: {
      main: 'index.html',
      landing: 'landing.html',
    },
  },
}
```

빌드 결과:
- `dist/index.html` (대시보드 SPA — 무변경)
- `dist/landing.html` (랜딩 — `main.js` 미경유)

### 6.3 스크롤 애니메이션

- `IntersectionObserver`로 뷰포트 진입 감지 → `.reveal` 클래스 토글
- CSS `opacity 0 → 1` + `translateY(20px) → 0` transition (~600ms)
- 추가 라이브러리 0, JS ~30줄

### 6.4 스타일

- Bootstrap 5 그리드·유틸 재사용 (npm 그대로 import)
- `landing.css`로 히어로·색감·전환·탭만 보강
- 대시보드 테마와 독립 (`index.css` 미혼입)

### 6.5 부팅 분리

- `landing.html`은 `<script type="module" src="/landing/landing.js"></script>`만 로드
- `main.js`·`authStore`·`socket`·`AppShell`·`/auth/me` 전부 미경유
- 공개 방문자 부팅 깨끗 (인증 요청 X, 소켓 X)

## 7. 콘텐츠 출처 매핑

L-2 결정으로 열람 범위가 확장됨 — 전체 요구사항 명세·기능 명세까지 활용 가능.

| 섹션 | 1차 출처 | 보조 출처 (L-2 확장) | 비고 |
|---|---|---|---|
| Hero 가치 제안 | `README.md` 1–4행 | `docs/internal/00_프로젝트_개요.md`, `docs/external/01_요구사항_명세.md` 배경/목적 | 직접 인용 가능 |
| How it works 다이어그램 | `README.md` "시스템 개요" ASCII | `docs/internal/00_프로젝트_개요.md` 시스템 아키텍처, `docs/internal/06_하드웨어_인프라.md` | 시각화 보강 |
| Features 4-카드 | `specs/role_based_ia.md` §6 | `docs/internal/03_기능_명세/`, `docs/internal/02_MVP_범위.md` | 핵심 4개 추림 |
| Use Cases 시나리오 | `README.md` 도입부 ("병원·물류창고") | `frontend/docs/SSAFY 연동용 최종 정리 문서.md` | 시나리오 카피 신규 |
| 연락처 (mailto) | L-1 잠금 → `ongjong521@gmail.com` | — | — |

## 8. 예상 일정

| 단계 | 소요 |
|---|---|
| `landing.html` + Vite input 추가 + 빈 골격 | 0.5h |
| Hero · Problem · How · Features 섹션 마크업·스타일 | 4–6h |
| Use Cases 탭 + 스크롤 애니메이션 | 2–3h |
| 카피 다듬기 · 반응형 점검 | 2h |
| **합계** | **1~2일** |

## 9. 오픈 이슈

| ID | 항목 | 상태 | 결정 |
|---|---|---|---|
| L-1 | 도입 문의 mailto 수신 주소 | ✅ 잠김 (2026-05-23) | `ongjong521@gmail.com` |
| L-2 | 카피 초안 주체 + 출처 범위 | ✅ 잠김 (2026-05-23) | (a) 제가 초안 → BK 검토. 출처: `README.md` + `frontend/docs/specs/*` + **`docs/external/`** + **`docs/internal/`** + **`SSAFY 연동용 최종 정리 문서.md`** 전체 열람 허용 |
| L-3 | 영문 버전 | ✅ 잠김 (2026-05-23) | (b) 한국어 + 영문 토글. 추가 ~3–4h |
| L-4 | OG/SEO 메타 | ✅ 잠김 (2026-05-23) | (b) 최소 포함 (`og:title`/`og:description`/`og:image`) |
| L-5 | 정적 호스트 URL: `/landing.html` vs `/landing` rewrite | ✅ 잠김 (2026-05-24) | (b) `/landing` 매핑. 인프라 담당자 회신 = **옵션 B 채택** (`location = /landing { try_files /landing.html =404; }` 명시 블록). 기존 `location /` 블록 무수정 |
| L-6 | 로고·브랜드 자산 + 톤 | ✅ 잠김 (2026-05-24) | (a) 대시보드 자산 재사용 + 화이트 베이스 + 로고 톤 (노랑은 액센트만). 잠정 팔레트(§78.5 참고)로 진행, 실 빌드 결과로 BK 검증·미세조정 |
| L-7 | 사진 자산 (플로터·현장·대시보드·팀) | ⏳ BK 가용 회신 대기 | 핵심 4 + 선택 2. 없는 자리는 Bootstrap 아이콘 + 텍스트 카드로 대체. 점진 추가 가능. **보관 폴더**: [`frontend/public/landing/`](../../public/landing/README.md) (명명 규칙·사양 README 안 참고) |

## 10. 결정 보류 / 비채택 옵션

| 항목 | 결정 | 사유 |
|---|---|---|
| 페이지 자체 탭 분리(멀티탭) | 비채택 | 원페이지 단일 스크롤 서사 붕괴 |
| 자체 문의 폼 + 백엔드 | 비채택(현재) | PoC 단계 mailto 충분, 백엔드 의존 회피 |
| SPA 내 공개 라우트로 편입 | 비채택 | `main.js` boot 무조건 실행 구조라 공개 방문자도 `/auth/me`·소켓 부팅을 탐 (부적절) |
| 별도 서브도메인·DNS | 비채택 | 인프라 변경 범위 과대 |

## 11. 변경 이력

| 날짜 | 변경 | 기록 |
|---|---|---|
| 2026-05-23 | 초안 작성 | `bk_agent_working.md` §78 결정 |
| 2026-05-23 | L-1 ~ L-4 잠금, L-5 ~ L-6 미결 → 인프라 회신·디자인 안 검토 대기 | `bk_agent_working.md` §78.5 |
| 2026-05-24 | L-5 잠금 (옵션 B 채택), L-6 잠금 (잠정 팔레트로 진행), L-7 신설 (사진 자산) | `bk_agent_working.md` §78.6 |
