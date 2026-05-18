# DCA ↔ Jetson MQTT 통신 명세서

> 최종 업데이트: 2026-05-16

---

# 1. 문서 목적

본 문서는 DCA와 Jetson(플로터에 탑재된 제어 컴퓨터) 사이
MQTT 통신 규약을 정의하는 명세서입니다.
이후 Jetson은 플로터 제어 컴퓨터를 지칭합니다.

DCA의 주요 역할은 다음과 같습니다.

- MQTT를 통해 Jetson에 이동/촬영 명령을 발행하고 응답을 수신
- 선반 접근 인원 감지 이벤트(PLOTTER_ENTER/EXIT)를 수신하여 장비 동작 제어
- 스캔 큐를 관리하고 섹션별 촬영 흐름을 순차 실행
- 촬영된 이미지를 기업 분석 서버(SSS)로 전달
- 스캔 결과를 클라우드 백엔드로 relay

---

# 2. 용어 정의

| 용어 | 설명 |
| --- | --- |
| DCA | Device Control API. 온프레미스 백엔드 서버 `:8001` |
| Jetson | 플로터에 탑재된 제어 컴퓨터. ROS 노드 실행 주체 |
| SSS | Section Scan Server. 기업 분석 서버. OCR/바코드 판독 담당 |
| T_ID | 명령 단위 고유 식별자 (uuid4). 발행-응답 매칭용 |
| P_ID | 플로터 디바이스 식별자 |
| stub | 현재 하드코딩된 임시 구현. 추후 실제 로직으로 교체 예정 |
| z_est_mm | Jetson이 시간 적분으로 추정하는 Z 위치값 |
| SSoT | Single Source of Truth. 특정 데이터의 유일한 신뢰 출처 |

---

# 3. 환경 정보

| 항목 | 개발 | 운영 |
| --- | --- | --- |
| DCA 주소 | `http://k14s302.p.ssafy.io:8001` | `http://localhost:8001` |
| MQTT 브로커 | `k14s302.p.ssafy.io:1883` | `localhost:1883` |
| MQTT 인증 | username `s302` / password `1` | 동일 |

브로커 이전 시:
```text
plotter_ws launch 파일에서 broker_host 파라미터 변경
DCA .env에서 MQTT_BROKER_HOST 변경
```

---

# 4. 좌표계

XY와 Z는 **서로 다른 좌표계**입니다. 독립적으로 관리합니다.

- **XY (CoreXY)** — 좌하단 (0,0), +X=우, +Y=위, 단위 mm (소수점 한 자리). 절대 위치 추적 (모터 인코더).
- **Z (카메라 서보)** — `z=0` 선반 밀착. `+z` 카메라가 선반에서 멀어지는 방향. 시간 적분 추정. 안전 한계 `[0, 55mm]`. 상세 → mqtt_z_spec.md

---

# 5. 토픽 구조

| 토픽 | 방향 | QoS | Retain | 용도 |
| --- | --- | --- | --- | --- |
| `plotter/cmd` | DCA 발행 → Jetson 구독 | 1 | false | 명령 전달 |
| `plotter/res` | Jetson 발행 → DCA 구독 | 1 | false | 명령 응답 |
| `plotter/state` | Jetson 발행 → DCA 구독 | 0 | true | 주기 상태 (200ms) |

---

# 6. 공통 메시지 포맷

## 6-1. 명령 (`plotter/cmd` 발행)

```json
{
  "T_ID":   "<uuid4 — 명령 단위 고유값>",
  "P_ID":   "<plotter_id>",
  "action": "<액션 이름>",
  "param":  { ... }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `T_ID` | string | 명령 단위 고유 식별자 (uuid4). 응답 매칭용 |
| `P_ID` | string | 플로터 디바이스 식별자 |
| `action` | string | 액션 이름 (§7 참조) |
| `param` | object | 액션별 파라미터 |

## 6-2. 응답 (`plotter/res` 구독)

액션별로 응답 구조가 다르며, 공통적으로 `T_ID`를 echo합니다.

## 6-3. 에러 처리 공통 원칙

모든 액션의 성공/실패는 `bool` 필드로 구분합니다.

```json
// 성공
{ "T_ID": "...", "bool": true, ... }

