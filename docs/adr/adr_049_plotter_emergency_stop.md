# ADR-049: PLOTTER_ENTER 시 in-flight scan emergency stop

## 날짜
2026-05-25

## 상태
확정

## 배경

DCA 의 `motion_service.handle_event` 가 PLOTTER_ENTER 수신 시 `person_count` 캐시만 갱신하고, 진행 중인 `_run_scan` 은 그대로 끝까지 진행한다 ([ADR-029](adr_029_scan_loop_ownership.md) 의 person counting 분리 원칙).

운영 안전 측면 문제:
- 사람이 zone 안으로 들어왔는데 plotter 는 `goto_sec`, `goto_xy`, `snap` 등을 계속 실행
- 사람이 plotter 영역으로 가까이 가면 충돌 위험
- queue layer 의 `_EXIT_EVENTS` 대기 (다음 작업 진입 차단) 는 작동하지만 *현재 작업* 은 중단 안 됨

기존 별도 즉시 정지는 `POST /stop` ([plotter_service.py](../../edge/device_control_api/app/services/plotter_service.py)) 운영자 수동 호출용. AI 자동 흐름에서는 호출 안 함.

## 결정

`QueueService` 에 in-flight `_run_scan` task tracking 추가 + `abort_active_scans(plotter_id, jetson)` 메서드. `MotionService.handle_event` 의 `PLOTTER_ENTER` 분기에서 호출.

**안전 critical 순서**:
1. `jetson.stop()` 동기 await (응답까지 ~수백ms) — plotter 물리 정지 보장
2. 등록된 task 들 `task.cancel()` — DCA 측 후속 명령 차단 (`_run_scan` 의 다음 stage 진입 X)

순서 거꾸로 하면 cancel 된 task 가 MQTT publish 도중이었을 경우 plotter 가 명령 받고 실행 → 충돌 위험. 그래서 stop 명령이 plotter 에 도달했음을 응답으로 확인한 후 cancel.

`_run_scan` 의 `try/except/finally` 에 `asyncio.CancelledError` 분기 추가:
- `aborted = True` flag set
- abort 알림은 `asyncio.create_task` 로 fire-and-forget (CancelledError 영향 받지 않도록 새 task 로 분리)
- `raise` 로 cancellation propagate (task 종료)
- finally 의 `home()` 호출 — `aborted` 면 **skip** (plotter 이미 정지 상태인데 home 호출하면 다시 움직임 → 충돌 위험)

## 이유

### 왜 단순 jetson.stop() 만으로 부족한가

- task 가 cancel 되지 않으면 다음 stage (예: `goto_xy`) 가 stop 직후 MQTT publish → plotter 다시 움직임
- task cancel 로 후속 명령 자체를 차단해야 진정한 emergency stop

### 왜 task.cancel() 만으로 부족한가

- cancel 시점이 MQTT publish 도중일 수 있음 — publish 는 완료됐고 plotter 는 명령 받음
- cancel 자체는 cooperative — DCA 측 코드만 중단, plotter 는 진행
- 명령 도중 cancel 하면 stop 안 보냈는데 plotter 가 motion 진행 → 충돌

### 왜 stop() 먼저 + cancel 나중인가

- stop 응답 확인 = plotter 가 stop 명령 수신·처리 시작
- 그 직후 cancel = DCA 가 다른 명령 publish 못 함
- 두 보호가 결합되어야 emergency stop 의미 충족

### 왜 home() skip 인가

- plotter 가 stop 상태인데 home() = 다시 movement
- 사람이 zone 안에 있는 상태에서 plotter 가 home (보통 0,0 좌표) 로 이동 → 충돌
- aborted flag 로 분기 처리

### 왜 abort 알림 fire-and-forget 인가

- `except asyncio.CancelledError` 안에서 `await motion_svc.send_scan_state(...)` 호출하면 그 await 도 CancelledError 받음 (cancellation propagate)
- `asyncio.create_task(...)` 로 새 task 만들면 부모 task cancel 과 무관 — 알림 정상 발사
- `raise` 로 cancellation propagate 보장하면서 알림 누락 안 함

## 영향 범위

### 신규 / 변경 파일

- **`edge/device_control_api/app/services/queue_service.py`**
  - `_active_tasks: dict[str, set[asyncio.Task]]` 신규 — plotter_id 별 in-flight scan task tracking
  - `register_active_task(plotter_id, task)` — task done 시 자동 unregister (`add_done_callback`)
  - `abort_active_scans(plotter_id, jetson) -> int` — `jetson.stop()` await + `task.cancel()`. 반환: cancel 시도 task 개수
- **`edge/device_control_api/app/services/motion_service.py`**
  - `handle_event` 의 PLOTTER_ENTER 분기에서 `await queue_service.abort_active_scans(plotter_id, self.jetson)` 호출
