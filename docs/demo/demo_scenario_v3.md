# Demo Scenario v3 — multi-section TSP narrative

> 작성 2026-05-26. v2 narrative (단일 section) 의 확장 — multi-section scan 으로 TSP planner 가시화.
> v2 는 freeze 유지, v3 는 추가 옵션 시나리오.

관련:
- [v2 narrative](demo_scenario_v2.md) (단일 section, 변경 X)
- [local_setup runbook](../runbooks/local_setup.md) §10
- 코드: [`frontend/src/components/sim/SimPage.js`](../../frontend/src/components/sim/SimPage.js) `runScenarioV3`
- 스크립트: [`exec/demo/v3-setup-local.ps1`](../../exec/demo/v3-setup-local.ps1), [`v3-replay-local.ps1`](../../exec/demo/v3-replay-local.ps1)

## 1. 차별점 (v2 대비)

| 측면 | v2 | v3 |
|---|---|---|
| Section | s-1 단독 | s-1 + s-2 (multi-section) |
| Action 1 scan | `[1]` (single) | `[1,2]` (multi) — **TSP planner 활성, n=2** |
| 행동 종류 | 꺼냄 + 보충 (둘 다 s-1) | 꺼냄 (s-1) + 입고 (s-2) → 두 방향 |
| SKU | 타이레놀 1개 | 타이레놀 (s-1) + 판콜에이 (s-2) |
| 알림 | s-1 stock_warning → s-1 expiry_critical | 동일 (알림은 s-1 만 — 청중 혼란 회피) |
| Phase 수 | 7 phase (v2) | 10 phase (v3) |

핵심: **multi-section scan 한 번** 으로 두 칸 동시 reconcile + TSP planner 가 좌표 기반 optimal 순서 결정.

## 2. 데이터 baseline (시작 상태)

| Section | Zone | SKU id | 이름 | qty | standard | 상태 |
|---|---|---|---|---|---|---|
| S-1 | zone-A | `20763000001136` | 타이레놀 500mg | 6 | 6 | 정상 (100%) |
| S-2 | zone-A | `20753000091136` | 판콜에이 정 500mg | 5 | 6 | 관찰 (83%) — scan 후 6/6 정상 |

자동 셋업: `/#/sim` → "↺ 초기 상태" 버튼 (v3 카드, 초록) — backend `/api/v1/demo/v3-baseline` 호출 → DB + redis + DCA mock 일괄 reset.

## 3. Narrative (10 phase)

### Action 1 — 사람 1차 ENTER → 두 칸 작업 → EXIT → multi-section scan

| Phase | 동작 | 결과 |
|---|---|---|
| [1/10] | 사람 plotter zone ENTER | DCA `POST /event/access PLOTTER_ENTER` |
| [2/10] | s-1 상단 — 박스 3개 꺼냄 (visual: 손 들어 위로) | qty 변화는 scan 후 |
| [3/10] | s-2 하단 — 박스 1개 입고 (visual: 새 박스 회색 추가) | 회색 unknown box (vision 미인식) |
| [4/10] | 사람 EXIT → compute lag (~1.5s) | DCA `POST /event/access PLOTTER_EXIT` |
| [5/10] | **multi-section scan [1,2]** → TSP planner 활성 | s-1: 6→3 reconcile + stock_warning. s-2: 5→6 reconcile (new box 색 normal 로 확정) |

### Action 2 — 사람 2차 ENTER → s-1 보충 → EXIT → single scan

| Phase | 동작 | 결과 |
|---|---|---|
| [6/10] | 사람 2차 ENTER (박스 들고) | PLOTTER_ENTER |
| [7/10] | s-1 박스 2개 보충 (1개 critical expiry) | 회색 box 2개 추가 |
| [8/10] | 사람 EXIT → compute lag | PLOTTER_EXIT |
| [9/10] | **scan [1]** (single — s-1 만) | s-1 3→5 reconcile, 새 batch (qty=1, expiry=오늘+1d) 등록 → **expiry_critical 발화**. 회색 box 색 갱신 (1개 critical 빨강, 1개 normal) |
| [10/10] | 결과 정리 — stock_warning + expiry_critical pending | 시각적으로 stock_warning 해소 표시 (현재 backend 는 수동 close, [향후 자동](https://...)) |

## 4. 알림 fanout 흐름

```
Action 1 scan [1,2]
  ├─ s-1 SSS=3 (mock cycle[0])
  │    → BE reconcile 6→3
  │    → check_stock_alerts: 50% < watch(80%) → stock_warning
  │    → mongo alerts.insert → Change Stream → socket.io → FE 종 +1
  └─ s-2 SSS=6 (mock cycle[0], 판콜에이 정 500mg)
       → BE reconcile 5→6
       → check_stock_alerts: 100% normal (변화 없음)

Action 2 scan [1]
  └─ s-1 SSS=5, expiry=[+180×4, +1d×1] (mock cycle[1])
       → BE reconcile 3→5 + 새 batch (qty=1, expiry=+1d)
       → check_expiry_alerts: 1d 잔여 < 7 → expiry_critical
       → mongo alerts.insert → Change Stream → socket.io → FE 종 +1
       → check_stock_alerts: 83% < 95%, > 50% → watch (info, 알림 ↓)
         → 기존 stock_warning auto-close (alert_jobs.py:_should_close_alert)
         → 단 현재 시점 (2026-05-26) 에선 stock_warning manual close 권장
```

## 5. 시연자 멘트 (제안)

| Phase | 멘트 |
|---|---|
| [3/10] | "선반 두 칸 동시에 작업하고 있어요. 한쪽은 꺼내고 한쪽은 채우는 거죠." |
| [5/10] | "Excel 이라면 두 번 분리해서 확인해야 하지만, AURA 는 **한 번의 스캔**으로 두 칸 모두 처리해요. 플로터가 좌표 기반 **최단 경로**를 자동 계산해서 움직입니다." |
| [9/10] | "보충 박스 중 유통기한 임박한 게 있으면 즉시 잡아내요 — 수동 입력 없이 SSS 카메라가 알아서 인식하니까요." |

## 6. 향후 backlog (v3+ 개선)

- [Auto-close alerts](../../#) — 재고 보충 후 stock_warning 자동 close (현재 수동, alert_jobs.py 의 _should_close_alert 발동 시점 검토 필요)
- TSP 시각화 — 현재 로그로만 확인 가능. 향후 sim 화면에 plotter 경로 화살표 overlay
- 운영 EC2 v3 적용 — `v3-setup-ec2.sh`, `v3-replay-ec2.sh` 작성 후 [ec2_real_mode_demo.md](../runbooks/ec2_real_mode_demo.md) §9-quater 갱신

## 7. v2 와의 공존

v2 freeze 유지. SimPage 우측 패널에 v2 (파랑) / v3 (초록) 두 카드 별도. 사용자가 시연 시점에 선택.

backend mock cycle (DCA `_DEMO_CYCLES`) 도 per-section 분리:
- section 1: v2 와 동일 (3 → 5 with critical)
- section 2: v3 신규 (6 normal, 변화 없음)
