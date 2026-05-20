# Z 모터 임시 보호 — move_z 강제 + scan_queue dist=0 우회

## 날짜
2026-05-21

## 상태
**임시 적용 중 (2단계)** — 부품 복구 후 원복 필요. 본 plan은 원복 시점에 삭제.

## 배경

운영 Z 모터(플로터 카메라 서보)가 일시 고장 → 시연 직전 서보모터 분리.
두 단계로 코드 보호 적용:

1. **(05-21 1차)** Jetson move_z 명령 발행 자체를 `+z 1mm`로 강제 → 모터 손상·과부하 방지
2. **(05-21 2차, 서보 분리 후)** Jetson move_z 응답 dist=0이 정상 케이스가 되어
   scan_queue의 `if dist <= 0: abort` 검증이 시연을 끊었음 → 검증을 SECTION_FINISH 우회로 변경

## 결정

`onpremise/embedded/device_control_api/app/clients/jetson_client.py:move_z()` 한 함수에서 모든 `move_z` 호출을 **방향·거리 무관 `+z 1mm`로 강제 발행**.

```python
async def move_z(self, direction: str, distance_mm: float) -> bool:
    # 임시 — Z 모터 고장 보호. 모든 move_z 호출을 +z 1mm로 강제.
    log.info("[move_z 임시 강제] 요청=(%s, %.1fmm) → 발행=(+z, 1mm)",
             direction, distance_mm)
    res = await self._send_and_wait("move_z", {
        "dir": "+z",
        "dist": 1.0,
    })
    return bool(res.get("bool"))
```

- 호출자(scan_queue·motion_service)는 의도된 방향·거리로 호출
- JetsonClient 계층에서 흡수해 실제 MQTT `plotter/cmd`에는 `+z 1mm`만 발행
- `z_home`은 별개 액션이라 영향 없음 (정상 동작 — 모터 부담 적음)

### 2단계 — scan_queue MOVE_FRONT/BACK 분기 dist=0 우회

`onpremise/embedded/device_control_api/app/api/v1/scan_queue.py:_scan_section`의
`MOVE_FRONT/MOVE_BACK` 분기에서 `dist <= 0` 시 기존엔 abort + `_handle_section_finish` 강제
종료였는데, 서보 분리 후 Jetson 응답 dist=0이 정상 케이스가 되어 시연이 끊김.
abort 대신 **SECTION_FINISH 정상 break 경로로 우아하게 진입**.

```python
if next_action in ("MOVE_FRONT", "MOVE_BACK"):
    dist = response.next_action_mm or 0.0
    if dist <= 0:
        # 2026-05-21 Z 서보 분리 임시 — SECTION_FINISH로 우회
        log.warning(
            "next_action=%s next_action_mm=0 (Z 서보 분리 임시) — SECTION_FINISH로 우회",
            next_action,
        )
        break  # 정상 SECTION_FINISH 경로
    # ... 기존 분기 처리
```

> `_XY_ACTIONS` 분기의 `if dist <= 0: abort`는 그대로 유지 — XY 서보는 정상 동작.

## 영향 범위

| 호출처 | 의도 | 임시 발행 |
|---|---|---|
| `scan_queue._move_z_safe(+z, OVERVIEW_Z_MM)` (snap 전 복원) | +z 30mm | **+z 1mm** |
| `scan_queue._move_z_safe(+z, OVERVIEW_Z_MM)` (XY 이동 후) | +z 30mm | **+z 1mm** |
| `motion_service._handle_z_action(MOVE_BACK)` | +z dist | **+z 1mm** |
| `jetson.home()` (homing 액션, XY) | XY 0,0 | 그대로 |
| `jetson.z_home()` (z_home 액션) | z=0 절대 | **그대로** |
| `jetson.set_position(goto_sec)` | XY 섹션 이동 | 그대로 |
| `jetson.shot_image(snap)` | 촬영 | 그대로 |

## 시연 시 동작 변화

- snap 시점에 카메라 Z 복원이 1mm만 — overview 촬영 위치 미달성
- SSS 분석 결과 부정확 가능 (이미지가 평소와 다른 거리)
- 다만 시연 흐름(scan→reconcile→알림→보충→close) 자체는 정상 동작

## 원복 절차

Z 모터 부품 교체·서보 재장착 완료 후 **반드시 2건 모두 원복**.

### 1-A. jetson_client.move_z 원복 (1단계)

`onpremise/embedded/device_control_api/app/clients/jetson_client.py:move_z()`를
원래 형태로 되돌린다.

```python
async def move_z(self, direction: str, distance_mm: float) -> bool:
    res = await self._send_and_wait("move_z", {
        "dir": direction,
        "dist": float(distance_mm),
    })
    return bool(res.get("bool"))
```

### 1-B. scan_queue dist=0 검증 원복 (2단계)

`onpremise/embedded/device_control_api/app/api/v1/scan_queue.py:_scan_section`의
MOVE_FRONT/BACK 분기를 원래 abort 정책으로 되돌린다.

```python
if next_action in ("MOVE_FRONT", "MOVE_BACK"):
    dist = response.next_action_mm or 0.0
    if dist <= 0:
        log.warning(
            "[scan_section] next_action=%s with next_action_mm=0 — abort. ...",
            next_action, section_id, frame_id,
        )
        await _emit("error", error_message=f"next_action_mm=0 with {next_action}")
        await motion_svc._handle_section_finish(scan_id, section_id, zone_id, response)
        return
```

### 1-C. commit 단위로 한 번에

위 두 fix가 git history에 분리돼 있으면 각각 revert 또는 위 코드대로 수동 원복.

### 2. 검증

운영 MQTT 로그에서 `move_z` 명령의 `dist`가 호출자 의도(예: 30mm)대로 발행되는지 확인:

```bash
sudo docker exec -it mosquitto mosquitto_sub -h localhost -p 1883 -t 'plotter/cmd' -v
```

기대:
```
plotter/cmd {"action":"move_z","param":{"dir":"+z","dist":30.0}}
```

`dist=1.0`이 더 이상 안 보이면 1단계 원복 완료.

또 SSS가 `next_action_mm=0`인 MOVE_FRONT/BACK 응답 보낼 때 — 정상적으로 abort 처리되어
`status=error`가 발생하면 2단계 원복 완료 (서보가 정상 동작하므로 dist=0은 다시 이상 케이스).

### 3. 본 plan 파일 삭제

```bash
rm docs/plan/z_motor_temp_clamp.md
# README.md의 plan 표에서도 라인 제거
```

## 관련 commit

- `632c20f fix: Z 모터 임시 보호 — move_z 발행을 (+z, 1mm)로 강제` (1단계)
- 본 변경 (2단계): scan_queue MOVE_FRONT/BACK 분기 dist=0 우회

## 관련 문서

- [`docs/api/mqtt/protocol.md` §3-8](../api/mqtt/protocol.md) — `move_z` 액션 정의
- [`docs/demo/demo_scenario.md`](../demo/demo_scenario.md) — 시연 walkthrough (Z 임시 강제 상태에서도 동작)
