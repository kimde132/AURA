"""POST /scan-queue — DCA 스캔 루프 (enterprise 모드, ADR-039).

AI 서버가 스캔 대상 section_id 목록을 제출하면 person_count 확인 후
즉시 또는 대기 후 첫 섹션 이동.
DCA가 snap(1회) + analyze/overview를 최초 forward.
이후 next_action 분기:
  SECTION_FINISH / null → 종료
  MOVE_FRONT|BACK → Z 이동 후 재촬영(frame_id++) + retry_target_ids 분기
  MOVE_LEFT|RIGHT|UP|DOWN / NEXT_AREA / MOVE_*_SECTION → XY 이동 후 재촬영(frame_id++) + retry_target_ids 분기
  그 외(미정의값) → unknown 분기 강제 종료

재촬영 후 분기 (_run_post_recapture_analysis):
  retry_target_ids 비어있음 → analyze_overview 계속
  retry_target_ids 있음 → 각 target_item_id별 analyze_retry 호출 (MAX_RETRY는 motion_service 측)

plan: docs/plan/scan_queue_retry_branch_alignment.md (RETRY 분기 정합 작업)
"""
from __future__ import annotations

import asyncio
import logging
import time

from fastapi import APIRouter, Request, status
from pydantic import BaseModel

from app.core.deps import get_motion_service, get_queue_service
from app.services.scan_planner import plan_path

log = logging.getLogger(__name__)
router = APIRouter(tags=["scan"])

# 매직 넘버는 Settings로 외부화 (dca_magic_numbers_to_env plan).
# 모듈 상수가 필요한 경우는 motion_svc.settings.{이름}으로 참조.

_XY_ACTIONS = frozenset({
    "MOVE_RIGHT", "MOVE_LEFT", "MOVE_UP", "MOVE_DOWN",
    "NEXT_AREA", "MOVE_RIGHT_SECTION", "MOVE_UP_SECTION",
})
_XY_ACTION_TO_DIR: dict[str, str] = {
    "MOVE_RIGHT":         "+x",
    "MOVE_LEFT":          "-x",
    "MOVE_UP":            "+y",
    "MOVE_DOWN":          "-y",
    "NEXT_AREA":          "+x",
    "MOVE_RIGHT_SECTION": "+x",
    "MOVE_UP_SECTION":    "+y",
}


class ScanQueueRequest(BaseModel):
    sections: list[int]
    plotter_id: str
    zone_id: str = ""
    # ADR-047/039 운영자 수동 트리거 통합: BE가 scan_id를 생성해 외부 주입할 수 있다.
    # 미지정 시 DCA가 자체 생성 (자동 흐름 호환).
    scan_id: int | None = None
    trigger_source: str = "access"  # "access" (AI 자동) | "manual" (BE /scans)


async def _z_home_safe(jetson, label: str) -> None:
    """z_home 실패해도 스캔 계속. 누적 오차 리셋 목적."""
    try:
        await jetson.z_home()
    except Exception as e:
        log.warning("[scan_section] z_home 실패 (%s) — 계속 진행 (%s: %s)",
                    label, type(e).__name__, e)


async def _move_z_safe(jetson, direction: str, dist: float, label: str) -> None:
    """move_z 실패해도 스캔 계속."""
    try:
        await jetson.move_z(direction, dist)
    except Exception as e:
        log.warning("[scan_section] move_z %s %.1fmm 실패 (%s) — 계속 진행 (%s: %s)",
                    direction, dist, label, type(e).__name__, e)


