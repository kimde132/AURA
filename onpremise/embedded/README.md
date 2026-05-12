# S302 Embedded Workspace

ROS 2 Humble 기반 XY 플로터 시스템.

## 디렉토리 구조

```
embedded/
├── README.md
├── docs/
│   └── mqtt_api.md                # 백엔드 ↔ 임베디드 MQTT 통신 규약
└── plotter_ws/                    # ROS 2 colcon 워크스페이스
    └── src/
        ├── plotter_camera/              # OAK-D-PRO 카메라 (RGB 토픽 publish)
        ├── plotter_ai_depth/            # AI(Depth Anything V2) depth 생성 + 스냅
        ├── plotter_mqtt/                # MQTT ↔ ROS 브리지
        ├── plotter_motor/               # XY 모터 제어 (servo57d, ESP32+CAN)
        ├── plotter_section/             # 섹션 CRUD + 좌표 이동
        └── plotter_section_interfaces/  # 섹션 패키지용 커스텀 srv/msg
```

## 전체 데이터 흐름

```
┌──────────────┐  /oak/rgb/image_raw/compressed  ┌──────────────────┐
│ depthai_ros  │ ─────────────────────────────►  │ plotter_camera   │ (RGB 토픽만 사용)
│   _driver    │                                 │  (camera.launch) │
└──────────────┘                                 └────────┬─────────┘
                                                          │ /oak/rgb/...
                                                 ┌────────▼──────────┐
                                                 │ plotter_ai_depth  │ ⭐
                                                 │ (snap_depth_node) │ Depth Anything V2
                                                 │ 트리거: /plotter/ │ → snapshot/<ts>.jpeg
                                                 │       snap        │ → snapshot/<ts>_depth.png
                                                 └───────────────────┘

┌──────────────┐  mosquitto k14s302.p.ssafy.io   ┌─────────────────┐
│  외부 MQTT   │  ◄────────────────────────────► │  plotter_mqtt   │
│   브로커     │   plotter/cmd ↔ plotter/res     │     (브리지)    │
└──────────────┘                                 └─────────────────┘
                                                          │
                                          /mqtt_in ▼      ▲ /mqtt_out
                                          (다른 노드들이 사용)

┌─────────────────┐ /section/goto  ┌─────────────────┐ /plotter/cmd_xy ┌────────────────┐
│ UI/사용자 호출  │ ─────────────► │ plotter_section │ ──────────────► │ plotter_motor  │
│  (서비스 콜)    │                │  (CRUD + 변환)  │                 │  (ESP32+CAN)   │
└─────────────────┘                └─────────────────┘                 └────────────────┘
                                          │                                    │
                                          ▼                                    ▼
                                    sections.yaml                       /dev/ttyUSB0 → ESP32
                                    (자동 저장)                          → CAN bus → servo57d x2
                                                                         (현재 dry-run)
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

### 0. 초기 1회
```bash
# ESP32 시리얼 권한 (한 번만 — dialout 그룹)
groups | grep -q dialout || sudo usermod -aG dialout $USER  # 적용 위해 재로그인
ls -l /dev/ttyUSB0   # 'crw-rw---- ... dialout ...' 이면 OK

