# 플로터 빌드 매뉴얼

> Jetson Orin Nano Super + ESP32 + DM542×2 기반 CoreXY 플로터의 **빌드 전용** 가이드.
> 운영/실행 절차는 [`../README.md`](../README.md), 회로/배선은 [`coreXY 전기배선도.pdf`](coreXY%20전기배선도.pdf), MQTT API는 [`mqtt_api_최신.md`](mqtt_api_최신.md) 참고.

---

## 0. 빌드 대상 한눈에 보기

| 빌드 대상 | 위치 | 도구 | 산출물 |
|---|---|---|---|
| ROS 2 워크스페이스 | `embedded/plotter_ws/` | `colcon build` | `install/` (source 대상) |
| ESP32 펌웨어 | `~/arduino_projects/motor_servo_bridge_dm542_v5/` | `arduino-cli` (`acompile`/`aupload`) | ESP32 flash |
| Device Control API | `embedded/device_control_api/` | (백엔드 담당, 본 문서 범위 밖) | — |

> 임베디드 담당이 직접 빌드하는 건 위 1·2번. Device Control API의 EC2 배포는 백엔드 영역이라 본 매뉴얼에서 제외.

---

## 1. 사전 준비 (Prerequisite)

이미 설치된 환경 기준 점검 리스트 — 새 머신을 셋업하는 게 아니라 **현재 상태 확인** 용도.

### 1-1. OS / ROS
```bash
lsb_release -d            # Ubuntu 22.04 Jammy (Jetson L4T)
echo $ROS_DISTRO          # humble (없으면 source 안 됨)
dpkg -l ros-humble-desktop 2>/dev/null | grep ^ii    # ros-humble-* 설치 확인
```

