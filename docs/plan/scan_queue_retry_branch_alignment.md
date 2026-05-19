# scan_queue.py RETRY 분기 코드 정합 작업

> 작성일: 2026-05-19 (최초) · 2026-05-19 (swagger 기준 결정 확정)
> 상태: 결정 완료 — 구현 대기
> 관련 문서: [`../api/sss/external_api.md`](../api/sss/external_api.md), [`../api/mqtt/protocol.md`](../api/mqtt/protocol.md) §4-3
> 관련 plan: [`scan_image_upload_dca.md`](scan_image_upload_dca.md) (본 plan이 선행되면 V5 검증 가능)
> 정본: SSS swagger (request 양식) + 우리 측 `AnalysisResponse` 모델 (response) + 응답 sample 3종

## 1. 배경 — 코드와 SSS 실제 동작 사이 두 가지 갭

SSS의 실제 응답 구조를 swagger·sample·`AnalysisResponse` 모델로 검증한 결과, 현재 `scan_queue.py`에 **두 가지 갭**이 있다.

### 갭 1: `next_action == "RETRY"`는 SSS에 없는 값 — 죽은 코드

응답 sample 3종(`docs/api/sss/samples/`) 검증:

| 파일 | next_action | retry_target_ids | read_success_count | read_fail_count |
|---|---|---|---|---|
| `overview_finish_all_success.json` | `SECTION_FINISH` | `[]` | 1 | 0 |
| `overview_move_front_all_retry.json` | `MOVE_FRONT` | `[1]` | 0 | 1 |
| `overview_move_front_mixed.json` | `MOVE_FRONT` | `[2]` | 1 | 1 |

**`next_action == "RETRY"` 값이 존재하지 않는다.** retry 의도는 `retry_target_ids`(재시도 대상 item_id 목록) + `next_action`(이동 명령)의 **조합**으로 표현됨. `AnalysisResponse.next_action`이 `str` 타입이라 임의 값 허용은 가능하지만, 실제 SSS는 `MOVE_*` / `SECTION_FINISH` / 알려진 motion action만 보낸다.

→ 현재 `scan_queue.py:201-224`의 `if next_action == "RETRY":` 분기는 **실행되지 않는 죽은 코드**.

### 갭 2: 재촬영 후 항상 `analyze_overview` — `retry_target_ids` 분기 누락

mqtt/protocol.md §4-3 retry 흐름:
```
SSS next_action (MOVE_* + next_action_mm)
  ▼
goto_xy { dir, dist: next_action_mm }
  ▼
2초 안정화 대기
  ▼
snap → z_home → SSS /analyze/retry  (target_item_id 유지)
```

→ 재촬영 후 호출할 SSS 엔드포인트는 **`retry_target_ids` 유무로 결정**되어야 한다:
- `len(retry_target_ids) > 0` → 각 `target_item_id`별로 `/analyze/retry` 호출
- 비어있음 → `/analyze/overview` 계속 호출

현재 코드(`scan_queue.py:144-199`)는 MOVE_* 분기에서 **항상 `execute_analyze_overview`** 호출. `retry_target_ids`를 보지 않는다.

## 2. 결정 사항

### 2-1. 죽은 코드 제거
`scan_queue.py:201-224`의 `if next_action == "RETRY":` 분기 전체 삭제. 코드 주석 *"snap 없음 — 기존 overview 이미지 재사용"*도 함께 삭제.

### 2-2. MOVE_* 분기에 `retry_target_ids` 분기 추가
재촬영 후 호출 엔드포인트를 응답의 `retry_target_ids` 유무로 분기. 본 plan §3 P2 참조.

### 2-3. 코드 스케치

