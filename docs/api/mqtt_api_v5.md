# Device Control API ↔ Jetson MQTT API 명세서

> 대상: 백엔드(Device Control API 구현) ↔ 하드웨어(Jetson/plotter_ws 구현)
> 목적: Device Control API와 Jetson 사이 MQTT 통신 규약 및 JPEG 이미지 전송 방식 정의
> 최종 업데이트: 2026-05-14
>
> ⚠️ TBD 항목은 §8 협의 필요 사항 참조. 확정 시 §9 변경 이력 갱신.

---

## 좌표계 약속

XY와 Z는 **서로 다른 좌표계**입니다. 독립적으로 관리합니다.

- **XY (CoreXY)** — 좌하단 (0,0), +X=우, +Y=위, 단위 mm (소수점 한 자리까지). 절대 위치 추적 (모터 인코더). home 명령으로 원점 복귀 가능하므로 절대 좌표 이동 액션 별도 추가 불필요.
- **Z (카메라 서보)** — `z=0`이 **선반 밀착 상태**. **`+z`는 카메라가 선반에서 멀어지는 방향**. 시간 적분으로 위치 추정하므로 매 부팅마다 수동 영점화 필수. 안전 한계 `[0, 80mm]`.

---

# 1. 브로커 정보

| 항목 | 값 | 비고 |
| --- | --- | --- |
| 호스트 (개발) | `k14s302.p.ssafy.io` | EC2 임시 배포 |
| 호스트 (운영) | `localhost` | 노트북 이전 후 |
| 포트 | `1883` | |
| 인증 | username `s302` / password `1` | ✅ 확정 |

브로커 이전 방법:
```text
plotter_ws launch 파일에서 broker_host 파라미터 변경
Device Control API .env에서 MQTT_BROKER_HOST 변경
```

---

# 2. 토픽 구조

| 토픽 | 방향 | QoS | Retain | 용도 |
| --- | --- | --- | --- | --- |
| `plotter/cmd` | Device Control API → Jetson | 1 | false | 명령 전달 |
| `plotter/res` | Jetson → Device Control API | 1 | false | 명령 응답 |
| `plotter/state` | Jetson → Device Control API | 0 | true | 주기 상태 (TBD) |

> `plotter/res` 통일 확정: 기존 plotter_mqtt 노드의 pub_topic 기본값 `plotter/status` → `plotter/res`로 통일. Jetson launch 파일에서 override 적용.
> `plotter/event` 토픽 미사용 확정. LWT 미사용 확정.

---

# 3. 공통 메시지 포맷

## 3-1. 명령 (`plotter/cmd`)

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
| `T_ID` | string | **명령 단위 고유 식별자** (uuid4). 응답 매칭용 |
| `P_ID` | string | 플로터 디바이스 식별자 |
| `action` | string | 액션 이름 (§4 참조) |
| `param` | object | 액션별 파라미터 |

> scan_id는 MQTT 메시지에 포함하지 않습니다.
> scan_id는 Section Scan Server(SSS) 호출 시 Device Control API가 전달하는 값으로,
> Jetson은 scan_id를 알 필요 없습니다.

## 3-2. 응답 (`plotter/res`)

액션별로 응답 구조가 다르며, 공통적으로 `T_ID`를 echo합니다.
`bool` 필드는 성공/실패 여부를 나타냅니다.
상세 구조는 §5 각 액션 항목 참조.

---

# 4. 명령 우선순위 및 큐 정책

```text
우선순위 (높은 순)
  1. stop     — 최우선. 언제든 즉시 실행. 진행 중인 모든 명령 중단.
  2. home     — stop 직후 한 세트로 실행. 사람에게 방해되지 않는 위치로 복귀.
  3. 일반 명령 — goto_xy, goto_sec, snap, move_z 등

이동 명령 ↔ snap 사이 선점 금지
  이동 명령(goto_xy, goto_sec) 완료 → snap 명령 사이에
  비상정지(stop) 외 다른 명령이 큐를 선점해서는 안 됨

snap 중 중단 불가
  snap 실행 중에는 stop 외 어떤 명령도 처리하지 않음
  snap이 완료된 후 다음 명령 처리

stop → home 한 세트
  stop 실행 시 Device Control API가 자동으로 home을 후속 실행
  단, 비상 상황 해제 후 오퍼레이터 확인이 필요한 경우 수동 home 호출 가능
```

