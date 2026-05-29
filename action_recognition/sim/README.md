# action_recognition/sim — 가상 시연 시뮬레이터

> 실 action_recognition/플로터 ROS/SSS 없이 BE/DCA 실 코드 흐름을 그대로 통과시키는 시뮬레이터.
> 설계: [`docs/plan/virtual_demo_simulators.md`](../../docs/plan/virtual_demo_simulators.md)

> ⚠️ **2026-05-24 변경**: SimPage(`#/sim`) 의 ▶ Play 자동 시연은 `person_simulator` 를
> 우회하고 DCA endpoint (`/event/access`, `/scan-queue`) 를 *직접* 호출하도록 바뀜.
> 이유: production vision pipeline 은 각 이벤트를 독립 발사하는데 `person_simulator`
> 의 4단계 묶음(ENTER→dwell→EXIT→scan-queue)은 inbound 호출이 ENTER↔EXIT 사이에
> 끼어들 수 없음. SimPage 가 vision 역할을 직접 수행해서 production 호출 순서를
> 정확히 모사함. 본 `person_simulator` 는 standalone CLI / HTTP 도구로만 사용 — sim
> 시연 외 백엔드 단독 검증·디버깅 시 유용.

## 구성

| 파일 | 역할 | 상태 |
|---|---|---|
| `spec.json` | 디지털 트윈용 plotter spec | ✅ 완료 (Phase ⑥) |
| `person_simulator.py` | standalone CLI/HTTP — DCA `/event/access`·`/scan-queue` 4단계 묶음 호출 | ✅ Phase B (SimPage 와 분리) |
| `plotter_simulator.py` (예정) | 플로터 MQTT subscribe/publish + SSS HTTP 응답 | 🟡 Phase C·D |

## 사용 (Person Simulator)

### CLI one-shot

```bash
# vision venv 활성 후
cd action_recognition/sim
python person_simulator.py --section 1 --dca-url http://localhost:8801
```

기본 흐름 (4단계, 약 4초) — production 순서 (ENTER → EXIT → scan-queue):
1. `POST /event/access {event_type:"PLOTTER_ENTER"}`  (YOLO+pose 진입 감지)
2. dwell 2초 (사람이 zone 안에서 박스 픽업)
3. `POST /event/access {event_type:"PLOTTER_EXIT"}`   (YOLO+pose 이탈 감지)
4. post_exit 1.5초 (관절 분석 compute lag 모사) → `POST /scan-queue {sections:[1]}`

> 실제 vision 에선 ENTER/EXIT 가 빠른 YOLO+pose 로 즉시 발사되고, scan-queue 는
> 관절 분석 compute 가 무거워 두 이벤트가 *모두 끝난 뒤* 늦게 도착함. simulator 도
> 이 순서를 정확히 모사 — DCA queue+drain edge-case 경로 발동 안 함.

### HTTP server (FE trigger)

```bash
pip install fastapi uvicorn   # 1회
python person_simulator.py serve --port 9100
```

FE 또는 curl 로 trigger:

```bash
curl -X POST http://localhost:9100/sim/run \
  -H "Content-Type: application/json" \
  -d '{"section_id": 1}'
```

응답 `{"status":"triggered"}` — background 로 4단계 실행. health check: `GET /sim/health`.

## 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--dca-url` | `http://localhost:8801` | DCA endpoint (Windows 로컬 default) |
| `--plotter-id` | `plotter-001` | sections.yaml 의 plotter ID 와 정합 |
| `--camera-id` | `camera-001` | 고정 카메라 ID (camera_roi_mappings 정합) |
| `--section` | `1` | scan-queue 발사할 section_id |
| `--dwell` | `2.0` | ENTER → EXIT 사이 (사람이 zone 안에 머무는 시간, 초) |
| `--post-exit` | `1.5` | EXIT → scan-queue 사이 (관절 분석 compute lag 모사, 초) |

## 사전 조건

- BE 가 `localhost:8000` 에 떠 있어야 (DCA 가 BE 로 forward)
- DCA 가 `localhost:8801` 에 떠 있어야
- Mongo/MySQL/Mosquitto/Redis 가 떠 있어야 (`bash infra/up.sh`)
- 또는 운영 EC2 (`--dca-url https://your-domain.example.com` 같이 override)

## 흐름 검증

simulator 실행 후 backend 로그 확인:

```bash
# backend uvicorn 띄운 터미널 — 다음 메시지 떠야 정상
# ...processing scan result for scan_id=...
# ...alerts check for section_id=1...
```

또는 BE API 직접 조회:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" -d '{"username":"admin","password":"admin"}' \
  | jq -r '.data.access_token')
curl http://localhost:8000/api/v1/alerts -H "Authorization: Bearer $TOKEN"
```

## 향후 (Phase C 이후)

- Phase C: plotter MQTT simulator — DCA 의 goto/snap 명령 받아서 가상 응답
- Phase D: SSS HTTP simulator — DCA 의 `/analyze/overview` 호출 받음 (현재는 `SSS_DEMO_STUB` 으로 우회)
- ~~Phase E·F: FE 디지털 트윈 ↔ simulator trigger 연결 (▶ Play 버튼이 본 `/sim/run` 호출)~~
  - 2026-05-24 변경: SimPage 가 DCA 직접 호출하는 path 로 전환 → `/sim/run` 호출 안 함

## 관련 문서

- [`docs/plan/virtual_demo_simulators.md`](../../docs/plan/virtual_demo_simulators.md) — 전체 design
- [`action_recognition/api/device_control.py`](../api/device_control.py) — 실 action_recognition 의 DCA 호출 코드 (simulator 가 흉내내는 대상)
- [`docs/api/dca/http_api.md`](../../docs/api/dca/http_api.md) — DCA HTTP 컨트랙트
- [`docs/runbooks/local_setup.md`](../../docs/runbooks/local_setup.md) — 로컬 셋업 (BE/DCA 띄우는 절차)
