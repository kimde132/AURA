"""QueueService.abort_active_scans / register_active_task unit test.

PLOTTER_ENTER 안전 보강 — 진행 중인 scan task abort + jetson.stop() 호출 검증.

standalone:
    cd edge/device_control_api && source venv/Scripts/activate
    python tests/test_queue_service_abort.py
"""
from __future__ import annotations

import asyncio
import os
import sys

# standalone 실행 시 app/ import path 확보
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.services.queue_service import QueueService  # noqa: E402


# ── mock ────────────────────────────────────────────────────────

class _MockJetson:
    """jetson.stop() 호출 추적 + 시간/실패 패턴 주입."""

    def __init__(self, stop_delay_s: float = 0.0, raise_exc: Exception | None = None):
        self.stop_delay_s = stop_delay_s
        self.raise_exc = raise_exc
        self.stop_call_count = 0

    async def stop(self) -> bool:
        self.stop_call_count += 1
        if self.stop_delay_s:
            await asyncio.sleep(self.stop_delay_s)
        if self.raise_exc:
            raise self.raise_exc
        return True


async def _long_action(name: str, duration: float = 10.0):
    """abort 대상 long-running task — sleep 으로 cancellation point 제공."""
    try:
        await asyncio.sleep(duration)
        return name
    except asyncio.CancelledError:
        raise  # propagate (실제 _run_scan 도 그렇게 동작)


# ── tests ───────────────────────────────────────────────────────

async def test_abort_no_active_returns_zero():
    """등록된 task 없으면 abort 호출은 no-op (count=0). jetson.stop() 도 호출 안 함."""
    svc = QueueService()
    jetson = _MockJetson()
    n = await svc.abort_active_scans("plotter-001", jetson)
    assert n == 0
    assert jetson.stop_call_count == 0


async def test_abort_cancels_active_task():
    """등록된 task 가 cancel 되고 jetson.stop() 호출됨."""
    svc = QueueService()
    jetson = _MockJetson()
    task = asyncio.create_task(_long_action("A"))
    svc.register_active_task("plotter-001", task)
    await asyncio.sleep(0.05)  # task 가 sleep 진입할 시간

    n = await svc.abort_active_scans("plotter-001", jetson)

    assert n == 1
    assert jetson.stop_call_count == 1
    await asyncio.sleep(0.05)  # cancel propagate
    assert task.cancelled() or (task.done() and isinstance(task.exception(), asyncio.CancelledError))


async def test_abort_cancels_multiple_tasks_per_plotter():
    """같은 plotter_id 등록 task 모두 cancel."""
    svc = QueueService()
    jetson = _MockJetson()
    tasks = [asyncio.create_task(_long_action(f"t{i}")) for i in range(3)]
    for t in tasks:
        svc.register_active_task("plotter-001", t)
    await asyncio.sleep(0.05)

    n = await svc.abort_active_scans("plotter-001", jetson)

    assert n == 3
    assert jetson.stop_call_count == 1
    await asyncio.sleep(0.05)
    for t in tasks:
        assert t.cancelled() or (t.done() and isinstance(t.exception(), asyncio.CancelledError))


async def test_abort_only_target_plotter():
    """다른 plotter_id task 는 영향 받지 않음 (plotter별 분리)."""
    svc = QueueService()
    jetson = _MockJetson()
    t1 = asyncio.create_task(_long_action("p1"))
    t2 = asyncio.create_task(_long_action("p2"))
    svc.register_active_task("plotter-001", t1)
    svc.register_active_task("plotter-002", t2)
    await asyncio.sleep(0.05)

    n = await svc.abort_active_scans("plotter-001", jetson)

    assert n == 1
    await asyncio.sleep(0.05)
    assert t1.cancelled() or (t1.done() and isinstance(t1.exception(), asyncio.CancelledError))
    assert not t2.done()  # 다른 plotter task 는 살아있음

    # cleanup
    t2.cancel()
    try:
        await t2
    except asyncio.CancelledError:
        pass


async def test_abort_stop_failure_still_cancels():
    """jetson.stop() 이 예외/timeout 던져도 task cancel 은 진행 (best-effort)."""
    svc = QueueService()
    jetson = _MockJetson(raise_exc=RuntimeError("MQTT 연결 끊김"))
    task = asyncio.create_task(_long_action("A"))
    svc.register_active_task("plotter-001", task)
    await asyncio.sleep(0.05)

    n = await svc.abort_active_scans("plotter-001", jetson)

    assert n == 1
    assert jetson.stop_call_count == 1  # 호출은 시도됨
    await asyncio.sleep(0.05)
    assert task.cancelled() or (task.done() and isinstance(task.exception(), asyncio.CancelledError))


async def test_abort_stop_timeout_still_cancels():
    """jetson.stop() 이 3초 timeout 초과해도 task cancel 진행."""
    svc = QueueService()
    jetson = _MockJetson(stop_delay_s=5.0)  # 5초 > 3초 timeout
    task = asyncio.create_task(_long_action("A"))
    svc.register_active_task("plotter-001", task)
    await asyncio.sleep(0.05)

    n = await svc.abort_active_scans("plotter-001", jetson)

    assert n == 1
    await asyncio.sleep(0.05)
    assert task.cancelled() or (task.done() and isinstance(task.exception(), asyncio.CancelledError))


async def test_done_task_auto_unregister():
    """task done 시 _active_tasks 에서 자동 제거됨 (add_done_callback)."""
    svc = QueueService()
    jetson = _MockJetson()

    async def _quick():
        return 42

    task = asyncio.create_task(_quick())
    svc.register_active_task("plotter-001", task)
    await task  # 즉시 done
    await asyncio.sleep(0.05)  # done_callback propagate

    # 이제 active task 없음 — abort 호출 시 count=0
    n = await svc.abort_active_scans("plotter-001", jetson)
    assert n == 0
    assert jetson.stop_call_count == 0


# ── standalone runner ───────────────────────────────────────────

async def _run_all():
    tests = [
        test_abort_no_active_returns_zero,
        test_abort_cancels_active_task,
        test_abort_cancels_multiple_tasks_per_plotter,
        test_abort_only_target_plotter,
        test_abort_stop_failure_still_cancels,
        test_abort_stop_timeout_still_cancels,
        test_done_task_auto_unregister,
    ]
    for t in tests:
        print(f"  {t.__name__} ... ", end="")
        try:
            await t()
            print("PASS")
        except AssertionError as e:
            print(f"FAIL\n    {e}")
            return False
        except Exception as e:
            print(f"ERROR\n    {type(e).__name__}: {e}")
            return False
    return True


if __name__ == "__main__":
    print("=== queue_service abort_active_scans unit tests ===")
    ok = asyncio.run(_run_all())
    print("=" * 50)
    print("ALL PASS" if ok else "SOME FAIL")
    sys.exit(0 if ok else 1)