async def _run_post_recapture_analysis(
    *,
    response,
    image_data: bytes,
    motion_svc,
    scan_id: int,
    section_id: int,
    frame_id: int,
    zone_id: str,
    emit,
    z_mm: float | None,
):
    """재촬영 후 SSS 분석 호출. retry_target_ids 유무로 분기.

    - retry_target_ids가 있으면 각 target_item_id별로 analyze_retry 호출 (MAX_RETRY는 motion_service 측 정책).
      마지막 retry_resp의 next_action을 다음 메인 루프 응답으로 반환.
    - 비어있으면 analyze_overview 계속 호출.

    plan: docs/plan/scan_queue_retry_branch_alignment.md §2-3
    """
    pending_retry_ids = list(response.retry_target_ids or [])

    # read_fail_count vs retry_target_ids 정합성 검증 (검증·로깅, 분기는 retry_target_ids 단독)
    if response.read_fail_count != len(pending_retry_ids):
        log.warning(
            "[scan_section] SSS response inconsistent: read_fail_count=%d retry_target_ids=%s "
            "— proceeding with retry_target_ids",
            response.read_fail_count, pending_retry_ids,
        )

    if pending_retry_ids:
        retry_resp = response
        for idx, target_id in enumerate(pending_retry_ids):
            await emit("analyzing", current_action=f"analyze_retry({target_id})")
            retry_resp = await motion_svc.execute_analyze_retry(
                image_data=image_data,
                scan_id=scan_id,
                section_id=section_id,
                target_item_id=target_id,
                retry_count=idx + 1,
                frame_id=frame_id,
                zone_id=zone_id,
            )
            if not retry_resp.next_action or retry_resp.next_action == "SECTION_FINISH":
                break
        return retry_resp

    await emit("analyzing", current_action="analyze_overview")
    overview_kwargs = {
        "image_data": image_data,
        "scan_id": scan_id,
        "section_id": section_id,
        "frame_id": frame_id,
        "zone_id": zone_id,
    }
    if z_mm is not None:
        overview_kwargs["z_mm"] = z_mm
    return await motion_svc.execute_analyze_overview(**overview_kwargs)


