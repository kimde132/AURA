# S302 Embedded Workspace

ROS 2 Humble 기반 XY 플로터 시스템.

## 디렉토리 구조

```
embedded/
├── README.md
├── docs/
│   └── mqtt_api.md                # 백엔드 ↔ 임베디드 MQTT 통신 규약
├── device_control_api/            # Jetson Device Control API (snap 이미지 업로드 등)
└── plotter_ws/                    # ROS 2 colcon 워크스페이스
    └── src/
        ├── plotter_camera/              # OAK-D 카메라 (RGB) + /plotter/snap 서비스
        ├── plotter_mqtt/                # MQTT ↔ ROS 브리지
        ├── plotter_motor/               # XY 모터 제어 (servo57d, ESP32+CAN)
        ├── plotter_section/             # 섹션 CRUD + 좌표 이동
        └── plotter_section_interfaces/  # 섹션 패키지용 커스텀 srv/msg
```

## 전체 데이터 흐름

```
┌──────────────┐  /oak/rgb/image_raw/compressed  ┌─────────────────────┐
│ depthai_ros  │ ─────────────────────────────►  │ plotter_camera      │
│   _driver    │  (RGB only, RGB pipeline)       │  - camera.launch    │
│   (OAK-D)    │                                 │  - snap_node.py     │
└──────────────┘                                 │  Srv: /plotter/snap │
                                                 │  → snapshot/<ts>.jpeg
                                                 │  → POST /internal/snap (multipart)
                                                 └─────────────────────┘

┌──────────────┐  mosquitto k14s302.p.ssafy.io   ┌─────────────────┐
│  외부 MQTT   │  ◄────────────────────────────► │  plotter_mqtt   │
│   브로커     │   plotter/cmd ↔ plotter/res     │     (브리지)    │
└──────────────┘                                 └─────────────────┘
                                                          │
                                          /mqtt_in ▼      ▲ /mqtt_out
                                          (다른 노드들이 사용)

┌─────────────────┐ /section/goto  ┌─────────────────┐ /plotter/cmd_xy ┌────────────────┐
│ UI/사용자 호출  │ ─────────────► │ plotter_section │ ──────────────► │ plotter_motor  │
│  (서비스 콜)    │                │  (XY→Z 시퀀서)  │ /plotter/cmd_z  │  (ESP32 시리얼)│
└─────────────────┘                └─────────────────┘ ──────────────► └────────────────┘
                                          │                                    │
                                          ▼                                    ▼
                                    sections.yaml                  /dev/ttyUSB0 → ESP32
                                    (자동 저장,                     ├ CAN bus → servo57d x2 (X/Y)
                                     x,y,z 모두 저장)               └ PWM GPIO18 → MG996R (Z)
```

> **CAN 통신 경로**: Jetson Orin Nano Super는 40핀에 CAN을 못 노출함.
> 그래서 ESP32 + SN65HVD230을 시리얼 브리지로 사용. (자세한 내용: `~/arduino_projects/README.md`)

## 빌드 & 환경 설정

```bash
cd /home/s302/S14P31S302/onpremise/embedded/plotter_ws

# 전체 빌드
source /opt/ros/humble/setup.bash
colcon build --symlink-install

# 워크스페이스 source (새 터미널마다 1회)
source /opt/ros/humble/setup.bash
source install/setup.bash
```

`--symlink-install`을 쓰면 Python 스크립트나 yaml/launch 파일은 재빌드 없이 바로 반영돼. C++ 코드만 바꾸면 다시 `colcon build` 필요.

---

## 빠른 시작 / 실행 순서

매번 켤 때 보는 cheatsheet. 트러블슈팅·로그 예시는 §통합 사용 예시: 백엔드(MQTT) → 모터 동작 검증 참고.

### 0. 초기 1회 (셋업)
```bash
# ESP32 시리얼 권한 (한 번만 — dialout 그룹)
groups | grep -q dialout || sudo usermod -aG dialout $USER  # 적용 위해 재로그인
ls -l /dev/ttyUSB0   # 'crw-rw---- ... dialout ...' 이면 OK

# 빌드 (C++ 코드 변경 시. Python/yaml/launch만 고쳤으면 생략 가능)
cd ~/S14P31S302/onpremise/embedded/plotter_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
```

### 0-b. ESP32 펌웨어 확인 (한 번만, 보드 교체 시)

현재 사용하는 펌웨어: **`motor_servo_bridge.ino`** (X/Y CAN + Z 서보 통합).

```bash
# 보드 환경 확인 (esp32 / esp32s3)
echo $ESP_BOARD                # ~/.bashrc에서 export
# 필요시 보드 전환
use-esp32                      # 또는 use-esp32s3

# 펌웨어 컴파일 + 플래시
cd ~/arduino_projects/motor_servo_bridge
acompile && aupload

# 시리얼 모니터로 부팅 메시지 확인 (선택)
#   READY motor_servo_bridge 1.0.0 ...
#   Z SHELF_SAFE=ON (...)
```

> ⚠️ 이전 `motor_bridge.ino`(XY만) 펌웨어는 `Z_*` 명령을 모르고 `ERR unknown` 반환 → Z 인터페이스 죽음. **반드시 `motor_servo_bridge` 사용.**

### 1. 매번 — 각 터미널 첫 줄
```bash
source /opt/ros/humble/setup.bash
source ~/S14P31S302/onpremise/embedded/plotter_ws/install/setup.bash
```

### 2. 노드 띄우는 순서

#### (a) 최소 구성 — XY 모터만 검증
| 터미널 | 명령 | 역할 |
|---|---|---|
| 1 | `ros2 launch plotter_motor plotter_motor.launch.py` | 모터 노드 (★ motor.yaml `dry_run:false`, `z_servo.enabled:true`) |
| 2 | `ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res` | MQTT 브리지 + 라우터 |
| 3 | `mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v` | 브로커 트래픽 모니터 |
| 4 | (publish 또는 백엔드 호출 — §4) | cmd 발신 |