> home의 의도: **사람에게 방해되지 않는 위치로 이동**.
> 어떤 경로로 이동할지(how)는 Device Control API가 상세 명령으로 처리.

---

# 5. Action 목록

| # | action | 설명 | 구현 상태 |
| --- | --- | --- | --- |
| 1 | `goto_xy` | XY mm 이동 (상대) | ✅ 확정 |
| 2 | `goto_sec` | 섹션 이동 (XY → Z 자동 시퀀스) | ✅ 확정 |
| 3 | `add_sec` | 섹션 등록 | ⬜ 추후 개발 예정 |
| 4 | `del_sec` | 섹션 삭제 | ⬜ 추후 개발 예정 |
| 5 | `sec_list` | 전체 섹션 조회 | ⬜ 추후 개발 예정 |
| 6 | `set_shelf` | 선반 크기 초기값 설정 | ⬜ 추후 개발 예정 |
| 7 | `stop` | 즉시 정지 (최우선) | ✅ 확정 |
| 8 | `snap` | 카메라 촬영 + JPEG HTTP 전송 | ✅ 확정 |
| 9 | `home` | 사람에게 방해되지 않는 위치로 복귀 | ✅ 확정 |
| 10 | `get_position` | 현재 XY 좌표 조회 | ✅ 확정 |
| 11 | `move_z` | Z 미세조정 (상대) | ✅ 확정 |
| 12 | `z_home` | Z 영점 리셋 (소프트) | ✅ 확정 |

---

# 6. 액션별 상세

## 6-1. `goto_xy` — XY 상대 이동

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
| `dir` | string | 이동 방향. `+x` / `-x` / `+y` / `-y` |
| `dist` | number | 이동 거리 (mm). 소수점 한 자리까지. 양수만 허용 |

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440000",
  "dir":  "+x",
  "dist": 100.5,
  "bool": true,
  "data": {
    "T_ID": "550e8400-e29b-41d4-a716-446655440000",
    "dir":  "+x",
    "dist": 100.5,
    "bool": true
  }
}
```

> 외부 필드와 `data` 내부 필드 중복은 **의도된 구조** (확정).
> 도착 대기 구현 완료 — state 폴링 + `goto_settle_s` 안정화 후 응답.

임베디드 매핑:
```text
(현재 위치) + (dir × dist) → 절대 좌표 변환
/plotter/cmd_xy 토픽으로 publish
```

---

## 6-2. `goto_sec` — 섹션 이동 (XY → Z 자동 시퀀스)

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
| `type` | string | `"SECTION"` 고정 (현재). 향후 다른 타입 추가 가능 |
| `num` | string | 섹션 번호. `"1"`, `"2"`, ... |

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440001",
  "type": "SECTION",
  "num":  "1",
  "bool": true,
  "data": {
    "T_ID": "550e8400-e29b-41d4-a716-446655440001",
    "type": "SECTION",
    "num":  "1",
    "bool": true,
    "x":    100.5,
    "y":    50.0,
    "z":    20.0
  }
}
```

> 외부/`data` 중복은 **의도된 구조** (확정).
> `data.x/y/z`는 실제 이동 완료한 섹션 좌표 (mm). 디버깅용 echo.

**Z 자동 시퀀스 동작:**
```text
1. 섹션의 (x, y)로 CoreXY 이동 (절대좌표)
2. XY 도달 (±goto_tol_mm) + goto_settle_s 안정화
3. Z 서보를 +z mm (선반에서 멀어짐, 카메라 빼는 방향)으로 이동
4. Z 이동 예상시간(z / z_servo.rate_mm_per_s) 경과 후 응답
```

