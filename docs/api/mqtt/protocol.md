# DCA ↔ Jetson MQTT 통신

> DCA가 Jetson(플로터 제어 컴퓨터)에 이동·촬영·정지 명령을 발행(publish)하고 응답을 수신(subscribe)하는 MQTT 규약.
> 본 문서는 HTTP가 아니라 MQTT 기반이라 SSS·DCA HTTP 템플릿과 일부 항목이 다르다 (엔드포인트 → 토픽, Request/Response → publish/subscribe payload).

## 1. 메타

### Broker

| 항목 | 개발 | 운영 |
|---|---|---|
| 브로커 호스트 | `k14s302.p.ssafy.io:1883` | `localhost:1883` |
| 인증 | `username=s302`, `password=1` | 동일 |

브로커 이전 시:
- `plotter_ws` launch 파일에서 `broker_host` 파라미터 변경
- DCA `.env`에서 `MQTT_BROKER_HOST` 변경

### 통신 방향

| 주체 | 역할 |
|---|---|
| DCA | Publisher(`plotter/cmd`) + Subscriber(`plotter/res`, `plotter/state`) |
| Jetson | Subscriber(`plotter/cmd`) + Publisher(`plotter/res`, `plotter/state`) |

### 토픽 구조

| 토픽 | 방향 | QoS | Retain | 용도 |
|---|---|---|---|---|
| `plotter/cmd` | DCA → Jetson | 1 | false | 명령 전달 |
| `plotter/res` | Jetson → DCA | 1 | false | 명령 응답 |
| `plotter/state` | Jetson → DCA | 0 | true | 주기 상태 (200ms) |

### 좌표계

XY와 Z는 **서로 다른 좌표계**이고 독립적으로 관리된다.

- **XY (CoreXY)**: 좌하단 `(0,0)`, `+X`=우, `+Y`=위, 단위 `mm` (소수점 한 자리). 절대 위치 추적 (모터 인코더).
- **Z (카메라 서보)**: `z=0` 선반 밀착, `+z`=카메라가 선반에서 멀어지는 방향. 시간 적분 추정. 안전 한계 `[0, 55mm]`. 상세는 ADR-022, 운용 정책은 §3-8/§3-9.

### 용어

| 용어 | 설명 |
|---|---|
| DCA | Device Control API. 온프레미스 백엔드 서버 `:8001` |
| Jetson | 플로터에 탑재된 제어 컴퓨터 — ROS 노드 실행 주체 |
| SSS | Section Scan Server. 기업 분석 서버 (HTTP). [`../sss/external_api.md`](../sss/external_api.md) |
| T_ID | 명령 단위 고유 식별자 (uuid4). 발행-응답 매칭용 |
| P_ID | 플로터 디바이스 식별자 |
| z_est_mm | Jetson이 시간 적분으로 추정하는 Z 위치값 |
| SSoT | Single Source of Truth — 특정 데이터의 유일한 신뢰 출처 |

---

## 2. 공통 메시지 포맷

### 2-1. 명령 (DCA → `plotter/cmd`)

```json
{
  "T_ID":   "<uuid4 — 명령 단위 고유값>",
  "P_ID":   "<plotter_id>",
  "action": "<액션 이름>",
  "param":  { ... }
}
```

| 필드 | 타입 | 비고 |
|---|---|---|
| `T_ID` | string | uuid4. 응답 매칭용 |
| `P_ID` | string | 플로터 디바이스 식별자 |
| `action` | string | 액션 이름 (§3) |
| `param` | object | 액션별 파라미터 |

### 2-2. 응답 (Jetson → `plotter/res`)

액션별로 응답 필드가 다르며, **공통적으로 `T_ID`를 echo**한다.

### 2-3. 성공/실패 공통 원칙

모든 액션의 결과는 `bool` 필드로 구분.

```json
// 성공
{ "T_ID": "...", "bool": true, ... }
// 실패
{ "T_ID": "...", "bool": false, "error": "<사유>" }
```

> 실패 응답은 가능한 한 즉시 도착한다. DCA는 timeout 만료를 기다리지 않고 즉시 에러 처리 진입 가능.

### 2-4. 명령 우선순위 및 큐 정책

```
우선순위 (높은 순)
  1. stop     — 최우선. 언제든 즉시 실행. 진행 중인 모든 명령 중단.
  2. homing   — stop 직후 한 세트로 실행.
  3. 일반     — goto_xy, goto_sec, snap, move_z 등

이동 명령 ↔ snap 사이 선점 금지
  goto_xy / goto_sec 완료 후 snap 사이에 stop 외 명령 큐 선점 불가

snap 중 중단 불가
  snap 실행 중 stop 외 어떤 명령도 처리하지 않음
  snap 완료 후 다음 명령 처리
```