#### (b) 풀 구성 — 섹션·Z·카메라·스냅 포함
| 터미널 | 명령 | 역할 |
|---|---|---|
| 1 | `ros2 launch plotter_motor plotter_motor.launch.py` | 모터 (XY CoreXY + Z 서보) |
| 2 | `ros2 launch plotter_section plotter_section.launch.py` | 섹션 시퀀서 (XY 도달 후 Z 자동 발행) |
| 3 | `ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res` | MQTT 브리지 + 라우터 |
| 4 | `ros2 launch plotter_camera camera.launch.py` | OAK-D RGB + `/plotter/snap` 서비스 |
| 5 | `mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v` | 트래픽 모니터 |
| 6 | 명령 발행 (mosquitto_pub / curl / `ros2 service call`) | 트리거 |

### 3. 상태 확인
```bash
ros2 node list
# 최소 구성 기대: /plotter_motor_node /plotter_mqtt_node /plotter_mqtt_router_node
# 풀 구성 추가:   /plotter_section_node /plotter_camera_snap_node + 카메라 노드들
```

### 4. **Z 영점화 (★ 매 부팅 필수)**

Z축은 인코더가 없어 시간 적분으로 위치 추정 → 부팅 시 좌표 신뢰 못 함. **카메라를 손으로 선반에 밀착시킨 뒤** z_home으로 영점:

```bash
# (옵션 A) ROS 서비스 직접
ros2 service call /plotter/z_home std_srvs/srv/Trigger

# (옵션 B) MQTT 액션
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"boot-z","P_ID":"plotter-1","action":"z_home","param":{}}'
```

> 캘리브 (rate/방향)는 별도. 부팅 시 motor.yaml의 `z_servo.rate_mm_per_s`로 자동 `Z_SET_RATE` 송신. 시계방향이 +가 아니라면 캘리브 단계에서 `Z_INVERT` 1회 (시리얼 모니터로).

### 5. 동작 확인 — 명령 발신

XY 이동 (`mosquitto_pub`으로 백엔드 흉내):
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-001","P_ID":"plotter-1","action":"goto_xy","param":{"dir":"+x","dist":50}}'
```

섹션 이동 (XY → Z 자동 시퀀스):
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-002","P_ID":"plotter-1","action":"goto_sec","param":{"type":"SECTION","num":"A"}}'
```

Z 미세조정 (카메라 빼기 / 다시 밀착):
```bash
# 카메라 빼기
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-003","P_ID":"plotter-1","action":"move_z","param":{"dir":"+z","dist":15}}'
# 밀착 복귀
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-004","P_ID":"plotter-1","action":"move_z","param":{"dir":"-z","dist":15}}'
```

스냅 (RGB jpeg 저장 + Device Control API 업로드):
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-005","P_ID":"plotter-1","action":"snap","param":{}}'
```

체크포인트:
- 라우터 터미널: `recv action=...` → JSON 도달
- 모터 터미널: `CoreXY move` / `cmd_z delta=` 로그 → ESP32까지 도달
- 트래픽 모니터: `plotter/res {...,"bool":true,...}` → 응답 round-trip

### 6. 종료
1. ROS 노드들: `Ctrl+C` (순서 무관)
2. `mosquitto_sub`: `Ctrl+C`
3. ESP32 USB 분리 시 노드부터 먼저 끄고 분리 (시리얼 점유 정리)

---

## 1. plotter_camera

OAK-D 카메라(**RGB 파이프라인**) + `/plotter/snap` 서비스 노드 패키지.

> **2026-05-14 변경**: depth 사용 안 함. OAK-D를 RGB-only 파이프라인으로 전환 (`camera.yaml` `i_pipeline_type: RGB`), 스냅은 jpeg 1장만 저장 → Device Control API로 업로드.

### 기능
- `depthai_ros_driver`를 RGB-only 파이프라인으로 launch (1280×720)
- `/oak/rgb/image_raw/compressed` 토픽으로 RGB 프레임 publish
- `snap_node.py` ⭐ 상시 노드 — `/plotter/snap` (`std_srvs/Trigger`) 호출 시:
  1. 최신 캐시 RGB 프레임을 `snapshot/<ts>.jpeg`로 저장 (`ts`=`YYYYMMDDhhmmss`)
  2. 응답 `message`에 `{"image_name":"<ts>","ext":"jpeg"}` JSON 인코딩
- `snap.py` — 인터랙티브 CLI (1프레임 떠와서 저장, ros2 run으로 단독 실행)
- `move_and_snap.py` — 캘리브레이션용 CLI. `/plotter/cmd_xy` 발행 → `/plotter/state`로 도달 확인 → 안정화 대기 → RGB 1프레임 저장 (mqtt 거치지 않음, 측정 단계 전용)

### 구현 상태
- 카메라 launch (RGB-only) ✅
- RGB compressed publish ✅
- snap_node.py 상시 노드 + `/plotter/snap` ✅
- jpeg → Device Control API multipart 업로드 ⏳ (snap_node 안에서 호출 예정)
- **자동 정리 정책 ❌ (현재 무한정 누적)** → 추후 결정

### 사용법
```bash
# 카메라 + 스냅 서비스 (한 번에)
ros2 launch plotter_camera camera.launch.py

# RGB 토픽 확인
ros2 topic echo /oak/rgb/image_raw/compressed --no-arr | head -20

# 스냅 트리거 (다른 터미널 / MQTT 라우터에서 호출)
ros2 service call /plotter/snap std_srvs/srv/Trigger

# 캘리브레이션 측정 사이클 (이동 + 안정화 + RGB 저장)
ros2 run plotter_camera move_and_snap.py --x 100 --y 100
```

응답 예시:
```yaml
success: true
message: '{"image_name":"20260514143022","ext":"jpeg"}'
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Sub | `/oak/rgb/image_raw/compressed` | `sensor_msgs/CompressedImage` | RGB 입력 |
| Srv | `/plotter/snap` | `std_srvs/Trigger` | 스냅 트리거. response.message는 JSON |

### 파라미터
| 이름 | 기본값 | 설명 |
|---|---|---|
| `rgb_topic` | `/oak/rgb/image_raw/compressed` | RGB 입력 토픽 |
| `snap_service` | `/plotter/snap` | 스냅 서비스 이름 |
| `snapshot_dir` | `.../plotter_camera/snapshot` | 저장 폴더 |

