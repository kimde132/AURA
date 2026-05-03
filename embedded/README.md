# S302 Embedded Workspace

ROS 2 Humble 기반 XY 플로터 시스템.

## 디렉토리 구조

```
embedded/
├── README.md
└── plotter_ws/                   # ROS 2 colcon 워크스페이스
    └── src/
        ├── plotter_camera/              # OAK-D-PRO 카메라 + RGB/Depth 스냅
        ├── plotter_mqtt/                # MQTT ↔ ROS 브리지
        ├── plotter_motor/               # XY 모터 제어 (servo57d, CAN)
        ├── plotter_section/             # 섹션 CRUD + 좌표 이동
        └── plotter_section_interfaces/  # 섹션 패키지용 커스텀 srv/msg
```

## 전체 데이터 흐름

```
┌──────────────┐  /oak/rgb/image_raw/compressed  ┌─────────────────┐
│ depthai_ros  │ ─────────────────────────────►  │ plotter_camera  │  스냅샷
│   _driver    │  /oak/stereo/image_raw          │  (snap.py)      │  → snapshot/
└──────────────┘                                 └─────────────────┘

┌──────────────┐  mosquitto k14s302.p.ssafy.io   ┌─────────────────┐
│  외부 MQTT   │  ◄────────────────────────────► │  plotter_mqtt   │
│   브로커     │      MQTT 토픽 (cmd/status)     │     (브리지)    │
└──────────────┘                                 └─────────────────┘
                                                          │
                                          /mqtt_in ▼      ▲ /mqtt_out
                                          (다른 노드들이 사용)

┌─────────────────┐ /section/goto  ┌─────────────────┐ /plotter/cmd_xy ┌────────────────┐
│ UI/사용자 호출  │ ─────────────► │ plotter_section │ ──────────────► │ plotter_motor  │
│  (서비스 콜)    │                │  (CRUD + 변환)  │                 │  (CAN servo)   │
└─────────────────┘                └─────────────────┘                 └────────────────┘
                                          │                                    │
                                          ▼                                    ▼
                                    sections.yaml                       CAN bus → servo57d
                                    (자동 저장)                          (현재 dry-run)
```

## 빌드 & 환경 설정

```bash
cd /home/s302/S14P31S302/embedded/plotter_ws

# 전체 빌드
source /opt/ros/humble/setup.bash
colcon build --symlink-install

# 워크스페이스 source (새 터미널마다 1회)
source /opt/ros/humble/setup.bash
source install/setup.bash
```

`--symlink-install`을 쓰면 Python 스크립트나 yaml/launch 파일은 재빌드 없이 바로 반영돼. C++ 코드만 바꾸면 다시 `colcon build` 필요.

---

## 1. plotter_camera

OAK-D-PRO 카메라에서 RGB + Depth를 받아 한 프레임씩 저장하는 패키지.

### 기능
- `depthai_ros_driver`를 RGBD 파이프라인으로 launch (1280×720, depth align ON, 후처리 필터 활성화)
- `snap.py`: 한 번 실행 시 RGB 1장 + Depth 1장 + Depth 컬러 미리보기 1장을 페어로 저장
- 자동 번호 매기기: `image_001.jpg`, `image_002.jpg`, ...

### 구현 상태
- 카메라 launch ✅
- RGB JPEG 스냅 ✅
- Depth 16-bit PNG 저장 (mm 단위 raw) ✅
- Depth 컬러맵 미리보기(JET) 저장 ✅
- "트리거 토픽이 오면 찍는" 상시 노드 → ❌ (현재는 일회성 스크립트)

### 사용법
```bash
# 1. 카메라 launch
ros2 launch plotter_camera camera.launch.py

# 2. 한 장 스냅 (다른 터미널)
ros2 run plotter_camera snap.py
# 옵션: --topic /oak/rgb/image_raw/compressed --depth-topic /oak/stereo/image_raw --dir <폴더>
```

저장 위치: `plotter_ws/src/plotter_camera/snapshot/`
- `image_NNN.jpg` — RGB
- `image_NNN_depth.png` — 16-bit raw depth (분석용, 시각적으로 검정에 가까움)
- `image_NNN_depth_vis.png` — 8-bit 컬러맵 미리보기

### 파라미터 (config/camera.yaml)
- `camera.i_pipeline_type: RGBD` — depth 활성화
- `rgb.i_width/height: 1280×720`
- `stereo.i_align_depth: true` — RGB 좌표계로 depth 정렬
- `stereo.i_enable_*_filter` — 노이즈 제거 후처리

---

## 2. plotter_mqtt

외부 MQTT 브로커와 ROS를 양방향 연결하는 브리지 노드.

### 기능
- `k14s302.p.ssafy.io:1883` 브로커에 자동 연결 + 재구독
- **MQTT → ROS**: 구독 토픽(`plotter/cmd`)에 들어온 메시지를 ROS 토픽 `mqtt_in` (std_msgs/String)으로 publish
- **ROS → MQTT**: ROS 토픽 `mqtt_out` (std_msgs/String)에 들어온 메시지를 MQTT 토픽(`plotter/status`)으로 publish

### 구현 상태
- 브로커 연결 + 자동 콜백 ✅
- 양방향 브리지 ✅
- 단일 토픽 페어만 (다중 토픽 매핑은 미구현)

### 사용법
```bash
ros2 run plotter_mqtt plotter_mqtt_node

# 토픽/브로커 변경 시 파라미터로 override
ros2 run plotter_mqtt plotter_mqtt_node --ros-args \
  -p sub_topic:=my/cmd -p pub_topic:=my/status
```

