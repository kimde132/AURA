# scan_queue.py RETRY 분기 코드·문서 정합 작업

> 작성일: 2026-05-19
> 상태: 협의 중 (코드 변경 전)
> 관련 문서: [`../api/sss/external_api.md`](../api/sss/external_api.md), [`../api/mqtt/protocol.md`](../api/mqtt/protocol.md) §4-3
> 관련 plan: [`scan_image_upload_dca.md`](scan_image_upload_dca.md) (본 plan이 선행)

## 1. 배경 — 코드와 문서가 어긋남

SSS 응답의 `next_action`은 본질적으로 카메라 이동 명령이고, 모든 분기는 이동 후 재촬영을 동반한다는 것이 **의도된 설계**다.

| `next_action` | 의도된 동작 | 코드 (`scan_queue.py`) 현재 동작 |
|---|---|---|
| `MOVE_FRONT` / `MOVE_BACK` | Z 이동 + 재촬영 + `execute_analyze_overview` | ✅ 일치 (L144-166) |
| `MOVE_LEFT/RIGHT/UP/DOWN`, `NEXT_AREA`, `MOVE_RIGHT_SECTION`, `MOVE_UP_SECTION` | XY 이동 + 재촬영 + `execute_analyze_overview` | ✅ 일치 (L168-199) |
| **`RETRY`** | **이동(next_action_mm) + 재촬영 + `execute_analyze_retry`** | ❌ **snap 없음, 기존 이미지 재사용** (L201-224) |
| `SECTION_FINISH` | 종료 + 집계 | ✅ 일치 |

### 문서 측 명시 (정본)

`docs/api/mqtt/protocol.md` §4-3 (retry 흐름):
```
SSS next_action (MOVE_* + next_action_mm)
  ▼
goto_xy { dir, dist: next_action_mm }
  ▼
2초 안정화 대기
  ▼
snap → z_home → SSS /analyze/retry  (target_item_id 유지)
  ▼
재판독 성공 → 완료
또는 MAX_RETRY=3 초과 → UNKNOWN 확정
또는 MOVE_BACK → overview 위치 복귀
```

→ retry는 이동·재촬영·재분석이 한 세트.

### 현재 코드 (`scan_queue.py:201-224`)

```python
if next_action == "RETRY":
    retry_ids = response.retry_target_ids
    log.info("[scan_section] RETRY ids=%s section_id=%d", retry_ids, section_id)
    # snap 없음 — 기존 overview 이미지 재사용
    for idx, target_id in enumerate(retry_ids):
        await _emit("analyzing", current_action=f"analyze_retry({target_id})")
        retry_resp = await motion_svc.execute_analyze_retry(
            image_data=image_data,        # ← 직전 overview 이미지 그대로
            scan_id=scan_id,
            section_id=section_id,
            target_item_id=target_id,
            retry_count=idx + 1,
            zone_id=zone_id,
        )
        if not retry_resp.next_action or retry_resp.next_action == "SECTION_FINISH":
            break
    else:
        await motion_svc._handle_section_finish(...)
    break
```

→ jetson.shot_image() 없음, `move_*` 없음, `image_data` 변수 재사용.

## 2. 결정 사항

### 2-1. 정본은 문서·의도
- `next_action: "RETRY"`도 다른 MOVE_*와 동일하게 **이동 + 재촬영 + execute_analyze_retry**가 정답.
- 같은 이미지를 재분석하는 것은 deterministic AI에서 의미가 약하다 (같은 입력 → 같은 출력). SSS retry의 가치는 다른 시야(가까이·옆에서)로 재시도하는 것에 있다.

### 2-2. 코드 변경 방향

RETRY 분기를 다음과 같이 보강:

```python
if next_action == "RETRY":
    retry_ids = response.retry_target_ids
    dist = response.next_action_mm or 0.0
    # SSS가 RETRY action으로 줄 때 함께 보내는 이동 거리·방향이 있는지 확정 필요 (§3 P2)
    for idx, target_id in enumerate(retry_ids):
        # 1. 이동 (next_action_mm 기준; 방향 정책은 §3 P2)
        await jetson.move(direction, int(dist))  # 또는 move_z, 정책에 따라
        await asyncio.sleep(2.0)
        # 2. 재촬영
        await _move_z_safe(jetson, "+z", _OVERVIEW_Z_MM, f"pre-snap(retry {target_id})")
        await _emit("scanning", current_action=f"snap(retry {target_id})")
        image_data = await jetson.shot_image()
        if not image_data:
            log.error(...)
            await _emit("error", ...)
            await motion_svc._handle_section_finish(...)
            return
        await _z_home_safe(jetson, f"post-snap(retry {target_id})")
        frame_id += 1
        # 3. SSS analyze_retry 호출 (새 image_data 전달)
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
    else:
        await motion_svc._handle_section_finish(...)
    break
```

핵심:
- `jetson.shot_image()` 호출 추가
- `frame_id += 1` (재촬영마다)
- 이동 방향·거리는 SSS 응답 필드 (`next_action_mm` 등)에서 결정 — 정책 합의 필요 (§3 P2)