> `home`의 의도: "사람에게 방해되지 않는 위치로 이동". 경로(how)는 DCA가 결정.

---

## 3. 액션별 상세

### 액션 목록

| # | action | 설명 | 상태 |
|---|---|---|---|
| 1 | `goto_xy` | XY 상대 이동 | ✅ |
| 2 | `goto_sec` | 섹션 이동 (XY만 — Z는 DCA 별도 관리) | ✅ |
| 3 | `stop` | 즉시 정지 (최우선) | ✅ |
| 4 | `homing` | (0,0) XY 절대 이동 | ✅ |
| 5 | `set_home` | 현재 위치를 (0,0)으로 소프트 리셋 | ✅ |
| 6 | `snap` | 촬영 + JPEG HTTP 전송 | ✅ |
| 7 | `get_position` | 현재 XY 좌표 조회 | ✅ |
| 8 | `move_z` | Z 상대 이동 | ✅ |
| 9 | `z_home` | Z축 원점 복귀 (리미트 스위치) | ✅ |
| — | `add_sec` / `del_sec` / `sec_list` / `set_shelf` | 추후 — 미확정 | ⬜ |

### 3-1. `goto_xy` — XY 상대 이동

**Command**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440000",
  "P_ID": "plotter-01",
  "action": "goto_xy",
  "param": { "dir": "+x", "dist": 100.5 }
}
```

| 필드 | 타입 | 비고 |
|---|---|---|
| `param.dir` | string | `+x` / `-x` / `+y` / `-y` |
| `param.dist` | number | 양수, mm, 소수점 한 자리 |

**Response**
```json
{ "T_ID": "...", "dir": "+x", "dist": 100.5, "bool": true }
```

> 도착 대기: state 폴링 + `goto_settle_s` 안정화 후 응답.

Jetson 구현:
- `(현재 위치) + (dir × dist)` → 절대 좌표 변환
- `/plotter/cmd_xy` 토픽으로 publish

### 3-2. `goto_sec` — 섹션 이동 (XY만)

**Command**
```json
{
  "T_ID": "...",
  "P_ID": "plotter-01",
  "action": "goto_sec",
  "param": { "type": "SECTION", "num": "1" }
}
```

| 필드 | 타입 | 비고 |
|---|---|---|
| `param.type` | string | `"SECTION"` 고정 |
| `param.num` | string | 섹션 번호 (`sections.section_no` 값) |

**Response**
```json
{ "T_ID": "...", "type": "SECTION", "num": "1", "bool": true, "x": 100.5, "y": 50.0, "z": 20.0 }
```

> `x/y/z`는 도착한 섹션 좌표(mm) — 디버그용 echo.
>
> ⚠️ `goto_sec`는 **XY 이동만** 수행한다. Z 처리는 Jetson 펌웨어가 하지 않으므로 DCA가 직접 관리:
> - `goto_sec` 호출 전: `z_home`으로 Z=0 확보 (이동 중 선반 충돌 방지)
> - `goto_sec` 완료 후: `move_z +z 30mm`로 overview 촬영 높이 복원

Jetson 구현:
- `/section/goto` 서비스 호출 → 섹션 노드가:
  1. `/plotter/cmd_xy` publish (x, y)
  2. `/plotter/state` 폴링으로 XY 도달 + 안정화 확인
  3. 응답 반환 (Z 이동 없음)

### 3-3. `stop` — 즉시 정지 (최우선)

**Command**
```json
{ "T_ID": "...", "P_ID": "plotter-01", "action": "stop", "param": {} }
```

**Response**
```json
{ "T_ID": "...", "bool": true, "nearest_type": "SECTION", "nearest_num": "1" }
```

| 필드 | 타입 | 비고 |
|---|---|---|
| `nearest_type` | string | 정지 시점 기준 최근접 섹션 타입 (stub) |
| `nearest_num` | string | 정지 시점 기준 최근접 섹션 번호 (stub) |

> stop 수신 시 DCA가 `stop → z_home → homing(XY)` 순서로 후속 호출. **z_home이 homing보다 반드시 먼저**.

Jetson 구현:
- `/plotter/stop` 서비스 호출 → XY/Z 모터 즉시 정지
- 현재 좌표 기준 최근접 섹션 검색 → 응답

### 3-4. `homing` — (0,0) XY 절대 이동

**Command**
```json
{ "T_ID": "...", "P_ID": "plotter-01", "action": "homing", "param": {} }
```

**Response**
```json
{ "T_ID": "...", "bool": true }
```

> 현재 위치에서 (0,0)으로 절대 이동. 이동 완료 후 응답.

Jetson 구현:
- `/plotter/cmd_xy` publish `(0, 0)` → state 폴링으로 도달 확인 후 응답

### 3-5. `set_home` — 현재 위치를 (0,0)으로 소프트 리셋

**Command**
```json
{ "T_ID": "...", "P_ID": "plotter-01", "action": "set_home", "param": {} }
```

**Response**
```json
{ "T_ID": "...", "bool": true }
```

> 현재 물리 위치를 원점으로 강제 리셋. **실제 이동 없음**. 부팅 직후 또는 캘리브레이션 시 사용.

Jetson 구현:
- 현재 위치 레지스터를 `(0, 0)`으로 강제 리셋 (모터 이동 없음)

### 3-6. `snap` — 촬영 및 JPEG 전송

> depth 미사용. RGB JPEG만 전송.

**Command**
```json
{ "T_ID": "...", "P_ID": "plotter-01", "action": "snap", "param": {} }
```

**Response**
```json
{ "T_ID": "...", "bool": true, "image_name": "20260513063000", "ext": "jpeg" }
```

| 필드 | 타입 | 비고 |
|---|---|---|
| `image_name` | string | 파일명 (확장자 제외). 형식 `YYYYMMDDhhmmss` |
| `ext` | string | `jpeg` 고정 |

**JPEG HTTP 전송 (MQTT 응답과 별도)**

```http
POST /internal/snap
Content-Type: multipart/form-data

