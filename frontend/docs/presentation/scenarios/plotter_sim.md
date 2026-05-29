# Plotter Simulator 시연 시나리오

> 작성: 2026-05-28
> 대상 페이지: **`/sim` 플로터 디지털 트윈** ([SimPage.js](../../../src/components/sim/SimPage.js))
> 함께 보기: [ops_manager.md](ops_manager.md), [field_manager.md](field_manager.md)
> 출처 코드: [`SimPage.js`](../../../src/components/sim/SimPage.js) 상단 주석의 v2/v3 narrative — 본 문서는 그 정리본

플로터 하드웨어 없이도 **사람 접근 → 박스 출입 → vision scan → BE reconcile → 알림 발화** 의 production 호출 순서를 3D 로 시각화하는 시연 페이지입니다. 발표에서 *"실제 알림이 어떻게 만들어지는지"* 를 보여주는 챕터에 사용합니다.

---

## 0. 진입 방법

| 권한 | 사이드바 메뉴 | URL `#/sim` 직접 진입 |
|---|---|---|
| `super_admin` | ✅ "플로터 시뮬레이터" 노출 | ✅ |
| `ops_manager` | ❌ 메뉴 비노출 | ✅ (가드 통과) |
| `field_manager` / `ai_monitor` | ❌ | ❌ (가드 차단) |

> sim 은 시연·디버그용 도구라 ops 사이드바에는 노출하지 않습니다. ops 계정으로 발표 시연하시려면 **주소창에 `#/sim` 직접 입력** 또는 사전 북마크.

---

## 1. 화면 구성

| 영역 | 내용 |
|---|---|
| 좌측 (col-9) | 3D scene — 책상·프레임·gantry·헤드·박스·사람(170cm). OrbitControls (드래그 회전·휠 줌·우클릭 이동) |
| 우측 (col-3) — v2 카드 | `▶ 재생` / `↺ 초기 상태` (단일 section narrative) |
| 우측 — v3 카드 | `▶ 재생` / `↺ 초기 상태` (multi-section TSP narrative) |
| 우측 — 실행 로그 | step 별 로그 + DCA 호출 응답 |
| 우측 — 디버그 (접힘) | X/Y/Z 슬라이더 + 박스 qty 슬라이더 (수동 조작) |

---

## 2. v2 시나리오 — 단일 section, 박스 행동 중심

박스 7-step narrative. **사람 1명 두 번 출입** — 출고 1회 + 보충 1회.

| # | step | 화면 동작 | 백엔드 호출 |
|---|---|---|---|
| 1 | 사람 PLOTTER_ENTER | 좌측에서 사람 등장 | `POST DCA /event/access` (ENTER) |
| 2 | APPROACH_CONFIRMED | s-1 손 들기 + 접근 표시 빨강 sphere | — |
| 3 | 박스 3개 꺼냄 | 사람이 박스 들기 | — (visual only) |
| 4 | 사람 EXIT → scan | 사람 이탈 → compute lag (1.5s) → 헤드 scan → 박스 6→3 → ⚠️ **stock_critical** | `POST /event/access` (EXIT) → `POST /scan-queue [1]` |
| 5 | 사람 PLOTTER_ENTER (보충) | 사람 박스 2개 들고 재진입 | `POST /event/access` (ENTER) |
| 6 | 박스 2개 release | 박스 qty 3→5, 새 박스 2개는 **회색(unknown)** — vision 미인식 표시 | — |
| 7 | EXIT → 재 scan | compute lag → snap → 새 박스 색 확정 (1개 critical 빨강, 1개 normal) → ⚠️ **expiry_critical** | `POST /event/access` (EXIT) → `POST /scan-queue [1]` |

**최종**: 알림 2건 pending — `stock_critical` + `expiry_critical`.

---

## 3. v3 시나리오 — multi-section TSP, "각각 넣고 빼고"

박스 10-step / 2-action narrative. **사람 1명 두 번 출입** — 첫 사이클에서 s-1 출고 + s-2 입고 동시 발생 (multi-section TSP planner 가시화).

### Action 1 [1~5/10] — 1차 ENTER → s-1 출고 + s-2 입고 → EXIT → multi-section scan

