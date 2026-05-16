# Plotter MQTT API 명세서

> 백엔드 ↔ 임베디드(plotter) 사이 MQTT 통신 규약.  
> 최종 업데이트: 2026-05-14
>
> ⚠️ **TBD가 많은 라이브 문서**. 협의 진행되면 §6 체크리스트와 §7 이력을 갱신할 것.
> 코드는 응답 형식이 바뀔 수 있으니 ROS 파라미터/JSON 구조로 분리해서 작성.

## 좌표계 약속

- **XY (CoreXY)** — 좌하단 (0,0), +X=우, +Y=위, 단위 mm. 절대 위치 추적 (모터 인코더).
- **Z (카메라 서보)** — `z=0`이 **선반 밀착 상태**. **`+z`는 카메라가 선반에서 멀어지는 방향**. 즉 평상시 z=0, 스냅 직전에 z를 양수로 빼고 찍은 뒤 다시 z=0으로 밀착시켜 XY 이동. 시간 적분으로 위치 추정하므로 매 부팅마다 수동 영점화 필수. 안전 한계 `[0, 80mm]`.

---

## 1. 브로커 정보

| 항목 | 값 |
|---|---|
| 호스트 | `k14s302.p.ssafy.io` |
| 포트 | `1883` |
| 인증 | username `s302` / password `1` ✅ |

---

## 2. 토픽 구조

| 토픽 | 방향 | QoS | Retain | 용도 |
|---|---|---|---|---|
| `plotter/cmd` | 백엔드 → 디바이스 | 1 | false | 명령 |
| `plotter/res` | 디바이스 → 백엔드 | 1 | false | cmd에 대한 응답 |
| `plotter/state` | 디바이스 → 백엔드 | 0 | true | 주기 상태 (TBD) |
| `plotter/event` | 디바이스 → 백엔드 | 1 | false | 비동기 이벤트 (TBD) |

> `state`, `event`는 후속 협의 사항.

---

## 3. 공통 메시지 포맷

### `plotter/cmd` (백엔드 → 디바이스)

```json
{
  "T_ID":   "<task_id, 요청 식별자>",
  "P_ID":   "<plotter_id, 디바이스 식별자>",
  "action": "<액션 이름>",
  "param":  { ... }
}
```

| 필드 | 의미 | 타입 | 설명 |
|---|---|---|---|
| `T_ID` | **task_id** | string | 요청 식별자. 응답 매칭용 |
| `P_ID` | **plotter_id** | string | 플로터 디바이스 식별자 |
| `action` | 액션 이름 | string | 아래 표 참조 |
| `param` | 액션 파라미터 | object | 액션별로 다름 |

### `plotter/res` (디바이스 → 백엔드)

응답 포맷은 **액션별로 다르며**, 공통적으로 `T_ID`를 echo함 (요청 매칭용).  
`bool` 필드 = 성공/실패 여부.  
상세 구조는 각 액션 항목(5-1 ~ 5-12) 참조.

---

## 4. Action 목록

| # | action | 설명 | param | 응답 |
|---|---|---|---|---|
| 1 | `goto_xy` | XY mm 이동 (상대) | `{dir, dist}` | `{T_ID, dir, dist, bool, data}` |
| 2 | `goto_sec` | 섹션으로 이동 (XY → Z) | `{type, num}` | `{T_ID, type, num, bool, data}` |
| 3 | `add_sec` | 섹션 등록 | TBD | TBD |
| 4 | `del_sec` | 섹션 삭제 | TBD | TBD |
| 5 | `sec_list` | 전체 섹션 조회 | TBD | TBD |
| 6 | `set_shelf` | 선반 크기 설정 | TBD | TBD |
| 7 | `stop` | 즉시 정지 | `{}` | `{T_ID, bool, data: {type, num}}` |
| 8 | `snap` | 카메라 스냅 | `{}` | `{T_ID, bool, image_name, ext}` |
| 9 | `home` | 초기 위치 (원점) | `{}` | `{T_ID, bool}` |
| 10 | `get_position` | 현재 위치 조회 | `{}` | `{T_ID, data: {p_x, p_y, p_z, bool}}` |
| 11 | `move_z` | Z 미세조정 (상대) | `{dir, dist}` | `{T_ID, dir, dist, bool, data}` |
| 12 | `z_home` | Z 영점 리셋(소프트) | `{}` | `{T_ID, bool}` |