### 파라미터 (config/camera.yaml)
- `camera.i_pipeline_type: RGB` (depth/stereo 비활성)
- `rgb.i_width/height: 1280×720`

---

## 2. plotter_mqtt

외부 MQTT 브로커 ↔ ROS 브리지 + **JSON 액션 라우터**.

이 패키지는 **노드 2개**로 구성:
1. `plotter_mqtt_node` — 단순 양방향 텍스트 브리지 (mosquitto ↔ ROS topic)
2. `plotter_mqtt_router_node` ⭐ — JSON 파싱 + 액션 디스패처 (MQTT API §4의 액션을 ROS service/topic으로 라우팅)

```
[Backend] ─MQTT plotter/cmd─> [plotter_mqtt_node] ─/mqtt_in─> [plotter_mqtt_router_node]
                                                                    │
                                                                    ├── /plotter/cmd_xy
                                                                    ├── /plotter/home (Trigger)
                                                                    ├── /plotter/stop (Trigger)
                                                                    └── /plotter/snap (Trigger)
                                                                    │
[Backend] <─MQTT plotter/res─ [plotter_mqtt_node] <─/mqtt_out─ [plotter_mqtt_router_node]
                                  (JSON 응답)
```

### 기능
- `k14s302.p.ssafy.io:1883` 브로커에 자동 연결 + 재구독
- **MQTT → ROS**: 구독 토픽(`plotter/cmd`)에 들어온 메시지를 ROS 토픽 `mqtt_in` (std_msgs/String)으로 publish
- **ROS → MQTT**: ROS 토픽 `mqtt_out` (std_msgs/String)에 들어온 메시지를 MQTT 토픽(`plotter/status`)으로 publish

### 구현 상태
- 브로커 연결 + 자동 콜백 ✅
- 양방향 브리지 ✅
- 단일 토픽 페어만 (다중 토픽 매핑은 미구현)

### 사용법

#### 둘 다 한 번에 (권장):
```bash
ros2 launch plotter_mqtt plotter_mqtt.launch.py
# → plotter_mqtt_node + plotter_mqtt_router_node 같이 실행

# 브로커/토픽 override
ros2 launch plotter_mqtt plotter_mqtt.launch.py \
  broker_host:=k14s302.p.ssafy.io broker_port:=1883 \
  sub_topic:=plotter/cmd pub_topic:=plotter/res
```

#### 개별 실행:
```bash
# 브리지만
ros2 run plotter_mqtt plotter_mqtt_node \
  --ros-args -p pub_topic:=plotter/res

# 라우터만 (mqtt_in/mqtt_out 토픽 직접 사용)
ros2 run plotter_mqtt plotter_mqtt_router_node
```

### 라우터 동작 (Phase 3-A + Z 확장)
| MQTT action | ROS 처리 |
|---|---|
| `home` | `/plotter/home` (Trigger) 호출. 진행 중 `goto_xy`가 있으면 `interrupted by home`으로 먼저 마무리 |
| `stop` | `/plotter/stop` (Trigger) + 가까운 섹션 stub. 진행 중 `goto_xy`가 있으면 `interrupted by stop`으로 먼저 마무리 |
| `get_position` | 캐시된 `/plotter/state` → `data.p_x/p_y/p_z` |
| `goto_xy` | `/plotter/cmd_xy` publish → `/plotter/state` 폴링으로 도달 대기(±`goto_tol_mm`) → `goto_settle_s` 안정화 → 응답 (명세 §5-1 응답 구조 그대로) |
| `goto_sec` | `/section/goto` 비동기 호출 (섹션 노드가 XY 도달 + Z 자동 이동까지 시퀀싱). 응답 `data`에 `x/y/z` echo |
| `move_z` | `/plotter/cmd_z` (Float64, signed mm) publish → `dist/z_rate_mm_per_s + z_post_settle_s` 경과 후 응답. `+z`=카메라 빠짐, `-z`=밀착. 안전가드: `current_z+delta`가 `[0, z_travel_max_mm]` 밖이면 거부 |
| `z_home` | `/plotter/z_home` (Trigger) — 펌웨어 `Z_HOME`. 모터 안 움직임, 추정 위치만 0으로 |
| `snap` | `/plotter/snap` (Trigger) → 응답 JSON 파싱하여 `image_name` 포함 (RGB jpeg만) |

> `goto_xy`는 한 번에 하나만 처리 — 진행 중인데 새 `goto_xy`가 오면 `error: "another goto_xy in progress"` 응답.
> `move_z`/`z_home`은 별도 큐 없음 — 백엔드가 연달아 보내면 펌웨어 큐가 직렬화함. Z는 시간 기반 자동 정지라 큰 위험은 없음.

### 파라미터 (브리지)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `broker_host` | `k14s302.p.ssafy.io` | MQTT 브로커 |
| `broker_port` | `1883` | 포트 |
| `sub_topic` | `plotter/cmd` | 구독 (BE→Device) |
| `pub_topic` | `plotter/status` | publish (Device→BE) — ⚠️ API는 `plotter/res` 권장 |

### 파라미터 (라우터 — `goto_xy` 도착 대기)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `goto_tol_mm` | `1.0` | 도달 판정 허용 오차 (mm). `|state - target| ≤ tol`이면 도달 |
| `goto_settle_s` | `2.0` | 도달 후 응답 발송 전 추가 대기 (초). 이동 후 카메라/기계 안정화 시간 |
| `goto_timeout_s` | `60.0` | 명령 발행 후 전체 timeout. 초과 시 `bool=false`, `error="timeout"` 응답 |

> 측정값에 따라 `goto_settle_s`를 낮춰 사이클 단축 가능. 현재 2.0s는 보수적 디폴트.

