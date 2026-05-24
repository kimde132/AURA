# 가상 시연 시뮬레이터 — Design (2영역 + BE/DCA 실 연결)

> 상태: **Design / Pre-implementation** (2026-05-24).
> 목적: 실 기기(고정 카메라 + 플로터 ROS) 없이 BE·DCA 실 API 흐름을 그대로 통과시키며 시연·검증.

## 1. 배경

- 1차 시연 + 운영 환경 안정성 확인 끝남
- 기기 시연마다 셋업·정렬·시드 적재 시간이 매번 소요 → 반복 검증 비효율
- **mock-only** 는 BE/DCA 흐름 검증 안 되고, **기기 사용** 은 시간 큼
- 중간 절충: **실 API 흐름은 그대로 통과 + 양 끝(사람 측 / 플로터 측) 을 simulator 로 대체**

## 2. 아키텍처

```
┌────────────────────────┐                  ┌────────────────────────┐
│ 사람 측 simulator         │                   │ 플로터 측 simulator      │
│ (vision 대체)            │                   │ (plotter_ws ROS + SSS) │
│                        │                   │                        │
│  사람 접근/이탈 trigger     │                   │  MQTT subscribe:        │
│   ↓                    │                   │   plotter/cmd           │
│  HTTP POST              │ ─→ BE / DCA ←─    │   (goto_xy, snap, ...)  │
│   /event/access (DCA)   │   (실 코드)         │                        │
│   /scan-queue   (DCA)   │                   │  → 좌표 lerp 시뮬          │
│                        │                   │  → MQTT publish:        │
│  + FE 사람 silhouette    │                   │   plotter/res / state   │
│  + AI overlay 시각화      │                   │                        │
│  (Overlap, pose 등)     │                   │  SSS HTTP 응답 처리:      │
│                        │                   │   /analyze/overview      │
│                        │                   │   /analyze/retry         │
│                        │                   │   (mock cycle [4,3,2,4]) │
└────────────────────────┘                  └────────────────────────┘
         ▲                                              │
         │                                              ▼
         │     ┌─────────────────────────────┐
         └──── │ 디지털 트윈 FE (/#/sim)         │ ←─── socket.io / BE state
               │  사람 + plotter + 박스 시각화     │
               │  시뮬레이터 trigger 버튼          │
               │  vision overlay 표시             │
               └─────────────────────────────┘
```

- **가운데 BE/DCA 는 실 코드 그대로** — `chore/post-demo-consolidation` 의 모든 변경 포함
- **사람 측 simulator** = vision 대체. DCA HTTP API 실 호출
- **플로터 측 simulator** = plotter_ws ROS + SSS 대체. MQTT subscribe/publish + SSS HTTP 응답
- **FE 디지털 트윈** 은 양 simulator 상태 시각화 + trigger UI

## 3. 사람 측 simulator (vision 대체)

### 3-1. 흉내내는 vision 동작 (사진 6장 분석)

```
[Stage 0] idle — 사람 없음
   ↓ trigger 또는 자동 timer
[Stage 1] PLOTTER_ENTER — 사람 frame 진입
   · HTTP: POST /event/access  {event_type:"PLOTTER_ENTER", camera_id, plotter_id, current_person_count:1, timestamp}
   ↓
[Stage 2] APPROACH_CONFIRMED — 사람이 S-N 영역에 손 (Overlap > 0.5)
   · 대기 (Dwell time 측정 시뮬, ~2초)
   ↓
[Stage 3] 박스 꺼냄 (행동 종료)
   · HTTP: POST /scan-queue  {sections:[1], plotter_id, scan_id:null, trigger_source:"access"}
   ↓
[Stage 4] PLOTTER_EXIT — 사람 frame 나감
   · HTTP: POST /event/access  {event_type:"PLOTTER_EXIT", current_person_count:0, ...}
   ↓
[Stage 0] idle 복귀
```

### 3-2. API contract (vision/api/device_control.py 정합)

**`POST /event/access`** (DCA endpoint):
```json
{
  "event_type": "PLOTTER_ENTER" | "PLOTTER_EXIT",
  "camera_id": "camera-001",
  "plotter_id": "plotter-001",
  "current_person_count": 1,
  "timestamp": "2026-05-24T12:34:56Z"
}
```

**`POST /scan-queue`** (DCA endpoint):
```json
{
  "sections": [1],
  "plotter_id": "plotter-001",
  "scan_id": null,
  "trigger_source": "access"
}
```

### 3-3. 구현 위치 후보