- **`edge/device_control_api/app/api/v1/scan_queue.py`**
  - `post_scan_queue` 에서 scan task 생성 후 `queue_svc.register_active_task(plotter_id, scan_task)` 호출
  - `_run_scan` 에 `asyncio.CancelledError` 분기 + `aborted` flag + finally 의 `home()` 조건부 skip + abort 알림 fire-and-forget
- **`edge/device_control_api/tests/test_queue_service_abort.py`** (신규) — 7개 test (pytest/standalone)

### 인터페이스 변화

**없음.** AI 서버 측 `/event/access` payload 그대로. MQTT plotter/cmd 의 `stop` action 은 기존 정의 ([mqtt_api.md §6-8-2](../api/mqtt/protocol.md)).

### 운영 동작 변화

- **PLOTTER_ENTER 수신 + 진행 중인 scan 있음**:
  - `[abort_active_scans] plotter=... — N active scan(s) 감지, emergency stop` (warning log)
  - `jetson.stop()` 발사 → plotter 물리 정지
  - task cancel → `_run_scan` 의 CancelledError 분기 → `[run_scan] aborted by PLOTTER_ENTER emergency stop` 로그
  - abort 알림 (`status="error"`, `error_message="aborted by PLOTTER_ENTER emergency stop"`) backend 로 push
  - finally 에서 `[run_scan] aborted — home() skip` 로그 + home() 호출 X
- **PLOTTER_ENTER 수신 + 진행 중인 scan 없음**: no-op (count=0 반환)
- **`jetson.stop()` 실패** (MQTT 연결 끊김 등): warning log + task cancel 그대로 진행 (best-effort). plotter 가 멈췄는지는 보장 못 하지만 DCA 측은 후속 명령 차단

### Lock / queue / planner 와의 정합

- `fix/dca-scan-queue-serialize` 의 `asyncio.Lock`: abort 와 무관 — abort 가 lock 잡고 있는 task 도 cancel 가능 (`async with lock` 안에서 await 면 CancelledError propagate, lock 자동 release)
- `feat/dca-scan-planner-tsp` 의 TSP planner: abort 가 ordered sections 순회 도중 어느 step 에서든 cancel — 그 시점까지의 사이즈만 진행, 이후 sections 는 cleanup 없이 종료. 안전 critical 우선
- 둘 다 abort 와 호환

## 검증

unit test (`tests/test_queue_service_abort.py`) — standalone:
```
ALL PASS
  test_abort_no_active_returns_zero            ← 빈 task set 시 no-op
  test_abort_cancels_active_task               ← 단일 task cancel + jetson.stop() 호출
  test_abort_cancels_multiple_tasks_per_plotter ← 같은 plotter 여러 task 모두 cancel
  test_abort_only_target_plotter               ← 다른 plotter task 영향 없음 (plotter 별 분리)
  test_abort_stop_failure_still_cancels        ← jetson.stop() 예외 시에도 cancel 진행
  test_abort_stop_timeout_still_cancels        ← jetson.stop() timeout 시에도 cancel 진행
  test_done_task_auto_unregister               ← task done 시 _active_tasks 자동 정리
```

운영 검증 (머지 후):
1. 시연 시 사람이 plotter 영역 가까이 접근 → AI 카메라 ENTER 감지
2. DCA 로그에서 `[abort_active_scans] plotter=... emergency stop` + `[run_scan] aborted by PLOTTER_ENTER` 메시지 확인
3. plotter 가 실제로 정지하는지 + 사람 이탈 후에도 멈춰있는지 확인 (home() skip 효과)
4. 다음 ENTER 시 z_home + goto_sec 이 새로 시작 (기존 동작)

## 후속 작업 / 검토

- **plotter 정지 후 복구 시나리오** — 현재는 사람 이탈 후 다음 scan 이 z_home + goto_sec 으로 새로 시작. 별도 "정지 해제" 명령은 없음. 운영에서 필요 시 별도 task
- **stop 명령 latency** — `jetson.stop()` MQTT round-trip 이 길면 (예: 1초+) 그 동안 plotter 가 추가 motion 진행. 임베팀 실측 후 평가
- **abort 알림 backend 처리** — `status="error"` + 특정 `error_message` 로 backend 에 도착. backend 가 이를 별도 카테고리로 분류 (예: `abnormal_access` alert) 할지는 별도 task
- **운영 monitoring** — `[abort_active_scans] plotter=...` 로그 빈도 + scan 중단으로 인한 데이터 불완전성 추적

## 관계

- ADR-029 (scan loop ownership) — DCA 가 scan 주체. 본 ADR 은 그 위에 안전 보강
- ADR-033 (event_type redefinition) — PLOTTER_ENTER 정의. 본 ADR 은 그 수신 시점에 abort 발동
- `fix/dca-scan-queue-serialize` — 동시 호출 race 차단. abort 는 그 lock 위에서 안전하게 작동
- `feat/dca-scan-planner-tsp` (ADR-048) — multi-section 순회. abort 는 순회 중 어느 시점이든 가능