### ⚠️ 백엔드 협의 미완료 (`docs/mqtt_api.md` §6 참고)
- **pub_topic** API 권장: `plotter/res`. 현재 기본값은 `plotter/status`. launch에서 `pub_topic:=plotter/res`로 override 필수.
- **goto_xy.dir** 표기 (`+x/-x/+y/-y` 가정 중). 백엔드와 다르면 라우터 코드 수정 1곳.
- **goto_xy 응답 타이밍** ✅ — 2026-05-13: 도달 + 안정화(`goto_settle_s` 기본 2.0s) 후 응답으로 변경. `mqtt_api.md` §7 예정 동작 구현. 응답 JSON 구조는 명세 §5-1 그대로.
- **stop.data.type/num** — 가까운 섹션 검색 미구현. 현재 stub `("SECTION", "1")`.
- **goto_sec / add_sec / del_sec / sec_list / set_shelf** — Phase 3-B (백엔드 협의 후).
- **단일 토픽 페어 한계** → `plotter/state` (retain), `plotter/event` 처리 안 됨.
- **QoS** → 현재 모두 0. API 명세는 cmd/res/event=1, state=0.
- **인증** → username `s302` / password `1` (2026-05-14 확정). 라우터/브리지에 적용 필요.

---

## 3. plotter_motor

`(x, y) mm` 좌표를 받아 **CoreXY 메커니즘**으로 모터 두 대(A/B)를 ESP32 시리얼 브리지를 통해 제어하는 패키지.

### ⚠️ 중요: CoreXY 메커니즘
**단순 XY가 아님.** 두 모터가 **함께 움직여야** 한 축 운동이 됨.

```
좌표계: 좌하단 (0,0) origin, +X=우, +Y=위 (표준 수학 convention)
선반 범위: X ∈ [0, 500] mm, Y ∈ [0, 696] mm

변환 (mm → 모터 명령):
  a_mm = sign_x_a × x + sign_y_a × y
  b_mm = sign_x_b × x + sign_y_b × y

현재 확정값 (2026-05-12 실측): a = −x − y,  b = −x + y
  (sign_x_a=-1, sign_y_a=-1, sign_x_b=-1, sign_y_b=+1)
  ※ MKS 드라이버 step counter가 F 방향과 반대로 증가하기 때문에
     move_cm.py(MOVE_REL 기반) 부호와 비교하면 4개 모두 반전 형태.
```

- belt 라우팅 방향이 바뀌면 부호도 뒤집힘 → `motor.yaml`의 `corexy.sign_*` 파라미터로 조정 후 [`move_cm.py`](../../../motor/move_cm.py)로 4방향 재검증
- 자세한 내용은 yaml 주석 참고

### 아키텍처

```
[/plotter/cmd_xy mm]
      ↓
[plotter_motor_node]
      ↓
[CoreXYController]   ← x,y mm ↔ A,B 펄스 변환 + 부호 처리
      ↓
[EspSerialMotor x2]  ← 단일 모터 추상화 (motor_id 1, 2)
      ↓
[EspSerialClient]    ← /dev/ttyUSB0 텍스트 프로토콜 (line 단위)
      ↓ MOVE_ABS / READ_POS / HOME / STOP
[ESP32 motor_bridge]
      ↓ CAN 500kbps
[SERVO57D #1 (A)] ─ CAN 데이지체인 ─ [SERVO57D #2 (B)]
```

### 단위 변환 (3종 단위 주의)
| 단계 | 단위 | 1회전당 |
|---|---|---|
| ROS 인터페이스 | **mm** | (실측 후 결정, 기본 40mm) |
| MOVE_ABS 입력 | **펄스** | 3200 (16분주 × 200) |
| READ_POS 응답 | **인코더** | 16384 (MKS 고정) |

```
mm → 펄스: pulses = mm × steps_per_rev / mm_per_rev
인코더 → mm: mm = enc × mm_per_rev / encoder_per_rev
```

### 구현 상태
- mm ↔ 펄스 변환 ✅
- CoreXY 변환 (부호 yaml로 가변) ✅
- `EspSerialClient` (시리얼 라인 통신) ✅
- `EspSerialMotor` (단일 모터 추상화) ✅
- `CoreXYController` (양 모터 조합 + 역변환) ✅
- Soft home (HOME → 모터 펌웨어가 0점 설정) ✅
- 상태 publish (양 모터 인코더 → mm 변환) ✅
- DRY-RUN 모드 (시리얼 미연결 시 로그만) ✅
- Real home (limit switch / 정밀 영점) ❌
- 부호 자동 캘리브레이션 ❌ (수동 yaml 조정)