# 빌드 (C++ 코드 변경 시. Python/yaml/launch만 고쳤으면 생략 가능)
cd ~/S14P31S302/onpremise/embedded/plotter_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
```

### 1. 매번 — 각 터미널 첫 줄
```bash
source /opt/ros/humble/setup.bash
source ~/S14P31S302/onpremise/embedded/plotter_ws/install/setup.bash
```

### 2. 노드 띄우는 순서 (모터 동작 검증 최소 구성)
| 터미널 | 명령 | 역할 |
|---|---|---|
| 1 | `ros2 launch plotter_motor plotter_motor.launch.py dry_run:=false speed:=100` | 모터 노드 (★ `dry_run:=false` 빠뜨리면 시리얼 송신 안 됨) |
| 2 | `ros2 launch plotter_mqtt plotter_mqtt.launch.py` | MQTT 브리지 + 라우터 (없으면 브로커 → ROS 변환 끊김) |
| 3 | `mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v` | 브로커 트래픽 모니터 |
| 4 | (publish 또는 백엔드 호출 — 아래) | cmd 발신 |

> 카메라·AI depth·섹션까지 다 필요하면 §통합 사용 예시: 섹션 등록 → 이동 → 스냅 의 5~6 터미널 시나리오 사용.

### 3. 상태 확인
```bash
ros2 node list
# 기대: /plotter_motor_node, /plotter_mqtt_node, /plotter_mqtt_router_node 셋 다
```

### 4. 동작 확인 — 터미널 4
백엔드 EC2가 안 떠 있으면 `mosquitto_pub`으로 흉내:
```bash
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-001","P_ID":"plotter-1","action":"goto_xy","param":{"dir":"+x","dist":50}}'
```
백엔드 EC2가 떠 있으면:
```bash
curl -X POST 'https://k14s302.p.ssafy.io/api/v1/operation/plotter/cmd' \
  -H 'Content-Type: application/json' \
  -d '{"action":"goto_xy","param":{"dir":"+x","dist":50},"plotter_id":"plotter-1"}'
```

체크포인트:
- 터미널 2: `recv action=goto_xy` → 라우터 도달
- 터미널 1: 시리얼 송신 로그 (DRYRUN 아닌 실송신) → ESP32까지 도달
- 모터 회전 → end-to-end OK
- 터미널 3: `plotter/res {...,"bool":true,...}` → 응답 round-trip

### 5. 종료
1. 터미널 1·2의 ROS 노드: `Ctrl+C` (순서 무관)
2. 터미널 3 `mosquitto_sub`: `Ctrl+C`
3. ESP32 USB 분리 시 노드부터 먼저 끄고 분리 (시리얼 점유 정리)

---

## 1. plotter_camera

OAK-D-PRO 카메라에서 **RGB 스트림**을 publish하는 패키지.

> **중요 변경**: depth는 OAK-D 하드웨어 stereo가 아닌 **plotter_ai_depth (Depth Anything V2)** 가 담당.
> plotter_camera는 RGB만 제공하면 됨.

### 기능
- `depthai_ros_driver`를 launch (1280×720)
- `/oak/rgb/image_raw/compressed` 토픽으로 RGB 프레임 publish
- (레거시) `snap.py`: OAK-D 하드웨어 RGB+Depth 페어 저장 — 현재는 사용 안 함

### 구현 상태
- 카메라 launch ✅
- RGB compressed publish ✅
- (레거시) snap.py 일회성 RGB+Depth 저장 ✅
- **AI depth로 대체됨** → 자세한 건 §2 plotter_ai_depth

### 사용법
```bash
# RGB 스트림만 띄우기 (AI depth 노드의 입력)
ros2 launch plotter_camera camera.launch.py

# RGB 토픽 확인
ros2 topic echo /oak/rgb/image_raw/compressed --no-arr | head -20
```

> 레거시 snap.py 사용법은 코드 주석 참고. 신규 개발은 §2 사용.

### 파라미터 (config/camera.yaml)
- `rgb.i_width/height: 1280×720`
- (depth 관련 설정은 무시 가능 — RGB만 사용)

---

## 2. plotter_ai_depth ⭐ NEW

OAK-D RGB 토픽을 받아 **Depth Anything V2 (Metric Indoor Small)** AI 모델로 depth를 추정하는 패키지.

### 기능
- `/oak/rgb/image_raw/compressed` 구독 (최신 RGB 프레임 캐싱)
- 모델 백그라운드 사전 로드 (첫 추론 빠르게)
- `/plotter/snap` 서비스 트리거 시:
  1. 캐시된 RGB 프레임 사용
  2. Depth Anything V2 추론
  3. 3개 파일 저장 (timestamp 기반)
  4. 응답 JSON 반환

### 저장 파일 (timestamp = `YYYYMMDDhhmmss`)
| 파일 | 설명 |
|---|---|
| `<ts>.jpeg` | RGB 95% JPEG |
| `<ts>_depth.png` | 16-bit metric depth (mm 단위) |
| `<ts>_depth_vis.png` | JET 컬러맵 미리보기 (디버깅용) |

저장 위치: `plotter_ws/src/plotter_ai_depth/snapshot/`

### 구현 상태
- snap_depth.py (일회성 스크립트, 디버그용) ✅
- snap_depth_node.py (상시 노드, MQTT 트리거용) ✅
- 모델 사전 로드 ✅
- ROS 서비스 인터페이스 ✅
- **자동 정리 정책 ❌ (현재 무한정 누적)** → 추후 결정 필요

### 사용법
```bash
# 1. 카메라 띄우기
ros2 launch plotter_camera camera.launch.py

