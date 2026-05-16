# ADR-026: 온프레미스 통신 아키텍처 확정

## 날짜
2026-05-13

## 상태
확정

## 배경
온프레미스 환경에 AI 서버와 Device Control API 두 서버가 존재하며
각각 클라우드 백엔드와 통신하는 방식을 결정해야 했음.
AI팀 초안(POST /events/access 직접 전송)과
백엔드 설계(ADR-015, camera_id+roi_id 매핑) 간 정합성 검토 필요.

## 결정

### 통신 구조
AI 서버는 Device Control API 단일 창구로만 통신.
클라우드 백엔드로의 직접 전송은 Device Control API가 relay.

  AI 서버 → POST /motion/event → Device Control API (노트북:8001)
    Device Control API
      → ZONE_EXIT/ROI_ENTER relay → 클라우드 POST /events/access
      → 스캔 트리거 → MotionService → MQTT → Jetson
      → 스캔 결과 → 클라우드 POST /internal/scan/result
  기업 분석 서버 → POST /move, /set-position 등 → Device Control API

### 역할 분리
  AI 서버:            감지/판단만. 클라우드 URL/인증 불필요
  Device Control API: 판단 없이 전달/제어만. 게이트웨이 역할
  클라우드 백엔드:    Device Control API 단일 소스에서 온프레미스 데이터 수신

### camera_id + roi_id 매핑
zone_id는 AI 서버가 직접 알 수 없음 (ADR-015).
AI 서버는 camera_id, roi_id만 전송.
클라우드 백엔드가 camera_roi_mappings 테이블로 zone_id, section_id 결정.
camera_roi_mappings 테이블 신설 (01_ddl.sql 17번).

### event_type 정의
  ZONE_EXIT: Zone 이탈 확정 → relay + 스캔 트리거
  ROI_ENTER: ROI 접근 확정 → relay + 스캔 트리거
  enter:     Zone 진입 → relay 없음, 로그만

## 이유

### AI 서버 단일 창구 원칙
온프레미스 → 클라우드 외부 통신 창구 최소화로 네트워크 관리 단순화.

### Device Control API 게이트웨이 역할
판단 없이 전달만 하므로 단일 책임 원칙 위배 아님.
Device Control API 장애와 AI 이벤트 유실이 무관해짐.

### camera_id + roi_id 매핑
ADR-015 기준 zone_id는 백엔드가 결정하는 값.
AI 서버가 zone_id 하드코딩 시 현장 변경 때마다 AI 서버 재배포 필요.

## 영향 범위
- infra/mysql/init/01_ddl.sql (camera_roi_mappings 테이블)
- backend/app/api/v1/events.py (POST /events/access)
- onpremise/embedded/device_control_api/app/api/v1/motion.py (relay)
- onpremise/embedded/device_control_api/app/core/config.py (CAMERA_ID)
- onpremise/ai/ (AI팀 구현 대기)
