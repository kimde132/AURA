"""인원 캐시 + 요청 큐 서비스 (ADR-029, ADR-047).

plotter_id별 person_count를 asyncio 변수로 관리한다.
person_count > 0일 때 /shot-image · /move 요청을 asyncio.Queue에 대기시킨다.
ZONE_EXIT + count==0 수신 시 큐를 순차 드레인하여 HTTP 응답을 반환한다.

큐 항목은 (action_fn: Callable[[], Coroutine], asyncio.Future) 튜플로 저장하여
어떤 작업이든 callable 형태로 등록 가능하다.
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
    ) -> T:
        """person_count == 0이면 즉시 실행, > 0이면 큐에 넣고 Future 대기."""
        count = await self.get_person_count(plotter_id)
        if count == 0:
            return await action_fn()

        loop = asyncio.get_event_loop()
        fut: asyncio.Future[T] = loop.create_future()
        await self._get_queue(plotter_id).put((action_fn, fut))
        log.info(
            "enqueue plotter=%s (person_count=%d) — HTTP 응답 대기",
            plotter_id, count,
        )

        # TOCTOU 방어: get_person_count(①)와 queue.put(②) 사이에
        # PLOTTER_EXIT + drain_queue가 실행되면 빈 큐를 보고 drain이 먼저 반환된다.
        # put 직후 count를 재확인해서 이미 0이면 drain을 즉시 호출한다.
        if await self.get_person_count(plotter_id) == 0:
            log.info("put 후 count==0 확인 — drain 즉시 실행 plotter=%s", plotter_id)
            await self.drain_queue(plotter_id)

        return await fut

    async def drain_queue(self, plotter_id: str) -> None:
        """해당 plotter_id 큐를 순차 드레인. 개별 실패 시 해당 Future만 에러 처리."""
        queue = self._queues.get(plotter_id)
        if not queue or queue.empty():
            return
        log.info("drain_queue plotter=%s qsize=%d", plotter_id, queue.qsize())
        while not queue.empty():
            try:
                action_fn, fut = queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            if fut.done():
                continue

            # 드레인 중 PLOTTER_ENTER가 오면 즉시 중단
            count = await self.get_person_count(plotter_id)
            if count > 0:
                await queue.put((action_fn, fut))
                log.info(
                    "drain_queue 중단: person_count=%d plotter=%s — 다음 EXIT 때 재개",
                    count, plotter_id,
                )
                break

            try:
                result = await action_fn()
                fut.set_result(result)
            except Exception as exc:
                log.warning("drain_queue 실행 실패: %s", exc)
                fut.set_exception(exc)

    def _get_queue(self, plotter_id: str) -> asyncio.Queue:
        if plotter_id not in self._queues:
            self._queues[plotter_id] = asyncio.Queue()
        return self._queues[plotter_id]
