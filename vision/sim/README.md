# vision/sim — 가상 시연 시뮬레이터

> 실 vision/플로터 ROS/SSS 없이 BE/DCA 실 코드 흐름을 그대로 통과시키는 시뮬레이터.
> 설계: [`docs/plan/virtual_demo_simulators.md`](../../docs/plan/virtual_demo_simulators.md)

## 구성

| 파일 | 역할 | 상태 |
|---|---|---|
| `spec.json` | 디지털 트윈용 plotter spec | ✅ 완료 (Phase ⑥) |
| `person_simulator.py` | 사람 측 simulator — DCA `/event/access`·`/scan-queue` HTTP 실 호출 | ✅ Phase B |
| `plotter_simulator.py` (예정) | 플로터 MQTT subscribe/publish + SSS HTTP 응답 | 🟡 Phase C·D |

## 사용 (Person Simulator)

### CLI one-shot

```bash
# vision venv 활성 후
cd vision/sim
python person_simulator.py --section 1 --dca-url http://localhost:8801
```

기본 흐름 (4단계, 약 4초):
1. `POST /event/access {event_type:"PLOTTER_ENTER"}`
2. dwell 2초 (APPROACH_CONFIRMED 시뮬)
3. `POST /scan-queue {sections:[1]}`
4. `POST /event/access {event_type:"PLOTTER_EXIT"}`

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
| `--dwell` | `2.0` | APPROACH_CONFIRMED 후 dwell (초) |
| `--post-pick` | `1.5` | scan-queue 후 PLOTTER_EXIT 까지 대기 (초) |

## 사전 조건

- BE 가 `localhost:8000` 에 떠 있어야 (DCA 가 BE 로 forward)
- DCA 가 `localhost:8801` 에 떠 있어야
- Mongo/MySQL/Mosquitto/Redis 가 떠 있어야 (`bash infra/up.sh`)
- 또는 운영 EC2 (`--dca-url https://k14s302.p.ssafy.io` 같이 override)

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
- Phase E·F: FE 디지털 트윈 ↔ simulator trigger 연결 (▶ Play 버튼이 본 `/sim/run` 호출)

## 관련 문서

- [`docs/plan/virtual_demo_simulators.md`](../../docs/plan/virtual_demo_simulators.md) — 전체 design
- [`vision/api/device_control.py`](../api/device_control.py) — 실 vision 의 DCA 호출 코드 (simulator 가 흉내내는 대상)
- [`docs/api/dca/http_api.md`](../../docs/api/dca/http_api.md) — DCA HTTP 컨트랙트
- [`docs/runbooks/local_setup.md`](../../docs/runbooks/local_setup.md) — 로컬 셋업 (BE/DCA 띄우는 절차)
