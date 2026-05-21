# S302 Embedded Workspace

ROS 2 Humble 기반 CoreXY 플로터 시스템 (Jetson Orin Nano Super + ESP32 + DM542 ×2).

## 디렉토리 구조

```
embedded/
├── README.md                       # 본 문서 (운영/실행 매뉴얼)
├── CONTRIBUTING.md                 # git 트래킹 정책
├── docs/
│   ├── build_manual.md             # 빌드 전용 가이드 (ROS + ESP32 펌웨어)
│   ├── circuit_diagram.md          # 회로/배선 요약
│   ├── control_sequence.md         # 명령 시퀀스
│   ├── xy_limit_switches.md        # XY 리미트 스위치 사양
│   ├── mqtt_api_최신.md            # 백엔드 ↔ 임베디드 MQTT 통신 규약
│   ├── mqtt_z_api.md               # Z 서보 MQTT 명세
│   └── coreXY 전기배선도.pdf
├── device_control_api/             # Jetson Device Control API (snap 업로드 — 백엔드 영역)
└── plotter_ws/                     # ROS 2 colcon 워크스페이스
    └── src/
        ├── plotter_camera/              # OAK-D RGB + /plotter/snap 서비스
        ├── plotter_mqtt/                # MQTT ↔ ROS 브리지 + JSON 라우터
        ├── plotter_motor/               # XY (plotter_motor_node) + Z (z_servo_node)
        ├── plotter_section/             # 섹션 CRUD + goto (XY 전용)
        └── plotter_section_interfaces/  # 섹션 패키지용 커스텀 srv/msg
```

## 전체 데이터 흐름

```
┌──────────────┐  /oak/rgb/image_raw/compressed  ┌─────────────────────┐
│ depthai_ros  │ ─────────────────────────────►  │ plotter_camera      │
│  _driver     │  (RGB only, 1280×720, focus 145)│  - camera.launch    │
│  (OAK-D)     │                                 │  - snap_node.py     │
└──────────────┘                                 │  Srv: /plotter/snap │
                                                 │  → snapshot/<ts>.jpeg
                                                 └─────────────────────┘

┌──────────────┐  mosquitto k14s302.p.ssafy.io   ┌─────────────────────────┐
│  외부 MQTT   │   plotter/cmd ↔ plotter/res     │  plotter_mqtt           │
│  브로커      │  ◄────────────────────────────► │  - bridge_node          │
└──────────────┘                                 │  - router_node ⭐ JSON  │
                                                 └─────────────────────────┘
                                                          │
                                          /mqtt_in ▼      ▲ /mqtt_out
                                          (다른 노드들이 사용)

┌─────────────────┐ /section/goto  ┌─────────────────┐ /plotter/cmd_xy ┌───────────────────┐
│ UI/사용자 호출  │ ─────────────► │ plotter_section │ ──────────────► │ plotter_motor_node│
│  (서비스 콜)    │                │   (XY 시퀀서)   │                 │ (XY + serial 점유)│
└─────────────────┘                └─────────────────┘                 └───────────────────┘
                                          │                                     │
                                          ▼                                     │
                                    sections.yaml                               │
                                    (shelf + XY 좌표,                           │
                                     z 필드 없음)                               │
                                                                                ▼
┌──────────────┐  plotter/cmd(move_z/z_home) ┌───────────────┐ /plotter/z_cmd_raw     │
│ MQTT 브로커  │ ──────────────────────────► │ z_servo_node  │ ──────────────────────►│
│ (cmd/res)    │ ◄────────────────────────── │  (Z 독립 노드)│ /plotter/z_resp_raw    │
└──────────────┘   plotter/res (Z 응답)      └───────────────┘ ◄──────────────────────│
                                                                                      ▼
                                                                /dev/ttyUSB0 → ESP32
                                                                ├ GPIO STEP/DIR×2 → DM542×2 (X/Y)
                                                                ├ GPIO18 PWM → MG996R CR (Z)
                                                                ├ GPIO19 NC → Z 리미트
                                                                └ GPIO4/13 NC → X-/Y- 리미트
```

> **제어 체인 변경 이력**: CAN+SERVO57D × 2 → ESP32 STEP/DIR → DM542 × 2 (2026-05-15). 자세한 핀맵·전기 배선은 [`docs/circuit_diagram.md`](docs/circuit_diagram.md) / [`docs/coreXY 전기배선도.pdf`](docs/coreXY%20전기배선도.pdf).
> **Z 제어는 별도 노드** (`z_servo_node`). 시리얼은 `plotter_motor_node`가 단독 점유하므로 Z는 raw 토픽으로 명령을 위임하고, MQTT는 직접 구독·발신함.

## 빌드 & 환경 설정

```bash
cd /home/s302/S14P31S302/onpremise/embedded/plotter_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install

# 각 새 터미널마다
source /opt/ros/humble/setup.bash
source install/setup.bash
```

`--symlink-install`을 쓰면 Python·yaml·launch는 재빌드 없이 반영됨. C++ 변경 시에만 `colcon build` 재실행.

빌드 사전 준비(시스템 패키지, arduino-cli, dialout 권한)와 펌웨어 컴파일은 **[`docs/build_manual.md`](docs/build_manual.md)** 참고.

---

## 빠른 시작 / 실행 순서

매번 켤 때 보는 cheatsheet.