> ⚠️ 응답 후 Z는 **밀착 상태로 자동 복귀하지 않는다** — 하드웨어 보호 이유.
> XY 이동 전에는 반드시 `move_z -z` 또는 `z_home`으로 Z 복귀 필요.
> XY 이동이 아닌 경우(snap 후 분석 대기 등)는 반드시 복귀할 필요 없음.

임베디드 매핑:
```text
/section/goto 서비스 호출 → 섹션 노드가:
  1. /plotter/cmd_xy publish (x, y)
  2. /plotter/state 폴링으로 XY 도달 + 안정화 확인
  3. /plotter/cmd_z (Float64) publish (+z mm)
  4. distance/rate로 계산한 Z 이동 시간 대기 후 응답
```

---

## 6-3 ~ 6-6. `add_sec` / `del_sec` / `sec_list` / `set_shelf`

**추후 개발 예정** (현재 Phase 범위 외, 파라미터/응답 구조 미확정).

`set_shelf`: 플로터가 감당할 수 있는 선반 크기의 초기값을 설정하는 액션.

임베디드 측 ROS 인터페이스 참고:

| action | ROS 서비스 | 주요 필드 |
| --- | --- | --- |
| `add_sec` | `AddSection` | name, x, y, width, height |
| `del_sec` | `RemoveSection` | name |
| `sec_list` | `ListSections` | (전체 목록 응답) |
| `set_shelf` | `SetShelf` | width, height |

---

## 6-7. `stop` — 즉시 정지 (최우선)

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
  "T_ID": "550e8400-e29b-41d4-a716-446655440002",
  "bool": true,
  "data": {
    "type": "SECTION",
    "num":  "1"
  }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `bool` | bool | 정지 성공 여부 |
| `data.type` | string | 정지 시점 기준 가장 가까운 섹션 타입 |
| `data.num` | string | 정지 시점 기준 가장 가까운 섹션 번호 |

> stop은 **최우선 명령**. 진행 중인 모든 명령을 즉시 중단.
> stop 실행 후 Device Control API가 home을 자동 후속 실행 (stop → home 한 세트).
> `data`는 최근접 섹션 검색 stub — 현재 항상 `("SECTION", "1")` 반환.

임베디드 매핑:
```text
/plotter/stop 서비스 호출 → 양 축 모터 정지
현재 좌표 기준 최근접 섹션 검색 → 응답
```

---

## 6-8. `snap` — 카메라 촬영 및 JPEG 전송

> **확정 (2026-05-14)**: depth 완전 미사용. RGB JPEG만 전송.

### 6-8-1. 촬영 명령 (MQTT)

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440003",
  "P_ID":   "plotter-01",
  "action": "snap",
  "param":  {}
}
```

**MQTT 응답** (`plotter/res`)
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
| `bool` | bool | 촬영 성공 여부 |
| `image_name` | string | RGB 파일명 (확장자 제외). 형식: `YYYYMMDDhhmmss` |
| `ext` | string | RGB 확장자. `jpeg` 고정 |

### 6-8-2. 명령 우선순위 및 큐 정책

```text
이동 명령(goto_xy, goto_sec) 완료 후 snap 사이
  → stop 외 다른 명령이 큐를 선점하면 안 됨

snap 실행 중
  → stop 외 어떤 명령도 처리하지 않음 (중단 불가)
  → snap 완료 후 다음 명령 처리

현재 구현 우선순위
  snap만 우선 구현
  응답값(image_name)은 로그로 확인 후 파이프라인 연동 진행
```

### 6-8-3. JPEG 전송 (HTTP multipart)

MQTT 응답과 **별도로**, Jetson이 촬영 직후 Device Control API로 JPEG를 HTTP multipart로 전송합니다.

```text
jpeg 캡처 완료
→ Jetson이 POST http://{DEVICE_CONTROL_URL}/internal/snap 호출
→ multipart/form-data로 JPEG 전송
→ 업로드 완료 후 plotter/res 응답
→ 업로드 실패 시 bool=false, error=<사유>로 MQTT 응답
```

**Jetson → Device Control API 요청**
```http
POST /internal/snap
Content-Type: multipart/form-data

