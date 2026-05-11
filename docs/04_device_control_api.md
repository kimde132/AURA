# 04. Device Control API

> ADR-014 (딜레이 정책), ADR-015 (플로터-Section 매핑), ADR-016 (API 설계) 정합.

---

## 1. 개요

플로터(이동형 OAK-D Pro 카메라)와 영상 촬영을 제어하는 별도 FastAPI 서버.
**기업 분석 서버**와 **AI 추론 서버** 사이의 중간 허브 역할을 한다.

```
역할
  → MQTT 로 Jetson 제어
  → HTTP 로 클라우드 백엔드와 통신
  → 모션 이벤트 수신 → 딜레이 정책에 따른 자동 스캔 트리거
```

### 배포 환경 (ADR-016 결정 5)
| 환경 | 위치 | 비고 |
|---|---|---|
| 운영 | 온프레미스 (모션 추론 서버와 같은 노트북) | Device Control + Mosquitto + Jetson 동거 |
| 개발 | EC2 임시 배포 (compose 내부) | 8001 포트, mosquitto / backend 컨테이너와 같은 네트워크 |

코드 변경 없이 환경변수(MQTT 호스트, BACKEND_URL)만 교체로 환경 전환.

### Base URL
```
http://localhost:8001     (개발: EC2 내부)
```

---

## 2. 엔드포인트 (5개, ADR-016 결정 1)

```
POST /motion/event   → AI 추론 서버 → 모션 감지 신호 수신
POST /move           → 기업 분석 서버 → 현재 위치 기준 미세 이동
POST /set-position   → 기업 분석 서버 → 기준점 이동 (HOME / SECTION)
GET  /get-position   → 기업 분석 서버 → 현재 위치 반환
POST /shot-image     → 기업 분석 서버 → 촬영 후 JPEG 바이너리 반환
```

### 호출 주체 분리 (ADR-016 결정 2)
| 호출자 | 역할 | 호출 가능 엔드포인트 |
|---|---|---|
| AI 추론 서버 | 이벤트 발신자 | `/motion/event` |
| 기업 분석 서버 | 명령 실행자 | `/move`, `/set-position`, `/get-position`, `/shot-image` |

스캔 트리거는 외부 노출하지 않음 — 딜레이 로직은 내부 비즈니스 로직으로 캡슐화.

---

## 3. 엔드포인트 상세

### 3.1 POST /motion/event
AI 추론 서버에서 Section 단위 모션 감지 신호 전달.

**Request**
```json
{
  "site_id":     "site-001",
  "zone_id":     "zone-A",
  "section_id":  "sec-A1",
  "event_type":  "enter",         // enter | exit | motion
  "person_count": 1,
  "timestamp":   "2026-05-10T12:34:56Z"
}
```

**Response 202**
```json
{ "accepted": true }
```

수신 후 내부 상태기계가 자동 진행 (4. 내부 흐름 참조).

---

### 3.2 POST /move
현재 위치 기준 상대 이동.

**Request**
```json
{ "direction": "LEFT", "distance_mm": 80 }
```

**Response 200**
```json
{ "success": true, "direction": "LEFT", "distance_mm": 80 }
```

내부적으로 MQTT `plotter/cmd` action=`goto_xy` 발행.

---

### 3.3 POST /set-position
기준점 절대 이동.

**Request**
```json
{ "position": "HOME" }                  // 또는 "SECTION:sec-A1" 등
```

**Response 200**
```json
{ "success": true, "position": "HOME" }
```

- `"HOME"` → MQTT action=`home`
- 그 외 → action=`goto_sec`

---

### 3.4 GET /get-position
현재 플로터 위치 조회.

**Response 200**
```json
{ "p_x": 120, "p_y": 0, "bool": true }
```

---

### 3.5 POST /shot-image
현재 위치에서 1장 촬영 → JPEG 바이너리 반환.

**Response 200**
```
Content-Type: image/jpeg
Body: <JPEG binary>
```

base64 인코딩 / grayscale 변환 없음. 호출자가 그대로 처리.
S3 업로드는 미확정(ADR-016 결정 6) — 향후 위반 증거/AI 학습용 보관 워크플로 명확해진 시점에 도입.

---

## 4. 내부 비즈니스 로직 (ADR-016 결정 3)

`/motion/event` 수신을 기점으로 내부 상태기계가 자동 진행.

```
[AI 추론 서버] POST /motion/event {event_type, person_count}
        │
        ▼
MotionService.handle_event
  · event_type == "enter"  → person_count 갱신, 진행 중 스캔 cancel + HOME
  · event_type == "exit"   → person_count 갱신
  · event_type == "motion" → last_motion_at 갱신
  · person_count == 0      → asyncio 타이머 재계산 (ADR-014 결정 2)

        ▼ DELAY_SECONDS(=5) 경과 후 person_count 재확인 OK
_run_scan
  1. set_position(section_id)
  2. shot_image()
  3. analyze(image, section_id)
     · next_action 있음 → move(direction, distance_mm) 후 다시 shot_image
     · next_action == None → 종료
  4. POST {BACKEND_URL}/api/v1/internal/scan/result {scan_id, slot_results, slot_depth, ...}

[재진입 발생 시 — ADR-014 결정 4]
   scan_task.cancel() → CancelledError → jetson.home() → 타이머 리셋
```