### 0. 초기 1회 (셋업)
```bash
# ESP32 시리얼 권한 (한 번만 — dialout 그룹)
groups | grep -q dialout || sudo usermod -aG dialout $USER  # 적용 위해 재로그인
ls -l /dev/ttyUSB0   # 'crw-rw---- ... dialout ...' 이면 OK

# 빌드 (C++ 변경 시. Python/yaml/launch만 고쳤으면 생략)
cd ~/S14P31S302/onpremise/embedded/plotter_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
```

### 0-b. ESP32 펌웨어 (보드 교체 / 펌웨어 수정 시)

현재 운용 펌웨어: **`motor_servo_bridge_dm542_v5.ino`** (DM542 STEP/DIR + Z MG996R + XY/Z 리미트 통합).

```bash
echo $ESP_BOARD                # esp32 / esp32s3 (~/.bashrc export)
# 보드 전환
use-esp32                      # 또는 use-esp32s3

cd ~/arduino_projects/motor_servo_bridge_dm542_v5
acompile && aupload

# 시리얼 모니터로 부팅 메시지 확인 (선택)
#   READY motor_servo_bridge_dm542 1.0.0 ...
#   Z LIMIT pin=19 NC+PULLUP
#   Z HOME starting (3s abort window) ...
#   OK Z_HOME est_mm=0.00 (limit_hit)
```

> ⚠️ **이전 펌웨어 사용 금지** — `motor_bridge.ino` / `motor_servo_bridge.ino` / `*_dm542.ino` / `*_dm542_v4.ino`. Z 리미트 핸들링/명령 사양이 달라 안전가드가 작동하지 않음. 반드시 `_dm542_v5` 사용.

### 1. 매번 — 각 터미널 첫 줄
```bash
source /opt/ros/humble/setup.bash
source ~/S14P31S302/onpremise/embedded/plotter_ws/install/setup.bash
```

### 2. 노드 띄우는 순서

#### (a) 최소 구성 — XY 모터만 검증
| 터미널 | 명령 | 역할 |
|---|---|---|
| 1 | `ros2 launch plotter_motor plotter_motor.launch.py` | XY 모터 + Z 서보 노드 (★ motor.yaml `dry_run:false`) |
| 2 | `ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res` | MQTT 브리지 + 라우터 |
| 3 | `mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v -u s302 -P 1` | 브로커 트래픽 모니터 |
| 4 | (publish 또는 백엔드 호출 — §5) | cmd 발신 |

#### (b) 풀 구성 — 섹션·카메라·스냅 포함
| 터미널 | 명령 | 역할 |
|---|---|---|
| 1 | `ros2 launch plotter_motor plotter_motor.launch.py` | XY (CoreXY) + Z 서보 |
| 2 | `ros2 launch plotter_section plotter_section.launch.py` | 섹션 시퀀서 (XY 도달 폴링) |
| 3 | `ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res` | MQTT 브리지 + 라우터 |
| 4 | `ros2 launch plotter_camera camera.launch.py` | OAK-D RGB + `/plotter/snap` |
| 5 | `mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v -u s302 -P 1` | 트래픽 모니터 |
| 6 | 명령 발행 (mosquitto_pub / curl / `ros2 service call`) | 트리거 |

### 3. 상태 확인
```bash
ros2 node list
# 최소 구성: /plotter_motor_node /z_servo_node /plotter_mqtt_node /plotter_mqtt_router_node
# 풀 구성 추가: /plotter_section_node /plotter_camera_snap_node + 카메라 노드들
```

### 4. **매 부팅 영점화 (★ 필수)**

XY는 인코더가 없는 STEP 누적 추정, Z는 시간 적분 추정이라 부팅 직후 좌표를 신뢰할 수 없음.

```bash
# (1) XY — 캐리지를 손으로 좌하단(0,0) 위치까지 옮긴 뒤 영점 선언
ros2 service call /plotter/set_home std_srvs/srv/Trigger
#   또는 MQTT
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"boot-xy","P_ID":"plotter-1","action":"set_home","param":{}}'

# (2) Z — 펌웨어가 부팅 시 자동 Z_HOME 수행 (모터 -z 회전 → 리미트 hit → 영점)
#   자동 호밍이 실패했거나 의심스러우면 수동으로:
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"boot-z","P_ID":"plotter-1","action":"z_home","param":{}}'
```

> `set_home`은 메모리상 좌표만 (0,0)으로 리셋. 물리 이동은 일어나지 않음. 물리 이동으로 (0,0)에 가려면 `homing` 액션 (`cmd_xy(0,0)` 발행).

### 5. 동작 확인 — 명령 발신

XY 상대 이동:
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"task-001","P_ID":"plotter-1","action":"goto_xy","param":{"dir":"+x","dist":50}}'
```

물리 (0,0) 이동:
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"task-002","P_ID":"plotter-1","action":"homing","param":{}}'
```

섹션 이동:
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"task-003","P_ID":"plotter-1","action":"goto_sec","param":{"type":"SECTION","num":"1"}}'
```

Z 미세조정 (카메라 빼기/밀착):
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"task-004","P_ID":"plotter-1","action":"move_z","param":{"dir":"+z","dist":15}}'
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"task-005","P_ID":"plotter-1","action":"move_z","param":{"dir":"-z","dist":15}}'
```

스냅 (RGB jpeg 저장):
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -u s302 -P 1 -m \
  '{"T_ID":"task-006","P_ID":"plotter-1","action":"snap","param":{}}'