```python
# scan_queue.py — MOVE_FRONT/BACK 또는 _XY_ACTIONS 분기 내부
if next_action in ("MOVE_FRONT", "MOVE_BACK") or next_action in _XY_ACTIONS:
    dist = response.next_action_mm or 0.0
    if dist <= 0:
        # P3: next_action_mm == 0 with MOVE_* — SSS 응답 이상. 안전 종료
        log.warning(
            "[scan_section] next_action=%s with next_action_mm=0 — abort. "
            "section_id=%d frame_id=%d", next_action, section_id, frame_id,
        )
        await _emit("error", error_message=f"next_action_mm=0 with {next_action}")
        await motion_svc._handle_section_finish(...)
        return

    # 이동 (Z 또는 XY)
    if next_action in ("MOVE_FRONT", "MOVE_BACK"):
        # _handle_z_action 내부에서 move_z + sleep 처리 (기존)
        ...
    else:
        await jetson.move(direction, int(dist))
        await asyncio.sleep(5.0)
        await _move_z_safe(jetson, "+z", _OVERVIEW_Z_MM, ...)

    # 재촬영
    image_data = await jetson.shot_image()
    if not image_data:
        ...
        return
    await _z_home_safe(jetson, ...)
    frame_id += 1

    # P1·P2: retry_target_ids 유무로 호출 엔드포인트 분기
    pending_retry_ids = list(response.retry_target_ids or [])
    # P5: read_fail_count vs retry_target_ids 정합성 검증 (검증·로깅만, 분기는 retry_target_ids 단독)
    if response.read_fail_count != len(pending_retry_ids):
        log.warning(
            "[scan_section] SSS response inconsistent: read_fail_count=%d retry_target_ids=%s — "
            "proceeding with retry_target_ids", response.read_fail_count, pending_retry_ids,
        )

    if pending_retry_ids:
        # 각 target_item_id 별로 analyze_retry 호출 (MAX_RETRY 한도)
        for idx, target_id in enumerate(pending_retry_ids):
            retry_resp = await motion_svc.execute_analyze_retry(
                image_data=image_data,
                scan_id=scan_id,
                section_id=section_id,
                target_item_id=target_id,
                retry_count=idx + 1,  # MAX_RETRY=3은 motion_service 측 정책
                zone_id=zone_id,
                # frame_id 시그니처 확장 검토 (§4-3)
            )
            if not retry_resp.next_action or retry_resp.next_action == "SECTION_FINISH":
                break
            # retry_resp.next_action이 또 MOVE_*면 재귀적으로 본 분기 진입 (다음 loop iteration)
        # for 끝까지 break 안 됐고 next_action이 살아있으면 다음 SSS 응답으로 일반 분기 재진입
        response = retry_resp  # 다음 loop 진입을 위한 response 갱신
    else:
        # retry_target_ids 비어있음 → analyze_overview 계속
        response = await motion_svc.execute_analyze_overview(
            image_data=image_data,
            scan_id=scan_id,
            section_id=section_id,
            frame_id=frame_id,
            zone_id=zone_id,
        )
    continue
```

상세 구현 디테일(MOVE_FRONT/BACK과 XY 분기 통합, frame_id 증가 시점, MAX_RETRY 처리)은 구현 PR 단계에서 결정.

## 3. 결정 항목과 근거 (필수 기록)

### P1 — retry 분기 식별 기준

**결정**: `next_action == "RETRY"` 분기는 제거. 진짜 retry 판단은 **`len(retry_target_ids) > 0`** 단독.

**근거**:
- 응답 sample 3종(`overview_finish_all_success`, `overview_move_front_all_retry`, `overview_move_front_mixed`) 어디에도 `next_action == "RETRY"` 값이 없음 (2026-05-19 검증).
- `AnalysisResponse.next_action: str` 타입이라 임의 값 허용은 가능하지만, swagger·sample·실제 SSS 동작 어느 곳도 그 값을 정의하지 않음.
- 현재 `scan_queue.py:201-224` 분기는 실행되지 않는 죽은 코드 — 제거하지 않으면 향후 작업자가 잘못된 분기 흐름을 가정할 위험.
- `retry_target_ids`는 "SSS가 retry 필요하다고 명시한 대상"이라는 의미가 가장 강함 → retry 진행 여부의 단일 진실 소스.

### P2 — 재촬영 후 호출 엔드포인트

**결정**: 응답에 따라 분기.
- `len(retry_target_ids) > 0` → 각 `target_item_id`별로 `motion_service.execute_analyze_retry` 호출 (MAX_RETRY 한도 내)
- 비어있음 → `motion_service.execute_analyze_overview` 계속

**근거**:
- mqtt/protocol.md §4-3에 명시된 흐름과 정합: *"snap → z_home → SSS /analyze/retry (target_item_id 유지)"*.
- SSS는 retry 대상이 있을 때만 `target_item_id` 단위로 별도 분석을 의도. 일반 overview 호출과 retry 호출의 처리 로직(`motion_service._process_overview_items` vs `_store_item` 직접 호출)이 다르므로 분기 필수.
- `AnalysisResponse.target_item_id: int | None`이 retry 응답 핵심 필드. retry_target_ids에서 하나씩 꺼내 보낸다는 흐름이 자연스러움.

