# 시연용 임시 fix 묶음 — Z 모터 보호 + section 강제 매핑

## 날짜
2026-05-21 (1차) · 2026-05-21 (1·2단계 원복 — 서보 복구)

## 상태
- **1·2단계 (Z 모터 관련) — 원복 완료** (2026-05-21, 서보모터 복구)
- **3·4·5단계 (SSS·SKU·LastScan 관련) — 임시 적용 중**

본 plan은 3·4·5단계 모두 원복 시점에 삭제.

## 배경

운영 Z 모터(플로터 카메라 서보)가 일시 고장 → 시연 직전 서보모터 분리.
또한 SSS의 sku barcode/OCR 인식 정확도가 시연 환경에서 불안정.
세 단계로 코드 보호 적용:

1. ~~**(05-21 1차)** Jetson move_z 명령 발행 자체를 `+z 1mm`로 강제 → 모터 손상·과부하 방지~~
   **→ 2026-05-21 서보 복구로 원복 완료. 호출자 인자(dir, distance_mm) 그대로 발행.**
2. ~~**(05-21 2차, 서보 분리 후)** Jetson move_z 응답 dist=0이 정상 케이스가 되어
   scan_queue의 `if dist <= 0: abort` 검증이 시연을 끊었음 → 검증을 SECTION_FINISH 우회로 변경~~
   **→ 2026-05-21 서보 복구로 원복 완료. 원래 abort + `_handle_section_finish` 정책 복원.**
3. **(05-21 3차, SSS sku 정확도 낮음)** `_map_sku`에서 section_id 1~4를 박스 4개 SKU로
   강제 매핑. SSS의 barcode/OCR 결과 무관하게 detected_item_count 기반 reconcile.
4. **(05-21 4차, SSS 서버 다운)** DCA `AnalysisServer.analyze_overview`/`analyze_retry`에서
   HTTP 호출 자체 생략하고 mock 응답 즉시 반환. detected_item_count는 호출 카운트 토글로
   4·3·4·3 반복. next_action=SECTION_FINISH 고정.
5. **(05-21 5차, Last Scan Information 갱신 안 됨)** BE `find_latest_section_scan_summary`에서
   section 1·2는 "항상 방금 스캔됨" 강제 + 카운트 토글 (DCA STUB과 정합).
   `last_scan_at`을 KST tz-aware로 변경 (시연 환경 timezone 일관).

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

### 3단계 — _map_sku section_id 강제 매핑 (SSS sku 정확도 낮음)

`backend/app/services/internal_service.py`에 `DEMO_SECTION_TO_SKU` dict + `_map_sku`에
section_id 인자 추가 + 매핑 시 SSS의 barcode/OCR 무시하고 강제 매핑.

```python
DEMO_SECTION_TO_SKU: dict[int, str] = {
    1: "tmp-20763000001136",  # 타이레놀 500mg
    2: "tmp-20753000091136",  # 판콜에이
    3: "tmp-20763000091136",  # 게보린
    4: "tmp-20763000033617",  # 훼스탈 플러스
}

async def _map_sku(self, site_id, item, section_id=None):
    if section_id in DEMO_SECTION_TO_SKU:
        return DEMO_SECTION_TO_SKU[section_id], True, None, item.get("expiry_date") or "2026-08-20"
    # 기존 barcode 매핑 — 다른 섹션은 그대로
    ...
```

호출처(process_scan_result, update_scan_item)에서 `section_id` 전달.

> SSS의 retry/MOVE_* 응답도 그대로 처리. detected_item_count는 SSS가 신뢰성 있게
> 반환하므로 자연스러운 재촬영 흐름 유지. non-finish 2회 누적 가드(`fe0da3b`)와
> Z dist=0 우회(`f0b2050`)가 자연 종료 책임.

### 4단계 — DCA AnalysisServer SSS HTTP 우회 (SSS 다운 대응)

`onpremise/embedded/device_control_api/app/clients/analysis_server.py`에
`_SSS_DEMO_STUB = True` 플래그 + `_demo_mock_response()` 헬퍼 추가.
`analyze_overview` / `analyze_retry` 진입 직후 분기:

```python
_SSS_DEMO_STUB = True
_DEMO_CALL_COUNT = 0

def _demo_mock_response(scan_id, section_id, frame_id, mode):
    global _DEMO_CALL_COUNT
    _DEMO_CALL_COUNT += 1
    count = 4 if _DEMO_CALL_COUNT % 2 == 1 else 3
    return AnalysisResponse(
        scan_id=int(scan_id), mode=mode,
        section_id=section_id, frame_id=frame_id,
        next_action="SECTION_FINISH", next_action_mm=0.0,
        detected_item_count=count,
        read_success_count=count, read_fail_count=0,
        confirmed_count=count,
        items=[AnalysisItem(item_id=i+1, barcode="20763000001136",
                           expiry_date="2026-08-20", read_success=True,
                           read_method="barcode", quantity=1)
               for i in range(count)],
        confirmed_items=[...],
    )

async def analyze_overview(...):
    if _SSS_DEMO_STUB:
        return _demo_mock_response(scan_id, section_id, frame_id, "overview")
    # 기존 HTTP 호출 흐름
    ...
```

호출 카운트 토글로 detected_item_count: **4·3·4·3** 반복. 시연 시연자가 박스 1개 빼면 3, 다시 넣으면 4로 보이는 효과.

### 운영 SQL — 박스 4개를 section 1·2·3·4 분산

```sql
DELETE FROM capacity_settings
WHERE sku_id IN ('tmp-20763000001136','tmp-20753000091136','tmp-20763000091136','tmp-20763000033617');
INSERT INTO capacity_settings (site_id, sku_id, section_id, standard_qty, updated_by) VALUES
  ('site-001', 'tmp-20763000001136', 1, 4, 'user-001'),
  ('site-001', 'tmp-20753000091136', 2, 4, 'user-001'),
  ('site-001', 'tmp-20763000091136', 3, 4, 'user-001'),
  ('site-001', 'tmp-20763000033617', 4, 4, 'user-001');
```

Mongo batches도 section 분산 (시연 walkthrough 명령 참조).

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

### 1-C. internal_service _map_sku 강제 매핑 원복 (3단계)

`backend/app/services/internal_service.py`에서:
- `DEMO_SECTION_TO_SKU` dict 제거
- `_map_sku` 시그니처에서 `section_id` 인자 제거 (또는 유지하되 미사용)
- `_map_sku` 본문의 `if section_id in DEMO_SECTION_TO_SKU` 분기 제거
- 호출처(process_scan_result, update_scan_item)의 `section_id=` 인자 제거

### 1-C2. DCA AnalysisServer SSS stub 원복 (4단계)

`onpremise/embedded/device_control_api/app/clients/analysis_server.py`에서:
- `_SSS_DEMO_STUB = False`로 변경 (또는 분기 자체 제거)
- `_DEMO_CALL_COUNT`, `_demo_mock_response` 함수 제거
- `analyze_overview` / `analyze_retry` 진입 직후 `if _SSS_DEMO_STUB:` 분기 제거

SSS 복구 확인: 호출 시 정상 HTTP 응답이 와야. 운영 로그에서
`SSS analyze_overview scan_id=...` 라인 보이고 `[SSS DEMO STUB]` 라인 안 보이면 OK.

### 1-C3. inventory_repo Last Scan Information mock 원복 (5단계)

`backend/app/repositories/inventory_repo.py`에서:
- `_KST`, `_DEMO_LAST_SCAN_SECTIONS`, `_DEMO_LAST_SCAN_CALL` 상수 제거
- `find_latest_section_scan_summary`의 `if section_id in _DEMO_LAST_SCAN_SECTIONS:` 분기 제거
- (선택) `last_scan_at`의 KST 변환도 원복 — UTC 그대로 반환할지 KST tz-aware 유지할지 정책 결정 (FE 표시 협의)

### 1-D. 운영 데이터 정리 (선택)

박스 4개의 capacity_settings·batches를 시연 분산 상태에서 운영 정합 형태로 되돌릴지
운영자가 결정. 시연 시드 그대로 둬도 무해.

### 1-E. commit 단위로 한 번에

위 fix들이 git history에 분리돼 있으면 각각 revert 또는 위 코드대로 수동 원복.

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

- ~~`632c20f`~~ Z 모터 임시 보호 — move_z 발행을 (+z, 1mm)로 강제 (1단계) **→ 2026-05-21 원복**
- ~~`f0b2050`~~ scan_queue Z dist=0 검증 우회 (2단계) **→ 2026-05-21 원복**
- `3dab14c` _map_sku section_id 강제 매핑 + DEMO_SECTION_TO_SKU dict (3단계)
- `2a99f1a` DCA AnalysisServer SSS HTTP 우회 + detected_item_count 4·3 토글 (4단계)
- `5ce00f2` inventory_repo Last Scan Information mock + KST tz (5단계)

## 관련 문서

- [`docs/api/mqtt/protocol.md` §3-8](../api/mqtt/protocol.md) — `move_z` 액션 정의
- [`docs/demo/demo_scenario.md`](../demo/demo_scenario.md) — 시연 walkthrough (Z 임시 강제 상태에서도 동작)