image_name: 20260513063000
file:       <JPEG 바이너리>
```

**Device Control API 응답**
```json
// 성공
{ "status": "success", "message": "image received" }

// 실패 — image_name 매칭 없음
{ "status": "fail", "message": "unknown image_name" }
```

### 6-8-4. 전체 snap 흐름

```text
1. Device Control API → MQTT plotter/cmd { action: "snap", scan_id: 101 }
2. Jetson이 RGB 촬영 (depth 없음)
3. Jetson → HTTP POST /internal/snap (JPEG multipart)     ─┐ 순서 바뀔 수 있음
4. Jetson → MQTT plotter/res { image_name, ext }          ─┘ 둘 다 도착 후 완료 처리
5. Device Control API가 image_name 기준으로 HTTP + MQTT 두 응답 매칭
   (image_name = YYYYMMDDhhmmss, 초 단위 유일성 보장. scan 중 명령 불가 정책으로 충돌 없음)
6. Device Control API → Section Scan Server로 JPEG 전달
```

임베디드 매핑:
```text
/plotter/snap 서비스 호출 → std_srvs/Trigger
response.message에 응답 JSON 인코딩
캡처 직후 jpeg 본문을 /internal/snap으로 업로드
DEVICE_CONTROL_URL 환경변수로 HTTP 전송 대상 설정
```

---

## 6-9. `home` — 안전 위치 복귀

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440004",
  "P_ID":   "plotter-01",
  "action": "home",
  "param":  {}
}
```

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440004",
  "bool": true
}
```

> **home의 의도**: 사람에게 방해되지 않는 위치로 이동.
> 어떤 경로로 이동할지(how)는 Device Control API가 상세 명령으로 처리.
> 부팅 시 모든 축 home 실행.
> 현재 soft home (메모리상 0). limit switch 기반 hard home은 부품 도착 후 구현 예정.

임베디드 매핑:
```text
/plotter/home 서비스 호출 → XY 양 축 원점 리셋
```

---

## 6-10. `get_position` — 현재 XY 좌표 조회

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440005",
  "P_ID":   "plotter-01",
  "action": "get_position",
  "param":  {}
}
```

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440005",
  "data": {
    "p_x":  140.5,
    "p_y":  90.0,
    "bool": true
  }
}
```

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `data.p_x` | number | 현재 X 좌표 (mm, 소수점 한 자리, 인코더 기반) |
| `data.p_y` | number | 현재 Y 좌표 (mm, 소수점 한 자리, 인코더 기반) |
| `data.bool` | bool | 위치 조회 성공 여부 |

> `bool`이 `data` 안에 위치하는 것은 **의도된 구조** (확정).
> Z 좌표는 XY와 다른 좌표계이므로 별도 관리. get_position 응답에 포함하지 않음.

**goto_xy 이후 get_position은 자동으로 호출되지 않습니다.**

```text
goto_xy 도착 감지 흐름 (Jetson 내부 자동 처리)
  1. Jetson이 /plotter/state 토픽을 200ms 주기로 자동 publish
  2. 현재 좌표가 목표 좌표 ±goto_tol_mm 범위 진입
  3. goto_settle_s 안정화 대기
  4. plotter/res { bool: true } 응답
  → Device Control API는 plotter/res만 기다림
  → get_position 별도 호출 없음

get_position 명시적 호출 시점
  retry 시 현재 XY 위치 기록 (overview 좌표 보존용)
  디버깅 또는 위치 확인이 필요한 경우