| # | step | 핵심 |
|---|---|---|
| 1 | 1차 ENTER | 사람 등장 |
| 2 | s-1 상단 박스 3개 꺼냄 | 손 높게 |
| 3 | s-2 하단 박스 1개 입고 | 손 낮게 — 새 박스 즉시 진열 (회색 unknown) |
| 4 | 1차 EXIT + compute lag | — |
| 5 | **multi-section scan [1,2]** — TSP planner 활성 (n=2) → home → s-1 snap → s-2 snap → home<br>· s-1: 6→3 reconcile → ⚠️ **stock_critical** (타이레놀)<br>· s-2: 5→6 reconcile, 회색 → normal 확정 (판콜에이, 알림 없음) | `POST /scan-queue [1,2]` |

### Action 2 [6~10/10] — 2차 ENTER → s-1 보충 → EXIT → single scan

| # | step | 핵심 |
|---|---|---|
| 6 | 2차 ENTER | 사람 박스 2개 들고 |
| 7 | s-1 박스 2개 보충 | qty 3→5, 새 박스 회색 unknown (1개는 critical expiry 예정) |
| 8 | 2차 EXIT + compute lag | — |
| 9 | single scan [1] → 색 확정 (index 3 = critical 빨강, index 4 = normal) → (의도) stock_critical 해소 → ⚠️ **expiry_critical** 신규 | `POST /scan-queue [1]` |
| 10 | 완료 | — |

### v2 대비 차별점

- Action 1 의 `scan-queue [1,2]` 가 **TSP planner 가시화** (Held-Karp DP, n=2)
- 한 사이클에 **출고(s-1) + 입고(s-2)** 동시 진행 — "각각 넣고 빼고" narrative
- 알림은 s-1 만 — 청중 혼란 최소화 의도

### 주의 (현재 backend 상태)

v3 step 9 에서 **stock_critical 해소는 시각적으로만** 표시됩니다. 현재 backend 는 보충 후 자동 close 안 됨 — 수동 close 필요. 알림 패널에서는 stock_critical + expiry_critical 둘 다 pending 으로 보일 수 있습니다. 향후 자동 close 별도 작업 예정.

> v3 `↺ 초기 상태` 버튼은 backend `/api/v1/demo/v3-baseline` 호출로 DB·Redis·DCA mock 까지 한 번에 리셋합니다. v2 reset 은 화면만 리셋.

---

## 4. 알림 발화 → 알림 패널 확인 흐름

sim 이 띄우는 알림은 **fake 시각화가 아니라 진짜 BE 알림** 입니다.

```
sim 재생 → fetch DCA /event/access·/scan-queue
         → DCA → SSS → BE reconcile
         → BE 알림 큐에 신규 알림 생성
         → AURA 전역 알림 벨/패널에 노출
```

발표 시 narrative 의 마지막 단계 — *"운영자가 알림을 인지"* — 까지 보여주려면 **알림 패널에 데이터가 있는 권한으로 시연**해야 합니다. → **ops_manager 권장** (super_admin 은 zone scope 매핑에 따라 알림 패널이 비어있을 수 있음).

---

## 5. 권장 발표 동선

| 단계 | 동작 | 시간 |
|---|---|---|
| 1 | ops_manager 로 로그인 → 사이드바에 sim 메뉴 **없음** 확인 (RBAC 의도) | 0:10 |
| 2 | 주소창에 `#/sim` 입력 → 진입 | 0:05 |
| 3 | v3 ▶ 재생 (또는 v2) | 0:45 ~ 1:00 |
| 4 | 우측 실행 로그에서 DCA 호출 → reconcile → 알림 발화 흐름 강조 | 동시 |
| 5 | 사이드바 알림 메뉴 클릭 → 방금 발화된 `stock_critical` / `expiry_critical` 확인 | 0:15 |
| 6 | (마무리 멘트) "플로터 hardware ↔ vision pipeline ↔ backend reconcile ↔ 운영자 알림 — 이 전체 흐름이 1분에 검증된다" | 0:10 |

> 시연 직전 `↺ 초기 상태` 한 번 눌러 이전 시연 잔재 정리.

---

## 6. 함께 보기

- [SimPage.js](../../../src/components/sim/SimPage.js) — 시나리오 원본 코드 + 주석
- [PlotterScene.js](../../../src/components/sim/PlotterScene.js) — 3D scene 빌더
- [spec.js](../../../src/components/sim/spec.js) — 플로터 spec (frame, strokes, sections)
- [components/sim/README.md](../../../src/components/sim/README.md) — 모듈 README
- [ops_manager.md](ops_manager.md) — ops 시연 동선 (sim 진입 직전 단계까지)
