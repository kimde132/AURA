# AURA Inventory — 사용 매뉴얼

AURA Inventory 웹 대시보드의 **역할(role) 별 사용 매뉴얼** 인덱스입니다. 각 매뉴얼은 해당 역할로 로그인한 사용자가 화면을 어떻게 사용하는지 메뉴별로 안내합니다.

> 시연·발표용 동선 시나리오 (시간 누적·발표 멘트 포함) 는 [`../presentation/scenarios/`](../presentation/scenarios/) 별도 폴더에 있습니다. 본 매뉴얼은 일반 사용자 안내 톤입니다.

---

## 역할별 매뉴얼

| 역할 | 매뉴얼 | 주요 책임 | mock 계정 |
|---|---|---|---|
| **현장 매니저** | [field_manager.md](field_manager.md) | 본인 zone 재고·알림·보충 요청·재스캔 | `field` / `Field1234!` |
| **운영자** | [ops_manager.md](ops_manager.md) | site 전체 재고·운영 통계·알림 임계값·사용자 관리 | `ops` / `Ops1234!` |
| **시스템 관리자** | [super_admin.md](super_admin.md) | 회사·사이트·운영자 계정 발급 | `admin` / `Admin1234!` |
| **AI 모니터** | [ai_monitor.md](ai_monitor.md) | 카메라·OCR·추론 메트릭 모니터링 | `ai` / `Ai1234!` |

> 위 mock 계정은 개발/시연 모드 (`VITE_USE_MOCK=true`) 전용입니다. 실 BE 운영 환경에서는 별도 발급된 계정을 사용하세요.

---

## 공통 화면 요소

모든 역할에 공통으로 표시되는 UI 입니다.

| 영역 | 위치 | 동작 |
|---|---|---|
| 사이드바 | 좌측 | 역할별 메뉴 트리. 좌하단 사용자 아이콘 = 내 계정 / 로그아웃 진입 |
| TopBar 브레드크럼 | 상단 좌 | 현재 site / zone scope 표시 |
| TopBar 종 아이콘 | 상단 우 | pending 알림 배지 + 드롭다운 (AI Monitor 제외) |
| TopBar 언어 토글 | 상단 우 | KO / EN 즉시 전환 |
| TopBar 다크모드 | 상단 우 | 라이트/다크 테마 토글 |
| TopBar 로그아웃 | 상단 우 끝 | 클릭 즉시 토큰 폐기 + 로그인 화면 |

---

## 자주 묻는 일반 동작

| 상황 | 동작 |
|---|---|
| 로그인 화면이 영어로만 보임 | 우상단 KO 토글 클릭 |
| 비밀번호를 잊었음 | 로그인 화면 "비밀번호 재설정 요청" → 운영자 / 시스템 관리자가 재발급 |
| 페이지가 갑자기 흰 화면 | 새로고침 (Ctrl+Shift+R). 지속 시 운영자에게 보고 |
| 시각 표시가 "MM-DD HH:MM" 형식 | 표·리스트의 시각은 모두 이 형식으로 통일되어 있음 (월-일 시:분) |
| 우상단 "업데이트됨 HH:MM" 시각 | 해당 화면 데이터의 마지막 fetch 시각. 자동/수동 새로고침 시 갱신 |

---

## 참고 문서

- [상위 docs 인덱스](../README.md) — 설계·아키텍처·명세
- [Frontend README](../../README.md) — 빌드·배포·환경 변수
- [시연 시나리오 (Field/Ops)](../presentation/scenarios/) — 발표용 동선