```

체크포인트:
- 라우터 터미널: `recv action=...` → JSON 도달
- 모터 터미널: `CoreXY move` / `Z_MOVE ...` → ESP32까지 도달
- 트래픽 모니터: `plotter/res {...,"bool":true,...}` → 응답 round-trip

### 6. 종료
1. ROS 노드들: `Ctrl+C` (순서 무관)
2. `mosquitto_sub`: `Ctrl+C`
3. ESP32 USB 분리 시 노드부터 먼저 끄고 분리 (시리얼 점유 정리)

---

## 1. plotter_camera

OAK-D 카메라(**RGB 파이프라인**) + `/plotter/snap` 서비스 노드 패키지.

> RGB-only 파이프라인(`camera.yaml`의 `i_pipeline_type: RGB`), 1280×720. 수동 focus `r_focus=145` 고정 (선반과 약 30cm 거리에서 캘리브 완료, 2026-05-21).

### 기능
- `depthai_ros_driver`를 RGB-only로 launch
- `/oak/rgb/image_raw/compressed` 토픽으로 RGB 프레임 publish
- `snap_node.py` ⭐ 상시 노드 — `/plotter/snap` (`std_srvs/Trigger`) 호출 시:
  1. 최신 캐시 RGB 프레임을 `snapshot/<ts>.jpeg`로 저장 (`ts`=`YYYYMMDDhhmmss`)
  2. 응답 `message`에 `{"image_name":"<ts>","ext":"jpeg"}` JSON 인코딩
- `snap.py` — 인터랙티브 CLI (1프레임 떠와서 저장, `ros2 run`)

### 구현 상태
- 카메라 launch (RGB-only, manual focus 고정) ✅
- RGB compressed publish ✅
- `snap_node.py` 상시 노드 + `/plotter/snap` ✅
- jpeg → Device Control API multipart 업로드 ⏳ (snap_node 안에서 호출 예정)
- 자동 정리 정책 ❌ (`snapshot/` 무한정 누적) → 추후 결정

### 사용법
```bash
# 카메라 + 스냅 서비스 (한 번에)
ros2 launch plotter_camera camera.launch.py

# RGB 토픽 확인
ros2 topic echo /oak/rgb/image_raw/compressed --no-arr | head -20

# 스냅 트리거
ros2 service call /plotter/snap std_srvs/srv/Trigger
```

응답 예시:
```yaml
success: true
message: '{"image_name":"20260521143022","ext":"jpeg"}'
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Sub | `/oak/rgb/image_raw/compressed` | `sensor_msgs/CompressedImage` | RGB 입력 |
| Srv | `/plotter/snap` | `std_srvs/Trigger` | 스냅 트리거. response.message는 JSON |

### 파라미터 (config/camera.yaml)
- `camera.i_pipeline_type: RGB` (depth/stereo 비활성)
- `rgb.i_width/height: 1280×720`
- `rgb.r_set_man_focus: true`, `rgb.r_focus: 145` — 수동 focus 고정 (값 변경 시 launch 재실행 필요)

---

## 2. plotter_mqtt

외부 MQTT 브로커 ↔ ROS 브리지 + **JSON 액션 라우터**.

이 패키지는 **노드 2개**:
1. `plotter_mqtt_node` — 단순 양방향 텍스트 브리지 (mosquitto ↔ ROS String 토픽)
2. `plotter_mqtt_router_node` ⭐ — JSON 파싱 + 액션 디스패처

```
[Backend] ─MQTT plotter/cmd─> [plotter_mqtt_node] ─/mqtt_in─> [plotter_mqtt_router_node]
                                                                    │
                                                                    ├── /plotter/set_home (Trigger)
                                                                    ├── /plotter/stop (Trigger)
                                                                    ├── /plotter/cmd_xy
                                                                    ├── /section/goto
                                                                    └── /plotter/snap (Trigger)
                                                                    │
[Backend] <─MQTT plotter/res─ [plotter_mqtt_node] <─/mqtt_out─ [plotter_mqtt_router_node]
                                  (JSON 응답)
```

### 기능
- `k14s302.p.ssafy.io:1883` 브로커에 자동 연결 + 재구독 (auth: `s302 / 1`)
- **MQTT → ROS**: `plotter/cmd` 메시지를 `/mqtt_in` (String) 으로 publish
- **ROS → MQTT**: `/mqtt_out` (String) 메시지를 `plotter/res` 로 publish

### 사용법

#### 둘 다 한 번에 (권장):
```bash
ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res
```

#### 개별 실행:
```bash
ros2 run plotter_mqtt plotter_mqtt_node \
  --ros-args -p pub_topic:=plotter/res
ros2 run plotter_mqtt plotter_mqtt_router_node
```

### 라우터 동작
| MQTT action | ROS 처리 |
|---|---|
| `set_home` | `/plotter/set_home` (Trigger) — 메모리상 좌표만 (0,0) 리셋. 모터 안 움직임 |
| `homing` | `/plotter/cmd_xy` publish `(0,0)` — 물리 이동으로 (0,0) 복귀. 진행 중 `goto_xy` 있으면 `interrupted by homing` |
| `stop` | `/plotter/stop` (Trigger) + 가까운 섹션 stub. 진행 중 `goto_xy` 있으면 `interrupted by stop` |
| `get_position` | 캐시된 `/plotter/state` → `data.p_x/p_y/p_z` |
| `goto_xy` | `/plotter/cmd_xy` publish → `/plotter/state` 폴링으로 도달 대기(±`goto_tol_mm`) → `goto_settle_s` 안정화 → 응답 |
| `goto_sec` | `/section/goto` 비동기 호출. 응답 `data`에 `x/y` echo (Z 자동 이동은 미수행) |
| `move_z` / `z_home` | **라우터는 분기만 인식, 응답 발송 안 함** — `z_servo_node`가 같은 broker에서 직접 처리 ([`docs/mqtt_z_api.md`](docs/mqtt_z_api.md)) |
| `snap` | `/plotter/snap` (Trigger) → 응답 JSON 파싱하여 `image_name`/`ext` 포함 |