image_name: 20260513063000
file:       <JPEG 바이너리>
```

HTTP + MQTT 둘 다 도착해야 완료 처리. `image_name`으로 매칭. 상세는 [`../dca/http_api.md`](../dca/http_api.md) §4-1.

Jetson 구현:
- `/plotter/snap` 서비스 호출 → `std_srvs/Trigger`
- 캡처 직후 JPEG를 `POST /internal/snap`으로 업로드
- 전송 대상은 `DEVICE_CONTROL_URL` 환경변수

### 3-7. `get_position` — 현재 XY 좌표 조회

**Command**
```json
{ "T_ID": "...", "P_ID": "plotter-01", "action": "get_position", "param": {} }
```

**Response**
```json
{ "T_ID": "...", "p_x": 140.5, "p_y": 90.0, "bool": true }
```

> Z 좌표 미포함 (Z SSoT는 Jetson 펌웨어).
> `goto_xy` 이후 자동 호출되지 않음. retry 시 XY 기록 또는 디버깅 용도로만 호출.

Jetson 구현:
- 라우터가 캐시한 마지막 `/plotter/state` 값을 응답 (200ms 주기 수신)

### 3-8. `move_z` — Z 상대 이동

**Command**
```json
{
  "T_ID": "...",
  "P_ID": "plotter-01",
  "action": "move_z",
  "param": { "dir": "+z", "dist": 15.0 }
}
```

| 필드 | 타입 | 비고 |
|---|---|---|
| `param.dir` | string | `"+z"` 빼기 / `"-z"` 밀착. case-sensitive |
| `param.dist` | number | 양수 mm |

**Success Response**
```json
{ "T_ID": "...", "dir": "+z", "dist": 15.0, "bool": true }
```

> `bool=true` = "PWM 송출 완료". 물리적 도달 보증 아님 (인코더 없는 open-loop). Z축 운용 원리 상세는 ADR-022.

**Error 케이스**

| `error` | 원인 | DCA 처리 |
|---|---|---|
| `"dist must be positive"` | `dist <= 0` | 코드 버그 |
| `"z servo not ready"` | 부팅 직후 z_home 미완료 | 2초 백오프 후 재시도 |
| `"target out of range"` | `[0, 55mm]` 범위 초과 | 상위 로직에 에러 전파 |
| `"z busy"` | 이전 Z 모션 진행 중 | 직전 응답 대기 후 재시도 |
| `"limit triggered (unexpected)"` | `+z` 중 리미트 트리거 (하드웨어 오류) | 자동 재시도 금지, 운영자 알림 |
| `"stopped"` | `stop`으로 강제 중단 | `stop → z_home → home(XY)` 시퀀스 |
| `"firmware timeout"` | Jetson 무응답 | 자동 재시도 신중, 운영자 알림 |

Jetson 구현:
- `dir`을 부호로, `dist`를 절댓값으로 풀어 signed delta mm 계산
- `/plotter/cmd_z` (`std_msgs/Float64`) publish
- `distance/rate` 기반 대기 후 응답

### 3-9. `z_home` — Z축 원점 복귀 (리미트 스위치 기반)

**Command**
```json
{ "T_ID": "...", "P_ID": "plotter-01", "action": "z_home" }
```

**Success Response**
```json
{ "T_ID": "...", "bool": true }
```

**Error 케이스**

| `error` | 원인 |
|---|---|
| `"z busy"` | 이전 Z 모션 진행 중 |
| `"z servo not ready"` | 부팅 직후 초기화 미완료 |
| `"stopped"` | `stop`으로 강제 중단 |

**호출 시점**
1. **매 `snap` 직후 (필수)** — 누적 오차를 매 사이클 0으로 재정렬
2. **`stop` 후속** — `stop → z_home → homing(XY)` (z_home이 homing보다 반드시 먼저)
3. **부팅 직후 자동 1회** (ESP32 + ROS 노드 양쪽 자동 실행)

Jetson 구현:
- `/plotter/z_home` 서비스 호출 → 펌웨어 `Z_HOME` (리미트 hit + `z_est_mm=0`)

---

## 4. 운용 시나리오

### 4-1. 부팅 초기화

```
[부팅]
  │
  ├─ ESP32 + ROS 노드 → z_home 자동 실행 (Z 영점화)
  │
  └─ homing {} ─────────────────────────────► [대기 상태]
               XY (0,0) 복귀
