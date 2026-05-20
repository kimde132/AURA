# XY 리미트 스위치 운용 명세

> 대상: ESP32 펌웨어(motor_servo_bridge_dm542_v5) ↔ plotter_motor_node
> 목적: CoreXY 플로터 X-/Y- 물리 리미트 스위치 (2중 안전장치) 의 시리얼 프로토콜 + ROS 동작 규약
> 최종 업데이트: 2026-05-17

---

## 1. 하드웨어 배선

| 신호 | ESP32 GPIO | 배선 | 트리거 위치 |
|---|---|---|---|
| X- limit | **GPIO4** | NC + INPUT_PULLUP, GND 접점 | x ≈ 0 직전 |
| Y- limit | **GPIO13** | NC + INPUT_PULLUP, GND 접점 | y ≈ 0 직전 |

- NC (Normally Closed) + INPUT_PULLUP → **idle=LOW, PRESSED/단선=HIGH** (fail-safe)
- 단선 / 미연결 / NC 불량 시 자동 PRESSED 로 인식 → 부팅 sanity check 가 거름

> X+ / Y+ 끝쪽은 물리 스위치 없음. 소프트 가드 (`on_cmd_xy` 의 shelf 0..430 / 0..620 mm reject) 단독 의존.

---

## 2. 안전 모델

### 2-1. 두 가지 시나리오

| 시나리오 | 트리거 | 펌웨어 동작 | ROS 동작 |
|---|---|---|---|
| **(나) Mid-motion HIT** (예상치 못한 fault) | LOW→HIGH rising edge | **양 모터 STEP 즉시 차단 (`motorEStop(M_BROADCAST)`)** + EVT 발송 | state 갱신, 경고 로그 |
| **(가) PRESSED 상태에서 신규 명령** | level=HIGH (cached state) | (검사 안 함, ROS 통과한 명령은 정상 실행) | 방향 검사: `dx<0 && x_limit` 또는 `dy<0 && y_limit` → reject |

> **펌웨어는 명령 단계 검사 안 함** — CoreXY 의 순차 MOVE_ABS (A 먼저, B 나중) 특성상 단일 모터 단위 보수적 검사는 코너 회복 시 false-positive 가 발생. 명령 단계는 ROS 가 단독 책임 지고, 펌웨어는 hardware-level 안전망 (ISR 스타일 mid-motion 정지) 만 담당.

### 2-2. CoreXY 커플링 주의

CoreXY 는 한 모터가 한 축에 단독 기여하지 않음 (`dx = -(da+db)/2`, `dy = (da-db)/2`). 따라서:

- **mid-motion HIT 시 한 모터만 정지하면 다른 모터가 단독 회전하면서 캐리지가 의도와 다른 대각으로 drift** → 양 모터 동시 정지가 유일한 안전 옵션 (시나리오 (나)).
- **신규 명령 검증은 무조건 절대 좌표 분해 (dx, dy) 단위로** (시나리오 (가)). 모터별 STEP 게이팅으로 풀려고 하지 말 것.

### 2-3. fault 모드 없음 (recoverable)

- HIT 발화 후 별도 `reset` 명령 불필요.
- PRESSED 상태에서 들어오는 다음 cmd_xy 가 허용 방향이면 자동 재가동.
- 별도 lock 플래그 없이 PRESSED level + 방향 검사로 자연 회복.

---

## 3. 시리얼 프로토콜 (펌웨어 ↔ ROS)

### 3-1. ROS → 펌웨어

| 명령 | 형식 | 동작 |
|---|---|---|
| `LIMITS_INFO` | `LIMITS_INFO\n` | 즉시 현재 level 응답 — 부팅 직후 ROS 가 1회 송신해 cached 상태 동기화 |

### 3-2. 펌웨어 → ROS

| 라인 | 형식 | 발화 시점 |
|---|---|---|
| `OK LIMITS` | `OK LIMITS x=<0\|1> y=<0\|1>` | `LIMITS_INFO` 쿼리 응답 |
| `EVT LIMIT_HIT` | `EVT LIMIT_HIT axis=X-` 또는 `axis=Y-` | ISR rising edge (PRESSED 전이). 둘 다 동시면 두 라인 연달아 발송. mid-motion 이었으면 양 모터 정지 직후 |
| `EVT LIMIT_CLEAR` | `EVT LIMIT_CLEAR axis=X-` 또는 `axis=Y-` | ISR falling edge (PRESSED 해제) |
| `ERR LIMIT_WIRING` | `ERR LIMIT_WIRING x=<0\|1> y=<0\|1>` | 부팅 직후 sanity 실패 (양 핀 중 1개라도 HIGH) |

> prefix 통일: 모든 limit 관련 라인은 `EVT LIMIT_*` / `OK LIMITS` / `ERR LIMIT_*` 로 시작. EspSerialClient 의 `is_limit_prefix_line` 가 이 prefix 로 callback 라우팅.