> `goto_xy`는 한 번에 하나만 처리. 진행 중인데 새 `goto_xy` 도착 시 `error: "another goto_xy in progress"`.

### 파라미터 (브리지)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `broker_host` | `k14s302.p.ssafy.io` | MQTT 브로커 |
| `broker_port` | `1883` | 포트 |
| `sub_topic` | `plotter/cmd` | 구독 (BE→Device) |
| `pub_topic` | `plotter/status` | publish (Device→BE) — ⚠️ launch에서 `plotter/res`로 override |
| `username` / `password` | `s302` / `1` | 브로커 auth |

### 파라미터 (라우터 — `goto_xy` 도착 대기)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `goto_tol_mm` | `1.0` | 도달 판정 허용 오차 (mm) |
| `goto_settle_s` | `2.0` | 도달 후 응답 발송 전 안정화 (초) |
| `goto_timeout_s` | `60.0` | 명령 발행 후 전체 timeout |

### ⚠️ 백엔드 협의 미완료 ([`docs/mqtt_api_최신.md`](docs/mqtt_api_최신.md) 참고)
- **stop.data.type/num** 최근접 섹션 검색 — 현재 stub `("SECTION", "1")`
- **`add_sec` / `del_sec` / `sec_list` / `set_shelf`** MQTT 라우팅 — Phase 3-B. 서비스 자체는 `plotter_section_node`에 enabled, 라우터에서만 미연결
- **단일 토픽 페어 한계** → `plotter/state` (retain), `plotter/event` 미처리
- **QoS** → 현재 모두 0. API 명세는 cmd/res/event=1, state=0

---

## 3. plotter_motor — XY (`plotter_motor_node`)

`(x, y) mm` 좌표를 받아 **CoreXY 메커니즘**으로 모터 2대(A/B)를 ESP32 시리얼 브리지를 통해 제어.

### ⚠️ CoreXY 메커니즘
**단순 XY가 아님.** 두 모터가 **함께 움직여야** 한 축 운동이 됨.

```
좌표계: 좌하단 (0,0) origin, +X=우, +Y=위 (표준 수학 convention)
선반 범위 (단일 소스 = sections.yaml): X ∈ [0, 430] mm, Y ∈ [0, 620] mm

변환 (mm → 모터 명령):
  a_mm = sign_x_a × x + sign_y_a × y
  b_mm = sign_x_b × x + sign_y_b × y

확정값 (2026-05-15 DM542 실측): a = −x + y,  b = −x − y
  (sign_x_a=-1, sign_y_a=+1, sign_x_b=-1, sign_y_b=-1)
```

belt 라우팅이나 드라이버 교체 시 부호 재검증 필요. yaml의 `corexy.sign_*` 조정 후 ESP32 직접 명령으로 4방향 확인.

### 아키텍처

```
[/plotter/cmd_xy mm]
      ↓
[plotter_motor_node]
      ↓
[CoreXYController]   ← x,y mm ↔ A,B 펄스 변환 + 부호 처리
      ↓
[EspSerialMotor × 2] ← 단일 모터 추상화 (motor_id 1, 2)
      ↓
[EspSerialClient]    ← /dev/ttyUSB0 텍스트 프로토콜 (line 단위)
      ↓ MOVE_ABS / READ_POS / HOME / STOP / Z_*
[ESP32 motor_servo_bridge_dm542_v5]
      ├ GPIO STEP/DIR × 2 → DM542 × 2 (X/Y)
      ├ GPIO18 PWM → MG996R CR (Z)
      ├ GPIO19 NC → Z 리미트
      └ GPIO4/13 NC → X-/Y- 리미트
```

### 단위 변환
| 단계 | 단위 | 1회전당 |
|---|---|---|
| ROS 인터페이스 | **mm** | 26.0 (GT2 + 13T 풀리, 2026-05-15 실측) |
| MOVE_ABS 입력 | **펄스** | 3200 (16 microstep × 200 step) |
| READ_POS 응답 | **STEP 카운트** | 3200 (DM542 환경: 펌웨어가 STEP 누적 반환) |

```
mm → 펄스:   pulses = mm × steps_per_rev / mm_per_rev
STEP → mm:  mm = steps × mm_per_rev / encoder_per_rev
```

### 구현 상태
- mm ↔ 펄스 변환 ✅
- CoreXY 변환 (부호 yaml로 가변) ✅
- `EspSerialClient` / `EspSerialMotor` / `CoreXYController` ✅
- Soft home (`set_home` — 메모리 0점 리셋) ✅
- 물리 homing (`cmd_xy(0,0)` 이동) ✅
- 상태 publish (양 모터 STEP → mm 변환, 0.05s 주기) ✅
- DRY-RUN 모드 ✅
- XY 리미트 스위치 (X-/Y-) — 방향 게이팅 + 양 모터 동시 정지 ✅ ([`docs/xy_limit_switches.md`](docs/xy_limit_switches.md))
- 리미트 상태 publish (`/plotter/limits`) ✅
- 운전 속도 `HARD_SPEED_RPM=40` 하드락 — yaml/launch/외부 값 무시 ✅
- Hard home 시퀀스 (XY 리미트 hit로 정밀 영점) ❌
- 부호 자동 캘리브레이션 ❌ (수동 yaml 조정)

