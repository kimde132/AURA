# ADR-048: DCA scan planner — Held-Karp TSP

## 날짜
2026-05-25

## 상태
확정

## 배경

DCA `POST /scan-queue` 는 AI 서버가 `sections: list[int]` 로 여러 section 을 한 번에 보낼 수 있다. vision pipeline 의 `final_candidate_sections` 가 multi-element list 인 경우가 빈번 ([vision/api/device_control.py:247](../../vision/api/device_control.py#L247), [02_ai_pipeline.md §...](../../vision/docs/02_ai_pipeline.md)).

기존 DCA 동작은 `sections[0]` 한 section 만 처리하고 나머지는 무시 + `log.warning` 만 남기는 형태였다. 즉:

- 정렬·우선순위 책임이 AI 측에 있었음 (단 plotter 현재 위치는 AI 가 모름)
- 여러 section 처리하려면 AI 가 후속 `/scan-queue` 호출 추가 발사 — round-trip 누적
- plotter 이동 경로 최적화 layer 없음

운영 환경에서 sections 가 multi-element 로 들어오는 빈도가 늘면서 이동 경로 최적화가 실질 영향을 가짐.

## 결정

DCA 내부에 **TSP optimal scan planner** 를 두어 `_run_scan` 진입 시 plotter 현재 좌표 + section 좌표 + 이동 비용으로 모델링한 TSP 로 변환 → optimal 순서 산출 후 순회한다.

알고리즘은 **Held-Karp dynamic programming** (bitmask state, `O(2ⁿ · n²)`). cost function 은 초기엔 단순 Euclidean 거리, 임베팀 실측값 (`v_max`, `accel`, `settle`) 받은 후 가속도 ramp-up/down 모델링한 이동 시간 cost 로 교체.

`n > 20` 일 때는 nearest-neighbor heuristic fallback (운영 plotter 환경에서 거의 발생 안 함, 안전망 용도).

## 이유

### 알고리즘 선택 — 후보 비교

| 알고리즘 | 복잡도 (n=5) | 정확성 | 비고 |
|---|---|---|---|
| Brute force | O(n!) = 120 | 100% | n ≤ 7 한계, 어필 약함 |
| **Held-Karp DP** | **O(2ⁿ · n²) = 800** | **100%** | **n ≤ 20 까지 정답. 채택** |
| Nearest-neighbor | O(n²) = 25 | ~75-85% | greedy, fallback 용도만 |
| 2-opt heuristic | iter 의존 | 90-95% | n > 20 권장 |
| 다익스트라 / A* | - | 부적합 | full mesh 그래프 (모든 section 끼리 직선 이동, obstacle 없음) — edge weight 만 비교 |
| OR-Tools / pulp | - | 100% | 외부 의존성, 적합하지만 어필·유지보수 trade-off |

**Held-Karp 채택 근거**:
- n=5 에서도 brute force 와 cost 차이 없음 (수백 ops, <1ms)
- n=15~20 까지 정답 보장 (확장성)
- bitmask DP 구조가 단순 + 명확 (~50줄)
- 코드 유지보수 자체 가능 (외부 라이브러리 없음)

**다익스트라가 부적합한 이유**: section 끼리 obstacle 없는 full mesh 그래프 (plotter CoreXY 가 자유 이동). 다익스트라가 풀 문제는 가중치 있는 edge 의 최단 경로인데, 여기서는 두 좌표 간 직선 거리 = 최단이라 edge weight 만 비교하면 끝. 즉 그래프 알고리즘 layer 가 필요한 문제가 아님.

### Cost function — 단순 거리 vs 이동 시간

**Phase 1 (현재)**: 단순 Euclidean (`sqrt(dx²+dy²)`). 정렬 순서 결정에 충분.

**Phase 2 (임베팀 실측 후)**: 가속도 ramp-up/down 모델링한 이동 시간 cost. 단거리 (constant velocity 도달 못 함) 는 sqrt 비례, 장거리는 선형:

```
d_ramp = v_max² / (2 · accel)
if dist < 2 · d_ramp:
    t = 2 · sqrt(dist / accel) + settle
else:
    t = 2 · (v_max / accel) + (dist - 2 · d_ramp) / v_max + settle
```

단순 거리 정렬과 이동 시간 정렬 결과가 다를 수 있는 시나리오: 단거리 cluster + 장거리 한 번. 시간 cost 가 정확.

### 복잡도 — n 별 비교

| n | Held-Karp ops | brute force ops | nearest-neighbor 추정 ops |
|---|---|---|---|
| 5 | 800 | 120 | 25 |
| 10 | 10K | 3.6M | 100 |
| 15 | 7M | 1300조 | 225 |
| 20 | 419M | 천문학적 | 400 |
| 22 | 4G (한계) | - | - |

운영 plotter section 이 5~10개 범위라 Held-Karp 는 millisecond 단위 응답. n > 20 가능성 낮지만 안전망으로 nearest-neighbor fallback 둠.

## 영향 범위

### 신규 / 변경 파일

- **`edge/device_control_api/app/services/scan_planner.py`** (신규) — `plan_path(current_xy, sections, section_coords, cost_fn)` + `euclidean_cost` / `time_cost` + `_nearest_neighbor` fallback
- **`edge/device_control_api/app/api/v1/scan_queue.py`** — `_run_scan` 안에 `_resolve_scan_order(sections, jetson, motion_svc)` 추가, planner 통한 정렬 후 `for section_id in ordered_sections: _scan_section(...)`. 정렬 실패 (좌표 조회 실패 등) 시 fallback 원본 순서 (safety first)
- **`edge/device_control_api/tests/test_scan_planner.py`** (신규) — pytest/standalone 호환. brute force vs Held-Karp cost 일치 검증 (random 10회) + cost function 분기 + nearest-neighbor fallback 등 9개 test

### 인터페이스 변화

**없음.** AI 서버 측 `/scan-queue` payload (`sections: list[int]`) 그대로. AI 는 list 만 보내고 정렬 책임은 DCA 가 가짐.

### 운영 동작 변화

- `len(sections) == 1`: 기존과 동일 (정렬 bypass)
- `len(sections) > 1`: planner 통해 plotter 현재 위치 기준 optimal 순서. log: `[run_scan] TSP planner: current=(x,y) sections=[...] → ordered=[...]`
- 좌표 조회 실패 / planner 예외: 원본 sections 순서 그대로 fallback (`log.warning`). 운영 안전 우선

### Lock / queue 정합

`fix/dca-scan-queue-serialize` 의 `asyncio.Lock` 그대로. 한 `_run_scan` 이 lock 잡고 ordered sections 전부 순회 — 같은 plotter 의 다른 `/scan-queue` 호출은 끝까지 대기. queue layer (FIFO) vs planner layer (한 request 내 정렬) 책임 분리.

## 검증

unit test (`tests/test_scan_planner.py`) — standalone 실행:
```
ALL PASS
  test_empty_sections
  test_single_section
  test_2_sections_nearest_first
  test_held_karp_matches_brute_force_random      ← 핵심: random 10회 모두 brute force cost 와 일치
  test_held_karp_returns_all_sections
  test_nearest_neighbor_fallback_covers_all
  test_time_cost_short_distance_sqrt_regime
  test_time_cost_long_distance_linear_regime
  test_plan_path_with_time_cost
```

운영 검증: scan-queue 에 multi-element sections 도착 시 backend log + DCA log 에 `TSP planner: ... → ordered=...` 메시지 확인.

## 후속 작업

- **임베팀 실측값 받은 후 `time_cost` 활성화** — `scan_queue.py` 의 `_resolve_scan_order` 에 cost_fn 인자 전달 (현재는 default `euclidean_cost`)
- **n > 20 모니터링** — 운영에서 발생하면 알림 + Lin-Kernighan / 2-opt 같은 더 정교한 heuristic 검토
- **return point 정책** — 현재는 마지막 section 에서 끝남 (start 복귀는 `_run_scan` finally 의 `home()` 책임). 만약 plotter 정지 위치를 마지막 section 또는 home 중 선택해야 하는 use case 가 생기면 별도 옵션

## 관계

- ADR-039 (SSS 통합 전략) — `/scan-queue` payload 구조 정의. 본 ADR 은 그 sections list 의 정렬 layer
- ADR-047 (DCA DB 의존성 제거) — section 좌표는 `section_service.get_section(id)` 통해 조회 (기존 path 그대로)
- `fix/dca-scan-queue-serialize` MR — queue layer 직렬화. 본 ADR 의 planner 는 그 lock 안에서 동작