async def _scan_section(
    section_id: int,
    scan_id: int,
    jetson,
    motion_svc,
    plotter_id: str | None = None,
    zone_id: str | None = None,
    trigger_source: str = "access",
) -> None:
    log.info("[scan_section] start section_id=%d scan_id=%d", section_id, scan_id)

    zone_id = zone_id or motion_svc.settings.ZONE_ID

    async def _emit(status: str, **kwargs) -> None:
        await motion_svc.send_scan_state(
            scan_id=scan_id,
            section_id=section_id,
            status=status,
            plotter_id=plotter_id,
            zone_id=zone_id,
            trigger_source=trigger_source,
            **kwargs,
        )

    # 1. goto_sec 전 Z=0 확보
    #    Jetson 펌웨어가 goto_sec 내에서 Z를 자동 처리하지 않으므로 DCA가 직접 관리.
    await _emit("moving", current_action="goto_sec")
    await _z_home_safe(jetson, "pre-goto_sec")

    # 2. goto_sec → XY 이동 (Z 변화 없음)
    await jetson.set_position(str(section_id))
    await asyncio.sleep(motion_svc.settings.XY_SETTLE_SEC)
    log.info("[scan_section] 이동 완료 section_id=%d — Z 복원 후 snap", section_id)

    # 3. overview 촬영 높이 복원 (Z=0 → Z=OVERVIEW_Z_MM)
    await _move_z_safe(jetson, "+z", motion_svc.settings.OVERVIEW_Z_MM, "pre-snap")
    await asyncio.sleep(motion_svc.settings.Z_SETTLE_SEC)  # Z 안정화

    # 4. snap 1회 — 섹션 도착 후 정지 상태에서 촬영
    await _emit("scanning", current_action="snap")
    image_data = await jetson.shot_image()
    if not image_data:
        log.error("[scan_section] snap 실패 section_id=%d — 섹션 스킵", section_id)
        await _emit("error", error_message="snap failed (initial)")
        return

    # 5. z_home — 누적 오차 리셋 (매 snap 직후 필수)
    await _z_home_safe(jetson, "post-snap")
    await asyncio.sleep(motion_svc.settings.Z_HOME_SETTLE_SEC)

    # 6. overview 1회 forward → SSS
    frame_id = 1

    await _emit("analyzing", current_action="analyze_overview")
    response = await motion_svc.execute_analyze_overview(
        image_data=image_data,
        scan_id=scan_id,
        section_id=section_id,
        frame_id=frame_id,
        zone_id=zone_id,
        z_mm=motion_svc.settings.OVERVIEW_Z_MM,
    )

    # 7. next_action 분기 루프
    # non-finish next_action(MOVE_*, NEXT_AREA, unknown 등) 누적 카운터.
    # 2회 누적 시 다음 섹션으로 강제 진행 — 같은 섹션에서 SSS가 비정상 무한 분기 보내는 경우
    # 시연 시간 지연 방지 (hotfix/be 강력 정책).
    non_finish_count = 0
    NON_FINISH_LIMIT = 2

    for _iteration in range(motion_svc.settings.SCAN_MAX_ITERATIONS):
        next_action = response.next_action

        if not next_action:
            log.warning("[scan] next_action=null — SECTION_FINISH로 처리 (section_id=%d)", section_id)
            break

        if next_action == "SECTION_FINISH":
            log.info("[scan_section] SECTION_FINISH section_id=%d", section_id)
            break

        # SECTION_FINISH 아닌 next_action 누적 — LIMIT 초과 시 강제 종료
        non_finish_count += 1
        if non_finish_count > NON_FINISH_LIMIT:
            log.warning(
                "[scan_section] non-finish next_action %d회 누적 — 강제 SECTION_FINISH "
                "section_id=%d (last=%s)",
                non_finish_count, section_id, next_action,
            )
            # status="aborted": 의도된 자동 중단. "finished"(성공)와 "error"(스캔 실패) 사이.
            # SSS가 SECTION_FINISH 안 보내고 무한 분기 시 시연 시간 보호용 종료.
            await _emit(
                "aborted",
                error_message=f"non-finish next_action {non_finish_count}회 누적 — 자동 종료",
            )
            await motion_svc._handle_section_finish(
                scan_id=scan_id,
                section_id=section_id,
                zone_id=zone_id,
                last_response=response,
            )
            return

        if next_action in ("MOVE_FRONT", "MOVE_BACK"):
            dist = response.next_action_mm or 0.0
            if dist <= 0:
                # next_action_mm == 0 with MOVE_* — SSS 응답 이상. 안전 종료.
                log.warning(
                    "[scan_section] next_action=%s with next_action_mm=0 — abort. section_id=%d frame_id=%d",
                    next_action, section_id, frame_id,
                )
                await _emit("error", error_message=f"next_action_mm=0 with {next_action}")
                await motion_svc._handle_section_finish(scan_id, section_id, zone_id, response)
                return
            # _handle_z_action이 execute_analyze_overview 내부에서 move_z + Z_SETTLE_SEC 완료.
            # 해당 Z 위치에서 재촬영 후 z_home.
            log.info("[scan_section] %s — 재촬영 section_id=%d", next_action, section_id)
            await _emit("moving", current_action=next_action)
            await _emit("scanning", current_action=f"snap({next_action})")
            image_data = await jetson.shot_image()
            if not image_data:
                log.error("[scan_section] %s 재촬영 실패 section_id=%d — 강제 종료", next_action, section_id)
                await _emit("error", error_message=f"snap failed ({next_action})")
                await motion_svc._handle_section_finish(scan_id, section_id, zone_id, response)
                return
            await _z_home_safe(jetson, f"post-snap({next_action})")
            frame_id += 1
            response = await _run_post_recapture_analysis(
                response=response,
                image_data=image_data,
                motion_svc=motion_svc,
                scan_id=scan_id,
                section_id=section_id,
                frame_id=frame_id,
                zone_id=zone_id,
                emit=_emit,
                z_mm=None,
            )
            continue

        if next_action in _XY_ACTIONS:
            dist = response.next_action_mm or 0.0
            if dist <= 0:
                log.warning(
                    "[scan_section] next_action=%s with next_action_mm=0 — abort. section_id=%d frame_id=%d",
                    next_action, section_id, frame_id,
                )
                await _emit("error", error_message=f"next_action_mm=0 with {next_action}")
                await motion_svc._handle_section_finish(scan_id, section_id, zone_id, response)
                return
            direction = _XY_ACTION_TO_DIR[next_action]
            log.info(
                "[scan_section] XY 이동: %s dir=%s dist=%.1fmm section_id=%d",
                next_action, direction, dist, section_id,
            )
            await _emit("moving", current_action=next_action)
            # Z=0 상태(z_home 후)로 XY 이동 → 안전
            await jetson.move(direction, int(dist))
            await asyncio.sleep(motion_svc.settings.XY_MOVE_SETTLE_SEC)
            # overview 촬영 높이 복원 후 snap
            await _move_z_safe(jetson, "+z", motion_svc.settings.OVERVIEW_Z_MM, f"pre-snap({next_action})")
            await asyncio.sleep(motion_svc.settings.Z_SETTLE_SEC)  # Z 안정화
            await _emit("scanning", current_action=f"snap({next_action})")
            image_data = await jetson.shot_image()
            if not image_data:
                log.error("[scan_section] XY 이동 후 snap 실패 section_id=%d — 강제 종료", section_id)
                await _emit("error", error_message=f"snap failed ({next_action})")
                await motion_svc._handle_section_finish(scan_id, section_id, zone_id, response)
                return
            await _z_home_safe(jetson, f"post-snap({next_action})")
            frame_id += 1
            response = await _run_post_recapture_analysis(
                response=response,
                image_data=image_data,
                motion_svc=motion_svc,
                scan_id=scan_id,
                section_id=section_id,
                frame_id=frame_id,
                zone_id=zone_id,
                emit=_emit,
                z_mm=motion_svc.settings.OVERVIEW_Z_MM,
            )
            continue

        log.warning(
            "[scan_section] unknown next_action=%s section_id=%d — SECTION_FINISH 강제 처리",
            next_action, section_id,
        )
        await _emit("error", error_message=f"unknown next_action={next_action}")
        await motion_svc._handle_section_finish(
            scan_id=scan_id,
            section_id=section_id,
            zone_id=zone_id,
            last_response=response,
        )
        return

    else:
        max_iter = motion_svc.settings.SCAN_MAX_ITERATIONS
        log.warning(
            "[scan_section] SCAN_MAX_ITERATIONS=%d 초과 — SECTION_FINISH 강제 처리 section_id=%d",
            max_iter, section_id,
        )
        await _emit("error", error_message=f"SCAN_MAX_ITERATIONS exceeded ({max_iter})")
        await motion_svc._handle_section_finish(
            scan_id=scan_id,
            section_id=section_id,
            zone_id=zone_id,
            last_response=None,
        )
        return

    # 정상 SECTION_FINISH break 경로
    await _emit("finished")


