"""TSP planner unit test — brute force optimal 과 Held-Karp 결과 일치 검증.

pytest 또는 standalone:
    cd edge/device_control_api && source venv/Scripts/activate
    python -m tests.test_scan_planner    # standalone
    pytest tests/test_scan_planner.py     # pytest (도입 시)
"""
from __future__ import annotations

import math
import os
import random
import sys
from itertools import permutations

# standalone 실행 시 app/ import path 확보
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.services.scan_planner import (  # noqa: E402
    _nearest_neighbor,
    euclidean_cost,
    plan_path,
    time_cost,
)


# ── helper ───────────────────────────────────────────────────────

def _brute_force_optimal(current_xy, sections, section_coords, cost_fn=euclidean_cost):
    """모든 순열 시도 — small n optimal baseline (n ≤ 8 권장)."""
    best_cost = math.inf
    best_order = None
    for perm in permutations(sections):
        cost = cost_fn(current_xy, section_coords[perm[0]])
        for i in range(len(perm) - 1):
            cost += cost_fn(section_coords[perm[i]], section_coords[perm[i + 1]])
        if cost < best_cost:
            best_cost = cost
            best_order = list(perm)
    return best_order, best_cost


def _total_cost(current_xy, order, section_coords, cost_fn=euclidean_cost):
    if not order:
        return 0.0
    cost = cost_fn(current_xy, section_coords[order[0]])
    for i in range(len(order) - 1):
        cost += cost_fn(section_coords[order[i]], section_coords[order[i + 1]])
    return cost


# ── tests ────────────────────────────────────────────────────────

def test_empty_sections():
    assert plan_path((0, 0), [], {}) == []


def test_single_section():
    assert plan_path((0, 0), [42], {42: (10, 10)}) == [42]


def test_2_sections_nearest_first():
    """n=2 — 어느 쪽이 가까운지에 따라 순서 결정."""
    coords = {1: (5, 0), 2: (100, 0)}
    # current (0,0) → 1 (거리 5) 가까움 → 1, 2 순서
    assert plan_path((0, 0), [1, 2], coords) == [1, 2]
    # 입력 순서 무관 — 결과 동일
    assert plan_path((0, 0), [2, 1], coords) == [1, 2]


def test_held_karp_matches_brute_force_random():
    """random 입력 10회에서 Held-Karp cost = brute force optimal cost."""
    random.seed(42)
    for trial in range(10):
        n = random.randint(3, 7)
        sections = list(range(1, n + 1))
        coords = {
            s: (random.uniform(0, 500), random.uniform(0, 500)) for s in sections
        }
        current = (random.uniform(0, 500), random.uniform(0, 500))

        bf_order, bf_cost = _brute_force_optimal(current, sections, coords)
        hk_order = plan_path(current, sections, coords)
        hk_cost = _total_cost(current, hk_order, coords)

        assert math.isclose(hk_cost, bf_cost, rel_tol=1e-9), (
            f"trial={trial} n={n} hk_cost={hk_cost:.4f} != bf_cost={bf_cost:.4f}\n"
            f"  hk_order={hk_order}\n  bf_order={bf_order}\n  coords={coords} current={current}"
        )
        # 모든 section 한 번씩 방문
        assert sorted(hk_order) == sorted(sections)


def test_held_karp_returns_all_sections():
    """입력 sections 모두 출력에 포함, 중복 없음."""
    coords = {i: (i * 10.0, i * 10.0) for i in range(1, 8)}
    order = plan_path((0, 0), list(coords.keys()), coords)
    assert sorted(order) == sorted(coords.keys())
    assert len(order) == len(set(order))


def test_nearest_neighbor_fallback_covers_all():
    """_nearest_neighbor 가 모든 sections 한 번씩 방문 (정답 보장은 안 함)."""
    coords = {i: (random.uniform(0, 100), random.uniform(0, 100)) for i in range(1, 6)}
    order = _nearest_neighbor((0, 0), list(coords.keys()), coords, euclidean_cost)
    assert sorted(order) == sorted(coords.keys())


def test_time_cost_short_distance_sqrt_regime():
    """단거리 (가속 도달 못 함) → sqrt 비례 분기."""
    # v_max=100mm/s, accel=200mm/s² → d_ramp = 100²/(2*200) = 25mm
    # 40mm < 2*25=50mm → sqrt 분기: 2*sqrt(40/200) + 0.5
    cost = time_cost((0, 0), (40, 0), v_max=100, accel=200, settle=0.5)
    expected = 2 * math.sqrt(40 / 200) + 0.5
    assert math.isclose(cost, expected, rel_tol=1e-9)


def test_time_cost_long_distance_linear_regime():
    """장거리 → ramp + constant + ramp 합성."""
    # 500mm 장거리: 2*(100/200) + (500-50)/100 + 0.5 = 1.0 + 4.5 + 0.5 = 6.0
    cost = time_cost((0, 0), (500, 0), v_max=100, accel=200, settle=0.5)
    assert math.isclose(cost, 6.0, rel_tol=1e-9)


def test_plan_path_with_time_cost():
    """time_cost 적용해도 plan_path 정상 작동."""
    coords = {1: (50, 0), 2: (200, 0), 3: (500, 0)}
    def cost_fn(p1, p2):
        return time_cost(p1, p2, v_max=100, accel=200, settle=0.5)
    order = plan_path((0, 0), list(coords.keys()), coords, cost_fn=cost_fn)
    # 일직선 + current 원점 → 가까운 순서: 1, 2, 3
    assert order == [1, 2, 3]


# ── standalone runner ────────────────────────────────────────────

def _run_all():
    tests = [
        test_empty_sections,
        test_single_section,
        test_2_sections_nearest_first,
        test_held_karp_matches_brute_force_random,
        test_held_karp_returns_all_sections,
        test_nearest_neighbor_fallback_covers_all,
        test_time_cost_short_distance_sqrt_regime,
        test_time_cost_long_distance_linear_regime,
        test_plan_path_with_time_cost,
    ]
    for t in tests:
        print(f"  {t.__name__} ... ", end="")
        try:
            t()
            print("PASS")
        except AssertionError as e:
            print(f"FAIL\n    {e}")
            return False
    return True


if __name__ == "__main__":
    print("=== scan_planner unit tests ===")
    ok = _run_all()
    print("=" * 32)
    print("ALL PASS" if ok else "SOME FAIL")
    sys.exit(0 if ok else 1)