### 사용법
```bash
# 통합 launch (XY + Z 서보 동시)
ros2 launch plotter_motor plotter_motor.launch.py

# DRY-RUN 강제 (시리얼 없이 로그만)
ros2 launch plotter_motor plotter_motor.launch.py dry_run:=true

# XY 절대 좌표 이동 (mm)
ros2 topic pub --once /plotter/cmd_xy geometry_msgs/msg/Point '{x: 100.0, y: 50.0}'

# 영점 / 정지
ros2 service call /plotter/set_home std_srvs/srv/Trigger   # 메모리 0점 리셋
ros2 service call /plotter/stop std_srvs/srv/Trigger        # XY+Z 모두 정지

# 현재 위치 / 리미트 상태
ros2 topic echo /plotter/state
ros2 topic echo /plotter/limits
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Sub | `/plotter/cmd_xy` | `geometry_msgs/Point` | XY 절대 좌표(mm) 이동 |
| Sub | `/plotter/z_cmd_raw` | `std_msgs/String` | z_servo_node가 보내는 raw 시리얼 라인 → ESP32 forward |
| Pub | `/plotter/state` | `geometry_msgs/PointStamped` | 현재 위치 (x,y STEP 추정, z 시간 적분 추정, 0.05s 주기) |
| Pub | `/plotter/z_resp_raw` | `std_msgs/String` | ESP32 시리얼 응답 → z_servo_node 라우팅 |
| Pub | `/plotter/limits` | `std_msgs/UInt8` | XY 리미트 비트 상태 (bit0=X-, bit1=Y-) |
| Srv | `/plotter/set_home` | `std_srvs/Trigger` | 메모리상 0점 리셋 (물리 이동 없음) |
| Srv | `/plotter/stop` | `std_srvs/Trigger` | XY+Z 즉시 정지 |

### 파라미터 (config/motor.yaml)
| 그룹 | 이름 | 기본값 | 설명 |
|---|---|---|---|
| 백엔드 | `dry_run` | `false` | true면 시리얼 미사용, 콜백만 로그 |
| 시리얼 | `esp_serial.device` | `/dev/ttyUSB0` | ESP32 USB 디바이스 |
| 시리얼 | `esp_serial.baudrate` | `115200` | 보드레이트 |
| CoreXY | `motor_a_id` / `motor_b_id` | 1 / 2 | 펌웨어 motor 번호 |
| CoreXY | `sign_x_a` / `sign_y_a` | -1 / +1 | A의 X,Y 기여 부호 (2026-05-15 DM542) |
| CoreXY | `sign_x_b` / `sign_y_b` | -1 / -1 | B의 X,Y 기여 부호 (2026-05-15 DM542) |
| 기계 | `mm_per_rev` | `26.0` | GT2 13T 추정, 2026-05-15 실측 평균 일치 |
| 기계 | `steps_per_rev` | `3200` | 200 step × 16 microstep |
| 기계 | `encoder_per_rev` | `3200` | DM542 환경: STEP 누적 반환 (SERVO 인코더는 16384) |
| 운전 | `motion.default_accel` | `2` | 0~255. **속도는 yaml에서 못 받음** — `corexy_controller.hpp`의 `HARD_SPEED_RPM=40`이 단일 소스 |
| 작업 | `sections_config_path` | `.../plotter_section/config/sections.yaml` | shelf 경계 읽어올 yaml 경로 |
| 운영 | `state_pub_period_sec` | `0.05` | 상태 publish 주기 (경계 트립 모니터 같이 동작) |

> ⚠️ `motion.default_speed`는 yaml/launch/MQTT 어디서도 변경 불가. 하드웨어 보호 목적으로 `HARD_SPEED_RPM=40`이 노드 빌드 시간에 고정됨 (2026-05-15 10→40 상향).

---

## 4. plotter_motor — Z (`z_servo_node`)

MG996R CR(연속 회전) + 모듈2 잇수9 랙앤피니언 기반 Z축 카메라 승강. 위치 인코더 없이 **시간 적분 추정**.

### 동작 개요
- 시리얼은 `plotter_motor_node`가 단독 점유하므로, `z_servo_node`는 **`/plotter/z_cmd_raw` String 토픽으로 raw 시리얼 라인을 위임**하고 응답은 `/plotter/z_resp_raw`로 받음
- MQTT 브로커는 **직접 구독·발신** (`plotter/cmd` ↔ `plotter/res`). 라우터의 `move_z`/`z_home` 분기는 응답 충돌 방지용 no-op
- 부팅 시 펌웨어가 자동 Z_HOME 수행 (3초 abort 윈도우 후 -z 회전 → GPIO19 리미트 hit → 영점)

### MQTT 인터페이스 (자세한 응답 포맷: [`docs/mqtt_z_api.md`](docs/mqtt_z_api.md))
| action | 동작 | 안전가드 |
|---|---|---|
| `move_z` (`+z`) | 카메라 빠짐 (위로) | 추정 `current_z + dist > z_travel_max_mm`면 거부 |
| `move_z` (`-z`) | 카메라 밀착 (아래로) | -z 중 리미트 hit 시 자동 영점 (`OK Z_MOVE est_mm=0.00 (limit_hit)`) |
| `z_home` | 펌웨어 `Z_HOME` 재실행 (hard home, 리미트로 영점) | HOME 직후 +z 출발 시 grace 보장 |

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Pub | `/plotter/z_cmd_raw` | `std_msgs/String` | ESP32에 보낼 raw 시리얼 라인 (`Z_MOVE 15.0` 등) |
| Sub | `/plotter/z_resp_raw` | `std_msgs/String` | ESP32 응답 라인 |

### 파라미터 (config/z_servo.yaml)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `boot_settle_s` | `7.0` | 펌웨어 부팅 + 자동 Z_HOME 대기 |
| `rate_mm_per_s` | `28.85` | 노드 부팅 시 ESP32에 `SET_RATE` 동기화. 펌웨어 기본값과 동일 |
| `z_home_timeout_s` | `8.0` | Z_HOME 응답 대기 |
| `move_timeout_margin_s` | `1.0` | `dist/rate + margin` |
| `mqtt_broker` | `k14s302.p.ssafy.io` | 본 노드가 직접 구독 |
| `mqtt_username` / `mqtt_password` | `s302` / `1` | broker auth |

### 단독 실행 (디버그용)
```bash
ros2 launch plotter_motor z_servo.launch.py
```
> 실 모션 검증은 통합 launch(`plotter_motor.launch.py`) 사용. 단독 launch는 `plotter_motor_node`가 없어 raw 토픽 forward가 닿지 않으므로 ready=false 고정 → `move_z` 거절.

---

## 5. plotter_section / plotter_section_interfaces

선반 위 섹션(이름 + XY 좌표)을 동적으로 관리하고, 섹션 이름으로 XY 이동을 트리거.

### 기능
- 섹션 CRUD — **이름 + (x, y) 한 점** (Z 좌표는 더 이상 저장하지 않음)
- 선반 경계 체크 (out-of-bounds add 거부)
- `sections.yaml`이 **shelf + sections 단일 소스**. `plotter_motor_node`도 이 yaml에서 shelf 경계를 읽음
- yaml 영구 저장 + autosave (변경 즉시 디스크 기록)
- `/section/goto`: `cmd_xy` publish → 도달 폴링 → 응답 (Z는 별도로 호출)
- `/section/set_shelf`: 선반 크기 변경 (sections.yaml 갱신)

### goto 시퀀스 (XY 전용)
```
/section/goto <name>
  ├─ cmd_xy publish (sec.x, sec.y)
  ├─ /plotter/state 폴링 ─ |state - target| ≤ goto_tol_mm 까지
  ├─ goto_settle_s 안정화 대기
  └─ response.success=true (x,y echo)