# 2. AI depth 상시 노드 띄우기 (다른 터미널)
ros2 launch plotter_ai_depth plotter_ai_depth.launch.py
# 또는: ros2 run plotter_ai_depth snap_depth_node.py

# 3. 스냅 트리거 (다른 터미널 / MQTT 라우터에서 호출)
ros2 service call /plotter/snap std_srvs/srv/Trigger
```

응답 예시:
```yaml
success: true
message: '{"image_name":"20260510143022","ext":"jpeg",
         "depth_name":"20260510143022_depth","depth_ext":"png"}'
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
| `snapshot_dir` | `.../plotter_ai_depth/snapshot` | 저장 폴더 |
| `model_id` | `depth-anything/Depth-Anything-V2-Metric-Indoor-Small-hf` | HuggingFace 모델 |
| `use_gpu` | `true` | CUDA 사용 (실패 시 CPU 폴백) |
| `jpeg_quality` | `95` | RGB JPEG 품질 |

### ⚠️ 백엔드 협의 미완료 항목 (`docs/mqtt_api.md` §6 참고)
다음 결정에 따라 응답 형식이 바뀔 수 있음:
- **응답에 depth 포함 여부** → 일단 RGB+depth 둘 다 응답에 포함
- **이미지 본문 전송 방식** (path/url/base64/외부 저장소) → 일단 파일 이름만
- **depth_vis 응답 포함 여부** → 일단 미포함 (필요시 추가)
- **저장 정책 (auto-cleanup 주기)** → 일단 무한정 (변경 가능)
- **파일명 규칙** → timestamp `YYYYMMDDhhmmss` 확정 ✅

> 위 항목은 백엔드 협의 후 코드 수정 가능하도록 ROS 파라미터/응답 JSON 구조로 분리해둠.

---

## 3. plotter_mqtt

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

### 라우터 동작 (Phase 3-A 구현 완료)
| MQTT action | ROS 처리 |
|---|---|
| `home` | `/plotter/home` (Trigger) 호출 |
| `stop` | `/plotter/stop` (Trigger) + 가까운 섹션 stub |
| `get_position` | 캐시된 `/plotter/state` → `data.p_x/p_y` |
| `goto_xy` | 현재 위치 + dir·dist → `/plotter/cmd_xy` publish (즉시 응답) |
| `snap` | `/plotter/snap` (Trigger) → 응답 JSON 파싱하여 `image_name`/`depth_name` 포함 |

### 파라미터 (브리지)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `broker_host` | `k14s302.p.ssafy.io` | MQTT 브로커 |
| `broker_port` | `1883` | 포트 |
| `sub_topic` | `plotter/cmd` | 구독 (BE→Device) |
| `pub_topic` | `plotter/status` | publish (Device→BE) — ⚠️ API는 `plotter/res` 권장 |

### ⚠️ 백엔드 협의 미완료 (`docs/mqtt_api.md` §6 참고)
- **pub_topic** API 권장: `plotter/res`. 현재 기본값은 `plotter/status`. launch에서 `pub_topic:=plotter/res`로 override 필수.
- **goto_xy.dir** 표기 (`+x/-x/+y/-y` 가정 중). 백엔드와 다르면 라우터 코드 수정 1곳.
- **goto_xy 응답 타이밍** — 현재 즉시 응답. 도착 추적은 향후 추가.
- **stop.data.type/num** — 가까운 섹션 검색 미구현. 현재 stub `("SECTION", "1")`.
- **goto_sec / add_sec / del_sec / sec_list / set_shelf** — Phase 3-B (백엔드 협의 후).
- **단일 토픽 페어 한계** → `plotter/state` (retain), `plotter/event` 처리 안 됨.
- **QoS** → 현재 모두 0. API 명세는 cmd/res/event=1, state=0.
- **인증/LWT** → 현재 미사용.

