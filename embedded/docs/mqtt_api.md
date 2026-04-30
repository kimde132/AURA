# Plotter MQTT API 명세서

> 백엔드 ↔ 임베디드(plotter) 사이 MQTT 통신 규약.  
> 최종 업데이트: 2026-04-30

---

## 1. 브로커 정보

| 항목 | 값 |
|---|---|
| 호스트 | `k14s302.p.ssafy.io` |
| 포트 | `1883` |
| 인증 | TBD (필요 시 username/password 협의) |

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
상세 구조는 각 액션 항목(5-1 ~ 5-10) 참조.

---

## 4. Action 목록

| # | action | 설명 | param | 응답 |
|---|---|---|---|---|
| 1 | `goto_xy` | mm 이동 (상대) | `{dir, dist}` | `{T_ID, dir, dist, bool, data}` |
| 2 | `goto_sec` | 섹션 이동 | `{type, num}` | `{T_ID, type, num, bool, data}` |
| 3 | `add_sec` | 섹션 등록 | TBD | TBD |
| 4 | `del_sec` | 섹션 삭제 | TBD | TBD |
| 5 | `sec_list` | 전체 섹션 조회 | TBD | TBD |
| 6 | `set_shelf` | 선반 크기 설정 | TBD | TBD |
| 7 | `stop` | 즉시 정지 | `{}` | `{T_ID, bool, data: {type, num}}` |
| 8 | `snap` | 카메라 스냅 | `{}` | `{T_ID, bool, image_name, ext}` |
| 9 | `home` | 초기 위치 (원점) | `{}` | `{T_ID, bool}` |
| 10 | `get_position` | 현재 위치 조회 | `{}` | `{T_ID, data: {p_x, p_y, bool}}` |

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
    "bool": true
  }
}
```

> goto_xy와 동일하게 외부/`data` 중복은 **의도된 구조** (확정).

**임베디드 매핑**
- 라우터가 `type + num` → 섹션 식별자 결합 (예: `"SECTION1"` 또는 `num`만 사용)
- `/section/goto` 서비스 호출 → `/plotter/cmd_xy`로 중심 좌표 publish

---

### 5-3 ~ 5-6. `add_sec`, `del_sec`, `sec_list`, `set_shelf`

**요청/응답**: 백엔드와 추가 협의 필요.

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

### 5-8. `snap` — 카메라 스냅

**요청 param**: `{}`

**응답**
```json
{
  "T_ID": "task-008",
  "bool": true,
  "image_name": "image_005",
  "ext": "jpg"
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `bool` | bool | 스냅 성공 여부 |
| `image_name` | string | 저장된 이미지 파일 이름 (확장자 제외, 예: `image_005`) |
| `ext` | string | 확장자 (예: `jpg`) |

> ⚠️ 추가 확인 필요:
> - **depth 이미지 처리**: 현재 plotter_camera는 `image_NNN.jpg` + `image_NNN_depth.png` + `image_NNN_depth_vis.png` 3개 파일 저장. RGB만 응답할지, depth도 같이 알려줄지 확인 필요
> - **이미지 본문 전송 여부**: 파일 경로/이름만 보낼지, base64로 본문도 보낼지

**임베디드 매핑**: 현재 `snap.py`는 일회성 스크립트 → **상시 노드로 변경하고 트리거 토픽 구독 필요** (구현 예정).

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
    "bool": true
  }
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `T_ID` | string | 요청과 동일 |
| `data.p_x` | number | 현재 플로터의 X 좌표 (mm) |
| `data.p_y` | number | 현재 플로터의 Y 좌표 (mm) |
| `data.bool` | bool | 위치 조회 성공/실패 여부 |

> `bool`이 `data` 안에 위치하는 것은 **의도된 구조** (확정).

**임베디드 매핑**: 라우터가 캐시한 마지막 `/plotter/state` 토픽 값을 응답.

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
- [x] **`stop.data` (type/num)** — 가까운 섹션 알고리즘으로 항상 채워서 응답 ✅
- [ ] **`snap` depth 이미지** 정보 응답 포함 여부
- [ ] **`snap` 이미지 본문 전송 방식** — 파일 경로? base64? URL?
- [ ] **`add_sec` / `del_sec` / `sec_list` / `set_shelf` 파라미터 + 응답 확정**

### 운영
- [ ] **인증** — 브로커 username/password? 인증서?
- [ ] **state 주기 publish** 필요 여부, 주기
- [ ] **event 토픽** 사용 여부 (도착/에러 알림 등)
- [ ] **LWT** (online/offline 알림) 사용 여부

---

## 7. 변경 이력

| 날짜 | 변경 내용 |
|---|---|
| 2026-04-30 | 초안 작성 — action 10개 정의 |
| 2026-04-30 | T_ID = task_id, P_ID = plotter_id 확정 |
| 2026-04-30 | `goto_sec.type = "SECTION"`, `num = "1"` 형식 확정 |
| 2026-04-30 | 응답(`plotter/res`) JSON 구조 추가 (action 1, 2, 7, 8, 9, 10) |
| 2026-04-30 | 응답 모호점 정리: 1/2번 중복 의도 확정, 8번 `BOOL`→`bool` 오타, 10번 `bool` 위치 의도, snap 영문 키 확정, stop은 최근접 섹션 알고리즘 사용 |
