# 인원 감지 기반 플로터 동작 제어 — 큐 메커니즘 설명서

> 대상 독자: DCA 신규 기여자, AI팀 연동 담당자
> 최종 업데이트: 2026-05-19 (ADR-047 반영: Redis 제거, asyncio in-memory 단일화)

---

## 1. 왜 이 문서가 필요한가

DCA는 플로터를 제어하는 서버입니다. 플로터가 동작 중에 사람이 선반 앞에 오면 충돌 위험이 있습니다.
이를 막기 위해 AI 서버(고정 카메라)로부터 인원 감지 이벤트를 받아 **플로터 이동 명령을 대기시키는 큐 메커니즘**이 구현되어 있습니다.

이 문서는 그 동작 원리를 설명합니다. API 명세(엔드포인트, Request/Response 스펙)는 `dca_http_api.md`를 참조하세요.

---

## 2. 전체 구조

```
[AI 서버]                       [DCA]                        [Jetson/플로터]
  │                              │
  │  POST /event/access           │
  │  PLOTTER_ENTER ──────────►   │  person_count += N
  │                              │  (asyncio in-memory dict)
  │                              │
[대시보드(FE) / 외부 클라이언트] │
  │  POST /set-position           │
  │  POST /move        ──────►   │  person_count > 0?
  │  POST /shot-image             │  ├─ YES → asyncio.Queue 대기
  │                              │  └─ NO  → 즉시 MQTT 발행 ──────────► [Jetson]
  │                              │
[AI 서버]                        │
  │  POST /event/access           │
  │  PLOTTER_EXIT ──────────►    │  person_count = 0
  │                              │  → 큐 drain (순차 실행) ────────────► [Jetson]
```

> DCA 주도 스캔 루프(`POST /scan-queue`)는 동일한 큐 게이팅을 거치지만 별도 경로다(ADR-039 참고).

**핵심 원칙**: 플로터가 물리적으로 이동하는 명령은 사람이 없을 때만 실행됩니다.

---

## 3. person_count 캐시

### 저장소

- **asyncio in-memory dict**: `QueueService._counts: dict[plotter_id, int]` (ADR-047)
- DCA가 단일 프로세스이므로 외부 캐시(Redis 등)를 두지 않습니다.
- 프로세스 재시작 시 캐시는 초기화됩니다.

### 관련 코드

```
app/services/queue_service.py
  get_person_count(plotter_id)  → self._counts.get(plotter_id, 0)
  set_person_count(plotter_id, count)  → self._counts[plotter_id] = count
```

### 주의사항

- DCA 시작 직후에는 캐시가 비어있어 `get_person_count()`는 **0**을 반환합니다.
- 즉 AI팀이 연동 전에는 person_count가 항상 0 → 모든 요청이 즉시 실행됩니다.
- AI팀 연동 후 처음으로 `PLOTTER_ENTER`가 수신되면 그때부터 큐 게이팅이 활성화됩니다.
- DCA 재시작 시 캐시가 사라지므로 AI 서버가 현재 상태를 다시 전송해야 큐가 정확해집니다.

---

## 4. 이벤트 수신 흐름

AI 서버는 `POST /event/access`로 인원 감지 이벤트를 전송합니다.

### 4-1. PLOTTER_ENTER (사람이 선반 앞에 들어옴)

```
AI 서버 → POST /event/access
  {
    "event_type": "PLOTTER_ENTER",
    "plotter_id": "plotter-1",
    "current_person_count": 1,
    ...
  }
```

DCA 처리:

```
motion_service.handle_event()
  └─ queue_service.set_person_count("plotter-1", 1)
     → _counts["plotter-1"] = 1
  (drain_queue 호출 안 함 — ENTER는 큐 재개 안 함)
```

이후 외부 클라이언트(대시보드 등)로부터 `/move`, `/set-position`, `/shot-image` 요청이 오면 큐에 쌓입니다.

### 4-2. PLOTTER_EXIT (사람이 선반 앞에서 나감)