### P3 — `next_action_mm == 0` 처리

**결정**: `next_action`이 `MOVE_*`인데 `next_action_mm == 0`이면 **강제 종료** + 별도 기록.
- `scan_state` push에 `error_message="next_action_mm=0 with {next_action}"` 기록.
- 정상 SECTION_FINISH와 구분되는 종료 사유로 운영 메트릭 추적 가능.

**근거**:
- `AnalysisResponse.next_action_mm: float = 0.0` — default 0.0 (필드 미전송 시 0).
- SSS가 어디로 이동할지 결정 못 한 상태로 보임. 같은 위치에서 또 호출하면 같은 응답 반복 가능 → 무한루프 (MAX_ITERATIONS=20 도달까지 시간 낭비).
- mqtt/protocol.md §4-3에 *"SSS가 bbox 중심 오차 기반 동적 계산 (X: 4.062 px/mm, Y: 4.026 px/mm)"* 명시 — SSS가 거리를 보내는 게 정상 흐름. 0은 비정상 상태.

### P4 — MAX_RETRY 한도

**결정**: 한 `target_item_id`당 최대 3회 retry. 도달 시 UNKNOWN 확정 후 **다음 retry_target_id로 진행** (전체 종료가 아님). 모든 retry_target_id가 끝나면 SECTION_FINISH로 진행.

**근거**:
- mqtt/protocol.md §4-3에 `MAX_RETRY=3` 명시 (*"MAX_RETRY=3 초과 → UNKNOWN 확정"*).
- 한 아이템 실패가 전체 섹션 스캔을 중단시키면 회복 불가 — target_id 단위로 한도 적용이 운영상 합리적.
- `motion_service.execute_analyze_retry`가 `retry_count: int`를 인자로 받음 (`motion_service.py:122-128`) — 이미 한도 추적 인프라 있음.

### P5 — `read_fail_count` 활용

**결정**: retry 분기 식별에는 **`retry_target_ids` 단독** 사용. `read_fail_count`는 검증·로깅·메트릭 보조.
- `read_fail_count != len(retry_target_ids)` → WARN 로그 + `scan_state` push에 두 값 모두 기록.
- 두 값이 달라도 retry 진행은 `retry_target_ids` 기준으로만.

**근거**:
- `retry_target_ids`는 SSS가 명시한 대상 ID 목록 — retry 분기에 직접 사용 가능.
- `read_fail_count`는 통계 — retry할 ID를 알려주지 않음. 분기 단일 기준으로 사용 불가.
- 두 값이 다른 정상 케이스도 존재: 어떤 target_item_id가 이미 MAX_RETRY 도달로 UNKNOWN 확정되어 `retry_target_ids`에서 빠지면, `read_fail_count`는 그대로지만 retry_target_ids는 비어 있을 수 있음. inconsistency를 무조건 종료시키면 정상 흐름 차단.
- 그러나 두 값이 다르면 SSS 측 문제 추적 가치가 있으므로 WARN 로그 + 메트릭에 남김.

### P6 — 보강 전 임시 안전망

**결정**: **불필요**.

**근거**:
- 현재 `scan_queue.py:201-224`의 RETRY 분기는 실행되지 않는 죽은 코드(P1 결정의 결과) — 무한루프나 시간낭비 없음.
- 갭 2 (retry_target_ids 분기 누락)는 현재 코드에서 MOVE_* 분기로 빠지고 `analyze_overview`를 호출, SSS가 또 retry 요청 시 같은 분기 반복 → MAX_ITERATIONS=20 도달 시 강제 종료. 위험 상태가 아님.
- 따라서 본 plan 실행 전이라도 안전망 추가 작업 없이 현 상태 유지 가능.

## 4. 작업 항목

### 4-1. DCA (임베디드 device_control_api)

1. **`scan_queue.py:201-224` RETRY 분기 전체 제거** (§2-1).
2. **MOVE_FRONT/BACK 분기(`scan_queue.py:144-166`)와 `_XY_ACTIONS` 분기(`scan_queue.py:168-199`) 통합 또는 보강**:
   - 재촬영 후 `retry_target_ids` 유무로 `execute_analyze_retry` / `execute_analyze_overview` 분기 (§2-3 스케치).
   - `next_action_mm == 0`이면 강제 종료 (§3 P3).
   - `read_fail_count` 정합성 검증 WARN 로그 (§3 P5).