### 파라미터
| 이름 | 기본값 | 설명 |
|---|---|---|
| `broker_host` | `k14s302.p.ssafy.io` | MQTT 브로커 주소 |
| `broker_port` | `1883` | 포트 |
| `keepalive` | `60` | keepalive 초 |
| `client_id` | `plotter_mqtt_node` | MQTT 클라이언트 ID |
| `sub_topic` | `plotter/cmd` | 구독할 MQTT 토픽 |
| `pub_topic` | `plotter/status` | publish할 MQTT 토픽 |

---

## 3. plotter_motor

mm 좌표를 받아 servo57d 두 축(XY)을 CAN으로 제어하는 패키지.

### 기능
- `(x, y) mm` → 모터 각도 → step 수 → MKS CAN 패킷 변환
- CAN 추상화: `DryRunCan` (로그만 찍음) / `SocketCan` (실제 전송)
- 선반 경계 체크 (out-of-bounds cmd 거부)

### 구현 상태
- mm ↔ steps 변환 ✅
- MKS SERVO57D CAN 패킷 빌더 (절대/상대/정지/인코더 읽기) ✅ (opcode는 데이터시트 검증 필요)
- DryRunCan (로그) ✅
- SocketCan (Linux SocketCAN) ✅ (하드웨어 미도착으로 실측 미검증)
- Soft home (현재 위치를 0으로 리셋) ✅
- Real home (limit switch / SET_ZERO 시퀀스) ❌

### 사용법
```bash
ros2 launch plotter_motor plotter_motor.launch.py

# 좌표 이동
ros2 topic pub --once /plotter/cmd_xy geometry_msgs/msg/Point '{x: 100.0, y: 50.0}'

# 원점 리셋 / 즉시 정지
ros2 service call /plotter/home std_srvs/srv/Trigger
ros2 service call /plotter/stop std_srvs/srv/Trigger
```

### ROS 인터페이스
| 종류 | 이름 | 타입 | 동작 |
|---|---|---|---|
| Sub | `/plotter/cmd_xy` | `geometry_msgs/Point` | 절대 좌표(mm) 이동 |
| Pub | `/plotter/state` | `geometry_msgs/PointStamped` | 현재 위치 (200ms 주기) |
| Srv | `/plotter/home` | `std_srvs/Trigger` | 원점 리셋 |
| Srv | `/plotter/stop` | `std_srvs/Trigger` | 즉시 정지 |

### 파라미터 (config/motor.yaml)
| 이름 | 기본값 | 설명 |
|---|---|---|
| `dry_run` | `true` | true면 CAN 전송 없이 로그만. 부품 도착 시 false로 |
| `can_interface` | `can0` | SocketCAN 인터페이스 |
| `shelf.width/height` | 800 / 600 | 선반 mm 경계 |
| `axis_x.can_id` / `axis_y.can_id` | 1 / 2 | servo57d CAN ID |
| `axis_x.mm_per_rev` | 40.0 | GT2 + 20T 풀리 (1회전 = 40mm) |
| `axis_x.steps_per_rev` | 3200 | 200 step × 16 microstep |
| `axis_x.default_speed` / `default_accel` | 500 / 2 | 모터 명령용 기본값 |
| `axis_x.invert_direction` | false | 방향 반전 |

### 부품 도착 시 할 일
1. `ip link show can0`로 CAN 인터페이스 확인
2. `motor.yaml`의 `dry_run: false`
3. `mm_per_rev` 실측: 1회전 시 캐리지 이동 거리(mm) 측정 후 yaml에 반영
4. MKS SERVO57D 데이터시트로 `mks_protocol.hpp` 명령 코드/체크섬 검증
5. Real home 시퀀스 구현 (limit switch or SET_ZERO)

---

## 4. plotter_section / plotter_section_interfaces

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
# 터미널 1 — 카메라
ros2 launch plotter_camera camera.launch.py

# 터미널 2 — 모터 (dry-run)
ros2 launch plotter_motor plotter_motor.launch.py

# 터미널 3 — 섹션
ros2 launch plotter_section plotter_section.launch.py

# 터미널 4 — MQTT 브리지 (선택)
ros2 run plotter_mqtt plotter_mqtt_node

# 터미널 5 — 명령
# 1. 선반 크기 설정
ros2 service call /section/set_shelf plotter_section_interfaces/srv/SetShelf \
  '{width: 800.0, height: 600.0}'

# 2. 섹션 등록
ros2 service call /section/add plotter_section_interfaces/srv/AddSection \
  '{name: A1, x: 100.0, y: 50.0, width: 80.0, height: 80.0}'

# 3. A1 중심으로 이동 → 모터 터미널에 CAN 프레임 로그가 찍힘
ros2 service call /section/goto plotter_section_interfaces/srv/GotoSection \
  '{name: A1}'

# 4. 도착 후 사진
ros2 run plotter_camera snap.py
```

---

## 다음 단계 후보

- [ ] `plotter_camera`에 트리거 토픽 구독 추가 (상시 노드, MQTT/section 신호로 자동 스냅)
- [ ] UI 드래그 → 픽셀 → mm 변환 로직 (별도 패키지 또는 plotter_section 확장)
- [ ] servo57d 부품 도착 후 SocketCAN 실측 + `mks_protocol` 검증
- [ ] 모터 real home (limit switch 또는 SET_ZERO 시퀀스)
- [ ] MQTT 명령 → section/motor 자동 라우팅 (예: `goto:A1` 메시지 → goto 서비스 호출)