### 사용법
```bash
# launch (motor.yaml에 dry_run:false, z_servo.enabled:true 가정)
ros2 launch plotter_motor plotter_motor.launch.py

# DRY-RUN 강제 (시리얼 없이 로그만)
ros2 launch plotter_motor plotter_motor.launch.py --ros-args -p dry_run:=true

# XY 절대 좌표 이동 (mm)
ros2 topic pub --once /plotter/cmd_xy geometry_msgs/msg/Point \
  '{x: 100.0, y: 50.0}'

# Z 상대 이동 (signed mm, +=카메라 빠짐, -=밀착)
ros2 topic pub --once /plotter/cmd_z std_msgs/msg/Float64 '{data: 15.0}'   # 15mm 빼기
ros2 topic pub --once /plotter/cmd_z std_msgs/msg/Float64 '{data: -15.0}'  # 다시 밀착

# 원점 / 정지
ros2 service call /plotter/home std_srvs/srv/Trigger
ros2 service call /plotter/stop std_srvs/srv/Trigger      # XY+Z 모두 정지
ros2 service call /plotter/z_home std_srvs/srv/Trigger    # Z 소프트 영점 (모터 안 움직임)
ros2 service call /plotter/z_stop std_srvs/srv/Trigger    # Z만 정지

# 현재 위치 모니터 (x,y=인코더, z=시간 적분 추정)
ros2 topic echo /plotter/state
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Sub | `/plotter/cmd_xy` | `geometry_msgs/Point` | XY 절대 좌표(mm) 이동 |
| Sub | `/plotter/cmd_z` | `std_msgs/Float64` | Z 상대 이동(signed mm). `+`=카메라 빠짐, `-`=밀착 |
| Pub | `/plotter/state` | `geometry_msgs/PointStamped` | 현재 위치 (x,y는 인코더, z는 시간 적분 추정값, 500ms 주기) |
| Srv | `/plotter/home` | `std_srvs/Trigger` | XY 원점 리셋 (양 모터 0점 설정) |
| Srv | `/plotter/stop` | `std_srvs/Trigger` | XY+Z 즉시 정지 |
| Srv | `/plotter/z_home` | `std_srvs/Trigger` | Z 소프트 영점 (펌웨어 `Z_HOME`, 모터 안 움직임) |
| Srv | `/plotter/z_stop` | `std_srvs/Trigger` | Z 단독 정지 |

### 파라미터 (config/motor.yaml)
| 그룹 | 이름 | 기본값 | 설명 |
|---|---|---|---|
| 백엔드 | `dry_run` | `true` | true면 시리얼 미사용, 콜백만 로그 |
| 시리얼 | `esp_serial.device` | `/dev/ttyUSB0` | ESP32 USB 디바이스 |
| 시리얼 | `esp_serial.baudrate` | `115200` | 보드레이트 |
| CoreXY | `corexy.motor_a_id` / `motor_b_id` | 1 / 2 | 펌웨어 motor 번호 |
| CoreXY | `corexy.sign_x_a` / `sign_y_a` | -1 / -1 | A의 X,Y 기여 부호 (2026-05-12 실측 확정, 좌하단 origin) |
| CoreXY | `corexy.sign_x_b` / `sign_y_b` | -1 / +1 | B의 X,Y 기여 부호 (2026-05-12 실측 확정) |
| 기계 | `mechanical.mm_per_rev` | 40.0 | 1회전당 캐리지 이동 mm (2026-05-12 실측 일치) |
| 기계 | `mechanical.steps_per_rev` | 3200 | 1회전당 펄스 |
| 기계 | `mechanical.encoder_per_rev` | 16384 | 1회전당 인코더 (MKS 고정) |
| 운전 | `motion.default_speed` | 10 | RPM — 하드웨어 보호 위해 10으로 고정, 임의 상향 금지 |
| 운전 | `motion.default_accel` | 2 | 가속도 |
| 작업 | `shelf.width/height` | 500.0 / 696.0 | 선반 mm 경계 (2026-05-12 실측) |
| 운영 | `state_pub_period_sec` | 0.5 | 상태 publish 주기 |
| Z서보 | `z_servo.enabled` | true | false면 Z_* 시리얼 미사용, cmd_z 로그만 |
| Z서보 | `z_servo.rate_mm_per_s` | 4.0 | `Z_SET_RATE` 인자(mm/s). 실측 후 조정 |
| Z서보 | `z_servo.travel_max_mm` | 80.0 | Z 안전 한계 (펌웨어와 동일) |
| Z서보 | `z_servo.shelf_off_on_start` | false | true면 부팅 시 `Z_SHELF_OFF` 자동 호출 |

### CoreXY 부호 검증 절차 (실측 필요)
1. `dry_run: false`로 시작 + 모터 연결
2. ESP32에 직접 명령 (screen 또는 echo):
   - `MOVE_ABS 1 3200` (모터 A만 1회전 정방향) → 툴이 어느 방향으로?
   - `HOME 1`
   - `MOVE_ABS 2 3200` (모터 B만 1회전 정방향) → 어느 방향으로?
3. 실측 결과로 부호 판단:
   - A만 +방향 → 툴이 (+x, +y) 가면: `sign_x_a=1, sign_y_a=1`
   - A만 +방향 → 툴이 (-x, +y) 가면: `sign_x_a=-1, sign_y_a=1`
   - 등등...
4. yaml 수정 후 재실행 → ROS에서 `cmd_xy` (10, 0)으로 X축 단독 이동 확인

> 부호가 틀리면 belt가 X자로 꼬이거나 툴이 의도와 다른 방향으로 이동. 모터/벨트 손상 위험 있으므로 **저속(default_speed=10 RPM 고정)으로 검증** 권장.

> ✅ **2026-05-12 실측 완료** — `move_cm.py`로 4방향 이동 검증, 좌하단 origin + `sign_x_a=-1, sign_y_a=-1, sign_x_b=-1, sign_y_b=+1`로 확정. 기계 분해/재조립 시에만 재검증 필요.

### TODO
- [x] ~~CoreXY 부호 실측 검증 + yaml 확정~~ (2026-05-12 완료)
- [x] ~~`mm_per_rev` 실측 후 yaml 반영~~ (2026-05-12 완료, 40.0 일치)
- [ ] Real home 시퀀스 (limit switch or SET_ZERO 92H 활용)
- [ ] `cmd_xy` 큐잉 / 비동기 처리 (현재는 동기 송신)

---

## 4. plotter_section / plotter_section_interfaces

선반 위 섹션(이름 + 영역)을 동적으로 관리하고, 섹션 중심으로 모터 이동을 트리거하는 패키지.

### 기능
- 섹션 CRUD (추가/삭제/조회) — **이름 + (x, y, z) 좌표 한 점**
- 선반 경계 체크 (out-of-bounds add 거부, (x, y) 단일 점 기준)
- yaml 영구 저장 + autosave (변경 즉시 디스크 기록)
- 이름으로 goto 시 **XY 이동 → 도달 폴링 → Z 자동 이동** 순서로 시퀀싱
- 응답은 Z까지 끝난 뒤 발송 (도달 timeout 시 `success=false, message="XY arrival timeout"`)

### goto 시퀀스 (XY → Z)
```
/section/goto A
  ├─ cmd_xy publish (A.x, A.y)
  ├─ /plotter/state 폴링 ─ |state - target| ≤ goto_tol_mm 까지
  ├─ goto_settle_s 안정화 대기
  ├─ if A.z > 0:
  │    cmd_z publish (+A.z)         # 카메라 빠짐
  │    wait (A.z / z_rate_mm_per_s + z_post_settle_s)
  └─ response.success=true