---

## 5. 액션별 상세

### 5-1. `goto_xy` — mm 이동 (상대)

**요청 param**
```json
{
  "dir":  "<방향>",
  "dist": <숫자>
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `dir` | string | 이동 방향 (TBD: 정확한 표기 협의 필요) |
| `dist` | number | 이동 거리 (mm) |

**요청 예시**
```json
{
  "T_ID":   "task-001",
  "P_ID":   "plotter-1",
  "action": "goto_xy",
  "param":  {"dir": "+x", "dist": 100.0}
}
```

**응답**
```json
{
  "T_ID": "task-001",
  "dir":  "+x",
  "dist": 100.0,
  "bool": true,
  "data": {
    "T_ID": "task-001",
    "dir":  "+x",
    "dist": 100.0,
    "bool": true
  }
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `dir` | string | 요청 echo |
| `dist` | number | 요청 echo |
| `bool` | bool | 이동 성공 여부 |
| `data` | object | 상세 결과 (T_ID/dir/dist/bool 포함) |

> 외부 필드와 `data`의 필드 중복은 **의도된 구조** (확정).

**임베디드 매핑**
- 라우터가 `(현재 위치) + (dir × dist)` 계산 → 절대 좌표 변환
- `/plotter/cmd_xy` 토픽으로 publish

---

### 5-2. `goto_sec` — 섹션 이동

**요청 param**
```json
{
  "type": "SECTION",
  "num":  "1"
}
```

| 필드 | 타입 | 값 | 설명 |
|---|---|---|---|
| `type` | string | `"SECTION"` 고정 (현재) | 위치 카테고리. 향후 다른 타입 추가 가능 |
| `num` | string | `"1"`, `"2"`, ... | 섹션 번호 |

**요청 예시**
```json
{
  "T_ID":   "task-002",
  "P_ID":   "plotter-1",
  "action": "goto_sec",
  "param":  {"type": "SECTION", "num": "1"}
}
```

**응답**
```json
{
  "T_ID": "task-002",
  "type": "SECTION",
  "num":  "1",
  "bool": true,
  "data": {
    "T_ID": "task-002",
    "type": "SECTION",
    "num":  "1",
    "bool": true,
    "x":    100.0,
    "y":    50.0,
    "z":    20.0
  }
}
```

> goto_xy와 동일하게 외부/`data` 중복은 **의도된 구조** (확정).
> `data.x/y/z`는 실제로 이동 완료한 섹션 좌표 (mm). 디버깅용으로 echo.

**동작 (Z 자동 시퀀스)**

`goto_sec`은 등록된 섹션의 `(x, y, z)`를 다음 순서로 실행한다:

1. 현재 위치에서 섹션의 `(x, y)`로 CoreXY 이동 (절대좌표)
2. XY 도달 (±`goto_tol_mm`) + `goto_settle_s` 안정화
3. Z 서보를 `+z mm` (선반에서 멀어짐, 카메라 빼는 방향)으로 이동
4. Z 이동 예상시간(`z / z_servo.rate_mm_per_s`) 경과 후 응답

응답 발송 시점은 **Z 이동 완료 후**. 도중 timeout/stop/home 가로채기로 실패 시 `bool=false, error=<사유>`.

> ⚠️ 응답 후 `z`는 **밀착 상태로 자동 복귀하지 않는다**. 후속 XY 이동 전에 백엔드가 `move_z`로 `-z`만큼 복귀하거나 `z_home`을 호출해야 함. (자동 복귀는 follow-up; §6 TBD)

**임베디드 매핑**
- 라우터가 `type + num` → 섹션 이름 (예: `"SECTION1"` 또는 `num` 단독 등 §6에서 협의 중)
- `/section/goto` 서비스 호출 → 섹션 노드가:
  1. `/plotter/cmd_xy` publish (x, y)
  2. `/plotter/state` 폴링으로 XY 도달 + 안정화 확인
  3. `/plotter/cmd_z` (Float64) publish (+z mm)
  4. distance/rate로 계산한 Z 이동 시간 대기 후 응답

---

### 5-3 ~ 5-6. `add_sec`, `del_sec`, `sec_list`, `set_shelf`

**요청/응답**: **추후 개발 예정** (현재 Phase 범위 외, 파라미터/응답 구조 미확정).

참고용 임베디드 측 ROS 인터페이스 (현재 구현):

| action | ROS 서비스 | 필요한 필드 |
|---|---|---|
| `add_sec` | `AddSection` | name, x, y, width, height |
| `del_sec` | `RemoveSection` | name |
| `sec_list` | `ListSections` | (응답으로 전체 목록) |
| `set_shelf` | `SetShelf` | width, height |

---

### 5-7. `stop` — 즉시 정지

**요청 param**: `{}`

**요청 예시**
```json
{"T_ID": "task-007", "P_ID": "plotter-1", "action": "stop", "param": {}}
```

**응답**
```json
{
  "T_ID": "task-007",
  "bool": true,
  "data": {
    "type": "SECTION",
    "num":  "1"
  }
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `bool` | bool | 정지 성공 여부 |
| `data.type` | string | 정지 시점에 가장 가까운 섹션 타입 |
| `data.num` | string | 정지 시점에 가장 가까운 섹션 번호 |

> 정지 시 섹션 위가 아닌 임의의 mm 좌표면 **"가장 가까운 섹션"을 찾는 알고리즘** (별도 구현 예정)으로 결정. → `data`는 항상 채워서 응답.

**임베디드 매핑**: `/plotter/stop` 서비스 호출 → 양 축 모터 정지 → 현재 좌표 기준 최근접 섹션 검색 → 응답.

---

### 5-8. `snap` — 카메라 스냅 (RGB)

> **변경 (2026-05-14)**: depth 사용 안 함 (DepthAI / Depth Anything V2 모두 미사용). 응답에는 **RGB(jpeg)만** 포함.

**요청 param**: `{}`

**응답**
```json
{
  "T_ID": "task-008",
  "bool": true,
  "image_name": "20260510143022",
  "ext": "jpeg"
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `bool` | bool | 스냅 성공 여부 |
| `image_name` | string | RGB 파일 이름 (확장자 제외) — **timestamp 형식** `YYYYMMDDhhmmss` |
| `ext` | string | RGB 확장자 (`jpeg`) |

**동작 시퀀스 (이동 ↔ 스냅 한 사이클)**

snap은 이동 완료 후 호출하는 것이 전제. 한 사이클은 다음 순서로 진행:

1. **이동 명령** (`goto_xy` 또는 `goto_sec`)
2. **이동 완료 피드백** (디바이스 → 백엔드: `bool=true`)
3. **스냅 명령** (`snap`)
4. **스냅 피드백** (디바이스 → 백엔드: `image_name`, `ext`)
   - 스냅 처리 중에는 **이동 명령을 수락하지 않는다** (busy).
5. 스냅 완료 후 백엔드가 보낸 다음 명령(`home`, `goto_xy`, …)을 순서대로 처리.

> 디바이스는 **명령 들어온 대로만 움직임**. 자동 home 복귀 등 백그라운드 시퀀스는 없음.

**확정된 사항** ✅
- 파일명 형식: `YYYYMMDDhhmmss` (timestamp)
- 응답은 RGB(jpeg)만. depth 미포함.
- 스냅 처리 중 이동 명령 거부 (busy).
- 이미지 본문은 **Jetson → Device Control API HTTP multipart 업로드**로 전송 (아래 §5-8.1)

**미정 (백엔드 협의 필요)** ⚠️
- 자동 정리 정책 (현재 snapshot 폴더에 무한 누적)

**임베디드 매핑**
- `/plotter/snap` 서비스 호출 → `std_srvs/Trigger`
- `response.message`에 위 응답 JSON 인코딩
- 캡처 직후 jpeg 본문을 §5-8.1 명세대로 Device Control API에 업로드

---

### 5-8.1. 이미지 업로드 (Jetson → Device Control API)

snap이 캡처한 jpeg 본문은 MQTT가 아닌 **HTTP multipart**로 Device Control API에 직접 업로드한다. MQTT `plotter/res`의 `image_name`은 이 업로드된 파일의 식별자로 사용된다.

**요청**
```http
POST /internal/snap
Content-Type: multipart/form-data

image_name: 20260513063000
file:       <JPEG 바이너리>
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `image_name` | form field | 확장자 제외 timestamp (`YYYYMMDDhhmmss`). MQTT `snap` 응답의 `image_name`과 동일 값 |
| `file` | file part | jpeg 바이너리 본문 |

**호출 시점**
- MQTT `snap` 명령 처리 도중, jpeg 캡처 직후 → 업로드 완료 후 `plotter/res` 응답.
- 업로드 실패 시 `bool=false, error=<사유>`로 MQTT 응답.

---

### 5-9. `home` — 초기 위치 (원점)

**요청 param**: `{}`

**응답**
```json
{
  "T_ID": "task-009",
  "bool": true
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `bool` | bool | 원점 복귀 성공 여부 |

**임베디드 매핑**: `/plotter/home` 서비스 호출 → 양 축 원점 리셋.

> 현재는 soft home (메모리상 0). 실제 limit switch 기반 home은 부품 도착 후 구현 예정.

---

### 5-10. `get_position` — 현재 위치 조회

**요청 param**: `{}`

**응답**
```json
{
  "T_ID": "task-010",
  "data": {
    "p_x":  140.0,
    "p_y":  90.0,
    "p_z":  0.0,
    "bool": true
  }
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `data.p_x` | number | 현재 플로터의 X 좌표 (mm, 인코더 기반) |
| `data.p_y` | number | 현재 플로터의 Y 좌표 (mm, 인코더 기반) |
| `data.p_z` | number | 현재 Z 추정 위치 (mm, **시간 적분 추정값** — 드리프트 가능) |
| `data.bool` | bool | 위치 조회 성공/실패 여부 |

> `bool`이 `data` 안에 위치하는 것은 **의도된 구조** (확정).
> `p_z`는 인코더가 없어 시간 적분 기반 추정. `z_home`을 매 부팅마다 호출해서 영점을 맞춰야 신뢰 가능.

**임베디드 매핑**: 라우터가 캐시한 마지막 `/plotter/state` 토픽 값을 응답.

---

### 5-11. `move_z` — Z 미세조정 (상대)

카메라가 선반에 밀착된 상태(z=0) 기준으로 **카메라를 빼거나(`+z`) 다시 밀착(`-z`)** 시키는 액션. `goto_sec`이 자동으로 z를 빼는 것과 별개로, 백엔드가 임의 시점에 미세조정하거나 스냅 후 다시 밀착 복귀시키는 용도.

**요청 param**
```json
{
  "dir":  "<방향>",
  "dist": <숫자>
}
```

| 필드 | 타입 | 값 | 설명 |
|---|---|---|---|
| `dir` | string | `"+z"` 또는 `"-z"` | `+z` = 카메라를 선반에서 멀어지게(빼기), `-z` = 다시 밀착 |
| `dist` | number | mm, 양수 | 이동 거리 |

**요청 예시**
```json
{
  "T_ID":   "task-011",
  "P_ID":   "plotter-1",
  "action": "move_z",
  "param":  {"dir": "+z", "dist": 15.0}
}
```

**응답**
```json
{
  "T_ID": "task-011",
  "dir":  "+z",
  "dist": 15.0,
  "bool": true,
  "data": {
    "T_ID": "task-011",
    "dir":  "+z",
    "dist": 15.0,
    "bool": true
  }
}
```

> `goto_xy`와 동일 구조 (외부/`data` 중복은 의도).

**실패 조건 (bool=false + error 필드)**
- `dist <= 0` → `error: "dist must be positive"`
- 추정 위치 + delta가 `[0, 80mm]` 안전 한계 밖 → `error: "z out of [0,80]mm"`
- Z 서보가 attached/rate 설정되지 않음 → `error: "z servo not ready"`
- 타임아웃 → `error: "timeout"`

**응답 시점**: Z 이동 예상시간(`dist / z_servo.rate_mm_per_s`) 경과 후. 펌웨어가 `Z_MOVE` 명령 후 자동 정지하므로 시간 기반.

**임베디드 매핑**
- 라우터가 `dir`을 부호로, `dist`를 절댓값으로 풀어 signed delta mm 계산
- `/plotter/cmd_z` (std_msgs/Float64) publish
- distance/rate 기반 대기 후 응답

---

### 5-12. `z_home` — Z 영점 리셋 (소프트)

현재 Z 위치를 0(밀착)으로 강제 선언. 실제 모터는 움직이지 않고 추정 위치만 0으로 리셋. **매 부팅 직후 카메라를 손으로 선반에 밀착시킨 다음 호출하는 캘리브 단계**.

**요청 param**: `{}`

**요청 예시**
```json
{"T_ID": "task-012", "P_ID": "plotter-1", "action": "z_home", "param": {}}
```

**응답**
```json
{
  "T_ID": "task-012",
  "bool": true
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `bool` | bool | 리셋 성공 여부 |

**임베디드 매핑**: `/plotter/z_home` 서비스 호출 → 펌웨어 `Z_HOME` (z_est_mm=0).

> 주의: 펌웨어 Z는 인코더 없이 시간 적분 추정이라, 카메라가 실제로 선반에 밀착돼 있을 때만 호출해야 의미 있음.

---

## 6. 백엔드 협의 필요 항목 (TBD)

### 메시지 포맷
- [x] T_ID = task_id ✅
- [x] P_ID = plotter_id ✅
- [x] 응답 외부/data 필드 중복(1, 2번) → 의도된 구조 ✅
- [x] `get_position`의 `bool`이 `data` 안에 위치 → 의도된 구조 ✅
- [x] `snap` 응답의 `BOOL` → `bool` (오타) ✅
- [x] `snap` 영문 키 (`image_name`, `ext`) ✅

### Action 파라미터 / 응답
- [ ] **`goto_xy.dir`** — 표기 방식 ("x"/"y" + 부호 dist? 아니면 "+x"/"-x"/"+y"/"-y"?)
- [ ] **`goto_xy.dist`** — 음수 허용 여부
- [ ] **상대 vs 절대 이동** — 누적 오차 방지 위해 절대 좌표 액션도 필요한지
- [ ] **`goto_sec` 섹션 식별자 결합** — `"SECTION" + "1"` → `"SECTION1"`? 아니면 num 단독 사용?
- [ ] **`type`이 "SECTION" 외 다른 값** 추가 예정인지
- [x] **`goto_sec`가 등록된 z만큼 카메라 자동 빼기** — XY→Z 순차 실행으로 결정 ✅
- [ ] **`goto_sec` 응답 후 Z 자동 복귀** — 현재 미구현. 다음 XY 이동 전 `move_z -z` 또는 `z_home`을 백엔드가 명시 호출. 자동 복귀로 갈지 follow-up
- [x] **`move_z.dir`** — `"+z"`/`"-z"`로 `goto_xy.dir`과 동형 채택 ✅
- [ ] **`move_z.dist`** — 음수 허용 여부 (현재 양수만, 부호는 dir로)
- [x] **`stop.data` (type/num)** — 가까운 섹션 알고리즘으로 항상 채워서 응답 ✅
- [x] **`snap` 파일명 규칙** — `YYYYMMDDhhmmss` timestamp 사용 ✅
- [x] **`snap` 응답** — RGB(jpeg)만 포함, depth 미사용 ✅
- [x] **`get_position.data.p_z` 신뢰도** — 현행 유지. 응답에 그대로 포함(드리프트 주의는 백엔드 책임) ✅
- [x] **`z_home` 부팅 시 자동 호출** — 수동 호출 유지 (캘리브 후 백엔드/오퍼레이터가 트리거) ✅
- [x] **`snap` 이미지 본문 전송 방식** — Jetson → Device Control API `POST /internal/snap` (multipart) ✅
- [ ] **`add_sec` / `del_sec` / `sec_list` / `set_shelf`** — **추후 개발 예정** (현재 Phase 범위 외)

### 운영
- [x] **인증** — username `s302` / password `1` ✅
- [ ] **state 주기 publish** 필요 여부, 주기
- [ ] **event 토픽** 사용 여부 (도착/에러 알림 등)
- [ ] **`plotter/res` vs `plotter/status`** — 기존 plotter_mqtt 노드의 pub_topic 기본값이 `plotter/status`인데 API는 `plotter/res`. 둘 중 하나로 통일 필요. 임베디드 측은 launch에서 `plotter/res`로 override 가능.
- [ ] **snapshot 자동 정리 정책** — 현재 `plotter_camera/snapshot/` 무한정 누적. 디스크 관리 정책 미정.

---

## 7. 변경 이력

| 날짜 | 변경 내용 |
|---|---|
| 2026-04-30 | 초안 작성 — action 10개 정의 |
| 2026-04-30 | T_ID = task_id, P_ID = plotter_id 확정 |
| 2026-04-30 | `goto_sec.type = "SECTION"`, `num = "1"` 형식 확정 |
| 2026-04-30 | 응답(`plotter/res`) JSON 구조 추가 (action 1, 2, 7, 8, 9, 10) |
| 2026-04-30 | 응답 모호점 정리: 1/2번 중복 의도 확정, 8번 `BOOL`→`bool` 오타, 10번 `bool` 위치 의도, snap 영문 키 확정, stop은 최근접 섹션 알고리즘 사용 |
| 2026-05-10 | **snap 변경**: depth는 OAK-D 하드웨어가 아닌 **Depth Anything V2 (AI)** 사용 |
| 2026-05-10 | snap 파일명 규칙 = `YYYYMMDDhhmmss` (timestamp) 확정 |
| 2026-05-10 | snap 응답에 RGB + Depth 둘 다 포함 (`image_name`/`depth_name`) 확정 |
| 2026-05-10 | snap 이미지 본문 전송 방식 / 자동 정리 정책 / 인증 / state·event 등 TBD 유지 |
| 2026-05-10 | **`plotter_mqtt_router_node` 구현 완료** — Phase 3-A 5개 액션 라우팅 (`home`, `stop`, `get_position`, `goto_xy`, `snap`) |
| 2026-05-10 | `goto_xy.dir` 일단 `"+x"/"-x"/"+y"/"-y"` 형식으로 구현. 백엔드 응답 다르면 라우터 1줄 수정 |
| 2026-05-10 | `goto_xy` 도착 대기 미구현 — 즉시 `bool=true` 응답. 향후 state 추적으로 도착 확인 추가 예정 |
| 2026-05-10 | `stop.data.type/num` 최근접 섹션 검색 stub — 현재 항상 `("SECTION", "1")` 응답 |
| 2026-05-13 | `goto_xy` 도착 대기 구현 ✅ — state 폴링 + `goto_settle_s` 안정화 후 응답 |
| 2026-05-13 | **Z축 추가** — 좌표계 §에 Z 방향 정의(`+z`=카메라 빠짐, z=0=밀착), `goto_sec`이 등록된 z만큼 카메라 자동 빼기로 명세 보강 |
| 2026-05-13 | **새 액션 추가** — `move_z` (5-11, Z 미세조정), `z_home` (5-12, Z 소프트 영점). `get_position.data`에 `p_z` 추가 |
| 2026-05-13 | `goto_sec` Z 자동 복귀는 미구현 — 백엔드가 `move_z -z` 또는 `z_home`을 후속 호출 |
| 2026-05-14 | **`snap` depth 제거** — DepthAI / Depth Anything V2 모두 미사용. 응답은 RGB(jpeg)만 (`image_name`, `ext`) |
| 2026-05-14 | `snap` 동작 시퀀스 명시 — 이동→이동완료피드백→snap→snap피드백 한 사이클. 스냅 중 이동 명령 거부 (busy). 디바이스는 명령대로만 움직임(자동 home 등 없음) |
| 2026-05-14 | **MQTT 인증 확정** — username `s302` / password `1` |
| 2026-05-14 | **LWT 항목 제거** — 사용 안 함 |
| 2026-05-14 | `get_position.data.p_z` 현행 유지 확정 — 응답에 그대로 포함, 드리프트 주의는 백엔드 책임 |
| 2026-05-14 | `z_home` 부팅 시 수동 호출 유지 확정 — 자동 호출 안 함 |
| 2026-05-14 | `add_sec` / `del_sec` / `sec_list` / `set_shelf` — **추후 개발 예정** 명시 (현재 Phase 범위 외) |
| 2026-05-14 | **`plotter_ai_depth` 패키지 삭제** — depth 사용 안 함. OAK-D도 RGB-only 파이프라인으로 전환 (`config/camera.yaml` `i_pipeline_type: RGB`) |
| 2026-05-14 | **§5-8.1 추가** — 이미지 본문 전송 방식 확정: Jetson → Device Control API `POST /internal/snap` (multipart, `image_name` + `file`) |