| 위치 | 장단점 |
|---|---|
| `vision/sim/person_simulator.py` | vision 폴더 내 — 진짜 vision 동작 대체 임을 명시 |
| `tools/scripts/person_simulator.py` | 일회성 시연 도구로 분리 |
| FE 직접 호출 (browser fetch) | CORS 설정 필요. 추가 시뮬레이터 없이 FE만으로 trigger |

**추천**: `vision/sim/person_simulator.py` (Python) + FE trigger button (FE는 person_simulator 의 HTTP endpoint 호출 또는 FE 가 직접 DCA 호출)

### 3-4. 시각화 (FE 디지털 트윈)

현재 SimPage 의 access indicator (빨간 sphere) 를 사람 모델로 확장:
- 사람 silhouette mesh (capsule 또는 humanoid) — frame 좌측에서 우측으로 이동
- pose keypoint 시각화 (어깨/팔꿈치/손목 sphere + line)
- AI overlay (HUD):
  - `plotter-001` 녹색 frame bbox
  - `S-1`, `S-2` cyan bbox
  - person 파란 bbox
  - `Overlap Ratio` / `Bottom State` / `Dwell` 텍스트

사용자가 올린 사진 6장이 정합 기준 — `edge/docs/Plotter/사진/` 또는 `vision/sim/refs/` 에 보관.

## 4. 플로터 측 simulator (plotter_ws ROS + SSS 대체)

### 4-1. 흉내내는 동작

DCA scan_queue 흐름 (`edge/device_control_api/app/api/v1/scan_queue.py`):
1. DCA 가 plotter MQTT 명령 발행 (`goto_xy`, `snap`, `move_z`, `goto_sec`, `z_home`)
2. plotter 가 응답 (`plotter/res`)
3. DCA 가 SSS HTTP 호출 (`/analyze/overview`, `/analyze/retry`)
4. SSS 응답에 따라 DCA 가 next_action 분기

### 4-2. MQTT subscribe (plotter/cmd)

`docs/api/mqtt/protocol.md` 정합. 핵심 메시지:

```json
// goto_xy
{"T_ID": "abc123", "action": "goto_xy", "param": {"x_mm": 200, "y_mm": 340}}

// snap
{"T_ID": "def456", "action": "snap", "scan_id": 12345}

// move_z
{"T_ID": "ghi789", "action": "move_z", "param": {"direction": "+z", "dist": 30}}

// z_home / goto_sec / stop / home / ...
```

### 4-3. MQTT publish (plotter/res)

```json
// goto_xy 응답 (도달 후 settle 2.0s 경과)
{"T_ID": "abc123", "result": "ok", "current": {"x_mm": 200, "y_mm": 340, "z_mm": 0}}

// snap 응답
{"T_ID": "def456", "result": "ok", "image_url": "s3://..." | base64 inline}

// move_z 응답
{"T_ID": "ghi789", "result": "ok", "current": {..., "z_mm": 30}}
```

### 4-4. 가상 좌표 lerp

- DCA 가 `goto_xy {x:200, y:340}` 발행 → simulator 가 현재 (cur_x, cur_y) 에서 (200, 340) 으로 lerp
- 진행 중 `plotter/state` 주기 publish (선택, FE 실시간 시각화 용)
- 도달 + settle 2초 후 `plotter/res ok` 응답

### 4-5. SSS HTTP 응답

DCA 의 SSS 호출은 두 경로:
- **이미 mock 모드**: `SSS_DEMO_STUB=true` 면 DCA 가 SSS HTTP 호출 자체를 안 함 → `_demo_mock_response` 응답
- **simulator 모드**: SSS_DEMO_STUB=false + 가상 SSS endpoint 가 `SSS_BASE_URL` 으로 응답

추천: **simulator 가 가상 SSS HTTP server 도 같이 띄움** (FastAPI). DCA 의 `SSS_BASE_URL` 을 그 simulator 의 endpoint 로 설정.

장점:
- DCA 실 코드의 SSS forward 흐름 그대로 통과 (mock 우회 X)
- simulator 가 v2 시나리오 [4, 3, 2, 4] cycle 또는 더 정교한 응답 제공

### 4-6. 구현 위치

```
edge/plotter_ws_sim/   (또는 vision/sim/plotter_simulator/)
├── plotter_mqtt_sim.py        # MQTT subscribe/publish
├── sss_http_sim.py            # FastAPI app (analyze/overview, analyze/retry)
├── coord_animator.py          # 가상 좌표 lerp
├── docker-compose.sim.yml     # mosquitto 연결, 가상 SSS port
└── README.md
```