```
> **Z 자동 복귀(밀착)는 미구현**. 다음 XY 이동 전 백엔드/오퍼레이터가 명시적으로 `move_z -z` 또는 `z_home` 호출 필요.

### 구현 상태
- CRUD 서비스 (add/remove/list) ✅
- goto 서비스 (`/plotter/cmd_xy` publish + 도달 폴링 + Z 자동 이동) ✅
- yaml 자동 로드/저장 ✅
- 선반 크기 변경 (`set_shelf`) ✅
- 픽셀 → mm 변환 (UI 드래그 연동) ❌ (UI 도착 후 추가)
- Z 자동 복귀 (다음 XY 명령 전 z=0 강제) ❌ (follow-up)

### 사용법
```bash
# 두 패키지를 별도 터미널로 띄움
ros2 launch plotter_motor plotter_motor.launch.py     # 터미널 1
ros2 launch plotter_section plotter_section.launch.py # 터미널 2

# 섹션 추가 (x, y, z mm)
#  - z=0  : 카메라 밀착 상태로 그 좌표에서 머무름 (Z 이동 스킵)
#  - z>0  : 도착 후 카메라를 z mm 만큼 빼고 응답
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: A, x: 200.0, y: 0.0, z: 20.0}'
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: B, x: 200.0, y: 340.0, z: 15.0}'

# 목록 조회
ros2 service call /section/list plotter_section_interfaces/srv/ListSections

# 섹션 좌표로 이동 — XY 이동 + 도달 폴링 + Z 자동 발행까지 한 사이클
#   응답은 Z 끝난 뒤. 도달 timeout 시 success=false, message="XY arrival timeout"
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection \
  '{name: A}'

# (스냅 호출은 별도 — §1 plotter_camera / `/plotter/snap`)
# 스냅이 끝났으면 Z를 다시 밀착시켜야 다음 XY 이동 안전:
ros2 topic pub --once /plotter/cmd_z std_msgs/msg/Float64 '{data: -20.0}'
# 또는 z_home으로 강제 영점 (위치가 의심스러우면 카메라 밀착시킨 뒤):
ros2 service call /plotter/z_home std_srvs/srv/Trigger

# 선반 크기 설정 (실측 작업영역)
ros2 service call /section/set_shelf plotter_section_interfaces/srv/SetShelf \
  '{width: 500.0, height: 696.0}'

# 삭제 / 수동 저장 / 다시 읽기
ros2 service call /section/remove plotter_section_interfaces/srv/RemoveSection '{name: A}'
ros2 service call /section/save std_srvs/srv/Trigger
ros2 service call /section/reload std_srvs/srv/Trigger
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Srv | `/section/add` | `AddSection` | 섹션 추가 (이름, x, y, z) |
| Srv | `/section/remove` | `RemoveSection` | 이름으로 삭제 |
| Srv | `/section/list` | `ListSections` | 전체 목록 (x, y, z 포함) |
| Srv | `/section/goto` | `GotoSection` | (x, y) → cmd_xy publish, z는 응답에 echo |
| Srv | `/section/set_shelf` | `SetShelf` | 선반 크기 변경 |
| Srv | `/section/save` | `std_srvs/Trigger` | 강제 저장 |
| Srv | `/section/reload` | `std_srvs/Trigger` | yaml에서 다시 읽기 |
| Pub | `/plotter/cmd_xy` | `geometry_msgs/Point` | goto 시 모터에 명령 |

### 파라미터
| 이름 | 기본값 | 설명 |
|---|---|---|
| `config_path` | `.../plotter_section/config/sections.yaml` | yaml 영구 저장 경로 |
| `autosave` | `true` | true면 변경 즉시 yaml에 기록 |
| `goto_tol_mm` | `1.0` | XY 도달 판정 허용 오차 (mm) |
| `goto_settle_s` | `2.0` | XY 도달 후 Z 발행 전 안정화 (초) |
| `goto_timeout_s` | `60.0` | XY 이동 전체 timeout |
| `z_rate_mm_per_s` | `4.0` | Z 이동시간 추정용 rate (motor.yaml과 일치시켜야 함) |
| `z_post_settle_s` | `0.3` | Z 이동 후 응답 발송 전 마진 (초) |

### sections.yaml 형식
```yaml
shelf:
  width: 425.0     # 실측 작업영역 X
  height: 610.0    # 실측 작업영역 Y
sections:
  - name: A1
    x: 100.0       # mm
    y: 50.0        # mm
    z: 0.0         # mm (Z축 이동 인터페이스는 추후 구현)
```

### plotter_section_interfaces

커스텀 메시지/서비스 정의만 들어 있는 패키지 (Section.msg + 5개 srv). plotter_section은 이 패키지에 의존.

---

## 통합 사용 예시: 섹션 등록 → 이동 → 스냅 → 다음 섹션

ESP32에 `motor_servo_bridge` 펌웨어 + 카메라가 선반에 밀착된 초기 상태 가정.

```bash
# ── 터미널 1~4: 노드 띄우기 (각 터미널에서 ROS 환경 source 후)
ros2 launch plotter_motor plotter_motor.launch.py             # 1: XY + Z
ros2 launch plotter_section plotter_section.launch.py         # 2: XY→Z 시퀀서
ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res  # 3: MQTT
ros2 launch plotter_camera camera.launch.py                   # 4: RGB + /plotter/snap

# ── 터미널 6 — 명령
# 0. Z 영점화 (카메라 손으로 선반에 밀착시킨 뒤)
ros2 service call /plotter/z_home std_srvs/srv/Trigger

# 1. 선반 크기 설정 (실측 작업영역)
ros2 service call /section/set_shelf plotter_section_interfaces/srv/SetShelf \
  '{width: 500.0, height: 696.0}'

# 2. 섹션 등록 (A: 카메라 20mm 빼서 찍기 / B: 15mm)
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: A, x: 200.0, y: 0.0,   z: 20.0}'
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: B, x: 200.0, y: 340.0, z: 15.0}'

# 3. A로 이동 (XY → Z+20mm 자동, 응답은 Z 끝난 뒤)
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection \
  '{name: A}'

# 4. 스냅 (RGB jpeg)
ros2 service call /plotter/snap std_srvs/srv/Trigger
# → response.message JSON에 image_name/ext 포함

# 5. ★ 다음 XY 이동 전 Z를 다시 밀착시켜야 충돌 안전
ros2 topic pub --once /plotter/cmd_z std_msgs/msg/Float64 '{data: -20.0}'

# 6. B로 이동 (XY → Z+15mm 자동)
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection \
  '{name: B}'
ros2 service call /plotter/snap std_srvs/srv/Trigger
ros2 topic pub --once /plotter/cmd_z std_msgs/msg/Float64 '{data: -15.0}'
```