3. **`motion_service.execute_analyze_retry` 시그니처 확장**:
   - `frame_id` 인자 추가 검토 (§4-2 참고).
   - SSS `/analyze/retry` form에 `frame_id` 전송 여부는 SSS 인터페이스 정합 — swagger에 frame_id가 있으므로 보내는 것으로 통일.
4. **테스트**:
   - 각 sample(`overview_finish_all_success`/`move_front_all_retry`/`move_front_mixed`)을 mock 응답으로 사용해 분기 처리 검증
   - `read_fail_count != len(retry_target_ids)` mock으로 WARN 로그 발생 검증
   - `next_action_mm == 0 with MOVE_*` mock으로 강제 종료 검증
   - MAX_RETRY=3 도달 시 다음 target_id로 진행 검증

영향 파일 (예상):
- `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py` (RETRY 분기 제거 + MOVE_* 분기 보강)
- `onpremise/embedded/device_control_api/app/services/motion_service.py` (`execute_analyze_retry` 시그니처에 `frame_id` 추가)
- `onpremise/embedded/device_control_api/app/real/analysis_server_real.py` (`/analyze/retry` form에 `frame_id` 추가)

### 4-2. `execute_analyze_retry` 시그니처 확장

현재(`motion_service.py:122-138`) `frame_id`를 받지 않음. retry 시에도 frame_id를 SSS에 보낸다면 (swagger request에 `frame_id` 필드 존재 → 일관성 위해 보내는 게 자연스러움) 시그니처 확장 필요.

추가 인자: `frame_id: int`.
영향: `analysis_server_real.analyze_retry` form `data["frame_id"] = str(frame_id)` 1줄 추가.

### 4-3. 문서 정합

- 본 plan 완료 시 [`scan_image_upload_dca.md`](scan_image_upload_dca.md) V5 검증을 함께 수행.
- mqtt/protocol.md §4-3 retry 흐름 다이어그램은 이미 의도된 동작 명시 — 변경 없음.

## 5. 검증 시나리오

- **V1**: SSS mock이 `next_action: "MOVE_FRONT"`, `next_action_mm: 30`, `retry_target_ids: [1]` 응답 → DCA가 (i) Z 이동 30mm (ii) 재촬영 (iii) `analyze_retry`(target_item_id=1) 호출하는지 trace 로그 확인.
- **V2**: retry_target_ids가 N개(예: `[1, 2, 3]`) → N번 `analyze_retry` 호출 + frame_id가 처음 1번 증가(재촬영) + retry_count가 1, 2, 3 순으로 증가.
- **V3**: `read_fail_count: 2`, `retry_target_ids: [1]` 응답(불일치) → WARN 로그 발생 + retry 진행은 `[1]` 기준으로만.
- **V4**: `next_action: "MOVE_FRONT"`, `next_action_mm: 0` 응답 → `_handle_section_finish` 호출 + `scan_state` push에 `error_message="next_action_mm=0 with MOVE_FRONT"` 기록.
- **V5**: 한 `target_item_id`에 대해 MAX_RETRY=3 도달 → UNKNOWN 확정 후 **다음 target_id**로 진행(전체 종료 아님).
- **V6 (회귀)**: SECTION_FINISH 응답 → 기존 종료 흐름 그대로 동작.
- **V7 (죽은 코드 제거 검증)**: mock으로 `next_action == "RETRY"` 응답을 의도적으로 만들어도 (실제 SSS에는 없는 값) → "알 수 없는 next_action" 분기로 빠져 강제 종료 (현재 `scan_queue.py:226-237`의 unknown 분기).

## 6. 비고

- 본 plan의 결정은 **외부 의존 0** — SSS swagger·sample·우리 측 코드 모델로 모두 확정 가능 (사용자 확인: 2026-05-19 swagger가 정본, 당장 변할 요소 없음).
- 본 plan 완료 후 [`scan_image_upload_dca.md`](scan_image_upload_dca.md)의 V5 검증이 자연스럽게 가능해진다 (retry 분기에서도 새 frame이 생기므로 BE 업로드가 자동 발사).
- ADR 승격은 구현 PR과 함께 진행. 본 plan은 결정 사항·근거가 모두 명시되어 ADR 변환이 용이.