```

임베디드 매핑:
```text
라우터가 캐시한 마지막 /plotter/state 토픽 값을 응답 (200ms 주기 수신)
```

---

## 6-11. `move_z` — Z 미세조정 (상대)

카메라가 선반에 밀착된 상태(z=0) 기준으로 카메라를 빼거나(`+z`) 다시 밀착(`-z`)시키는 액션.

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
| `dir` | string | `+z` = 카메라를 선반에서 멀어지게(빼기), `-z` = 다시 밀착 |
| `dist` | number | 이동 거리 (mm). 소수점 한 자리. 양수만 허용 |

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440006",
  "dir":  "+z",
  "dist": 15.0,
  "bool": true,
  "data": {
    "T_ID": "550e8400-e29b-41d4-a716-446655440006",
    "dir":  "+z",
    "dist": 15.0,
    "bool": true
  }
}
```

**실패 조건 (`bool=false` + `error` 필드)**
```text
dist <= 0                          → error: "dist must be positive"
추정 위치 + delta가 [0, 80mm] 밖  → error: "z out of [0,80]mm"
Z 서보 미설정                      → error: "z servo not ready"
타임아웃                           → error: "timeout"
```

임베디드 매핑:
```text
dir을 부호로, dist를 절댓값으로 풀어 signed delta mm 계산
/plotter/cmd_z (std_msgs/Float64) publish
distance/rate 기반 대기 후 응답
```

---

## 6-12. `z_home` — Z 영점 리셋 (소프트)

현재 Z 위치를 0(밀착)으로 강제 선언. 실제 모터는 움직이지 않고 추정 위치만 0으로 리셋.
**매 부팅 직후 카메라를 손으로 선반에 밀착시킨 다음 호출하는 캘리브 단계.**

**명령**
```json
{
  "T_ID":   "550e8400-e29b-41d4-a716-446655440007",
  "P_ID":   "plotter-01",
  "action": "z_home",
  "param":  {}
}
```

**응답**
```json
{
  "T_ID": "550e8400-e29b-41d4-a716-446655440007",
  "bool": true
}
```

> 수동 호출 유지 확정. 자동 호출 없음.
> Z는 XY와 다른 좌표계. `home` 명령과 별개로 관리.

임베디드 매핑:
```text
/plotter/z_home 서비스 호출 → 펌웨어 Z_HOME (z_est_mm=0)
```

---

# 7. 액션 사용 시나리오

## 7-1. 액션 분류

| 분류 | 액션 | 설명 |
| --- | --- | --- |
| **overview 스캔** | `goto_sec` | section 시작 위치로 이동 + Z 자동 빼기 |
| | `snap` | 현재 위치에서 촬영 |
| | `move_z` | XY 이동 전 Z 밀착 복귀 (필수) |
| | `goto_xy` | next_action MOVE_* 계열 미세 이동 |
| **retry** | `goto_xy` | 판독 실패 item 위치로 미세 이동 |
| | `move_z` | Z 조정 (근접 촬영 준비) |
| | `snap` | 재촬영 |
| | `move_z` | Z 복귀 |
| **안전/운영** | `stop` | 긴급 정지 (최우선) |
| | `home` | stop 후속 or 부팅 시 안전 위치 복귀 |
| **캘리브** | `z_home` | 부팅 시 Z 영점 리셋 (수동) |
| | `get_position` | 현재 XY 좌표 조회 |
| **추후 개발** | `add_sec` / `del_sec` / `sec_list` / `set_shelf` | 파라미터 미확정 |

---

## 7-2. 부팅 시 초기화 흐름

```text
1. 카메라를 선반에 수동으로 밀착
2. z_home {}  → Z 추정값 0으로 리셋
3. home {}    → XY 안전 위치 복귀
4. 스캔 대기 상태
```

---

## 7-3. overview 스캔 흐름

```text
1. goto_sec { type: "SECTION", num: "1" }
   → section XY 이동 + Z 자동 빼기
   → 응답 수신

2. snap {}
   → RGB JPEG 촬영
   → HTTP + MQTT 둘 다 수신 후 완료
   → Device Control API가 SSS /analyze/overview 호출 시 scan_id 전달

3. [XY 이동 전 필수] move_z { dir: "-z", dist: <뺀 거리> }
   → 카메라 밀착 복귀

4. Section Scan Server 분석 후 next_action 반환
   [MOVE_RIGHT]     → goto_xy { dir: "+x", dist: mm } → move_z 복귀 → snap
   [MOVE_UP]        → goto_xy { dir: "+y", dist: mm } → move_z 복귀 → snap
   [SECTION_FINISH] → 스캔 종료
```