> 5번 Z 밀착 복귀는 follow-up에서 자동화 예정 (mqtt_api.md §6 TBD). 현재는 백엔드/오퍼레이터가 명시 호출.

---

## 통합 사용 예시: 백엔드(MQTT) → 모터 동작 검증

실제 백엔드가 EC2에 떠 있지 않은 단계에서 `mosquitto_pub`으로 백엔드를 흉내내어
**브로커 → MQTT 브리지/라우터 → 모터**까지 end-to-end가 동작하는지 검증하는 절차.
2026-05-11 기준 `goto_xy +x 50mm`로 실 모터 회전 확인됨.

### 사전 조건
- ESP32 `motor_servo_bridge` 펌웨어 + USB 연결 (`/dev/ttyUSB0`)
- 외부 브로커 `k14s302.p.ssafy.io:1883` 접근 가능 (EC2의 mosquitto 컨테이너 가동 중)
- 워크스페이스 빌드 + 각 터미널에서 `source install/setup.bash`
- `sudo apt install mosquitto-clients` (검증 명령용)
- (Z 검증 시) 카메라가 선반에 밀착된 상태에서 시작

### 5 터미널 시나리오

```bash
# 터미널 1 — 모터 노드 (motor.yaml의 dry_run:false, z_servo.enabled:true)
ros2 launch plotter_motor plotter_motor.launch.py

# 터미널 2 — 섹션 노드 (goto_sec 시퀀서 — Z 같이 검증할 때만 필요)
ros2 launch plotter_section plotter_section.launch.py

# 터미널 3 — MQTT 브리지 + 라우터 (응답을 API 명세대로 plotter/res로)
ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res

# 터미널 4 — 브로커 트래픽 모니터 (cmd / res 동시 관찰)
mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v

# 터미널 5 — 백엔드 publish 흉내. 아래 명령들을 순서대로:

# (0) Z 영점 — 카메라 손으로 선반에 밀착 시킨 뒤
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"boot-z","P_ID":"plotter-1","action":"z_home","param":{}}'

# (1) XY 상대 이동
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-001","P_ID":"plotter-1","action":"goto_xy","param":{"dir":"+x","dist":50}}'

# (2) Z 미세조정 — 카메라 빼고 / 다시 밀착
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-002","P_ID":"plotter-1","action":"move_z","param":{"dir":"+z","dist":15}}'
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-003","P_ID":"plotter-1","action":"move_z","param":{"dir":"-z","dist":15}}'

# (3) 섹션 등록 + 섹션 이동 (XY → Z 자동)
#     섹션 등록은 ROS 서비스로만 가능 (add_sec MQTT 액션은 Phase 3-B).
#     일단 ros2 service로 등록 후, goto_sec MQTT 호출.
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: "1", x: 200.0, y: 100.0, z: 20.0}'
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-004","P_ID":"plotter-1","action":"goto_sec","param":{"type":"SECTION","num":"1"}}'

# (4) 현재 위치 조회
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-005","P_ID":"plotter-1","action":"get_position","param":{}}'
```

### 정상 동작 시 관찰 로그

```
# 터미널 2 (mqtt + router)
[plotter_mqtt_node]: MQTT recv (plotter/cmd) {...goto_xy...}
[plotter_mqtt_router_node]: recv action=goto_xy T_ID=task-001
[task-001] goto_xy +x 50.00 mm -> target (50.00, 0.00) — waiting arrival
[task-001] reached target after X.XXXs, settling 2.00s
[task-001] goto_xy done bool=true total=X.XXXs

# 터미널 1 (모터)
plotter_motor_node ready (shelf=800.0x600.0 mm, dry_run=false)
(이후 cmd_xy 송신 + ESP32 시리얼 응답)

# 터미널 3 (sub)
plotter/cmd {"T_ID":"task-001",...,"action":"goto_xy",...}
# (이동 + 2초 안정화 후)
plotter/res {"T_ID":"task-001","bool":true,"data":{...}}
```

모터가 실제로 50mm `+x` 방향으로 회전하면 end-to-end 통신 성공.

### 자주 막히는 곳

| 증상 | 원인 | 해결 |
|---|---|---|
| 모터 노드에 `[DRYRUN] cmd_xy ...` 로그만 뜨고 모터가 안 돔 | `dry_run` 기본값이 `true` (motor.yaml) | motor.yaml에서 `dry_run: false`로 또는 launch 인자 `--ros-args -p dry_run:=false` |
| `ros2 node list`에 `/plotter_motor_node`만 보임 | `plotter_mqtt` 패키지가 안 떠 있어 브로커 ↔ ROS 변환이 끊김 | 별도 터미널에서 `ros2 launch plotter_mqtt plotter_mqtt.launch.py` |
| `mosquitto_sub`에 cmd 자체가 안 찍힘 | 브로커 호스트 오타 / 방화벽 | `ping k14s302.p.ssafy.io`, `nc -vz k14s302.p.ssafy.io 1883` |
| 모터 노드가 `EspSerialClient opened` 직후 죽음 | `/dev/ttyUSB0` 권한 없음 또는 다른 프로그램이 시리얼 점유 | `groups`로 `dialout` 확인, 시리얼 모니터/screen 종료 |
| cmd 도착했는데 모터 노드까지 안 옴 | `pub_topic` override 안 한 경우 응답이 `plotter/status`로 가서 백엔드가 못 받음 | launch 인자 `pub_topic:=plotter/res` |
| `move_z`/`cmd_z`에 모터 노드 로그가 `Z_ATTACH failed` / `ERR unknown Z_*` | ESP32에 구 펌웨어 `motor_bridge.ino`만 올라가 있음 | `~/arduino_projects/motor_servo_bridge/`에서 `acompile && aupload` |
| `cmd_z` 보냈는데 응답이 `target X.XX out of [0..80] mm` warn | 추정 z + delta가 안전 한계 밖. 부팅 후 `z_home` 빠뜨려서 추정값이 어긋났을 가능성 | 카메라 손으로 밀착 후 `ros2 service call /plotter/z_home std_srvs/srv/Trigger` |
| `goto_sec` 응답이 `XY arrival timeout` | XY 모터가 cmd_xy를 무시(shelf 범위 밖) / `goto_timeout_s` 너무 짧음 / state pub 멈춤 | 섹션 좌표가 motor.yaml `shelf` 안인지 확인, `ros2 topic echo /plotter/state`로 갱신 여부 확인 |
| `goto_sec` 후 다음 XY 명령에서 카메라가 선반에 박힘 | Z가 +상태로 남아 있는데 자동 복귀 안 됨 | 다음 XY 전에 `cmd_z -section.z` 또는 `move_z -z` 명시 호출 (follow-up에서 자동화 예정) |
| Z 방향이 거꾸로 (밀착되어야 하는데 빠짐) | `z_direction_sign` 미캘리브 | 시리얼 모니터에서 `Z_INVERT` 1회. 그 후 `Z_HOME` |
| Z가 풀파워로 안 움직임 (작은 거리만 됨) | 부팅 직후 `SHELF_SAFE=ON`이 `Z_JOG`만 막음. `Z_MOVE`는 영향 없음 | 보통 무시 OK. 풀파워 필요하면 `motor.yaml`의 `z_servo.shelf_off_on_start: true` |

