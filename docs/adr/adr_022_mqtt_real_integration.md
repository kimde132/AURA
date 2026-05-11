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
  T_ID 형식: "task-{uuid4().hex[:8]}"
- paho 콜백 → asyncio 브리지:
  loop.call_soon_threadsafe(future.set_result, payload)
- 응답 토픽: plotter/res (plotter/status 아님)
- 타임아웃: MQTT_RESPONSE_TIMEOUT 환경변수 (기본 10초)
  타임아웃 시 HTTP 504 반환
- Mock 모드: DEVICE_MOCK_MODE=true 시 MQTT 연결 없이
  즉시 성공 응답 반환 (기존 Mock 레이어 유지)
- P_ID: MQTT_PLOTTER_ID 환경변수로 주입

## 이유
- paho-mqtt를 유지한 이유: 기존 의존성, aiomqtt 대비 안정성
- Future 기반 매칭을 선택한 이유:
  MQTT는 비동기 pub/sub이라 HTTP 요청-응답 패턴으로
  변환하려면 Future로 대기하는 구조가 가장 단순
- plotter/res 토픽을 선택한 이유:
  임베디드 측이 launch에서 plotter/res로 override 예정

## 미결
- goto_sec Real 모드: 임베디드 Phase 3-B 구현 대기
- snap 이미지 본문 전송 방식: 파일명만/URL/base64/S3 미확정
- MQTT 브로커 인증: username/password 협의 필요

## 영향 범위
- onpremise/device_control/real/mqtt_publisher_real.py
- onpremise/device_control/real/jetson_client_real.py
- onpremise/device_control/core/config.py
- onpremise/device_control/core/deps.py
- onpremise/device_control/main.py