---

## 7-4. next_action ↔ goto_xy 방향 매핑

```text
플로터 이동과 이미지 내 라벨 이동 방향은 반대:
  플로터 +X 이동 → 이미지 속 라벨은 왼쪽으로 이동
  플로터 +Y 이동 → 이미지 속 라벨은 아래쪽으로 이동

SSS는 bbox를 화면 중앙으로 맞추기 위해 아래 기준으로 action 반환:
  MOVE_RIGHT → goto_xy +x (target이 화면 오른쪽 → 라벨을 왼쪽으로)
  MOVE_LEFT  → goto_xy -x (target이 화면 왼쪽 → 라벨을 오른쪽으로)
  MOVE_UP    → goto_xy +y (target이 화면 위 → 라벨을 아래로)
  MOVE_DOWN  → goto_xy -y (target이 화면 아래 → 라벨을 위로)
```

---

## 7-5. MOVE_FRONT/BACK Z축 정책

```text
overview 기본 촬영 위치: Z=30mm
close-up 촬영 위치: Z=0mm

MOVE_FRONT next_action_mm
  Z를 줄이는 방향 (선반 접근, overview → close-up)
  현재 Z에서 next_action_mm만큼 감소
  Z < 0 clamp: 최종 Z가 0 미만이면 Z=0까지만 이동
  예) 현재 Z=30, MOVE_FRONT 30 → Z=0
      현재 Z=10, MOVE_FRONT 30 → Z=0 (clamp)

MOVE_BACK next_action_mm
  Z를 늘리는 방향 (close-up → overview 복귀)
  현재 Z에서 next_action_mm만큼 증가
  안전 한계 80mm 초과 불가

구현: move_z 액션으로 처리
  MOVE_FRONT → move_z { dir: "-z", dist: next_action_mm } (clamp 적용)
  MOVE_BACK  → move_z { dir: "+z", dist: next_action_mm }
```

---

## 7-6. retry 흐름

```text
1. next_action 확인
   SSS가 반환한 next_action 방향으로 next_action_mm만큼 goto_xy 이동
   이동량은 SSS가 bbox 중심 오차 기반으로 동적 계산해서 전달
   (X축: 4.062 px/mm, Y축: 4.026 px/mm 기준)

2. 이동 후 2초 안정화 대기 (goto_settle_s)

3. snap → SSS /analyze/retry 호출 (target_item_id 유지)

4. retry 완료 또는 MAX_RETRY=3 초과 시 UNKNOWN 확정

5. MOVE_BACK 수신 시 overview 위치로 Z 복귀
   → goto_sec으로 overview 위치 복귀 또는 MOVE_BACK next_action_mm 적용
```

---

## 7-7. 긴급 정지 흐름

```text
stop {}  (최우선, 즉시 실행)
→ 진행 중인 모든 명령 중단
→ Device Control API가 home {} 자동 후속 실행
→ 사람에게 방해되지 않는 위치로 복귀
```

---

# 8. Device Control API 구현 사항

```text
snap 수신 엔드포인트 (구현 완료)
  POST /internal/snap
  Content-Type: multipart/form-data
  image_name으로 매칭 (timestamp 기반, 초 단위 유일성 보장)
  HTTP 수신 + MQTT 수신 둘 다 도착 후 완료 처리
  수신 후 Section Scan Server로 JPEG 전달

현재 구현 범위
  snap만 우선 구현
  응답값(image_name)은 로그로 확인 후 파이프라인 연동

환경변수 (Jetson 측)
  DEVICE_CONTROL_URL=http://{노트북_IP}:8001

MQTT 인증 설정
  MQTT_USERNAME=s302
  MQTT_PASSWORD=1
```