async def _resolve_scan_order(
    sections: list[int],
    jetson,
    motion_svc,
) -> list[int]:
    """sections > 1 일 때 TSP optimal 순서 산출 (Held-Karp DP).

    실패 시 (좌표 조회 실패, plotter 위치 query 실패 등) fallback to 원본 order —
    safety 우선, 정렬은 best-effort.
    """
    if len(sections) <= 1:
        return list(sections)
    try:
        # plotter 현재 XY 위치
        pos = await jetson.get_position()
        current_xy = (float(pos.get("p_x", 0.0)), float(pos.get("p_y", 0.0)))

        # 각 section 좌표 조회 (motion_svc 가 가진 section_service 사용)
        section_service = getattr(motion_svc, "_section_service", None)
        if section_service is None:
            log.warning("[run_scan] section_service 없음 — TSP 정렬 skip")
            return list(sections)
        section_coords: dict[int, tuple[float, float]] = {}
        for sid in sections:
            sec = await section_service.get_section(sid)
            if sec.x_mm is None or sec.y_mm is None:
                log.warning(
                    "[run_scan] section_id=%d 좌표 없음 — TSP 정렬 skip (원본 순서)", sid,
                )
                return list(sections)
            section_coords[sid] = (float(sec.x_mm), float(sec.y_mm))

        ordered = plan_path(current_xy, list(sections), section_coords)
        log.info(
            "[run_scan] TSP planner: current=(%.1f,%.1f) sections=%s → ordered=%s",
            current_xy[0], current_xy[1], sections, ordered,
        )
        return ordered
    except Exception as e:
        log.warning(
            "[run_scan] TSP 정렬 실패 — 원본 순서 fallback (%s: %s)",
            type(e).__name__, e,
        )
        return list(sections)