---

## 4. 펌웨어 구현 요구사항

### 4-1. 핀 초기화

```c
#define X_LIMIT_PIN          4
#define Y_LIMIT_PIN          13
#define LIMIT_PRESSED_LEVEL  HIGH   // NC + INPUT_PULLUP

pinMode(X_LIMIT_PIN, INPUT_PULLUP);
pinMode(Y_LIMIT_PIN, INPUT_PULLUP);
```

### 4-2. 폴링 + 디바운스 + edge 검출

ISR 대신 **`loop()` 폴링** 방식 채택 (Z limit 의 `updateLimit()` 와 동일 패턴, 코드 일관성). ESP32 loop 주기가 충분히 빨라서 (sub-ms) edge 검출 지연은 무시 가능.

```c
void updateXYLimits() {
  // raw 읽기 → 변화 검출 → LIMIT_DEBOUNCE_MS (15ms) 지난 후 state 갱신
  // rising edge: motorEStop(M_BROADCAST) + "EVT LIMIT_HIT axis=X-"
  // falling edge: "EVT LIMIT_CLEAR axis=X-"
}
```

- `loop()` 매 틱 호출
- 디바운스 통과 후 edge 발화 시점에 직접 `Serial.println` 호출 (ISR 아니므로 안전)
- rising edge → 양 모터 `motorEStop(M_BROADCAST)` 즉시 발사

### 4-3. 명령 단계 검사 — **펌웨어 미관여**

CoreXY 의 순차 MOVE_ABS API 특성상 펌웨어 단일 모터 단위 검사가 코너 회복에서 false-positive 를 일으킬 수 있어 **명령 단계 검사는 ROS 가 단독 책임**. 펌웨어는 `MOVE_ABS` / `MOVE_REL` / `F1` / `R1` / `F2` / `R2` 등 모든 모션 명령을 기존대로 처리하고, 트리거 발생 시 ISR (폴링) 이 즉시 차단.

> **trade-off**: 시리얼 콘솔에서 직접 `MOVE_ABS 1 -100000` 같은 위험 명령을 치면 모터가 일단 출발하긴 함. 단, 닿는 순간 `updateXYLimits()` 가 `motorEStop` 으로 멈추므로 기구 파손은 방지. 운영 환경에선 ROS 가 cmd_xy 단에서 거부하므로 이 경로 자체가 차단됨.

### 4-4. 부팅 sanity check

```c
setup() 끝부분:
  pinMode(X/Y_LIMIT_PIN, INPUT_PULLUP);
  delay(20);   // 풀업 안정화
  g_x_limit_state = digitalRead(X_LIMIT_PIN) == HIGH;
  g_y_limit_state = digitalRead(Y_LIMIT_PIN) == HIGH;
  if (g_x_limit_state || g_y_limit_state) {
    g_xy_wiring_fault = true;
    Serial.print("ERR LIMIT_WIRING x=... y=...");
  }
```

`ENABLE` 명령 핸들러에서 `g_xy_wiring_fault` 가 true 면 `ERR LIMIT_WIRING enable refused` 응답으로 모터 활성화 거부. `LIMITS_INFO` 도 wiring fault 상태에서는 `OK LIMITS` 대신 `ERR LIMIT_WIRING` 응답하여 ROS 노드가 safe default (양쪽 PRESSED) 로 cached state 갱신.

복구는 배선 점검 + ESP32 리부팅 (전원 또는 EN 핀).

---

## 5. ROS 노드 동작 (plotter_motor_node, 구현 완료)

### 5-1. limit_callback 등록

- `EspSerialClient::set_limit_line_callback` 으로 LIMIT prefix 라인 라우팅 받음
- 부팅 직후 1회 `LIMITS_INFO` 송신해 cached state 동기화

### 5-2. cached state

- `x_limit_pressed_`, `y_limit_pressed_` 두 bool
- EVT HIT → true, EVT CLEAR → false
- `ERR LIMIT_WIRING` 수신 시 양쪽 모두 true 로 설정 (safe default — 모든 cmd 거부)

### 5-3. cmd_xy 게이팅

```
shelf bounds check (1차)
↓
dx = msg.x - last_x, dy = msg.y - last_y
↓
if (x_limit_pressed && dx < 0) reject
if (y_limit_pressed && dy < 0) reject
↓
corexy->move_to_xy_mm(...)
```

평행 이동 (dx=0 또는 dy=0) 은 허용 — 그 방향 위반 없음.

### 5-4. /plotter/limits 토픽

- 타입: `std_msgs/UInt8`
- bit 0: X- pressed, bit 1: Y- pressed
- EVT 수신 시 즉시 publish (push 기반)

---

## 6. MQTT 응답 (백엔드 → 라우터 거부)

