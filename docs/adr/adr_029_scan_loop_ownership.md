# ADR-029: 스캔 루프 주체 및 역할 확정

## 날짜
2026-05-14

## 상태
확정

## 배경
ADR-024에서 MotionService가 스캔 파이프라인 루프를 직접 주도하는 구조를 설계했으나,
기업 분석 서버(SSS)가 스캔 루프를 주도해야 한다는 요구사항이 확인됨.
AI 서버(고정 카메라), 기업 분석 서버, Device Control API 세 주체의 역할이
명확히 분리되지 않아 구현 방향 충돌 발생.

## 결정

### 스캔 루프 주체: 기업 분석 서버
- 기업 분석 서버 → /shot-image, /move 직접 호출 → 루프 주도
- SSAFY: /analyze/overview, /analyze/retry 엔드포인트로 이미지 수신 → 기업 서버 응답 반환
- retry 트리거: 기업 분석 서버 자체 주도

### AI 서버(고정 카메라) 역할
- PLOTTER_ENTER 감지 → POST /event/access (최초 스캔 트리거 신호)
- 스캔 중 지속 감시 → current_person_count → POST /event/access 지속 전송
- 스캔 루프 자체 불개입 (analyze_overview 호출 없음)

### Device Control API: 인원 캐시 + 큐
- POST /event/access 수신 → plotter_id 기준 person_count Redis 캐시 갱신
- 기업 분석 서버 요청(/shot-image, /move, retry) 수신 시:
  - person_count > 0 → asyncio.Queue 보관(대기), HTTP 응답 홀딩
  - person_count == 0 → 즉시 Jetson 실행 후 응답 반환
- ZONE_EXIT/PLOTTER_EXIT 수신 + count == 0 → 대기 큐 순차 재개

## 이유
- 기업 분석 서버가 촬영 시점·위치·retry 기준을 판단하는 것이 역할 분리 원칙에 부합
- SSAFY가 루프를 주도하면 기업 서버의 판단 로직과 중복·충돌 발생 가능
- Device Control API는 판단 없이 제어 전담으로 역할 단순화

## MotionService 변경 (ADR-024 → ADR-029)

### 제거
- `_run_scan()` 루프
- `analyze_overview/retry` 직접 호출
- `next_action` 분기 처리, `MAX_ITERATIONS`
- `_handle_retry()`

### 유지
- `/shot-image`, `/move`, `/set-position`, `/analyze/overview`, `/analyze/retry` 엔드포인트
- 인원 캐시 판단 (QueueService 위임)
- MQTT Jetson 연동
- `/internal/scan/result` 전송

## 영향 범위
- DCA `services/motion_service.py`: 스캔 루프 제거, handle_event + execute_analyze_overview/retry로 재편
- DCA `api/v1/analyze.py`: 신규 엔드포인트 (POST /analyze/overview, POST /analyze/retry)
- DCA `services/queue_service.py`: 신규 서비스 (Redis person_count 캐시 + asyncio.Queue)