```
> Z 이동은 백엔드/오퍼레이터가 별도로 `move_z` 호출. 섹션 노드는 Z를 다루지 않음.

### 사용법
```bash
ros2 launch plotter_motor plotter_motor.launch.py     # 터미널 1
ros2 launch plotter_section plotter_section.launch.py # 터미널 2

# 섹션 추가 (x, y mm)
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: "1", x: 205.0, y: 360.0}'
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: "2", x: 200.0, y: 30.0}'

# 목록 조회
ros2 service call /section/list plotter_section_interfaces/srv/ListSections

# 섹션 이름으로 이동
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection '{name: "1"}'

# 선반 크기 변경
ros2 service call /section/set_shelf plotter_section_interfaces/srv/SetShelf \
  '{width: 430.0, height: 620.0}'

# 삭제
ros2 service call /section/remove plotter_section_interfaces/srv/RemoveSection '{name: "1"}'
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Srv | `/section/add` | `AddSection` | 추가 (이름, x, y) |
| Srv | `/section/remove` | `RemoveSection` | 이름으로 삭제 |
| Srv | `/section/list` | `ListSections` | 전체 목록 |
| Srv | `/section/goto` | `GotoSection` | (x, y) → `cmd_xy` publish + 도달 폴링 |
| Srv | `/section/set_shelf` | `SetShelf` | 선반 크기 변경 |
| Pub | `/plotter/cmd_xy` | `geometry_msgs/Point` | goto 시 모터에 명령 |

### 파라미터
| 이름 | 기본값 | 설명 |
|---|---|---|
| `config_path` | `.../plotter_section/config/sections.yaml` | yaml 영구 저장 경로 |
| `autosave` | `true` | true면 변경 즉시 디스크 기록 |
| `goto_tol_mm` | `1.0` | XY 도달 판정 허용 오차 |
| `goto_settle_s` | `2.0` | XY 도달 후 응답 발송 전 안정화 |
| `goto_timeout_s` | `60.0` | XY 이동 전체 timeout |

### sections.yaml 형식
```yaml
shelf:
  width: 430
  height: 620
sections:
  - name: "1"
    x: 205
    y: 360
  - name: "2"
    x: 200
    y: 30
```

### plotter_section_interfaces
커스텀 메시지/서비스 정의 패키지 (`Section.msg` + 5개 srv). `plotter_section`이 의존.

---

## 통합 사용 예시: 섹션 등록 → 이동 → 스냅

