"""TSP optimal scan path planner — Held-Karp dynamic programming (bitmask state).

AI 서버가 단순 `sections: [int]` 리스트만 보내고, DCA 가 plotter 현재 좌표 +
section 좌표 + 이동 시간 비용으로 modeling 한 TSP 로 변환 → optimal 순서 산출.

알고리즘 선택 근거 (ADR-048):
  - Brute force O(n!): n ≤ 7 한계
  - Held-Karp O(2ⁿ · n²): n ≤ 20 까지 millisecond. 운영 plotter section 수 대비 충분
  - Nearest-neighbor greedy: ~75% optimal, 정확도 부족
  - 다익스트라 / A*: full mesh 그래프 (모든 section 끼리 직선 이동, obstacle 없음)
    이라 부적합 — edge weight 만 비교

복잡도:
  - O(2ⁿ · n²) time, O(2ⁿ · n) memory
  - n=5  : 800 ops    (<1ms)
  - n=10 : 10K ops    (~1ms)
  - n=15 : 7M ops     (~수십 ms)
  - n=20 : 419M ops   (~수초, 한계)
  - n>20 : nearest-neighbor heuristic fallback (운영에서 거의 없음)

cost 함수:
  - 초기: 단순 Euclidean 거리 — 정렬 순서만 결정하면 충분
  - 임베팀 실측 후: 가속도 ramp-up/down 모델링한 이동 시간 cost 로 교체.
    단거리에선 constant velocity 도달 못 하므로 sqrt 비례, 장거리는 선형.
"""
from __future__ import annotations

import logging
import math
from collections.abc import Callable
from itertools import combinations

log = logging.getLogger(__name__)

XY = tuple[float, float]
SectionId = int
CostFn = Callable[[XY, XY], float]

_HK_MAX_N = 20  # Held-Karp 한계 — 그 이상은 heuristic fallback


# ── cost functions ───────────────────────────────────────────────

def euclidean_cost(p1: XY, p2: XY) -> float:
    """단순 직선 거리 (mm). 정렬 순서만 결정하면 충분."""
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def time_cost(
    p1: XY,
    p2: XY,
    v_max: float,
    accel: float,
    settle: float,
) -> float:
    """가속도 ramp-up/down 모델링한 이동 시간 (s).

    임베팀 실측값 (v_max mm/s, accel mm/s², settle s) 받으면 활성화 권장.
    현재는 euclidean_cost 가 default — 정렬 순서만 같으면 결과 동등하므로 운영 영향 X.

    단거리: 가속 도달 못 함 (constant velocity 없음) → sqrt 비례
    장거리: ramp-up + constant + ramp-down 합성
    """
    dist = euclidean_cost(p1, p2)
    d_ramp = (v_max ** 2) / (2 * accel)
    if dist < 2 * d_ramp:
        return 2 * math.sqrt(dist / accel) + settle
    return 2 * (v_max / accel) + (dist - 2 * d_ramp) / v_max + settle


# ── planner ──────────────────────────────────────────────────────

def plan_path(
    current_xy: XY,
    sections: list[SectionId],
    section_coords: dict[SectionId, XY],
    cost_fn: CostFn = euclidean_cost,
) -> list[SectionId]:
    """plotter 현재 위치에서 sections 모두 방문하는 optimal 순서 산출 (TSP path).

    return point 없음 — 마지막 section 에서 끝남 (start 복귀는 _run_scan finally
    의 home() 책임).

    Args:
      current_xy: plotter 현재 (x, y) mm
      sections: 방문할 section_id 리스트
      section_coords: {section_id: (x_mm, y_mm)} 매핑
      cost_fn: 두 좌표 간 비용 함수 (default Euclidean)

    Returns:
      optimal 순서로 정렬된 section_id 리스트

    Raises:
      KeyError: sections 중 section_coords 에 없는 id

    n ≤ 20 → Held-Karp DP (정답).
    n > 20 → nearest-neighbor heuristic fallback (운영 plotter 에선 거의 없음).
    """
    n = len(sections)
    if n == 0:
        return []
    if n == 1:
        return list(sections)
    if n > _HK_MAX_N:
        log.warning(
            "plan_path: n=%d > %d — nearest-neighbor heuristic fallback (~75-85%% optimal)",
            n, _HK_MAX_N,
        )
        return _nearest_neighbor(current_xy, sections, section_coords, cost_fn)

    coords = [section_coords[s] for s in sections]

    # dp[(mask, i)] = (cost, prev_i_local): mask 내 모든 노드 방문 + i 에서 끝나는 최소 cost
    # i, prev_i_local 은 sections 리스트 안의 local 인덱스 (0..n-1)
    dp: dict[tuple[int, int], tuple[float, int]] = {}

    # 초기: current_xy → 각 section (방문 set = {i} 단일)
    for i in range(n):
        dp[(1 << i, i)] = (cost_fn(current_xy, coords[i]), -1)

    # 점진 확장 — 방문 set 크기 2 부터 n 까지
    for size in range(2, n + 1):
        for subset in combinations(range(n), size):
            mask = 0
            for i in subset:
                mask |= 1 << i
            for last in subset:
                prev_mask = mask ^ (1 << last)
                best_cost = math.inf
                best_prev = -1
                for prev in subset:
                    if prev == last:
                        continue
                    prev_state = (prev_mask, prev)
                    if prev_state not in dp:
                        continue
                    c = dp[prev_state][0] + cost_fn(coords[prev], coords[last])
                    if c < best_cost:
                        best_cost = c
                        best_prev = prev
                dp[(mask, last)] = (best_cost, best_prev)

    # 최적 종점 — full set 에서 끝나는 노드 중 최소 cost
    full = (1 << n) - 1
    best_last = min(range(n), key=lambda i: dp[(full, i)][0])

    # backtrack → 순서 복원
    ordered: list[SectionId] = []
    mask = full
    cur = best_last
    while cur != -1:
        ordered.append(sections[cur])
        prev = dp[(mask, cur)][1]
        mask ^= (1 << cur)
        cur = prev
    ordered.reverse()

    log.info(
        "plan_path: n=%d sections=%s → optimal=%s cost=%.2f",
        n, sections, ordered, dp[(full, best_last)][0],
    )
    return ordered


def _nearest_neighbor(
    current_xy: XY,
    sections: list[SectionId],
    section_coords: dict[SectionId, XY],
    cost_fn: CostFn,
) -> list[SectionId]:
    """n > _HK_MAX_N 일 때 fallback. greedy nearest-neighbor.

    평균 ~75-85% optimal. 정확한 최단은 보장 못 하지만 운영 plotter 에서
    section 수가 20 초과하는 시나리오 자체가 거의 없으므로 안전망 용도.
    """
    remaining = list(sections)
    ordered: list[SectionId] = []
    cur = current_xy
    while remaining:
        nxt = min(remaining, key=lambda s: cost_fn(cur, section_coords[s]))
        ordered.append(nxt)
        remaining.remove(nxt)
        cur = section_coords[nxt]
    return ordered