```
AI 서버 → POST /event/access
  {
    "event_type": "PLOTTER_EXIT",
    "plotter_id": "plotter-1",
    "current_person_count": 0,
    ...
  }
```

DCA 처리:

```
motion_service.handle_event()
  └─ queue_service.set_person_count("plotter-1", 0)
     → _counts["plotter-1"] = 0
  └─ (current_count == 0) → queue_service.drain_queue("plotter-1")
     → 큐에 쌓인 요청을 순서대로 실행
     → 각 요청의 HTTP 응답이 비로소 호출자(대시보드 등)에게 반환됨
```

### 4-3. current_person_count 값 의미

DCA는 `current_person_count` 값을 **그대로** in-memory dict에 씁니다. 증감 계산은 AI 서버가 담당합니다.

| current_person_count | DCA 동작 |
|---------------------|---------|
| 1 이상 | 큐 대기 상태 유지 |
| 0 (EXIT 이벤트와 함께) | 큐 drain 시작 |
| 0이지만 ENTER 이벤트 | drain 안 함 (EXIT만 drain 트리거) |

---

## 5. 큐 게이팅 메커니즘

### 5-1. enqueue_or_execute() 흐름

큐 게이팅 대상 엔드포인트는 모두 `queue_service.enqueue_or_execute(plotter_id, action_fn)`을 거칩니다.

```python
# 개념적 흐름 (app/services/queue_service.py)

async def enqueue_or_execute(plotter_id, action_fn, section_id=None):
    count = await get_person_count(plotter_id)

    if count == 0:
        return await action_fn()          # 즉시 실행, HTTP 응답 반환

    fut = loop.create_future()
    queue.put((section_id, action_fn, fut))  # 큐에 등록 (section_id는 운영 로그 가시화용)

    # TOCTOU 방어: put 직후 count 재확인
    if await get_person_count(plotter_id) == 0:
        await drain_queue(plotter_id)     # 이미 0이면 즉시 drain

    return await fut                      # HTTP 요청은 여기서 블로킹 대기
```

SSS의 HTTP 요청은 큐에 넣는 순간부터 `fut`이 resolve될 때까지 **응답을 받지 못하고 대기**합니다.
PLOTTER_EXIT가 도착해 drain이 완료되면 그제야 SSS가 응답을 받습니다.

### 5-2. drain_queue() 흐름

```python
# 개념적 흐름 (app/services/queue_service.py)

async def drain_queue(plotter_id):
    while not queue.empty():
        section_id, action_fn, fut = queue.get_nowait()

        # drain 도중 새 PLOTTER_ENTER가 오면 즉시 중단
        count = await get_person_count(plotter_id)
        if count > 0:
            queue.put((section_id, action_fn, fut))  # 꺼낸 항목 복원
            break                                    # 다음 PLOTTER_EXIT 때 재개

        result = await action_fn()        # 실제 MQTT 발행
        fut.set_result(result)            # SSS HTTP 응답 반환
```

### 5-3. 엔드포인트별 큐 정책 요약

| 엔드포인트 | 큐 게이팅 | 이유 |
|-----------|---------|------|
| `POST /move` | ✅ | XY 물리 이동 — 충돌 위험 |
| `POST /shot-image` | ✅ | snap 전 goto_sec 이동 포함 |
| `POST /set-position` | ✅ | XY 물리 이동 — 충돌 위험 |
| `POST /stop` | ❌ | 최우선 긴급 명령. 사람이 있어도 즉시 실행 필요 |
| `POST /move-z` | ❌ | SSS retry 내부 보조 액션. Z축만 이동 (선반 충돌 위험 낮음) |
| `GET /get-position` | ❌ | 조회 전용. 물리 동작 없음 |

---

## 6. 엣지 케이스

### 6-1. PLOTTER_ENTER 연속 2회, EXIT 없음

```
ENTER (count=1) → person_count = 1
ENTER (count=2) → person_count = 2  ← 덮어씀
```

큐는 PLOTTER_EXIT + count==0 전까지 계속 블로킹됩니다.
사람이 몇 명이든 count가 0이 되기 전까지 drain은 실행되지 않습니다.