```

### 4-2. overview 스캔 사이클

```
z_home {}  ◄── goto_sec 전 Z=0 확보 (이동 중 선반 충돌 방지)
  │
  ▼
goto_sec { num: "1" }
  │  XY 이동만. Z는 변화 없음.
  ▼
(asyncio.sleep 5.0 — 진동 안정화)
  │
  ▼
move_z { dir:"+z", dist:30 }  ◄── overview 촬영 높이 복원 (Z=0 → Z=30mm)
  │
  ▼
snap {}
  │  JPEG 촬영 → HTTP + MQTT 둘 다 수신
  ▼
z_home {}  ◄── 매 snap 직후 필수 (누적 오차 리셋, Z=0 복귀)
  │
  ▼
SSS /analyze/overview
  │
  ├─ MOVE_RIGHT / LEFT / UP / DOWN  (Z=0 상태로 안전하게 XY 이동)
  │    goto_xy { dir, dist }
  │    move_z { dir:"+z", dist:30 }  (overview 높이 복원)
  │    snap → z_home → SSS
  │
  ├─ MOVE_FRONT  →  move_z { dir:"-z", dist:mm }  (close-up 접근. clamp: Z<0 → Z=0)
  │    snap → z_home → SSS
  │
  ├─ MOVE_BACK   →  move_z { dir:"+z", dist:mm }  (overview 복귀)
  │    snap → z_home → SSS
  │
  └─ SECTION_FINISH  ──────────────────────────► [스캔 종료]
```

### 4-3. retry 흐름

```
SSS next_action (MOVE_* + next_action_mm)
  │
  ▼
goto_xy { dir, dist: next_action_mm }
  │  SSS가 bbox 중심 오차 기반 동적 계산 (X: 4.062 px/mm, Y: 4.026 px/mm)
  ▼
2초 안정화 대기
  │
  ▼
snap → z_home → SSS /analyze/retry  (target_item_id 유지)
  │
  ├─ 재판독 성공  ─────────────────────────────► 완료
  │
  ├─ MAX_RETRY=3 초과  ────────────────────────► UNKNOWN 확정
  │
  └─ MOVE_BACK   →  move_z +z (overview 위치 복귀)
```

### 4-4. 긴급 정지 및 복귀

```
[이상 감지 / 사람 접근]
  │
  ▼
stop {}  ◄── 최우선. 진행 중 모든 명령 즉시 중단
  │
  ▼
z_home {}  ◄── Z 위치 재교정 (순서 엄수 — home보다 먼저)
  │
  ▼