---

# 9. 협의 필요 사항

## 확정된 항목 ✅

| 항목 | 확정 내용 |
| --- | --- |
| T_ID | 명령 단위 uuid4. 요청-응답 매칭용 |
| scan_id | SSS /analyze/overview 호출 시 Device Control API가 전달. MQTT에는 포함 안 함 |
| 좌표 단위 | mm, 소수점 한 자리까지 |
| XY / Z 좌표계 | 서로 다른 좌표계. 독립 관리 |
| 응답 외부/data 중복 | 의도된 구조 |
| `get_position` — Z 제외 | XY만 응답. Z는 별도 좌표계 |
| `snap` depth 미사용 | RGB JPEG만. depth 완전 제거 |
| `snap` 이미지 전송 방식 | HTTP multipart POST /internal/snap |
| `snap` 수신 완료 기준 | HTTP + MQTT 둘 다 도착 후 완료 처리 |
| `snap` 스냅 중 중단 불가 | stop 외 명령 처리 안 함 |
| `snap` 이동↔snap 선점 금지 | stop 외 큐 선점 불가 |
| `stop` 우선순위 | 최우선. 모든 명령 즉시 중단 |
| `stop → home` | 한 세트로 자동 실행 |
| `home` 의도 | 사람에게 방해되지 않는 위치 |
| `set_shelf` 용도 | 플로터가 감당할 수 있는 선반 크기 초기값 설정 |
| `goto_sec` Z 자동 복귀 안 함 | 하드웨어 보호 이유. XY 이동 전 반드시 복귀 필요 |
| 절대 좌표 액션 불필요 | home 명령으로 원점 복귀 가능하므로 추가 불필요 |
| `stop.data` (type/num) | 최근접 섹션 알고리즘 (현재 stub) |
| `plotter/res` 토픽 통일 | `plotter/res`로 확정 |
| `goto_xy.dir` 형식 | `+x` / `-x` / `+y` / `-y` |
| `move_z.dir` 형식 | `+z` / `-z` |
| Z 안전 한계 | `[0, 80mm]` |
| `z_home` 호출 방식 | 수동 호출. 자동 호출 없음 |
| MQTT 인증 | username: `s302` / password: `1` |
| `plotter/event` 토픽 | 미사용 확정 |
| LWT | 미사용 확정 |
| `add_sec` ~ `set_shelf` | 추후 개발 예정 |
| `MOVE_RIGHT_SECTION` / `MOVE_UP_SECTION` | MVP 미사용 확정. 한 Section이 overview 1장에 들어오는 환경 기준. 추후 한 장에 들어오지 않는 경우 대비 확장 action. |
| `goto_sec.num` ↔ section 매핑 | `goto_sec.num` = `sections.section_no` (임베디드 이동용 정수). SSS `section_id` = `sections.section_id` (DB PK integer). 별개 필드로 분리 |
| `sections.section_id` 타입 | integer (auto increment PK). 의미있는 문자열(p1s1 등) 사용 안 함. 이유: MVP 이후 플로터 재배치·섹션 재구성·다중 현장 확장 시 ID 재발급 문제 발생. 표시용은 `section_name` 컬럼으로 분리. |

## 미확정 항목 ⬜

현재 미확정 항목 없음.

---

# 10. 변경 이력