async def _run_scan(
    sections: list[int],
    plotter_id: str,
    jetson,
    motion_svc,
    scan_id: int,
    zone_id: str = "",
    trigger_source: str = "access",
) -> dict:
    if not sections:
        log.warning("[run_scan] sections 비어있음 — 이동 없음")
        return {"scan_id": scan_id, "sections": sections, "plotter_id": plotter_id}

    # multi-section 이면 TSP planner 로 optimal 순서 산출 (n≤20 Held-Karp DP).
    # vision pipeline 의 final_candidate_sections 는 multi-element 가능.
    ordered_sections = await _resolve_scan_order(sections, jetson, motion_svc)

    section_id = ordered_sections[0]  # error_message 등에서 첫 section 참조
    aborted = False
    try:
        for section_id in ordered_sections:
            await _scan_section(
                section_id,
                scan_id,
                jetson,
                motion_svc,
                plotter_id=plotter_id,
                zone_id=zone_id,
                trigger_source=trigger_source,
            )
    except asyncio.CancelledError:
        # 안전 보강: PLOTTER_ENTER 시 abort_active_scans 가 task.cancel() 호출.
        # plotter 는 이미 jetson.stop() 으로 물리 정지 — finally 의 home() 도 skip 해야
        # cancel 후 다시 움직이는 위험 차단.
        aborted = True
        log.warning(
            "[run_scan] aborted by PLOTTER_ENTER emergency stop scan_id=%d section_id=%d",
            scan_id, section_id,
        )
        # abort 알림 fire-and-forget — CancelledError 영향 받지 않도록 새 task 로 분리
        asyncio.create_task(motion_svc.send_scan_state(
            scan_id=scan_id,
            section_id=section_id,
            status="error",
            plotter_id=plotter_id,
            zone_id=zone_id or motion_svc.settings.ZONE_ID,
            trigger_source=trigger_source,
            error_message="aborted by PLOTTER_ENTER emergency stop",
        ))
        raise  # cancellation propagate — task 종료
    except Exception:
        log.exception("[run_scan] section_id=%d 스캔 실패 (ordered=%s)", section_id, ordered_sections)
        await motion_svc.send_scan_state(
            scan_id=scan_id,
            section_id=section_id,
            status="error",
            plotter_id=plotter_id,
            zone_id=zone_id or motion_svc.settings.ZONE_ID,
            trigger_source=trigger_source,
            error_message="unhandled exception in _scan_section",
        )
    finally:
        if aborted:
            # plotter 가 이미 jetson.stop() 으로 정지 상태. home() 호출하면 다시 움직임 → 사람 충돌 위험.
            log.info(
                "[run_scan] aborted — home() skip (plotter already stopped) scan_id=%d", scan_id,
            )
        else:
            # 스캔 종료 후 home 복귀 — 정상·예외 모든 경로에서 보장 (abort 제외).
            # home 실패는 시연 영향 X로 흡수 (다음 ENTER 시 z_home + goto_sec이 재정의).
            # MQTT 연결 끊김(rc=4)·Jetson 응답 없음(timeout)은 운영 환경 일시 문제로 traceback 생략.
            try:
                await jetson.home()
                log.info("[run_scan] home 복귀 완료 scan_id=%d", scan_id)
            except Exception as e:
                log.warning("[run_scan] home 복귀 실패 scan_id=%d — 무시 (%s: %s)",
                            scan_id, type(e).__name__, e)
    return {"scan_id": scan_id, "sections": sections, "plotter_id": plotter_id}


@router.post("/scan-queue", status_code=status.HTTP_202_ACCEPTED)
async def post_scan_queue(payload: ScanQueueRequest, request: Request) -> dict:
    queue_svc = get_queue_service(request)
    motion_svc = get_motion_service(request)
    jetson = request.app.state.services["jetson"]
    person_count = await queue_svc.get_person_count(payload.plotter_id)

    # scan_id: BE가 외부 주입했으면 그대로, 자동 흐름이면 DCA 자체 생성
    scan_id = payload.scan_id if payload.scan_id is not None else int(time.time() * 1000)

    log.info(
        "[scan-queue] scan_id=%d sections=%s plotter_id=%s trigger_source=%s person_count=%d",
        scan_id, payload.sections, payload.plotter_id, payload.trigger_source, person_count,
    )

    # accepted 단계 push — 자동 흐름에서는 DCA가 emit, 수동 흐름에서는 BE가 이미 emit했지만
    # 동일 흐름 보장을 위해 DCA에서도 한 번 더 발화한다 (멱등).
    if payload.sections:
        await motion_svc.send_scan_state(
            scan_id=scan_id,
            section_id=payload.sections[0],
            status="accepted",
            plotter_id=payload.plotter_id,
            zone_id=payload.zone_id or motion_svc.settings.ZONE_ID,
            trigger_source=payload.trigger_source,
        )

    scan_task = asyncio.create_task(
        queue_svc.enqueue_or_execute(
            payload.plotter_id,
            lambda: _run_scan(
                payload.sections,
                payload.plotter_id,
                jetson,
                motion_svc,
                scan_id=scan_id,
                zone_id=payload.zone_id,
                trigger_source=payload.trigger_source,
            ),
            section_id=payload.sections[0] if payload.sections else None,
        )
    )
    # PLOTTER_ENTER 시 abort 대상으로 등록. task done 시 자동 unregister.
    queue_svc.register_active_task(payload.plotter_id, scan_task)

    queued = person_count > 0
    return {
        "scan_id": scan_id,
        "status": "queued" if queued else "accepted",
        "message": "인원 감지 중 — 대기 큐에 등록되었습니다" if queued else "즉시 스캔을 시작합니다",
        "sections": payload.sections,
        "plotter_id": payload.plotter_id,
        "trigger_source": payload.trigger_source,
    }