### 6-1. 처리 흐름

라우터 (`plotter_mqtt_router_node`) 가 `/plotter/limits` 토픽을 구독하여 cached level 유지. **두 가지 시점**에 limit 검사 동작:

**(가) 명령 수신 시점 — 사전 거부**

`goto_xy` / `homing` 액션 수신 시 송신 전 방향 검사 → 금지 성분이면 **즉시 에러 응답** (cmd_xy publish 안 함, timeout 안 기다림).

```
백엔드 → plotter/cmd {action:"goto_xy", T_ID:"X", param:{dir:"-x", dist:50}}
   ↓
라우터: dx=-50, dy=0 계산
       check_limit_block(dx, dy):
         X- limit PRESSED && dx<0 → "limit_x_active"
   ↓
즉시 plotter/res 응답 발송 (cmd_xy 토픽 publish 안 함)
```

**(나) Mid-motion HIT — pending goto abort**

명령 송신 후 도달 폴링 중에 limit 새로 눌리면 (rising edge, motor_node → /plotter/limits push), 펌웨어 ISR 이 양 모터를 정지시킨 것 → state 가 target 에 도달 못함 → **timeout 안 기다리고 즉시 abort 응답**.

```
백엔드 → goto_xy -x 100
   ↓
라우터: pending_goto_ 등록 → cmd_xy publish → state 폴링 시작
   ↓
캐리지 -X 방향 이동 중 X- 스위치 누름 (또는 진짜 limit 도달)
   ↓
펌웨어 ISR → motorEStop → "EVT LIMIT_HIT axis=X-" → motor_node → /plotter/limits bit0=1
   ↓
라우터 on_limits 콜백: x_rising 감지 + pending_goto_ 있음
   → finish_pending_goto(false, "limit_x_active")
   ↓
즉시 plotter/res 응답 발송 (goto_timeout_s=60s 안 기다림)
```

### 6-2. 응답 JSON 포맷

#### `goto_xy` 거부 (mqtt_api.md §5-1 구조)
```json
{
  "T_ID": "...",
  "dir": "-x",
  "dist": 50.0,
  "bool": false,
  "error": "limit_x_active"
}
```

#### `homing` 거부 (mqtt_api.md §5-13 구조)
```json
{
  "T_ID": "...",
  "bool": false,
  "error": "limit_x_active"
}
```

### 6-3. `error` 필드 값

| error | 의미 |
|---|---|
| `"limit_x_active"` | X- limit PRESSED 상태에서 dx<0 명령 |
| `"limit_y_active"` | Y- limit PRESSED 상태에서 dy<0 명령 |
| `"limit_xy_active"` | 양쪽 limit PRESSED 상태에서 dx<0 AND dy<0 명령 (예: 코너에서 더 코너로) |

### 6-4. 백엔드 권장 처리

- **즉시 사용자/UI 알림** — timeout 과 다르게 명령이 처음부터 거부됐다는 명확한 신호
- **자동 재시도 금지** — 같은 명령 다시 보내도 limit 풀리지 않으면 똑같이 거부됨
- **회복 명령**: 반대 방향 (+x / +y) 또는 평행 이동 (dx=0 또는 dy=0) 으로 빠져나오라고 운영자/스크립트가 결정
- limit 해제는 캐리지가 스위치에서 떨어지는 순간 자동 (펌웨어 EVT LIMIT_CLEAR 후 ROS 가 `/plotter/limits` bit clear)

### 6-5. 향후 검토

백엔드 UI 가 limit 상태를 **사전에** 알아야 하면 (예: -x 버튼을 grey-out) 신규 액션 `get_limits` 추가 검토. 현재는 시도 후 거부 (try-then-reject) 모델로 충분.

---

## 7. 테스트 절차 (배선 후)

1. **부팅 sanity** — ESP32 reset 후 시리얼 모니터에 `ERR LIMIT_WIRING` 안 뜨는지 확인. 떴으면 배선 점검.
2. **수동 HIT 시뮬** — 캐리지 정지 상태에서 스위치 손으로 누름. 시리얼 `EVT LIMIT_HIT axis=X-` 발화 + `/plotter/limits` 토픽 bit0=1 확인.
3. **방향 게이팅** — X 손으로 누른 상태에서:
   - `cmd_xy(현재 X-10, 현재 Y)` → reject 로그 확인 (motor 안 움직임)
   - `cmd_xy(현재 X+10, 현재 Y)` → 정상 이동 → CLEAR 발화
4. **mid-motion HIT** — 느린 속도 (~5 RPM 임시) 로 -X 명령 후 손으로 스위치 누름. 양 모터 즉시 정지 확인.
5. **2축 동시** — X, Y 둘 다 누름. cmd_xy 양쪽 음수 모두 reject.

> 통합 테스트는 위 5단계 모두 통과해야 운영 전환.