// 실패
{ "T_ID": "...", "bool": false, "error": "<사유>" }
```

> 실패 응답은 가능한 한 즉시 도착합니다. DCA는 timeout 만료를 기다리지 않고 즉시 에러 처리를 시작할 수 있습니다.

---

# 7. 명령 우선순위 및 큐 정책

```text
우선순위 (높은 순)
  1. stop     — 최우선. 언제든 즉시 실행. 진행 중인 모든 명령 중단.
  2. homing — stop 직후 한 세트로 실행.
  3. 일반 명령 — goto_xy, goto_sec, snap, move_z 등

이동 명령 ↔ snap 사이 선점 금지
  goto_xy / goto_sec 완료 후 snap 사이에 stop 외 명령 큐 선점 불가

snap 중 중단 불가
  snap 실행 중 stop 외 어떤 명령도 처리하지 않음
  snap 완료 후 다음 명령 처리
```

> `home`의 의도: 사람에게 방해되지 않는 위치로 이동. 경로(how)는 DCA가 처리.

---

# 8. 액션 목록

본 문서에서 정의하는 MQTT 액션은 아래와 같습니다.

| # | action | 설명 | 상태 |
| --- | --- | --- | --- |
| 1 | `goto_xy` | XY 상대 이동 | ✅ |
| 2 | `goto_sec` | 섹션 이동 (XY + Z 자동 빼기) | ✅ |
| 3 | `stop` | 즉시 정지 (최우선) | ✅ |
| 4 | `homing` | (0,0)으로 XY 이동 | ✅ |
| 5 | `set_home` | 현재 위치를 (0,0)으로 리셋 | ✅ |
| 6 | `snap` | 촬영 + JPEG HTTP 전송 | ✅ |
| 7 | `get_position` | 현재 XY 좌표 조회 | ✅ |
| 8 | `move_z` | Z 상대 이동 | ✅ |
| 9 | `z_home` | Z축 원점 복귀 (리미트 스위치 기반) | ✅ |
| 10 | `add_sec` | 섹션 등록 | ⬜ 추후 |
| 11 | `del_sec` | 섹션 삭제 | ⬜ 추후 |
| 12 | `sec_list` | 전체 섹션 조회 | ⬜ 추후 |
| 13 | `set_shelf` | 선반 크기 초기값 설정 | ⬜ 추후 |

---

# 9. 액션별 상세

## 9-1. `goto_xy` — XY 상대 이동

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440000",
  "P_ID":   "plotter-01",
  "action": "goto_xy",
  "param":  { "dir": "+x", "dist": 100.5 }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `dir` | string | `+x` / `-x` / `+y` / `-y` |
| `dist` | number | 이동 거리 (mm). 소수점 한 자리. 양수만 허용 |

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440000",
  "dir":  "+x",
  "dist": 100.5,
  "bool": true
}
```

> 도착 대기: state 폴링 + `goto_settle_s` 안정화 후 응답.

Jetson 구현 참조:
```text
(현재 위치) + (dir × dist) → 절대 좌표 변환
/plotter/cmd_xy 토픽으로 publish
```

---

## 9-2. `goto_sec` — 섹션 이동 (XY만. Z는 DCA가 별도 관리)

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440001",
  "P_ID":   "plotter-01",
  "action": "goto_sec",
  "param":  { "type": "SECTION", "num": "1" }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `type` | string | `"SECTION"` 고정 (현재) |
