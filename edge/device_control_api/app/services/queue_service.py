"""인원 캐시 + 요청 큐 서비스 (ADR-029, ADR-047).

plotter_id별 person_count를 asyncio 변수로 관리한다.
person_count > 0일 때 /shot-image · /move 요청을 asyncio.Queue에 대기시킨다.
ZONE_EXIT + count==0 수신 시 큐를 순차 드레인하여 HTTP 응답을 반환한다.

큐 항목은 (section_id, action_fn, asyncio.Future) 튜플로 저장한다.
section_id는 스캔 큐 가시화 용 — 운영 로그에서 어떤 섹션이 대기 중인지 보기 위함.
section 정보가 없는 호출(/shot-image, /move 등)은 section_id=None.

scan in-flight serialize (2026-05-24):
plotter_id별 asyncio.Lock으로 같은 plotter에서 동시 다발 _run_scan을 직렬화한다.
person_count==0 분기에서 즉시 실행하던 path가 lock 보호 — 짧은 간격으로 scan-queue가
두 번 도착해도 두 번째는 첫 번째 끝날 때까지 대기 (Jetson "snap in progress (busy)"
race condition 차단).
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

log = logging.getLogger(__name__)

T = TypeVar("T")


class QueueService:
    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue] = {}
        self._counts: dict[str, int] = {}
        # plotter_id별 in-flight scan lock — 같은 plotter 동시 _run_scan 직렬화.
        # Jetson snap 명령이 진행 중인데 두 번째 scan-queue 가 즉시 시작해
        # "busy" 응답 받는 race condition 차단.
        self._scan_locks: dict[str, asyncio.Lock] = {}
        # plotter_id별 in-flight scan task tracking — PLOTTER_ENTER 안전 보강용.
        # 사람이 접근하면 motion_service 가 abort_active_scans 호출해서
        # 1) jetson.stop() 동기 발사 → plotter 물리 정지
        # 2) tracking 된 task 들 cancel → DCA 측 후속 명령 차단
        self._active_tasks: dict[str, set[asyncio.Task]] = {}

    # ── person_count ──────────────────────────────────────────────────────

    async def get_person_count(self, plotter_id: str) -> int:
        return self._counts.get(plotter_id, 0)

    async def set_person_count(self, plotter_id: str, count: int) -> None:
        self._counts[plotter_id] = count
        log.debug("person_count[%s] = %d", plotter_id, count)

    # ── 요청 큐 ──────────────────────────────────────────────────────────

    async def enqueue_or_execute(
        self,
        plotter_id: str,
        action_fn: Callable[[], Coroutine[Any, Any, T]],
        section_id: int | None = None,
    ) -> T:
        """person_count == 0이면 (scan lock 보호하에) 즉시 실행, > 0이면 큐에 넣고 Future 대기.

        section_id: scan-queue 호출 시 어떤 섹션이 대기 중인지 로그에 표기.

        scan lock: 같은 plotter_id 에서 _run_scan 이 이미 진행 중이면 이번 호출은
        끝날 때까지 await — Jetson snap 동시 호출로 인한 "busy" race condition 차단.
        """
        count = await self.get_person_count(plotter_id)
        if count == 0:
            lock = self._get_scan_lock(plotter_id)
            if lock.locked():
                log.info(
                    "[queue] plotter=%s scan in-flight — 직전 _run_scan 끝날 때까지 wait (section=%s)",
                    plotter_id, section_id if section_id is not None else "-",
                )
            async with lock:
                return await action_fn()

        loop = asyncio.get_event_loop()
        fut: asyncio.Future[T] = loop.create_future()
        await self._get_queue(plotter_id).put((section_id, action_fn, fut))
        log.info(
            "[queue] ENQUEUE plotter=%s section=%s (person_count=%d) — 대기 큐: %s",
            plotter_id, section_id if section_id is not None else "-",
            count, self._section_snapshot(plotter_id),
        )

        # TOCTOU 방어: get_person_count(①)와 queue.put(②) 사이에
        # PLOTTER_EXIT + drain_queue가 실행되면 빈 큐를 보고 drain이 먼저 반환된다.
        # put 직후 count를 재확인해서 이미 0이면 drain을 즉시 호출한다.
        if await self.get_person_count(plotter_id) == 0:
            log.info("[queue] put 후 count==0 확인 — drain 즉시 실행 plotter=%s", plotter_id)
            await self.drain_queue(plotter_id)

        return await fut

    async def drain_queue(self, plotter_id: str) -> None:
        """해당 plotter_id 큐를 순차 드레인. 개별 실패 시 해당 Future만 에러 처리."""
        queue = self._queues.get(plotter_id)
        if not queue or queue.empty():
            return
        log.info(
            "[queue] DRAIN start plotter=%s qsize=%d sections=%s",
            plotter_id, queue.qsize(), self._section_snapshot(plotter_id),
        )
        while not queue.empty():
            try:
                section_id, action_fn, fut = queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            if fut.done():
                continue

            # 드레인 중 PLOTTER_ENTER가 오면 즉시 중단
            count = await self.get_person_count(plotter_id)
            if count > 0:
                await queue.put((section_id, action_fn, fut))
                log.info(
                    "[queue] DRAIN 중단: person_count=%d plotter=%s — 다음 EXIT 때 재개 (남은=%s)",
                    count, plotter_id, self._section_snapshot(plotter_id),
                )
                break

            log.info(
                "[queue] DRAIN → plotter=%s section=%s (remaining=%d)",
                plotter_id, section_id if section_id is not None else "-", queue.qsize(),
            )
            lock = self._get_scan_lock(plotter_id)
            try:
                async with lock:
                    result = await action_fn()
                fut.set_result(result)
            except Exception as exc:
                log.warning("[queue] DRAIN 실행 실패: %s", exc)
                fut.set_exception(exc)

    def _get_queue(self, plotter_id: str) -> asyncio.Queue:
        if plotter_id not in self._queues:
            self._queues[plotter_id] = asyncio.Queue()
        return self._queues[plotter_id]

    def _get_scan_lock(self, plotter_id: str) -> asyncio.Lock:
        if plotter_id not in self._scan_locks:
            self._scan_locks[plotter_id] = asyncio.Lock()
        return self._scan_locks[plotter_id]

    # ── 안전 보강: in-flight scan tracking + abort ─────────────────────────

    def register_active_task(self, plotter_id: str, task: asyncio.Task) -> None:
        """in-flight _run_scan task 등록 — PLOTTER_ENTER 시 abort 대상.

        task done 시 자동 unregister (add_done_callback).
        """
        bucket = self._active_tasks.setdefault(plotter_id, set())
        bucket.add(task)
        task.add_done_callback(lambda t, pid=plotter_id: self._active_tasks.get(pid, set()).discard(t))

    async def abort_active_scans(self, plotter_id: str, jetson) -> int:
        """PLOTTER_ENTER 시 안전 보강 — plotter 즉시 정지 + in-flight task cancel.

        순서 critical:
          1. jetson.stop() 동기 await (응답까지) — plotter 물리 정지 보장
          2. task.cancel() — DCA 측 후속 명령 차단 (_run_scan 의 다음 stage 진입 X)

        2 를 1 보다 먼저 하면 cancel된 task 가 MQTT publish 도중이었을 경우
        plotter 가 명령 받고 실행 → 사람 충돌 위험.

        반환: cancel 시도한 task 개수.
        """
        tasks = self._active_tasks.get(plotter_id, set())
        pending = [t for t in tasks if not t.done()]
        if not pending:
            return 0

        log.warning(
            "[abort_active_scans] plotter=%s — %d active scan(s) 감지, emergency stop",
            plotter_id, len(pending),
        )

        # 1. plotter 물리 정지 먼저 (timeout 3s — stop 명령은 가벼움)
        try:
            await asyncio.wait_for(jetson.stop(), timeout=3.0)
            log.info("[abort_active_scans] jetson.stop() OK plotter=%s", plotter_id)
        except Exception as e:
            log.warning(
                "[abort_active_scans] jetson.stop() 실패 — task cancel 은 그대로 진행 (%s: %s)",
                type(e).__name__, e,
            )

        # 2. task cancel — _run_scan 의 await point 에서 CancelledError 발생,
        #    finally 의 home() 은 cancellation 분기에서 skip 됨
        for task in pending:
            if not task.done():
                task.cancel()
        return len(pending)

    def _section_snapshot(self, plotter_id: str) -> list[int | str]:
        """현재 큐에 쌓여 있는 section_id 스냅샷. 운영 로그용 — 정확도 best-effort.

        asyncio.Queue 내부 deque(_queue) 직접 read — 변경 없이 조회만.
        """
        q = self._queues.get(plotter_id)
        if not q:
            return []
        try:
            return [
                (item[0] if item[0] is not None else "-")
                for item in list(q._queue)  # type: ignore[attr-defined]
            ]
        except Exception:
            return []