### 6-2. EXIT 수신했으나 count가 0이 아님

```
EXIT (count=1) → person_count = 1 → drain 안 함
```

`drain_queue`는 EXIT 이벤트라도 `current_person_count == 0`일 때만 호출됩니다.
한 명이 나갔어도 아직 한 명이 남아있으면 대기 유지.

### 6-3. drain 중 새 PLOTTER_ENTER 수신

drain이 실행 중인 상태에서 새 ENTER 이벤트가 오면:

1. ENTER 처리: `person_count = N` (in-memory dict)
2. drain: 다음 항목 실행 전 person_count 재확인 → N > 0 → 현재 항목 큐에 복원 후 중단
3. 다음 EXIT 이벤트가 올 때 drain 재개

이 구간에서 이미 실행된 항목은 완료, 복원된 항목부터 다음 EXIT 때 재개됩니다.

### 6-4. TOCTOU (time-of-check-to-time-of-use) 경쟁 조건

`get_person_count` 확인(①)과 `queue.put`(②) 사이에 PLOTTER_EXIT + drain이 실행될 수 있습니다.
이 경우 drain은 빈 큐를 보고 종료하고, put 이후 항목은 영구 대기 상태가 됩니다.

**해결**: `queue.put` 직후 person_count를 재확인합니다.

```python
await queue.put((section_id, action_fn, fut))

# put 직후 재확인 — 이미 0이면 drain 즉시 호출
if await get_person_count(plotter_id) == 0:
    await drain_queue(plotter_id)
```

---

## 7. Mock 모드와 Real 모드 차이

| 항목 | Mock 모드 (`DEVICE_MOCK_MODE=true`) | Real 모드 |
|------|-------------------------------------|---------|
| person_count 캐시 | asyncio dict (`_counts`) | 동일 (ADR-047: 외부 캐시 없음) |
| MQTT 발행 | `MqttPublisherMock` (로그만 기록) | `MqttPublisherReal` (Mosquitto 브로커) |
| Jetson 응답 | `JetsonClientMock` (즉시 가짜 응답) | `JetsonClientReal` (MQTT plotter/res 대기) |
| 큐 동작 | 동일 (`asyncio.Queue` 동일하게 작동) | 동일 |

Mock 모드에서도 큐 게이팅 로직은 완전히 동일하게 동작합니다.
`POST /event/access`로 PLOTTER_ENTER를 보내면 큐 대기가 실제로 걸립니다.

---

## 8. AI팀 연동 체크리스트

AI 서버가 `POST /event/access`를 올바르게 전송하려면 아래 항목을 확인하세요.

### 8-1. 필수 필드

```json
{
  "event_type":           "PLOTTER_ENTER",
  "camera_id":            "camera-001",
  "plotter_id":           "plotter-001",
  "current_person_count": 1,
  "timestamp":            "2026-05-16T10:30:00+09:00"
}
```

| 필드 | 주의사항 |
|------|---------|
| `event_type` | `PLOTTER_ENTER` 또는 `PLOTTER_EXIT` 중 하나. 대소문자 구분 |
| `plotter_id` | DCA `MQTT_PLOTTER_ID` 환경변수와 일치해야 함. 기본값: `"plotter-1"` |
| `current_person_count` | **현재 감지 인원 수**. 증감이 아닌 절댓값. AI 서버가 직접 계산해서 전송 |
| `timestamp` | ISO 8601 형식 필수 |

### 8-2. PLOTTER_ENTER/EXIT 전송 시점

```
[사람 진입 감지]
  → PLOTTER_ENTER (current_person_count = 현재 감지 인원 수)

[사람 퇴장 감지]
  → PLOTTER_EXIT (current_person_count = 남은 인원 수)
  (마지막 1명이 나가면 current_person_count = 0)
```

> DCA는 `current_person_count == 0`인 EXIT 이벤트가 왔을 때 큐를 실행합니다.
> 따라서 마지막 사람이 나갈 때 count=0인 PLOTTER_EXIT를 반드시 전송해야 합니다.

