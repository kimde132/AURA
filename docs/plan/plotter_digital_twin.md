# Plotter Digital Twin — Design

> 상태: **Design / Spec only** (2026-05-22).
> 구현 (Three.js scaffold + FE 라우트)은 별도 PR.

## 1. 목적

플로터 하드웨어 없이 시연·검증 가능하게 하는 3D/2D digital twin.
- **시연 임팩트**: 평가관 앞에서 "실제 박스 없이도" 헤드가 움직이는 시각화
- **개발 가치**: row/col grid memory (⑩ PR) 검증, mock cycle 시연 시 헤드 위치 동기화

## 2. 스코프 (MVP)

| 필수 | 선택 |
|---|---|
| 프레임 외형 (425 × 610 × ?) | 선반 ⊥-keyhole 슬롯 시각화 |
| CoreXY 헤드 + 카메라 위치 (X, Y) 실시간 | Y 캐리지 양쪽 + X 갠트리 빔 |
| Z 카메라 in/out (0 ~ 55 mm) | 카메라 frustum (시야각 표시) |
| 2 sections (상단/하단) 위치 표시 | 박스 4개 (qty 변화 반영) |
| 외부 입력: WebSocket으로 (x, y, z) 좌표 수신 | 클릭으로 헤드 수동 이동 (디버그) |

## 3. 기술 스택

| 항목 | 선택 | 근거 |
|---|---|---|
| 3D 엔진 | **Three.js** (vanilla) | FE가 Vanilla JS + Vite 기반. r3f(react-three-fiber)는 React 의존성 추가. plain Three.js가 자연스러움. |
| 패키지 매니저 | npm | FE 기존 `package.json` 그대로 |
| 좌표 streaming | **Socket.io** (재사용) | FE가 이미 BE socket.io 사용. 새 채널만 추가. 또는 MQTT-WS(9001)도 가능 |
| 데이터 source | `vision/sim/spec.json` | 디지털 트윈용 검증된 spec |

## 4. 디렉토리

```
frontend/src/sim/
├── index.html              # /#/sim 라우트 진입
├── SimScene.js             # Three.js scene 초기화
├── PlotterFrame.js         # 프레임 + 선반 mesh
├── PlotterHead.js          # 헤드 + 카메라 mesh
├── Sections.js             # 2 sections 표시
├── Boxes.js                # 박스 4개 (qty 변화 반영)
├── SocketBridge.js         # BE socket.io 또는 mqtt-ws subscribe
└── style.css

vision/sim/
├── spec.json               # ★ 본 PR 추가 (검증된 치수)
├── spec.schema.json        # JSON Schema (선택, validator)
└── extract_dims.py         # STEP CAD에서 치수 추출 (추후)
```

## 5. 좌표 변환

**플로터 좌표계** (mm, bottom-left origin) → **Three.js scene 좌표** (m, center-origin)

```js
// plotter (mm) → three.js (m, center-origin)
function plotterToScene(x_mm, y_mm, z_mm) {
  const W = 0.430, H = 0.620;  // m
  return {
    x: (x_mm / 1000) - W / 2,   // center to origin
    y: (y_mm / 1000) - H / 2,
    z: -(z_mm / 1000),          // Z+ = 뒤로 = scene z 음수
  };
}
```

3D scene은 카메라가 "관객 시점 + 약간 위에서" frame을 바라보게 둠 (`OrbitControls`로 자유 회전).

## 6. 데이터 흐름

```
[Real Mode]
ROS plotter_motor /plotter/state (PointStamped x, y, z mm)
  → plotter_mqtt → MQTT broker
    → BE socket.io bridge (신규 채널 추가 필요)
      → FE SocketBridge.js → 3D scene head 위치 갱신

[Mock Mode]
DCA /scan-queue 진행 중에 FE가 polling으로 BE /api/v1/admin/scan/state 조회
  또는 mock socket.io 발생기로 임의 패턴 송출 (시연용)
```

## 7. 시연 활용 시나리오

### 시연 1 — 헤드 이동 시각화

평가관이 박스 없이도 "지금 헤드가 section 1으로 이동 중입니다" 멘트와 함께 3D head가 (200, 0, 0)으로 이동하는 모습 표시.

### 시연 2 — row/col grid memory 검증 (⑩ PR과 페어)

⑩ 구현 후 시연 시:
- 헤드 위치 a → SSS 응답에 confirmed[0,0], confirmed[0,1] 표시
- 헤드 위치 b로 이동 → 좌측 confirmed가 frame 밖으로
- accumulator가 누적하므로 final response에 4개 모두 포함 → 3D scene에 4개 박스 모두 highlight

### 시연 3 — 시나리오 v2 동기화

`docs/demo/demo_scenario_v2.md`의 4-step 스토리와 동기:
- Step 1 박스 꺼냄 → 3D scene 박스 1개 사라짐 + 헤드 이동
- Step 3 expired 폐기 → 3D scene 박스 1개 추가로 사라짐 (별색)
- Step 4 replenish → 3D scene 박스 2개 재등장

## 8. 영향 범위

| 파일 | 변경 | 본 PR | 추후 PR |
|---|---|---|---|
| `vision/sim/spec.json` | 신규 | ✅ | — |
| `docs/plan/plotter_digital_twin.md` | 신규 (본 문서) | ✅ | — |
| `frontend/package.json` | three 의존성 추가 | — | ✅ |
| `frontend/src/sim/*` | Three.js scene scaffold | — | ✅ |
| `frontend/src/main.js` (라우터) | /#/sim 라우트 추가 | — | ✅ |
| `backend/app/core/socketio.py` | plotter 좌표 채널 추가 | — | ✅ |
| `edge/plotter_ws/.../plotter_mqtt` | MQTT topic publish (필요 시) | — | ✅ |

본 PR은 spec + design doc만 추가. FE/BE 코드 변경 없음.

## 9. spec.json TODO 처리 시퀀스

1. **Phase A** (본 PR): spec.json의 검증된 값 + TODO 식별
2. **Phase B**: STEP 파일 자동 추출 스크립트 (`vision/sim/extract_dims.py` + cascadio/trimesh) → frame depth 채우기
3. **Phase C**: 박스 외형 줄자 측정 → demo_box 채우기
4. **Phase D**: 4K 기준 px/mm 재측정 → camera_legacy_resolution 제거
5. **Phase E**: Three.js scaffold 구현 → /#/sim 라우트
6. **Phase F**: socket.io 좌표 채널 연결
7. **Phase G**: 시연 시나리오 v2 동기화 + Playwright E2E test_06

## 10. 관련 문서

- [`vision/sim/spec.json`](../../vision/sim/spec.json) — spec
- [`onpremise/embedded/docs/Plotter/ssafy_calibration_measurements.md`](../../edge/docs/Plotter/ssafy_calibration_measurements.md) — calibration §1~§3 검증값 출처
- [`docs/plan/sss_partial_result_memory.md`](sss_partial_result_memory.md) — row/col grid memory 디자인 (페어 작업)
- [`docs/demo/demo_scenario_v2.md`](../demo/demo_scenario_v2.md) — 시연 v2 스토리
- [Three.js docs](https://threejs.org/docs/) — 라이브러리