---

## 4. plotter_motor

`(x, y) mm` 좌표를 받아 **CoreXY 메커니즘**으로 모터 두 대(A/B)를 ESP32 시리얼 브리지를 통해 제어하는 패키지.

### ⚠️ 중요: CoreXY 메커니즘
**단순 XY가 아님.** 두 모터가 **함께 움직여야** 한 축 운동이 됨.

```
변환 (mm → 모터 명령):
  a_mm = sign_x_a × x + sign_y_a × y
  b_mm = sign_x_b × x + sign_y_b × y

기본값 (표준 CoreXY):  a = x + y,  b = x − y
```

- belt 라우팅 방향에 따라 부호가 바뀔 수 있음 → `motor.yaml`의 `corexy.sign_*` 파라미터로 조정
- 실측 검증 필요 (자세한 건 yaml 주석 참고)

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
# (DRY-RUN 기본)
ros2 launch plotter_motor plotter_motor.launch.py

# 실제 ESP32 연결 후
ros2 launch plotter_motor plotter_motor.launch.py \
  --ros-args -p dry_run:=false

# 좌표 이동 (mm)
ros2 topic pub --once /plotter/cmd_xy geometry_msgs/msg/Point \
  '{x: 100.0, y: 50.0}'

# 원점 / 정지
ros2 service call /plotter/home std_srvs/srv/Trigger
ros2 service call /plotter/stop std_srvs/srv/Trigger

# 현재 위치 모니터
ros2 topic echo /plotter/state
```

### ROS 인터페이스 (변경 없음)
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Sub | `/plotter/cmd_xy` | `geometry_msgs/Point` | 절대 좌표(mm) 이동 |
| Pub | `/plotter/state` | `geometry_msgs/PointStamped` | 현재 위치 (기본 500ms 주기) |
| Srv | `/plotter/home` | `std_srvs/Trigger` | 원점 리셋 (양 모터 0점 설정) |
| Srv | `/plotter/stop` | `std_srvs/Trigger` | 즉시 정지 |

### 파라미터 (config/motor.yaml)
| 그룹 | 이름 | 기본값 | 설명 |
|---|---|---|---|
| 백엔드 | `dry_run` | `true` | true면 시리얼 미사용, 콜백만 로그 |
| 시리얼 | `esp_serial.device` | `/dev/ttyUSB0` | ESP32 USB 디바이스 |
| 시리얼 | `esp_serial.baudrate` | `115200` | 보드레이트 |
| CoreXY | `corexy.motor_a_id` / `motor_b_id` | 1 / 2 | 펌웨어 motor 번호 |
| CoreXY | `corexy.sign_x_a` / `sign_y_a` | 1 / 1 | A의 X,Y 기여 부호 (±1) |
| CoreXY | `corexy.sign_x_b` / `sign_y_b` | 1 / -1 | B의 X,Y 기여 부호 (±1) |
| 기계 | `mechanical.mm_per_rev` | 40.0 | 1회전당 캐리지 이동 mm |
| 기계 | `mechanical.steps_per_rev` | 3200 | 1회전당 펄스 |
| 기계 | `mechanical.encoder_per_rev` | 16384 | 1회전당 인코더 (MKS 고정) |
| 운전 | `motion.default_speed` | 320 | RPM |
| 운전 | `motion.default_accel` | 2 | 가속도 |
| 작업 | `shelf.width/height` | 800 / 600 | 선반 mm 경계 |
| 운영 | `state_pub_period_sec` | 0.5 | 상태 publish 주기 |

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

> 부호가 틀리면 belt가 X자로 꼬이거나 툴이 의도와 다른 방향으로 이동. 모터/벨트 손상 위험 있으므로 **저속(default_speed=100)으로 검증** 권장.

### TODO
- [ ] CoreXY 부호 실측 검증 + yaml 확정
- [ ] `mm_per_rev` 실측 후 yaml 반영
- [ ] Real home 시퀀스 (limit switch or SET_ZERO 92H 활용)
- [ ] `cmd_xy` 큐잉 / 비동기 처리 (현재는 동기 송신)

---

## 5. plotter_section / plotter_section_interfaces

선반 위 섹션(이름 + 영역)을 동적으로 관리하고, 섹션 중심으로 모터 이동을 트리거하는 패키지.

### 기능
- 섹션 CRUD (추가/삭제/조회)
- 중심 좌표 자동 계산 (`x + w/2`, `y + h/2`) — 저장 안 하고 매번 계산
- 선반 경계 체크 (out-of-bounds add 거부)
- yaml 영구 저장 + autosave (변경 즉시 디스크 기록)
- 이름으로 goto 시 `/plotter/cmd_xy` publish → plotter_motor에 전달

### 구현 상태
- CRUD 서비스 (add/remove/list) ✅
- goto 서비스 (`/plotter/cmd_xy` publish) ✅
- yaml 자동 로드/저장 ✅
- 선반 크기 변경 (`set_shelf`) ✅
- 픽셀 → mm 변환 (UI 드래그 연동) ❌ (UI 도착 후 추가)

### 사용법
```bash
# 두 패키지를 별도 터미널로 띄움
ros2 launch plotter_motor plotter_motor.launch.py     # 터미널 1
ros2 launch plotter_section plotter_section.launch.py # 터미널 2