ESP32 펌웨어(`motor_servo_bridge_dm542_v5`) 부팅 + 캐리지를 좌하단으로 옮긴 상태 가정.

```bash
# ── 터미널 1~4: 노드 띄우기
ros2 launch plotter_motor plotter_motor.launch.py             # 1: XY + Z 서보
ros2 launch plotter_section plotter_section.launch.py         # 2: 섹션 시퀀서
ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res  # 3: MQTT
ros2 launch plotter_camera camera.launch.py                   # 4: RGB + /plotter/snap

# ── 터미널 5 — 명령
# 0. XY 영점 선언 (캐리지를 손으로 좌하단에 놓은 상태에서)
ros2 service call /plotter/set_home std_srvs/srv/Trigger

# 1. 섹션 등록 (XY만)
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: "A", x: 200.0, y: 30.0}'
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: "B", x: 205.0, y: 360.0}'

# 2. A로 이동 (XY 단독)
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection '{name: "A"}'

# 3. Z 빼기 (카메라 작업 거리 확보)
ros2 topic pub --once /plotter/z_cmd_raw std_msgs/msg/String '{data: "Z_MOVE 15.0"}'
#   또는 MQTT로 z_servo_node에 위임
#   mosquitto_pub … -m '{"action":"move_z","param":{"dir":"+z","dist":15}}'

# 4. 스냅
ros2 service call /plotter/snap std_srvs/srv/Trigger

# 5. Z 밀착 복귀 (다음 이동 전 충돌 방지)
ros2 topic pub --once /plotter/z_cmd_raw std_msgs/msg/String '{data: "Z_MOVE -15.0"}'

# 6. B로 이동
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection '{name: "B"}'
```

> Z 자동 복귀는 미구현 — 다음 XY 이동 전 백엔드/오퍼레이터가 명시 호출. 자동화는 follow-up.

---

## 통합 사용 예시: 백엔드(MQTT) → end-to-end

실제 백엔드 없이 `mosquitto_pub`으로 흉내내어 **브로커 → 라우터 → 모터** 한 사이클 검증.

### 사전 조건
- ESP32 `motor_servo_bridge_dm542_v5` 펌웨어 + USB 연결 (`/dev/ttyUSB0`)
- 외부 브로커 `k14s302.p.ssafy.io:1883` 접근 (auth: `s302 / 1`)
- 워크스페이스 빌드 + 각 터미널에서 `source install/setup.bash`
- `sudo apt install mosquitto-clients`

### 5 터미널 시나리오

```bash
# 터미널 1 — XY + Z 노드 (motor.yaml dry_run:false)
ros2 launch plotter_motor plotter_motor.launch.py

# 터미널 2 — 섹션 노드 (goto_sec 검증 시)
ros2 launch plotter_section plotter_section.launch.py

# 터미널 3 — MQTT 브리지 + 라우터
ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res

# 터미널 4 — 브로커 트래픽 모니터
mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t 'plotter/#' -v

# 터미널 5 — 백엔드 publish 흉내. 순서대로:

# (0) XY 영점 선언 (캐리지를 손으로 (0,0) 위치에 놓고)
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t plotter/cmd -m \
  '{"T_ID":"boot-xy","P_ID":"plotter-1","action":"set_home","param":{}}'

# (1) XY 상대 이동
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t plotter/cmd -m \
  '{"T_ID":"task-001","P_ID":"plotter-1","action":"goto_xy","param":{"dir":"+x","dist":50}}'

# (2) Z 미세조정 (z_servo_node가 직접 처리, 라우터는 no-op)
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t plotter/cmd -m \
  '{"T_ID":"task-002","P_ID":"plotter-1","action":"move_z","param":{"dir":"+z","dist":15}}'
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t plotter/cmd -m \
  '{"T_ID":"task-003","P_ID":"plotter-1","action":"move_z","param":{"dir":"-z","dist":15}}'

# (3) 섹션 등록 (현재는 ROS 서비스만) + goto_sec MQTT
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: "1", x: 200.0, y: 100.0}'
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t plotter/cmd -m \
  '{"T_ID":"task-004","P_ID":"plotter-1","action":"goto_sec","param":{"type":"SECTION","num":"1"}}'

# (4) 현재 위치 조회
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -u s302 -P 1 -t plotter/cmd -m \
  '{"T_ID":"task-005","P_ID":"plotter-1","action":"get_position","param":{}}'
```

### 정상 동작 시 관찰 로그

```
# 터미널 3 (mqtt + router)
[plotter_mqtt_node]: MQTT recv (plotter/cmd) {...goto_xy...}
[plotter_mqtt_router_node]: recv action=goto_xy T_ID=task-001
[task-001] goto_xy +x 50.00 mm -> target (50.00, 0.00) — waiting arrival
[task-001] reached target after X.XXXs, settling 2.00s
[task-001] goto_xy done bool=true total=X.XXXs

# 터미널 1 (모터)
plotter_motor_node ready (shelf=430.0x620.0 mm from sections.yaml, dry_run=false)
(이후 cmd_xy 송신 + ESP32 시리얼 응답)

# 터미널 4 (sub)
plotter/cmd {"T_ID":"task-001",...,"action":"goto_xy",...}
plotter/res {"T_ID":"task-001","bool":true,"data":{...}}
```

### 자주 막히는 곳