### 실 백엔드 사용 시

EC2에 백엔드가 떠 있다면 `mosquitto_pub` 대신 REST 호출:

```bash
curl -X POST 'https://k14s302.p.ssafy.io/api/v1/operation/plotter/cmd' \
  -H 'Content-Type: application/json' \
  -d '{"action":"goto_xy","param":{"dir":"+x","dist":50},"plotter_id":"plotter-1"}'
# 응답: {"T_ID":"task-XXXX","status":"published","payload":{...}}
```

백엔드는 이 요청을 받아 `plotter/cmd` 토픽으로 동일한 JSON을 publish함. 임베디드 측은 받는 모양이 같아서 추가 변경 불필요.
응답(`plotter/res`) 매칭은 백엔드 Phase 2(Future registry)에서 추가 예정 — 현재는 publish-only.

> 백엔드 측 구현 위치: `S14P31S302/backend/app/api/v1/operation.py`, `S14P31S302/backend/app/infrastructure/mqtt/client.py`

---

## 다음 단계 후보

### 🔴 진행 중 / 우선순위 높음
- [x] **`plotter_camera` snap_node** 상시 노드화 + `/plotter/snap` 서비스 (RGB jpeg only, depth 제거) ✅
- [x] **`plotter_motor` ESP32 시리얼 백엔드** — CoreXY 변환 포함 ✅
  - [x] ESP32 펌웨어 (`motor_bridge.ino`) 단위 테스트 통과 ✅
  - [x] `EspSerialClient` / `EspSerialMotor` / `CoreXYController` 작성 ✅
  - [ ] CoreXY 부호 실측 검증 → yaml 확정 (사용자 작업)
  - [x] 실 모터 연결 후 `cmd_xy` 통합 테스트 (2026-05-11, MQTT → 라우터 → 모터 한 사이클 검증) ✅
- [x] **`plotter_mqtt_router_node` 구현** — JSON 액션 디스패치 (Phase 3-A + Z 확장) ✅
  - [x] `home`, `stop`, `get_position`, `goto_xy`, `snap` 액션
  - [x] ~~`goto_xy` 도착 추적~~ (2026-05-13 구현 — state 폴링 + `goto_settle_s` 안정화)
  - [x] ~~`goto_sec` (XY→Z 자동 시퀀스)~~ (2026-05-13 구현)
  - [x] ~~`move_z` (카메라 미세조정)~~ (2026-05-13 구현)
  - [x] ~~`z_home` (Z 소프트 영점)~~ (2026-05-13 구현)
  - [ ] `stop.data.type/num` 최근접 섹션 검색 (현재 stub)
  - [ ] `add_sec`, `del_sec`, `sec_list`, `set_shelf` (Phase 3-B, 백엔드 협의 후)
  - [ ] `goto_sec` 후 Z 자동 복귀 가드 (follow-up — 현재는 백엔드가 `move_z -z` 또는 `z_home` 명시 호출)

### ⚠️ 백엔드 협의 필요 (`docs/mqtt_api.md` §6 참고)
- [ ] `goto_xy.dir` 표기 (`"+x"` vs `"x"+부호 dist`)
- [ ] `goto_sec` 식별자 (`"SECTION1"` vs `"1"`)
- [x] snap 응답 형식 ✅ — RGB(jpeg) 단독 (`image_name`/`ext`), depth 제거
- [x] snap 이미지 본문 전송 방식 ✅ — Jetson → Device Control API `POST /internal/snap` (multipart)
- [ ] add_sec/del_sec/sec_list/set_shelf — 추후 개발 예정
- [x] 인증 ✅ — username `s302` / password `1`
- [ ] state 주기 publish 여부

### 🟡 부품 도착 후
- [ ] `mm_per_rev` 실측 후 motor.yaml 반영
- [ ] Real home 시퀀스 (limit switch or SET_ZERO)
- [ ] 듀얼 모터 데이지체인 + ESP32 시리얼 실측 (이미 `~/arduino_projects/dual_once.ino`로 검증됨)

### 🟢 추후
- [ ] UI 드래그 → 픽셀 → mm 변환 로직
- [ ] snapshot 폴더 자동 정리 (현재 `plotter_camera/snapshot/` 무한정 누적)

---

## 외부 문서

- **`CONTRIBUTING.md`** — git 트래킹 정책 (커밋 OK / 금지 영역, colcon 빌드 산출물 정리)
- **`docs/mqtt_api.md`** — 백엔드와의 MQTT 통신 규약 (액션 10개)
- **`~/arduino_projects/README.md`** — ESP32 + SERVO57D CAN 제어 셋업 기록 (트러블슈팅 포함)