### 8-3. 빠른 검증 방법 (curl)

```bash
# 사람 진입 시뮬레이션
curl -X POST http://localhost:8001/event/access \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "PLOTTER_ENTER",
    "camera_id": "camera-001",
    "plotter_id": "plotter-1",
    "current_person_count": 1,
    "timestamp": "2026-05-16T10:00:00+09:00"
  }'
# 응답: {"accepted": true}

# 이 시점에서 /set-position, /move, /shot-image 요청은 대기 상태

# 사람 퇴장 시뮬레이션 (큐 drain 트리거)
curl -X POST http://localhost:8001/event/access \
  -H "Content-Type: application/json" \
  -d '{
    "event_type": "PLOTTER_EXIT",
    "camera_id": "camera-001",
    "plotter_id": "plotter-1",
    "current_person_count": 0,
    "timestamp": "2026-05-16T10:01:00+09:00"
  }'
# 응답: {"accepted": true}  ← 이 시점에 대기 중이던 요청들이 순차 실행됨
```

### 8-4. plotter_id 확인 방법

```bash
# DCA 설정 확인
curl http://localhost:8001/
# 응답: {"status": "ok", "mode": "live"}

# .env 파일에서 직접 확인
cat .env | grep MQTT_PLOTTER_ID
```

---

## 9. 관련 소스 파일

| 파일 | 역할 |
|------|------|
| `app/services/queue_service.py` | person_count 캐시(asyncio dict) + asyncio.Queue 관리 |
| `app/services/motion_service.py` | `handle_event()` — ENTER/EXIT 처리, drain 트리거 |
| `app/api/v1/motion.py` | `POST /event/access` 핸들러 |
| `app/api/v1/plotter.py` | `/move`, `/set-position`, `/shot-image` — enqueue_or_execute 경유 |
| `app/api/v1/scan_queue.py` | `POST /scan-queue` — DCA 주도 스캔 루프 (ADR-039) |
| `app/core/config.py` | `MQTT_PLOTTER_ID` 등 설정 |

---

## 10. 자주 묻는 질문

**Q. AI팀 연동 전에도 DCA가 동작하나요?**
네. in-memory dict에 값이 없으면 0으로 간주하여 모든 요청이 즉시 실행됩니다.

**Q. 외부 클라이언트(대시보드 등) 요청이 얼마나 오래 대기할 수 있나요?**
asyncio.Queue 자체에 타임아웃은 없습니다. PLOTTER_EXIT가 올 때까지 대기합니다.
호출 측에서 HTTP 타임아웃을 설정했다면 그 시간이 지나면 연결이 끊깁니다.

**Q. PLOTTER_EXIT 없이 DCA가 재시작되면 큐는 어떻게 되나요?**
재시작 시 asyncio.Queue와 person_count 캐시(in-memory dict) 모두 초기화됩니다.
따라서 재시작 후 AI 서버가 현재 person_count를 담은 이벤트를 다시 전송해야 정확한 상태가 됩니다.

**Q. HTTP 요청이 큐 대기 중 타임아웃 나면 어떻게 되나요?**
호출자 연결이 끊겨도 Future는 resolve되지 않은 채 남습니다. 이후 drain 시 `action_fn` 실행은 되지만 응답을 받을 곳이 없습니다. 호출 측 HTTP 타임아웃 설정을 충분히 길게 잡거나, 추후 Future orphan 처리 로직 추가가 필요합니다.

**Q. 큐 게이팅 없이 테스트하고 싶으면요?**
PLOTTER_EXIT count=0 이벤트를 전송하면 됩니다.
```bash
curl -X POST http://localhost:8001/event/access \
  -H "Content-Type: application/json" \
  -d '{"event_type":"PLOTTER_EXIT","camera_id":"camera-001","plotter_id":"plotter-1","current_person_count":0,"timestamp":"2026-05-19T10:00:00+09:00"}'
```
또는 DCA를 재시작해 캐시를 비우는 방법도 가능합니다.