# 섹션 추가 (좌하단 x, y + 가로/세로)
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: A1, x: 100.0, y: 50.0, width: 80.0, height: 80.0}'

# 목록 조회
ros2 service call /section/list plotter_section_interfaces/srv/ListSections

# 섹션 중심으로 이동 (모터에 자동 전달)
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection \
  '{name: A1}'

# 선반 크기 설정
ros2 service call /section/set_shelf plotter_section_interfaces/srv/SetShelf \
  '{width: 1000.0, height: 700.0}'

# 삭제 / 수동 저장 / 다시 읽기
ros2 service call /section/remove plotter_section_interfaces/srv/RemoveSection '{name: A1}'
ros2 service call /section/save std_srvs/srv/Trigger
ros2 service call /section/reload std_srvs/srv/Trigger
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Srv | `/section/add` | `AddSection` | 섹션 추가 (이름, x, y, w, h) |
| Srv | `/section/remove` | `RemoveSection` | 이름으로 삭제 |
| Srv | `/section/list` | `ListSections` | 전체 목록 (center 포함) |
| Srv | `/section/goto` | `GotoSection` | 중심 계산 → cmd_xy publish |
| Srv | `/section/set_shelf` | `SetShelf` | 선반 크기 변경 |
| Srv | `/section/save` | `std_srvs/Trigger` | 강제 저장 |
| Srv | `/section/reload` | `std_srvs/Trigger` | yaml에서 다시 읽기 |
| Pub | `/plotter/cmd_xy` | `geometry_msgs/Point` | goto 시 모터에 명령 |

### 파라미터
| 이름 | 기본값 | 설명 |
|---|---|---|
| `config_path` | `.../plotter_section/config/sections.yaml` | yaml 영구 저장 경로 |
| `autosave` | `true` | true면 변경 즉시 yaml에 기록 |

### sections.yaml 형식
```yaml
shelf:
  width: 800.0
  height: 600.0
sections:
  - name: A1
    x: 100.0       # 좌하단 x (mm)
    y: 50.0        # 좌하단 y (mm)
    width: 80.0
    height: 80.0
    # center는 메모리에서 매번 계산, yaml에는 저장 안 함
```

### plotter_section_interfaces

커스텀 메시지/서비스 정의만 들어 있는 패키지 (Section.msg + 5개 srv). plotter_section은 이 패키지에 의존.

---

## 통합 사용 예시: 섹션 등록 → 이동 → 스냅

부품 도착 전 dry-run 기준 시나리오:

```bash
# 터미널 1 — 카메라 (RGB만 사용)
ros2 launch plotter_camera camera.launch.py

# 터미널 2 — AI depth 노드 (모델 로드되면 /plotter/snap 서비스 활성화)
ros2 launch plotter_ai_depth plotter_ai_depth.launch.py

# 터미널 3 — 모터 (dry-run, 부품 연결 후 ESP32 시리얼로 변경)
ros2 launch plotter_motor plotter_motor.launch.py

# 터미널 4 — 섹션
ros2 launch plotter_section plotter_section.launch.py

# 터미널 5 — MQTT 브리지 + 라우터 (선택)
ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res

# 터미널 6 — 명령
# 1. 선반 크기 설정
ros2 service call /section/set_shelf plotter_section_interfaces/srv/SetShelf \
  '{width: 800.0, height: 600.0}'

# 2. 섹션 등록
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: A1, x: 100.0, y: 50.0, width: 80.0, height: 80.0}'

# 3. A1 중심으로 이동 → 모터 터미널에 명령 로그
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection \
  '{name: A1}'

# 4. 도착 후 AI depth 스냅
ros2 service call /plotter/snap std_srvs/srv/Trigger
# → 응답에 image_name/depth_name 포함된 JSON 받음
```

---

## 통합 사용 예시: 백엔드(MQTT) → 모터 동작 검증

실제 백엔드가 EC2에 떠 있지 않은 단계에서 `mosquitto_pub`으로 백엔드를 흉내내어
**브로커 → MQTT 브리지/라우터 → 모터**까지 end-to-end가 동작하는지 검증하는 절차.
2026-05-11 기준 `goto_xy +x 50mm`로 실 모터 회전 확인됨.

### 사전 조건
- ESP32 motor_bridge 보드 USB 연결 (`/dev/ttyUSB0`)
- 외부 브로커 `k14s302.p.ssafy.io:1883` 접근 가능 (EC2의 mosquitto 컨테이너 가동 중)
- 워크스페이스 빌드 + 각 터미널에서 `source install/setup.bash`
- `sudo apt install mosquitto-clients` (검증 명령용)

### 4 터미널 시나리오

```bash
# 터미널 1 — 모터 노드 (★ 반드시 dry_run=false, 처음엔 저속 100rpm)
ros2 launch plotter_motor plotter_motor.launch.py dry_run:=false speed:=100

# 터미널 2 — MQTT 브리지 + 라우터 (cmd 토픽 구독 시작)
ros2 launch plotter_mqtt plotter_mqtt.launch.py
# 응답 토픽을 API 명세대로 plotter/res로 보내려면:
#   ros2 launch plotter_mqtt plotter_mqtt.launch.py pub_topic:=plotter/res

# 터미널 3 — 브로커 트래픽 모니터 (cmd / res 동시 관찰)
mosquitto_sub -h k14s302.p.ssafy.io -p 1883 -t 'plotter/#' -v

# 터미널 4 — 백엔드 publish 흉내 (실 백엔드와 동일 JSON 포맷)
mosquitto_pub -h k14s302.p.ssafy.io -p 1883 -t plotter/cmd -m \
  '{"T_ID":"task-001","P_ID":"plotter-1","action":"goto_xy","param":{"dir":"+x","dist":50}}'
```

### 정상 동작 시 관찰 로그

```
# 터미널 2 (mqtt + router)
[plotter_mqtt_node]: MQTT recv (plotter/cmd) {...goto_xy...}
[plotter_mqtt_router_node]: recv action=goto_xy T_ID=task-001
[task-001] goto_xy +x 50.00 mm -> target (50.00, 0.00)

# 터미널 1 (모터)
plotter_motor_node ready (shelf=800.0x600.0 mm, dry_run=false)
(이후 cmd_xy 송신 + ESP32 시리얼 응답)

# 터미널 3 (sub)
plotter/cmd {"T_ID":"task-001",...,"action":"goto_xy",...}
plotter/res {"T_ID":"task-001","bool":true,"data":{...}}
```

모터가 실제로 50mm `+x` 방향으로 회전하면 end-to-end 통신 성공.

### 자주 막히는 곳