| `num` | string | 섹션 번호. `"1"`, `"2"`, ... (`sections.section_no` 값) |

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440001",
  "type": "SECTION",
  "num":  "1",
  "bool": true,
  "x":    100.5,
  "y":    50.0,
  "z":    20.0
}
```

> `x/y/z` 는 이동 완료한 섹션 좌표 (mm). 디버깅용 echo.
> ⚠️ `goto_sec`는 **XY 이동만** 수행한다. Z 처리는 Jetson 펌웨어가 하지 않으므로 DCA가 직접 관리해야 한다.
> - `goto_sec` 호출 전: `z_home`으로 Z=0 확보 (이동 중 선반 충돌 방지)
> - `goto_sec` 완료 후: `move_z +z 30mm`로 overview 촬영 높이 복원

Jetson 구현 참조:
```text
/section/goto 서비스 호출 → 섹션 노드가:
  1. /plotter/cmd_xy publish (x, y)
  2. /plotter/state 폴링으로 XY 도달 + 안정화 확인
  3. 응답 반환 (Z 이동 없음)
```

---

## 9-3. `stop` — 즉시 정지 (최우선)

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440002",
  "P_ID":   "plotter-01",
  "action": "stop",
  "param":  {}
}
```

**응답**
```json
{
  "T_ID":         "550e8400-e29b-41d4-a716-446655440002",
  "bool":         true,
  "nearest_type": "SECTION",
  "nearest_num":  "1"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `nearest_type` | string | 정지 시점 기준 최근접 섹션 타입 (stub) |
| `nearest_num` | string | 정지 시점 기준 최근접 섹션 번호 (stub) |

> stop 수신 시 DCA가 `stop → z_home → homing(XY)` 순서로 후속 호출. z_home이 homing보다 반드시 먼저.

Jetson 구현 참조:
```text
/plotter/stop 서비스 호출 → XY/Z 모터 즉시 정지
현재 좌표 기준 최근접 섹션 검색 → 응답
```

---

## 9-4. `homing` — (0,0)으로 XY 이동

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440004",
  "P_ID":   "plotter-01",
  "action": "homing",
  "param":  {}
}
```

**응답**
```json
{ "T_ID": "550e8400-e29b-41d4-a716-446655440004", "bool": true }
```

> 현재 위치에서 (0,0)으로 절대 이동. 이동 완료 후 응답.

Jetson 구현 참조:
```text
/plotter/cmd_xy publish (0, 0) → /plotter/state 폴링으로 도달 확인 후 응답
```

---

## 9-5. `set_home` — 현재 위치를 (0,0)으로 리셋

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440005",
  "P_ID":   "plotter-01",
  "action": "set_home",
  "param":  {}
}
```

**응답**
```json
{ "T_ID": "550e8400-e29b-41d4-a716-446655440005", "bool": true }
```

> 현재 물리 위치를 원점 (0,0)으로 소프트 리셋. 실제 이동 없음.
> 부팅 직후 또는 캘리브레이션 시 사용.

Jetson 구현 참조:
```text
현재 위치 레지스터를 (0, 0)으로 강제 리셋 (모터 이동 없음)
```

---

## 9-6. `snap` — 촬영 및 JPEG 전송

> depth 미사용. RGB JPEG만 전송.

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440003",
  "P_ID":   "plotter-01",
  "action": "snap",
  "param":  {}
}
```

**응답**
```json
{
  "T_ID":       "550e8400-e29b-41d4-a716-446655440003",
  "bool":       true,
  "image_name": "20260513063000",
  "ext":        "jpeg"
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `image_name` | string | 파일명 (확장자 제외). 형식: `YYYYMMDDhhmmss` |
| `ext` | string | `jpeg` 고정 |

**JPEG HTTP 전송 (MQTT 응답과 별도)**

```http
POST /internal/snap
Content-Type: multipart/form-data