또는 단일 스크립트 (`tools/scripts/plotter_simulator.py`) 로 시작 가능.

## 5. FE 디지털 트윈 — 시뮬레이터 연결

### 5-1. 좌표 streaming (옵션)

- 플로터 simulator 가 가상 좌표 publish (MQTT 또는 WebSocket)
- BE 가 좌표를 socket.io 채널로 forward (신규 채널 `plotter:state`)
- FE 가 그 채널 subscribe → 헤드 mesh lerp 갱신

또는 단순화: FE가 사람 simulator를 trigger 후 헤드 애니메이션은 FE 자체 lerp (현재 SimPage 구조). 정확도 vs 단순성 trade-off.

### 5-2. 사람 + AI overlay 시각화

새 component (`PersonSimulator.js` 또는 PlotterScene 안):
- 사람 silhouette (capsule) — `setPersonPosition(x_world, y_world)` API
- pose keypoints (sphere + line)
- HUD overlay (canvas 2D 또는 HTML 위에 absolute): bbox + text

### 5-3. trigger 흐름

FE "▶ Play v2" 버튼:
1. 사람 simulator HTTP endpoint 호출 (e.g. `POST /sim/person/run`)
2. 시뮬레이터가 vision 동작 4단계 자동 진행:
   - `POST DCA /event/access {PLOTTER_ENTER}`
   - 잠시 후 `POST DCA /scan-queue`
   - 잠시 후 `POST DCA /event/access {PLOTTER_EXIT}`
3. DCA → 플로터 simulator MQTT → 가상 응답 → DCA → SSS simulator HTTP → 가상 응답 → DCA → BE forward
4. BE 가 batches 갱신 → socket.io → FE 박스 mesh 변화
5. (선택) FE 가 사람 simulator state 와 플로터 좌표를 별도 채널로 받아 헤드/사람 시각화

## 6. 구현 시퀀스

| Phase | 산출물 | 의존 |
|---|---|---|
| **A** | 본 design doc (현재) | — |
| **B** | 사람 simulator (`vision/sim/person_simulator.py`) — HTTP trigger → DCA 실 호출 | A |
| **C** | 플로터 MQTT simulator — DCA cmd subscribe → 가상 응답 publish | A |
| **D** | SSS HTTP simulator (FastAPI) — `/analyze/*` mock 응답 | A |
| **E** | FE 디지털 트윈에 사람 silhouette + AI overlay HUD | B |
| **F** | FE ↔ simulator trigger 연결 (▶ Play v2 가 sim 흐름 진짜로 발동) | B+E |
| **G** | 좌표 streaming (선택) — plotter sim → BE socket → FE 헤드 lerp | C+F |
| **H** | docs/runbooks/virtual_demo.md — 사용 가이드 | B~G |

## 7. 영향 / 비영향

**영향 없음**:
- BE/DCA 실 코드 (그대로 통과)
- 운영 EC2 배포 (simulator 는 로컬 검증 전용)
- 기존 mock 토글 (`SSS_DEMO_STUB`, `BE_DEMO_STUB`) — 그대로 사용 가능

**새로 추가**:
- simulator 디렉토리 (Phase B/C/D 신규)
- FE Sim 페이지 trigger 흐름 변경 (Phase F)
- (선택) BE socket.io 새 채널 (Phase G)

## 8. 참고 자료

- 사용자가 올린 6장 사진 (vision overlay 시각 reference)
- [`vision/api/device_control.py`](../../vision/api/device_control.py) — DCA HTTP 호출 위치
- [`vision/pipeline/pipeline.py`](../../vision/pipeline/pipeline.py) — vision state machine
- [`edge/device_control_api/app/api/v1/scan_queue.py`](../../edge/device_control_api/app/api/v1/scan_queue.py) — DCA scan loop
- [`edge/device_control_api/app/models/analysis.py`](../../edge/device_control_api/app/models/analysis.py) — SSS Analysis schema
- [`edge/docs/mqtt_api_최신.md`](../../edge/docs/mqtt_api_최신.md) — Plotter MQTT 컨트랙트
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS 컨트랙트
- [`docs/plan/plotter_digital_twin.md`](plotter_digital_twin.md) — 기존 디지털 트윈 design (시각화 위주)
- [`docs/demo/demo_scenario_v2.md`](../demo/demo_scenario_v2.md) — v2 시연 흐름
- [`frontend/src/components/sim/`](../../frontend/src/components/sim/) — 현재 sim 구현 (Phase E·F 에서 확장)