homing {}  ──────────────────────────────────► [대기 상태]
```

> ⚠️ `z_home` → `homing(XY)` 순서 엄수. Z 미상 상태로 XY 이동 시 선반 충돌 위험.

### 4-5. SSS `next_action` ↔ MQTT 액션 매핑

플로터 이동과 이미지 내 라벨 이동 방향은 **반대**다.

| SSS next_action | MQTT 액션 | 설명 |
|---|---|---|
| `MOVE_RIGHT` | `goto_xy +x` | target이 화면 오른쪽 → 라벨을 왼쪽으로 |
| `MOVE_LEFT` | `goto_xy -x` | target이 화면 왼쪽 → 라벨을 오른쪽으로 |
| `MOVE_UP` | `goto_xy +y` | target이 화면 위 → 라벨을 아래로 |
| `MOVE_DOWN` | `goto_xy -y` | target이 화면 아래 → 라벨을 위로 |
| `MOVE_FRONT` | `move_z { dir:"-z", dist:mm }` | 선반 접근 (overview → close-up). clamp 적용 |
| `MOVE_BACK` | `move_z { dir:"+z", dist:mm }` | 선반에서 멀어짐 (close-up → overview) |
| `SECTION_FINISH` | (스캔 종료) | — |

---

## 5. 타임아웃 권장값

DCA가 MQTT 응답 대기 시 적용. HTTP 레이어 타임아웃은 [`../dca/http_api.md`](../dca/http_api.md) §1 참조.

| 액션 | timeout | 비고 |
|---|---|---|
| `goto_xy` / `goto_sec` | 이동 거리 기반 + 2s | 거리/속도 + `goto_settle_s` 마진 |
| `snap` | 6~10s | HTTP 업로드 포함 |
| `move_z` | `dist / rate_mm_per_s + 1s` | 최대 약 3s |
| `z_home` | 5s | 트래블 전체 ~2s + 마진 |
| `stop` / `homing` | 1s | 거의 즉시 응답 |

---

## 6. 정합성 메모

- **T_ID vs scan_id 역할 분리**: `T_ID`는 MQTT 명령 단위 식별자(매번 새 uuid4), `scan_id`는 스캔 세션 식별자(여러 명령 묶음). 두 개념을 혼동하지 말 것.
- **Z SSoT**: Z 좌표의 최종 소스는 Jetson 펌웨어. DCA의 추정값(`z_est_mm`)은 캐시일 뿐이며, `z_home`이 매 snap 직후 호출되므로 누적 오차가 사이클 단위로 0으로 재정렬된다.
- **`goto_sec`가 Z를 자동 처리하지 않음**: 펌웨어 책임 분리. DCA가 사이클 단위로 `z_home` → `goto_sec` → `move_z +30` → `snap` → `z_home` 순서를 보장해야 안전.
- **응답 flat 구조**: 모든 응답은 `data` 래퍼 없이 평탄(flat). 클라이언트 파싱 단순화.
- **state 토픽 retain**: `plotter/state`는 retain=true로 마지막 값이 브로커에 보존된다. 재연결 시 즉시 최신 상태 수신 가능.

---

## 7. 변경 이력

| 날짜 | 변경 내용 |
|---|---|
| 2026-04-30 | 초안 — action 10개 정의. T_ID / P_ID. 응답 JSON 구조 추가 |
| 2026-05-10 | snap 파일명 `YYYYMMDDhhmmss`. goto_xy.dir 형식 |
| 2026-05-13 | Z축 추가. snap HTTP multipart. plotter/res 통일 |
| 2026-05-14 | snap depth 제거. MQTT 인증. T_ID/scan_id 역할 분리. stop→z_home→home 시퀀스. section_id 구조 |
| 2026-05-15 | retry 흐름 수정. next_action 매핑 표. MOVE_FRONT/BACK Z축 정책 |
| 2026-05-15 | Z축 운용 원리를 별도 spec(ADR-022)로 분리 |
| 2026-05-15 | 가독성 개선 — 문서 목적/용어 정의 신설. pub/sub 용어. 시나리오 다이어그램화. 에러 처리 공통 원칙. 타임아웃 표 |
| 2026-05-16 | 액션 목록 표로 변환. plotter/event·LWT 미사용 주석 제거 |
| 2026-05-16 | `home` → `homing` / `set_home` 분리. 전체 응답 flat화 (`data` 래퍼 제거) |
| 2026-05-19 | `goto_sec` Z 자동 처리 없음으로 정정. DCA가 `z_home(전) + move_z +30mm(후)` 직접 관리. 4-2 다이어그램 수정 |
| 2026-05-19 | `docs/api/mqtt/protocol.md`로 이전 (디렉토리화 + 도메인명). SSS·DCA 문서와 일관된 메타·정합성 메모 섹션 추가 |