image_name: 20260513063000
file:       <JPEG 바이너리>
```

HTTP + MQTT 둘 다 도착 후 완료 처리. `image_name`으로 매칭.

Jetson 구현 참조:
```text
/plotter/snap 서비스 호출 → std_srvs/Trigger
캡처 직후 JPEG를 POST /internal/snap으로 업로드
DEVICE_CONTROL_URL 환경변수로 HTTP 전송 대상 설정
```

---

## 9-7. `get_position` — 현재 XY 좌표 조회

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440009",
  "P_ID":   "plotter-01",
  "action": "get_position",
  "param":  {}
}
```

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440009",
  "p_x":  140.5,
  "p_y":  90.0,
  "bool": true
}
```

> Z 좌표 미포함 (Z SSoT는 Jetson 펌웨어).
> goto_xy 이후 자동 호출되지 않음. retry 시 XY 기록 또는 디버깅 용도로만 호출.

Jetson 구현 참조:
```text
라우터가 캐시한 마지막 /plotter/state 값을 응답 (200ms 주기 수신)
```

---

## 9-8. `move_z` — Z 상대 이동

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440006",
  "P_ID":   "plotter-01",
  "action": "move_z",
  "param":  { "dir": "+z", "dist": 15.0 }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `dir` | string | `"+z"` 빼기 / `"-z"` 밀착. case-sensitive |
| `dist` | number | 이동 거리 (mm). 양수만 허용 |

**성공 응답**
```json
{ "T_ID": "...", "dir": "+z", "dist": 15.0, "bool": true }
```

> `bool=true` = "PWM 송출 완료". 물리적 도달 보증 아님 (인코더 없는 open-loop).
> 상세 (리미트 스위치, 응답 타이밍, 동시성) → **mqtt_z_spec.md §5-1**

**실패 케이스**

| `error` | 원인 | 처리 |
| --- | --- | --- |
| `"dist must be positive"` | `dist <= 0` | 코드 버그 |
| `"z servo not ready"` | 부팅 직후 z_home 미완료 | 2초 백오프 후 재시도 |
| `"target out of range"` | `[0, 55mm]` 범위 초과 | 상위 로직에 에러 전파 |
| `"z busy"` | 이전 Z 모션 진행 중 | 직전 응답 대기 후 재시도 |
| `"limit triggered (unexpected)"` | `+z` 중 리미트 트리거 (하드웨어 오류) | 자동 재시도 금지, 운영자 알림 |
| `"stopped"` | `stop`으로 강제 중단 | `stop → z_home → home(XY)` 시퀀스 |
| `"firmware timeout"` | Jetson 무응답 | 자동 재시도 신중, 운영자 알림 |

Jetson 구현 참조:
```text
dir을 부호로, dist를 절댓값으로 풀어 signed delta mm 계산
/plotter/cmd_z (std_msgs/Float64) publish
distance/rate 기반 대기 후 응답
```

---

## 9-9. `z_home` — Z축 원점 복귀 (리미트 스위치 기반)

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440008",
  "P_ID":   "plotter-01",
  "action": "z_home"
}
```

**성공 응답**
```json
{ "T_ID": "550e8400-e29b-41d4-a716-446655440008", "bool": true }
```

**실패 케이스**

| `error` | 원인 |
| --- | --- |
| `"z busy"` | 이전 Z 모션 진행 중 |
| `"z servo not ready"` | 부팅 직후 초기화 미완료 |
| `"stopped"` | `stop`으로 강제 중단 |

**호출 시점**
```text
1. 매 snap 직후 (필수) — 누적 오차를 매 사이클 0으로 재정렬
2. stop 후속 — stop → z_home → homing(XY) (z_home이 homing보다 반드시 먼저)
3. 부팅 직후 자동 1회 (ESP32 + ROS 노드 양쪽 자동 실행)
```

> 상세 (정합 모델, 2층 redundancy) → **mqtt_z_spec.md §5-2**

Jetson 구현 참조:
```text
/plotter/z_home 서비스 호출 → 펌웨어 Z_HOME (리미트 hit + z_est_mm=0)
```

---

## 9-10. `add_sec` / `del_sec` / `sec_list` / `set_shelf`

추후 개발 예정 — 파라미터/응답 구조 미확정.

---

# 10. 운용 시나리오

## 10-1. 부팅 초기화

```
[부팅]
  │
  ├─ ESP32 + ROS 노드 → z_home 자동 실행 (Z 영점화)
  │
  └─ homing {} ─────────────────────────────► [대기 상태]
               XY (0,0) 복귀
```