### 2-3. 결과적으로 [`scan_image_upload_dca.md`](scan_image_upload_dca.md)의 C2 정책이 자동 적용
- `execute_analyze_retry` 진입 시점에 새 `image_data`가 있고 `frame_id`도 증가했으므로, motion_service 안의 fire-and-forget BE 업로드가 자연스럽게 발사됨.
- 별도 분기 처리 불필요.

## 3. 합의 필요 항목 (정책)

| # | 항목 | 내용 / 결정 후보 |
|---|---|---|
| P1 | RETRY 분기의 이동 의미 | (a) `next_action_mm`이 `MOVE_*`와 동일하게 거리로 사용 / (b) `target_item_id`별 SSS가 위치를 따로 계산 — **기업 측 확인 필요** |
| P2 | 이동 방향 결정 | (a) `MOVE_*` 분기처럼 SSS가 명시 / (b) DCA가 `target_item_id`의 bbox 중심·overview 좌표 차이로 자체 계산 / (c) 다음 SSS 응답을 보고 결정 — **`mqtt/protocol.md §4-3`의 "SSS가 bbox 중심 오차 기반 동적 계산"이 (a)에 가깝게 시사됨** |
| P3 | RETRY action 응답에 `next_action_mm` 필드가 항상 오는가 | **기업 측 확인 필요** |
| P4 | RETRY 중 추가 SSS 응답이 또 RETRY/MOVE_*면 | 루프 안에서 재처리 vs `_handle_z_action`처럼 분기. **권장: 현재 MOVE_FRONT/BACK 처리 패턴을 따라가는 것이 일관됨** |
| P5 | 보강 전 임시 동작 | 현재 코드 그대로(같은 이미지 재사용) 유지. RETRY 발생 빈도가 낮으면 일시적으로 안전 |

## 4. 각자 할 일

### 4-1. 기업 측 (SSS) — 확인 요청
- [ ] `next_action == "RETRY"` 시 함께 보내는 필드(`next_action_mm`, `retry_target_ids` 외에 방향 정보가 있는지)
- [ ] RETRY 분기에서 SSS가 기대하는 DCA 동작 (이동 + 재촬영 vs 같은 이미지 재전송)
- [ ] retry 시 카메라 위치 정보(`x_mm`/`y_mm`/`z_mm`, `overview_x_mm`/`overview_y_mm`/`overview_z_mm`)가 어떻게 활용되는지

### 4-2. DCA (임베디드 device_control_api)
1. **`scan_queue.py:201-224` RETRY 분기 재구현** (§2-2 코드 스케치 기준)
2. **이동·거리·방향 결정 로직** 합의된 정책(§3 P1·P2)에 따라 구현
3. **테스트**
   - RETRY 분기에서 `jetson.shot_image()` 호출 횟수가 `len(retry_target_ids)`와 일치
   - frame_id가 retry마다 증가
   - 새 image_data가 `execute_analyze_retry`에 전달되는지 mock 검증

영향 파일:
- `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py` (RETRY 분기 재구현)
- `motion_service.execute_analyze_retry` 시그니처 — `frame_id` 인자 추가 가능 (§4-3 §6 참조)

### 4-3. 부수 — `execute_analyze_retry` 시그니처 확장
- 현재 `motion_service.execute_analyze_retry`는 `frame_id`를 받지 않는다 (`motion_service.py:122-138`).
- RETRY 시에도 frame_id를 보낸다면 `analyze_retry` form에 `frame_id: str`이 포함되도록 시그니처 확장 필요.
- 단 SSS `/analyze/retry` 스펙에 `frame_id`가 명시되어 있지 않을 가능성 → 기업 측 확인 필요. 없어도 무방하면 SSS에는 미전송, BE에는 전송하는 비대칭도 허용.

### 4-4. 문서 정합
- 본 plan 완료 시 [`scan_image_upload_dca.md`](scan_image_upload_dca.md) V5 검증을 함께 수행.
- `docs/api/mqtt/protocol.md` §4-3은 이미 의도된 동작을 정확히 기술하고 있어 변경 없음.

## 5. 검증 시나리오

- **V1**: SSS가 `next_action: "RETRY"`로 응답하는 케이스를 mock으로 생성 → DCA가 이동·재촬영·analyze_retry 호출 순서로 진행하는지 trace 로그 확인.
- **V2**: retry_target_ids가 N개 → N번 재촬영 + N번 analyze_retry 호출 + frame_id가 N만큼 증가.
- **V3**: retry 도중 새 응답이 `MOVE_FRONT` → MOVE_FRONT 분기로 자연스럽게 전환되는지 (P4 정책 따라).
- **V4**: 기존 회귀 — 비-RETRY 분기는 동작 변화 없음.

## 6. 비고

- 본 plan은 [`scan_image_upload_dca.md`](scan_image_upload_dca.md)의 **선행 작업**으로 봐도, **별개 독립 작업**으로 봐도 무방하다. 다만 본 plan이 먼저 완료되면 scan_image_upload의 V5 검증이 자연스럽게 가능해진다.
- 기업 측 확인이 길어질 경우, scan_image_upload 구현은 본 plan 완료 전이라도 시작할 수 있다 — RETRY 분기에서만 업로드가 발사되지 않는 일시적 상태가 되며, V5만 보류된다.
- ADR 승격은 §3 합의가 모두 끝난 뒤. 현재는 협의 단계.