| 증상 | 원인 | 해결 |
|---|---|---|
| 모터 노드에 `[DRYRUN] cmd_xy ...` 로그만 뜨고 모터가 안 돔 | `dry_run` 기본값이 `true` (motor.yaml) | launch 인자에 `dry_run:=false` |
| `ros2 node list`에 `/plotter_motor_node`만 보임 | `plotter_mqtt` 패키지가 안 떠 있어 브로커 ↔ ROS 변환이 끊김 | 별도 터미널에서 `ros2 launch plotter_mqtt plotter_mqtt.launch.py` |
| `mosquitto_sub`에 cmd 자체가 안 찍힘 | 브로커 호스트 오타 / 방화벽 | `ping k14s302.p.ssafy.io`, `nc -vz k14s302.p.ssafy.io 1883` |
| 모터 노드가 `EspSerialClient opened` 직후 죽음 | `/dev/ttyUSB0` 권한 없음 또는 다른 프로그램이 시리얼 점유 | `groups`로 `dialout` 확인, 시리얼 모니터/screen 종료 |
| cmd 도착했는데 모터 노드까지 안 옴 | `pub_topic` override 안 한 경우 응답이 `plotter/status`로 가서 백엔드가 못 받음 | launch 인자 `pub_topic:=plotter/res` |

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
- [x] **`plotter_ai_depth`** 상시 노드화 + `/plotter/snap` 서비스 ✅
- [x] **`plotter_motor` ESP32 시리얼 백엔드** — CoreXY 변환 포함 ✅
  - [x] ESP32 펌웨어 (`motor_bridge.ino`) 단위 테스트 통과 ✅
  - [x] `EspSerialClient` / `EspSerialMotor` / `CoreXYController` 작성 ✅
  - [ ] CoreXY 부호 실측 검증 → yaml 확정 (사용자 작업)
  - [x] 실 모터 연결 후 `cmd_xy` 통합 테스트 (2026-05-11, MQTT → 라우터 → 모터 한 사이클 검증) ✅
- [x] **`plotter_mqtt_router_node` 구현** — JSON 액션 디스패치 (Phase 3-A) ✅
  - [x] `home`, `stop`, `get_position`, `goto_xy`, `snap` 액션
  - [ ] `goto_xy` 도착 추적 (현재 즉시 응답)
  - [ ] `stop.data.type/num` 최근접 섹션 검색 (현재 stub)
  - [ ] `goto_sec`, `add_sec`, `del_sec`, `sec_list`, `set_shelf` (Phase 3-B, 백엔드 협의 후)

### ⚠️ 백엔드 협의 필요 (`docs/mqtt_api.md` §6 참고)
- [ ] `goto_xy.dir` 표기 (`"+x"` vs `"x"+부호 dist`)
- [ ] `goto_sec` 식별자 (`"SECTION1"` vs `"1"`)
- [ ] snap 응답에 depth 정보 포함 형식 (현재 `image_name`/`depth_name` 둘 다 응답)
- [ ] snap 이미지 본문 전송 방식 (path/url/base64/외부저장소)
- [ ] add_sec/del_sec/sec_list/set_shelf 파라미터·응답 확정
- [ ] 인증 (username/password)
- [ ] state 주기 publish 여부, LWT 사용 여부

### 🟡 부품 도착 후
- [ ] `mm_per_rev` 실측 후 motor.yaml 반영
- [ ] Real home 시퀀스 (limit switch or SET_ZERO)
- [ ] 듀얼 모터 데이지체인 + ESP32 시리얼 실측 (이미 `~/arduino_projects/dual_once.ino`로 검증됨)

### 🟢 추후
- [ ] UI 드래그 → 픽셀 → mm 변환 로직
- [ ] snapshot 폴더 자동 정리 (현재 무한정 누적)
- [ ] depth_vis 응답 포함 여부 결정

---

## 외부 문서

- **`CONTRIBUTING.md`** — git 트래킹 정책 (커밋 OK / 금지 영역, colcon 빌드 산출물 정리)
- **`docs/mqtt_api.md`** — 백엔드와의 MQTT 통신 규약 (액션 10개)
- **`~/arduino_projects/README.md`** — ESP32 + SERVO57D CAN 제어 셋업 기록 (트러블슈팅 포함)