| 날짜 | 변경 내용 |
| --- | --- |
| 2026-04-30 | 초안 작성 — action 10개 정의 |
| 2026-04-30 | T_ID = task_id, P_ID = plotter_id 확정 |
| 2026-04-30 | `goto_sec.type = "SECTION"`, `num = "1"` 형식 확정 |
| 2026-04-30 | 응답(`plotter/res`) JSON 구조 추가 (action 1, 2, 7, 8, 9, 10) |
| 2026-04-30 | 응답 모호점 정리: 중복 의도 확정, snap BOOL→bool 오타, 10번 bool 위치 의도, snap 영문 키 확정, stop 최근접 섹션 알고리즘 확정 |
| 2026-05-10 | snap 파일명 규칙 = `YYYYMMDDhhmmss` 확정 |
| 2026-05-10 | `plotter_mqtt_router_node` 구현 완료 — Phase 3-A 5개 액션 라우팅 |
| 2026-05-10 | `goto_xy.dir` `+x/-x/+y/-y` 형식으로 구현 확정 |
| 2026-05-10 | `stop.data.type/num` 현재 stub (`"SECTION", "1"` 고정) |
| 2026-05-13 | `goto_xy` 도착 대기 구현 완료 |
| 2026-05-13 | Z축 추가 — 좌표계 섹션, `goto_sec` Z 자동 시퀀스, `move_z`, `z_home` 추가 |
| 2026-05-13 | snap 이미지 전송 방식 확정 — HTTP multipart POST /internal/snap |
| 2026-05-13 | `plotter/res` 통일 확정 |
| 2026-05-14 | snap depth 완전 제거. 응답 `image_name` / `ext`만 유지 |
| 2026-05-14 | snap 동작 시퀀스 명시 — busy, 선점 금지 |
| 2026-05-14 | MQTT 인증 확정 — username `s302` / password `1` |
| 2026-05-14 | `plotter/event` 토픽 미사용 확정. LWT 제거 |
| 2026-05-14 | `add_sec` ~ `set_shelf` 추후 개발 예정 확정 |
| 2026-05-14 | **T_ID / scan_id 역할 분리 확정** — T_ID: 명령 단위 uuid4, scan_id: SSS 호출 시 전달. MQTT에는 포함 안 함 |
| 2026-05-14 | **좌표 소수점 한 자리 확정** |
| 2026-05-14 | **XY / Z 다른 좌표계 확정** — get_position에서 p_z 제거 |
| 2026-05-14 | **`goto_sec` Z 자동 복귀 안 함** — 하드웨어 보호 이유. XY 이동 전 반드시 복귀 명시 |
| 2026-05-14 | **`stop → home` 한 세트** 확정. stop 최우선 명령 명시 |
| 2026-05-14 | **home 의도** — 사람에게 방해되지 않는 위치. how는 Device Control API 담당 |
| 2026-05-14 | **`set_shelf` 용도** — 플로터가 감당할 수 있는 선반 크기 초기값 설정 |
| 2026-05-14 | **부팅 시 초기화** — z_home → home 순서 확정 |
| 2026-05-14 | **절대 좌표 액션 불필요** 확정 — home으로 원점 복귀 가능 |
| 2026-05-14 | **snap 수신 완료 기준** — HTTP + MQTT 둘 다 도착 후 완료 처리 |
| 2026-05-14 | **snap 우선 구현** — 응답값 로그 확인 후 파이프라인 연동 |
| 2026-05-14 | **section_id 구조 확정** — integer PK + section_name 분리. goto_sec.num = section_no (임베디드용), SSS section_id = sections.section_id (DB PK) |
| 2026-05-14 | **plotter/state 주기** — 200ms 확정 |
| 2026-05-14 | **get_position 자동 호출 없음** 명시 — goto_xy 도착 감지는 Jetson 내부 state 폴링으로 처리. get_position은 명시적 호출 시에만 실행 |
| 2026-05-14 | §4 명령 우선순위 및 큐 정책 섹션 신설 |
| 2026-05-15 | retry 흐름 수정 — bbox 중심 기반 동적 이동량, 2초 안정화 명시 |
| 2026-05-15 | MOVE_LEFT/RIGHT/UP/DOWN ↔ goto_xy 방향 매핑 섹션(§7-4) 추가 |
| 2026-05-15 | MOVE_FRONT/BACK Z축 정책 섹션(§7-5) 추가 (overview=30mm, close-up=0mm, clamp) |
| 2026-05-15 | MOVE_RIGHT_SECTION/MOVE_UP_SECTION MVP 미사용 확정 |