ROS 2 Humble이 비어 있다면 [공식 가이드](https://docs.ros.org/en/humble/Installation.html) 또는 `apt install ros-humble-desktop ros-dev-tools` 필요. Jetson L4T는 `arm64` 패키지 사용.

### 1-2. 시스템 패키지
```bash
sudo apt install -y \
  python3-colcon-common-extensions python3-rosdep \
  libyaml-cpp-dev libmosquitto-dev nlohmann-json3-dev \
  ros-humble-depthai-ros-driver ros-humble-image-proc \
  python3-opencv python3-numpy mosquitto-clients
```

| 패키지 | 쓰임 |
|---|---|
| `colcon-common-extensions` | 워크스페이스 빌드 도구 |
| `libyaml-cpp-dev` | `plotter_motor` / `plotter_section` (yaml 파싱) |
| `libmosquitto-dev`, `nlohmann-json3-dev` | `plotter_mqtt` (브리지·라우터) |
| `ros-humble-depthai-ros-driver` | `plotter_camera` 실행 의존 (OAK-D) |
| `python3-opencv`, `python3-numpy` | `plotter_camera` (snap 노드) |
| `mosquitto-clients` | 동작 검증용 `mosquitto_pub` / `mosquitto_sub` |

### 1-3. 시리얼 권한 (ESP32 USB)
```bash
groups | grep -q dialout || sudo usermod -aG dialout $USER     # 처음 1회 (재로그인 필요)
ls -l /dev/ttyUSB0                                             # crw-rw---- ... dialout
```

`dialout` 그룹에 없으면 `/dev/ttyUSB0`에 접근 못 함 → 펌웨어 업로드/시리얼 통신 둘 다 실패.

### 1-4. arduino-cli + ESP32 코어
```bash
arduino-cli version                       # 설치 확인 (사용자 환경: ~/bin/arduino-cli)
arduino-cli core list | grep esp32        # esp32:esp32 X.X.X
arduino-cli lib list | grep -i ESP32Servo # Z 서보 PWM 제어용 (3.x)
```

빠진 경우:
```bash
arduino-cli core update-index
arduino-cli core install esp32:esp32
arduino-cli lib install "ESP32Servo"
```

### 1-5. 보드 환경 변수
ESP32 / ESP32-S3 핫스왑 토글 — `~/.bashrc`에 이미 등록되어 있음:
```bash
echo $ESP_BOARD                # esp32 (기본) 또는 esp32s3
# 보드 전환
use-esp32         # 원래 ESP32 DevKitC V4
use-esp32s3       # 임시 ESP32-S3 DevKitC-1
```

⚠️ **보드를 교체했으면 반드시 `use-esp32(s3)` → 펌웨어 재컴파일·재플래시**. FQBN이 굳어 있으면 잘못된 보드용 바이너리가 올라감.

---

## 2. ROS 2 워크스페이스 빌드 (`plotter_ws`)

### 2-1. 전체 빌드
```bash
cd ~/S14P31S302/onpremise/embedded/plotter_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
```

| 옵션 | 의미 |
|---|---|
| `--symlink-install` | Python 스크립트·`launch/*.py`·`config/*.yaml`을 심볼릭 링크로 install. **다음 빌드 안 하고 바로 반영됨.** C++ 코드만 재빌드 필요 |
| (없음) | C++ 변경 시 기본 동작 — 영향 받은 패키지만 자동 재빌드 |

산출물은 `build/`, `install/`, `log/` 3개 디렉토리. 모두 `.gitignore` 처리됨 ([`../CONTRIBUTING.md`](../CONTRIBUTING.md) §2 참고).

### 2-2. 특정 패키지만 빌드
인터페이스(`msg`/`srv`) 추가 시 의존 패키지가 깨질 수 있어서 처음엔 인터페이스부터:
```bash
colcon build --symlink-install --packages-select plotter_section_interfaces
colcon build --symlink-install --packages-select plotter_section
```

빌드 캐시가 꼬여서 진단이 안 될 때만 **clean rebuild**:
```bash
rm -rf build install log
colcon build --symlink-install
```

### 2-3. 빌드 의존도 (그래프)
```
plotter_section_interfaces  ← (msg/srv 생성)
        ▲
        │
plotter_section ── 사용
plotter_mqtt ──── 사용

plotter_motor  ─ (독립)
plotter_camera ─ (독립, ament_cmake 래퍼만)
```

`plotter_section_interfaces`를 먼저 빌드해야 `plotter_section` / `plotter_mqtt`의 헤더 생성이 보장됨. `colcon build`는 자동으로 정렬해주지만, 단일 패키지 빌드 시는 직접 순서 지킬 것.

### 2-4. 환경 source (각 터미널마다 1회)
```bash
source /opt/ros/humble/setup.bash
source ~/S14P31S302/onpremise/embedded/plotter_ws/install/setup.bash
```

`install/setup.bash`는 빌드 후 자동 생성. 두 줄을 `~/.bashrc`에 박아두면 매번 입력 안 해도 됨 (개인 취향).

### 2-5. 빌드 검증
```bash
ros2 pkg list | grep ^plotter_           # 5개 다 보여야 함
#   plotter_camera
#   plotter_motor
#   plotter_mqtt
#   plotter_section
#   plotter_section_interfaces

ros2 interface list | grep plotter_section_interfaces    # 커스텀 srv/msg 확인
ros2 launch plotter_motor plotter_motor.launch.py --show-args  # launch 파싱 OK
```

---

## 3. ESP32 펌웨어 빌드 (`motor_servo_bridge_dm542_v5`)

현재 운용 펌웨어: **`motor_servo_bridge_dm542_v5.ino`** — XY (DM542 STEP/DIR) + Z 서보(MG996R CR, GPIO18) + Z 리미트 스위치(GPIO19) + XY 리미트(GPIO4/13) 통합.

> 이전 펌웨어(`motor_bridge.ino`, `motor_servo_bridge.ino`, `*_dm542.ino`, `*_dm542_v4.ino`)는 **사용 금지**. `Z_*` 명령 미지원 또는 리미트 스위치 핸들링 누락 → 안전가드 작동 안 함.

### 3-1. 컴파일 + 플래시
```bash
# 보드 환경 점검 (esp32 / esp32s3)
echo $ESP_BOARD
# 필요 시 전환 후 새 셸 / source ~/.bashrc

cd ~/arduino_projects/motor_servo_bridge_dm542_v5

acompile        # = arduino-cli compile --fqbn esp32:esp32:${ESP_BOARD} .
aupload         # = arduino-cli upload -p /dev/ttyUSB0 --fqbn esp32:esp32:${ESP_BOARD} .
```

업로드 중 ESP32가 다른 시리얼 사용자(ROS 노드, 시리얼 모니터)에게 잡혀 있으면 실패. 노드 다 끈 상태에서 진행.

### 3-2. 부팅 / 자가진단 시리얼 출력
업로드 직후 시리얼 모니터 (115200 bps):
```bash
# arduino-cli 내장
arduino-cli monitor -p /dev/ttyUSB0 -c baudrate=115200

# 또는 screen
screen /dev/ttyUSB0 115200       # 빠져나오기: Ctrl+A, K, Y
```

정상 부팅 시그니처 (예):
```
READY motor_servo_bridge_dm542_v5 ...
Z LIMIT pin=19 NC+PULLUP
Z HOME starting (3s abort window) ...
OK Z_HOME est_mm=0.00 (limit_hit)
```

> Z 리미트 스위치가 부팅 시 안 눌려 있으면 자동 HOME이 -Z로 회전하며 리미트를 찾음. 카메라가 선반에 안전하게 놓여 있는지 확인하고 부팅 후 3초 abort 윈도우 안에 잡지 못할 상황이면 Ctrl+C(시리얼로 STOP)로 끊을 것.

### 3-3. 펌웨어 명령 사양
- XY: `MOVE_ABS <motor_id> <pulses>`, `HOME <id>`, `STOP <id>`, `READ_POS <id>` (라인 단위 텍스트)
- Z: `Z_MOVE <signed_mm>`, `Z_HOME`, `Z_STOP`, `Z_SET_RATE <mm_per_s>`, `Z_SHELF_OFF`
- XY 리미트: GPIO4 (X-) / GPIO13 (Y-), NC+PULLUP, 트립 시 방향 게이팅 (X-/Y- 방향만 차단)
- Z 리미트: GPIO19, NC+PULLUP, -Z 중 자동 영점, +Z 중 트립 시 fault

상세 시퀀스는 [`control_sequence.md`](control_sequence.md), 회로 핀맵은 [`circuit_diagram.md`](circuit_diagram.md) / [`xy_limit_switches.md`](xy_limit_switches.md) 참고.

---

## 4. 자주 막히는 빌드 에러

| 증상 | 원인 / 대처 |
|---|---|
| `fatal error: yaml-cpp/yaml.h: No such file` | `libyaml-cpp-dev` 미설치 → §1-2 |
| `mosquitto.h: No such file` | `libmosquitto-dev` 미설치 → §1-2 |
| `nlohmann/json.hpp: No such file` | `nlohmann-json3-dev` 미설치 → §1-2 |
| `Package 'plotter_section_interfaces' not found` | 인터페이스 패키지 먼저 빌드 안 됨 → §2-3 순서 |
| `ros2: command not found` | `source /opt/ros/humble/setup.bash` 빠짐 |
| `ros2 launch plotter_motor` → `package not found` | 워크스페이스 install setup source 빠짐 → §2-4 |
| `colcon` 빌드 멈춤 + RAM 부족 | Jetson에서 병렬 빌드가 무거움 → `MAKEFLAGS="-j2" colcon build --executor sequential` |
| `arduino-cli upload` → `Permission denied: /dev/ttyUSB0` | `dialout` 그룹 → §1-3 (재로그인 필요) |
| `arduino-cli upload` → `serial port busy` | ROS 모터 노드 / `screen` / `arduino-cli monitor` 점유 중 → 모두 종료 후 재시도 |
| 펌웨어 정상인데 `ERR unknown Z_HOME` | 옛 펌웨어가 올라가 있음 → `motor_servo_bridge_dm542_v5` 다시 플래시 |

---

## 5. 변경 → 재빌드 매트릭스

자주 헷갈리는 부분 — 어디만 고치면 뭘 다시 해야 하는지.

| 변경 부위 | 필요한 재빌드 | 재시작 필요 |
|---|---|---|
| `plotter_*/*.py` (Python 노드) | (없음, symlink-install) | 노드만 재기동 |
| `launch/*.launch.py` | (없음, symlink-install) | 노드 재기동 |
| `config/*.yaml` | (없음, symlink-install) | 노드 재기동 (yaml 파라미터는 시작 시 로드) |
| `*.hpp` / `*.cpp` (C++) | `colcon build --packages-select <pkg>` | 노드 재기동 |
| `msg/*.msg` / `srv/*.srv` | `plotter_section_interfaces` 빌드 → 사용 패키지 재빌드 | 의존 노드 모두 재기동 |
| `motor_servo_bridge_dm542_v5.ino` | `acompile && aupload` | ROS 모터 노드 재기동 (시리얼 재연결) |
| `~/.bashrc` `ESP_BOARD` 변경 | 새 셸에서 펌웨어 재컴파일·재플래시 | — |

---

## 6. 빌드 후 확인 — 최소 동작 체크

빌드 매뉴얼 범위는 여기까지. 실제 동작 검증은 [`../README.md`](../README.md) **§매번 — 각 터미널 첫 줄**부터 따라가면 됨.

빌드 직후 가장 가벼운 sanity check:
```bash
# 워크스페이스 source 후
ros2 launch plotter_motor plotter_motor.launch.py
# → 'CoreXY ready ...' / 'serial /dev/ttyUSB0 opened' 로그면 OK
# → 'dry_run=true' 로그가 보이면 motor.yaml 확인 (false로)
```

이 단계까지 통과하면 빌드 산출물 자체는 정상. 그 다음은 운영 매뉴얼로 넘어갈 것.

---

## 부록 A. 디렉토리 레퍼런스

```
embedded/
├── README.md                   ← 운영/실행 매뉴얼
├── CONTRIBUTING.md             ← 트래킹 정책
├── docs/
│   ├── build_manual.md         ← (본 문서)
│   ├── circuit_diagram.md
│   ├── control_sequence.md
│   ├── xy_limit_switches.md
│   ├── mqtt_api_최신.md
│   ├── mqtt_z_api.md
│   └── coreXY 전기배선도.pdf
├── device_control_api/         ← 백엔드 영역
└── plotter_ws/
    └── src/
        ├── plotter_camera/
        ├── plotter_motor/
        ├── plotter_mqtt/
        ├── plotter_section/
        └── plotter_section_interfaces/

~/arduino_projects/
└── motor_servo_bridge_dm542_v5/    ← 현재 운용 펌웨어
```

## 부록 B. 관련 메모 (memory 기준)

- 플로터 제어 체인: Jetson → ESP32 → DM542×2 (STEP/DIR). CAN/SERVO57D는 폐기.
- mm/rev = 26.0 (GT2 13T), steps/rev = 3200, encoder/rev = 3200 (DM542 환경에선 STEP 카운트 그대로).
- 작업 영역: 430 × 620 mm. `plotter_section/config/sections.yaml`이 단일 진실.
- 운전 속도 40 RPM은 `corexy_controller.hpp`의 `HARD_SPEED_RPM` 상수가 단일 소스. yaml/launch 값은 무시됨.
- 부팅 시 매번 수동 영점화(XY home / Z home) 필수 — 시간 기반 추정이라 부팅 위치 신뢰 못 함.