---

## 10-2. overview 스캔 사이클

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

---

## 10-3. retry 흐름

```
SSS next_action (MOVE_* + next_action_mm)
  │
  ▼
goto_xy { dir, dist: next_action_mm }
  │  SSS가 bbox 중심 오차 기반 동적 계산
  │  (X: 4.062 px/mm, Y: 4.026 px/mm)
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

---

## 10-4. 긴급 정지 및 복귀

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

---

## 10-5. next_action ↔ 액션 매핑

플로터 이동과 이미지 내 라벨 이동 방향은 **반대**입니다.

| SSS next_action | DCA 액션 | 설명 |
| --- | --- | --- |
| `MOVE_RIGHT` | `goto_xy +x` | target이 화면 오른쪽 → 라벨을 왼쪽으로 |
| `MOVE_LEFT` | `goto_xy -x` | target이 화면 왼쪽 → 라벨을 오른쪽으로 |
| `MOVE_UP` | `goto_xy +y` | target이 화면 위 → 라벨을 아래로 |
| `MOVE_DOWN` | `goto_xy -y` | target이 화면 아래 → 라벨을 위로 |
| `MOVE_FRONT` | `move_z { dir:"-z", dist:mm }` | 선반 접근 (overview → close-up). clamp 적용 |
| `MOVE_BACK` | `move_z { dir:"+z", dist:mm }` | 선반에서 멀어짐 (close-up → overview) |
| `SECTION_FINISH` | 스캔 종료 | — |

---

# 11. DCA 구현 참고

## 11-1. snap 수신 엔드포인트

```text
POST /internal/snap (multipart/form-data)
image_name으로 HTTP + MQTT 매칭 (초 단위 유일성 보장)
수신 완료 후 SSS로 JPEG 전달
```

## 11-2. 타임아웃 권장값

| 액션 | timeout | 비고 |
| --- | --- | --- |
| `goto_xy` / `goto_sec` | 이동 거리 기반 + 2s | 거리/속도 + goto_settle_s 마진 |
| `snap` | 6~10s | HTTP 업로드 포함 |
| `move_z` | `dist / rate_mm_per_s + 1s` | 최대 약 3s |
| `z_home` | 5s | 트래블 전체 ~2s + 마진 |
| `stop` / `homing` | 1s | 거의 즉시 응답 |

---

# 12. 변경 이력

| 날짜 | 변경 내용 |
| --- | --- |
| 2026-04-30 | 초안 — action 10개 정의. T_ID / P_ID. 응답 JSON 구조 추가 |
| 2026-05-10 | snap 파일명 `YYYYMMDDhhmmss`. goto_xy.dir 형식 |
| 2026-05-13 | Z축 추가. snap HTTP multipart. plotter/res 통일 |
| 2026-05-14 | snap depth 제거. MQTT 인증. T_ID/scan_id 역할 분리. stop→z_home→home 시퀀스. section_id 구조 |
| 2026-05-15 | retry 흐름 수정. next_action 매핑 표. MOVE_FRONT/BACK Z축 정책 |
| 2026-05-15 | Z축 운용 원리 → mqtt_z_spec.md 분리 |
| 2026-05-15 | 가독성 개선 — 문서 목적/용어 정의 신설. pub/sub 용어. 시나리오 다이어그램화. 에러 처리 공통 원칙. 타임아웃 표. 확정 단어 제거. Jetson 첫 병기 후 단독 사용 |
| 2026-05-16 | 액션 목록 표로 변환. "선반 접근 인원 감지 이벤트" 표현 수정. plotter/event·LWT 미사용 주석 제거. 관련 문서 섹션 제거 |
| 2026-05-16 | `home` → `homing` / `set_home` 분리. 전체 응답 flat화 (`data` 래퍼 제거) |
| 2026-05-19 | `goto_sec` Z 자동 처리 없음으로 정정. DCA가 z_home(전) + move_z +30mm(후) 직접 관리. 10-2 스캔 사이클 다이어그램 수정. |