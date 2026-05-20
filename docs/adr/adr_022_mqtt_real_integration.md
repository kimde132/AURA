# ADR-022: Device Control API MQTT Real 연동 구조

## 날짜
2026-05-11

## 상태
확정

## 배경
Device Control API의 Mock 레이어(ADR-016)가 구현된 후
실제 MQTT 브로커와의 연동이 필요해짐.
paho-mqtt는 동기 콜백 기반이라 FastAPI의 asyncio 루프와
브리지 처리가 필요했음.

## 결정
- MQTT 클라이언트: paho-mqtt (기존 의존성 유지)
- 요청-응답 매칭: T_ID 기반 asyncio.Future dict
  T_ID 형식: str(uuid.uuid4()) — full uuid4 (이전: task-{hex[:8]}, 충돌 가능성으로 변경)
- paho 콜백 → asyncio 브리지:
  loop.call_soon_threadsafe(future.set_result, payload)
- 응답 토픽: plotter/res 단일 구독 (plotter/status, plotter/event 미사용 확정)
- 타임아웃: MQTT plotter/res 대기 10초, HTTP /internal/snap 대기 30초
  타임아웃 시 MqttTimeoutError → HTTP 504 반환
- Mock 모드: DEVICE_MOCK_MODE=true 시 MQTT 연결 없이
  즉시 성공 응답 반환 (기존 Mock 레이어 유지)
- P_ID: MQTT_PLOTTER_ID 환경변수로 주입

### MQTT 브로커 인증 (확정)
- username: s302, password: 1
- 환경변수: MQTT_USERNAME, MQTT_PASSWORD
- paho 연결 시 connect() 직전 username_pw_set() 호출

### snap 이미지 전송 방식 (확정)
- MQTT snap 명령 → plotter/res { bool, image_name, ext } 수신
- Jetson이 별도로 HTTP POST /internal/snap (multipart/form-data) 으로 JPEG 업로드
  → image_name 키로 등록된 asyncio.Future를 resolve → bytes 반환
- MQTT 응답 + HTTP 업로드 둘 다 도착해야 shot_image() 완료
- 순서 보장: Jetson은 HTTP 업로드 완료 후 MQTT 응답 발송
- depth 이미지 미사용 확정 — RGB JPEG만 전송

### stop → home 자동 실행 (확정)
- PlotterService.stop(): jetson.stop() → jetson.home() 순서로 자동 실행
- POST /stop 엔드포인트 신설

### move_z (신규 액션)
- JetsonClientInterface에 move_z(direction, distance_mm) 추가
- MQTT action: "move_z", param: { dir: "+z"/"-z", dist: mm }
- XY 이동(goto_xy) 전: move_z("-z", section_z_mm) — Z 복귀 (카메라 밀착)
- XY 이동 후: move_z("+z", section_z_mm) — Z 재상승
- section_z_mm = NULL이면 move_z 스킵 (안전 처리)
- POST /move-z 엔드포인트 신설

## 이유
- paho-mqtt를 유지한 이유: 기존 의존성, aiomqtt 대비 안정성
- Future 기반 매칭을 선택한 이유:
  MQTT는 비동기 pub/sub이라 HTTP 요청-응답 패턴으로
  변환하려면 Future로 대기하는 구조가 가장 단순
- plotter/res 토픽 단일화 이유:
  임베디드 측 launch override로 확정. event/status 토픽 불필요
- snap HTTP multipart를 선택한 이유:
  JPEG 크기가 수십~수백 KB로 MQTT payload 한계 초과 가능.
  HTTP는 스트리밍 전송이 안정적이고 타임아웃 분리 가능

## 미결 / 해소 현황
- ~~goto_sec Real 모드: 임베디드 Phase 3-B 구현 대기~~ ✅ MQTT goto_sec 실 연동 완료
- snap HTTP 선착 race condition: Jetson이 HTTP → MQTT 순서 보장하므로
  실용적으로 무해하나, 역방향 버퍼 미구현 (Post-MVP)

## 영향 범위
- onpremise/embedded/device_control_api/app/real/mqtt_publisher_real.py
- onpremise/embedded/device_control_api/app/real/jetson_client_real.py
- onpremise/embedded/device_control_api/app/mock/jetson_client_mock.py
- onpremise/embedded/device_control_api/app/services/interfaces/jetson_client_interface.py
- onpremise/embedded/device_control_api/app/services/plotter_service.py
- onpremise/embedded/device_control_api/app/api/v1/plotter.py
- onpremise/embedded/device_control_api/app/api/v1/internal.py
- onpremise/embedded/device_control_api/app/core/config.py
- onpremise/embedded/device_control_api/app/core/deps.py