### 딜레이 정책 (ADR-014)
```
트리거 단위 : Section
조건         : ROI 사람 == 0 AND 마지막 모션 후 N초 경과
기본값       : 5초 (관리자 설정 가능: 3초/5초/직접 입력)
재진입       : 즉시 스캔 중단 → HOME 복귀 → 타이머 리셋
스캔보다 사람 작업 우선 (병목 방지)
타임아웃 중간 스캔 (30초+) : Post-MVP
```

---

## 5. Mock 레이어 (ADR-016 결정 4)

`DEVICE_MOCK_MODE=true` 환경변수로 토글. 인터페이스 추상화 3종.

| 인터페이스 | Real 책임 | Mock 동작 |
|---|---|---|
| `MqttPublisherInterface` | paho-mqtt로 토픽 발행 | 로그만 출력 |
| `JetsonClientInterface` | MQTT 발행 + 응답 수신 | 더미 응답 + 50바이트 JPEG |
| `AnalysisServerInterface` | 분석 서버 HTTP 호출 | `next_action=None` 즉시 종료 |

### 디렉토리 구조
```
onpremise/embedded/device_control_api/
├── Dockerfile
├── requirements.txt
├── .env.example
└── app/
    ├── main.py                  # FastAPI lifespan + 라우터 mount
    ├── core/
    │   ├── config.py            # pydantic-settings (MQTT 호스트, Mock 토글, BACKEND_URL ...)
    │   └── deps.py              # build_services (Mock vs Real 분기)
    ├── api/v1/
    │   ├── router.py
    │   ├── motion.py            # POST /motion/event
    │   └── plotter.py           # POST /move, /set-position, GET /get-position, POST /shot-image
    ├── services/
    │   ├── interfaces/
    │   │   ├── mqtt_publisher_interface.py
    │   │   ├── jetson_client_interface.py
    │   │   └── analysis_server_interface.py
    │   ├── motion_service.py    # Section별 타이머 관리, _run_scan
    │   └── plotter_service.py   # JetsonClient 위임
    └── mock/
        ├── mqtt_publisher_mock.py
        ├── jetson_client_mock.py
        └── analysis_server_mock.py
```

---

## 6. 환경 변수 (`.env.example`)

```
MQTT_BROKER_HOST=mosquitto          # 운영: 온프레미스 호스트
MQTT_BROKER_PORT=1883
DEVICE_MOCK_MODE=true               # false 시 Real 구현 필요 (NotImplementedError)
BACKEND_URL=http://backend:8000     # 운영: 클라우드 URL
ANALYSIS_SERVER_URL=http://analysis-server:8002
DELAY_SECONDS=5.0                   # ADR-014 기본값
```

---

## 7. MQTT 토픽 (Jetson 측 인터페이스)

상세는 `onpremise/embedded/docs/mqtt_api.md` 참조. Mock 모드에서는 발행만 시뮬레이션.

| 토픽 | 방향 | 용도 |
|---|---|---|
| `plotter/cmd` | Backend → 디바이스 | 명령 (T_ID, P_ID, action, param) |
| `plotter/res` | 디바이스 → Backend | 응답 (T_ID echo, bool, data) |

JetsonClientMock은 `plotter/cmd`에 다음 action을 발행: `home`, `goto_xy`, `goto_sec`, `snap`.

---

## 8. 거부된 방향 (ADR-016)

```
별도 트리거 엔드포인트 (/scan/start 등)
  → 딜레이 로직이 외부 노출 → ADR-014 정책 일관성 깨짐
  → 외부에서 강제 트리거 가능 → 의도치 않은 스캔

기존 클라우드 백엔드에 통합
  → 온프레미스/클라우드 분리 필요 (배포 단위 다름)
  → 장애 격리/네트워크 토폴로지 측면 불리
```

---

## 9. 미결 사항

| 항목 | 메모 |
|---|---|
| `depth_mm → after_qty` 환산식 보정 | 현재 `round(depth_mm / sku.depth_mm)` 단순화. HW 실측 후 보정 |
| 보충 시 OCR `expiry_date` 페이로드 합의 | `SlotResult.expiry_date` 필드 포함 여부 분석 서버와 협의 |
| S3 이미지/영상 저장 | 미확정 (ADR-016 결정 6). 워크플로 명확해진 시점에 도입 |
| Real 구현체 (MQTT/Jetson/AnalysisServer) | HW 연결 시점에 진행 |

---

## 10. docker-compose 통합 (개발 환경)

```yaml
device_control:
  build: ./onpremise/embedded/device_control_api
  container_name: device_control
  ports:
    - "8001:8001"
  env_file:
    - /home/ubuntu/app/.env
  depends_on:
    - mosquitto
    - backend
  networks:
    - app-network
  restart: unless-stopped
```

운영(온프레미스) 배포 시에는 별도 노드에서 단독 실행. 클라우드 compose 와 분리.