| 증상 | 원인 | 해결 |
|---|---|---|
| 모터 노드에 `[DRYRUN] cmd_xy ...` 로그만 뜨고 모터가 안 돔 | `dry_run: true` | `motor.yaml`에서 `false`로 또는 launch 인자 `dry_run:=false` |
| `mosquitto_sub`에 cmd 자체가 안 찍힘 | 브로커 호스트 오타 / 방화벽 / auth 빠짐 | `ping k14s302.p.ssafy.io`, `nc -vz ... 1883`, `-u s302 -P 1` 확인 |
| 모터 노드가 `EspSerialClient opened` 직후 죽음 | `/dev/ttyUSB0` 권한 없음 / 다른 프로그램이 시리얼 점유 | `groups`로 `dialout` 확인, 시리얼 모니터·`arduino-cli monitor` 종료 |
| cmd 도착했는데 응답이 `plotter/status`로 감 | `pub_topic` override 안 함 | launch 인자 `pub_topic:=plotter/res` |
| `move_z`에 `ERR unknown Z_*` 또는 응답 없음 | 구 펌웨어 (`motor_bridge.ino` 등) | `~/arduino_projects/motor_servo_bridge_dm542_v5/`에서 `acompile && aupload` |
| `move_z` 응답이 `target ... out of [0..MAX] mm` | 추정 z + delta가 안전 한계 밖. 부팅 후 Z_HOME 어긋남 | 자동 Z_HOME 재실행: `action:"z_home"`. 또는 시리얼 모니터에서 `Z_HOME` |
| `goto_sec` 응답이 `XY arrival timeout` | XY가 cmd_xy 무시 (shelf 밖) / state pub 멈춤 / timeout 짧음 | 좌표가 sections.yaml의 shelf 안인지, `ros2 topic echo /plotter/state` 갱신 여부 확인 |
| 캐리지가 X-/Y- 방향으로 안 가다 | XY 리미트 트립 — 방향 게이팅 발동 중 | `/plotter/limits` 확인. 캐리지를 반대 방향으로 살짝 옮긴 뒤 재시도. 자세한 동작: [`docs/xy_limit_switches.md`](docs/xy_limit_switches.md) |
| Z 방향이 거꾸로 (밀착 대신 빠짐) | `z_direction_sign` 미캘리브 | 시리얼 모니터에서 `Z_INVERT` 1회 후 `Z_HOME` |
| 속도가 RPM 1만큼 안 빨라짐 | yaml/launch의 `speed`/`default_speed`는 **무시됨** (HARD_SPEED_RPM=40 단일 소스) | 변경하려면 `corexy_controller.hpp`의 상수 수정 후 재빌드 — 단, 하드웨어 보호 한계 |

### 실 백엔드 사용 시

EC2 백엔드가 떠 있다면 `mosquitto_pub` 대신 REST:

```bash
curl -X POST 'https://k14s302.p.ssafy.io/api/v1/operation/plotter/cmd' \
  -H 'Content-Type: application/json' \
  -d '{"action":"goto_xy","param":{"dir":"+x","dist":50},"plotter_id":"plotter-1"}'
```

백엔드는 이 요청을 받아 `plotter/cmd` 토픽에 동일한 JSON publish. 임베디드 측 변경 불필요.

> 백엔드 구현 위치: `S14P31S302/backend/app/api/v1/operation.py`, `…/infrastructure/mqtt/client.py` (백엔드 영역, 본 워크스페이스 밖)

---

## 다음 단계 후보

### 진행 중 / 우선순위 높음
- [ ] `goto_sec` 후 Z 자동 복귀 가드 (follow-up — 현재는 백엔드가 `move_z -z` 명시 호출)
- [ ] `stop.data.type/num` 최근접 섹션 검색 (현재 stub)
- [ ] 라우터에 `add_sec` / `del_sec` / `sec_list` / `set_shelf` 분기 (Phase 3-B, 백엔드 협의 후)
- [ ] jpeg → Device Control API multipart 업로드 (snap_node 안에서 호출)

### 부품/실측 관련
- [ ] XY hard home 시퀀스 (X-/Y- 리미트 hit로 정밀 영점)
- [ ] `cmd_xy` 큐잉 / 비동기 처리 (현재는 동기 송신)

### 추후
- [ ] UI 드래그 → 픽셀 → mm 변환 로직
- [ ] `snapshot/` 자동 정리 정책 (현재 무한정 누적)
- [ ] state retain publish (`plotter/state`)

---

## 외부 문서

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — git 트래킹 정책 (커밋 OK / 금지 영역, colcon 산출물 정리)
- [`docs/build_manual.md`](docs/build_manual.md) — ROS 워크스페이스 + ESP32 펌웨어 빌드 가이드
- [`docs/mqtt_api_최신.md`](docs/mqtt_api_최신.md) — 백엔드 ↔ 임베디드 MQTT 통신 규약
- [`docs/mqtt_z_api.md`](docs/mqtt_z_api.md) — Z 서보 MQTT 응답 포맷 / 안전가드
- [`docs/circuit_diagram.md`](docs/circuit_diagram.md) / [`docs/coreXY 전기배선도.pdf`](docs/coreXY%20전기배선도.pdf) — 회로/배선
- [`docs/xy_limit_switches.md`](docs/xy_limit_switches.md) — XY 리미트 사양 + 방향 게이팅
- [`docs/control_sequence.md`](docs/control_sequence.md) — 명령 시퀀스
- `~/arduino_projects/README.md` — ESP32 + DM542 셋업 트러블슈팅 기록
