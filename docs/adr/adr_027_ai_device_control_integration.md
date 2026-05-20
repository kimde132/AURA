# ADR-027: AI 서버 ↔ Device Control API 연동 구조 확정

## 날짜
2026-05-14

## 상태
확정. ADR-031(/scan-queue 분리), ADR-033(event_type 재정의), ADR-029(person_count DCA 캐시)로 일부 변경됨.

## 배경
ADR-026에서 AI 서버 → Device Control API 단일 창구 원칙을 확정했으나
세부 연동 구조(엔드포인트, 매핑 방식, 딜레이 정책, timestamp 동기화)가
미확정 상태였음. 또한 camera_id + roi_id 매핑 방식에서 plotter_id 기반으로
전환이 결정되어 ADR-026 일부를 변경함.

상세 명세는 `docs/onpremise/embedded/docs/ai_api_spec_v5.md` 참조.

## 결정

### 엔드포인트
- POST /event/access : AI 서버 → Device Control API 이벤트 전달 (유지)
- ~~POST /set-position : AI 서버 → section 이동 요청 (기업 분석 서버 전용에서 확장)~~
  (ADR-031: AI 서버 전용 /scan-queue 신설. /set-position은 SSS 전용으로 분리)
- POST /scan-queue : AI 서버 전용, 탐색 section 목록 전달 (ADR-031)

### 공간·장비 매핑
- 선반 1대 ↔ 플로터 1대 (물리적 1:1 대응)
- plotter_id = 선반 식별자 (AI 서버가 전달)
- roi_id = AI 서버 내부 전용. 외부로 전달하지 않음
- camera_roi_mappings 테이블: roi_id 컬럼 제거, plotter_id 기반 매핑으로 전환 (TODO)

### event_type (ADR-026 → ADR-027 → ADR-033 순으로 변경됨)
| 기존 (ADR-026) | ADR-027 | 현행 (ADR-033) |
|---|---|---|
| ROI_ENTER | PLOTTER_ENTER | PLOTTER_ENTER (유지) |
| ZONE_EXIT | ZONE_EXIT (유지) | ZONE_EXIT (유지) |
| enter | ZONE_ENTER | ~~ZONE_ENTER~~ (ADR-033 제거) |
| — | — | PLOTTER_EXIT (ADR-033 추가) |

현행 처리 (ADR-033 기준):
- PLOTTER_ENTER: 인원 선반 접근 → person_count 캐시 갱신 (relay 없음)
- PLOTTER_EXIT: 인원 선반 이탈 → ZONE_EXIT로 변환 relay + count==0 시 큐 재개
- ZONE_EXIT: Zone 이탈 → 그대로 relay

~~- PLOTTER_ENTER: 선반 접근 확정 → relay + 딜레이 후 스캔 트리거~~
~~- ZONE_EXIT: Zone 이탈 확정 → relay~~
~~- ZONE_ENTER: Zone 진입 → 로그만~~ (ADR-033 제거)

### /event/access 요청 필드
```json
{
  "event_type": "PLOTTER_ENTER",
  "camera_id":  "fixed-camera-01",
  "plotter_id": "plotter-001",
  "timestamp":  "2026-05-14T10:00:00Z"
}
```
- plotter_id: ZONE_EXIT/ZONE_ENTER 시 null 가능

### current_person_count 판단 주체 (ADR-029로 변경됨)
~~- AI 서버가 계산 후 /set-position 호출 시 전달~~
~~- Device Control API는 전달값 기준으로 이동 가능 여부만 판단 (자체 카운트 없음)~~

현행 (ADR-029):
- AI 서버가 /event/access 호출 시 current_person_count 전달
- **DCA가 Redis 캐시에 plotter_id 기준 person_count 보관** (자체 캐시 관리)
- SSS 요청(/shot-image, /move 등) 수신 시 캐시 기준으로 이동 가능 여부 판단
  - person_count > 0 → asyncio.Queue 대기
  - person_count == 0 → 즉시 Jetson 실행

### 응답 구조
```json
{ "status": "success" | "fail", "message": "..." }
```
백엔드 `{"success": bool}` 구조와 별도 — AI ↔ Device Control 구간 전용

### timestamp 동기화
- AI 서버 로컬 캐시 DB에서 timezone 조회 (클라우드 왕복 제거)
- 캐시 대상: timezone / delay_sec / camera_id → plotter_id 매핑
- 동기화 트리거 1: AI 서버 기동 시 POST /internal/ai/settings-sync 호출 (pull)
- 동기화 트리거 2: 클라우드 settings 변경 시 AI 서버로 webhook (push)

### 딜레이 정책 (ADR-014 연계)
- PLOTTER_ENTER 수신 후 조건 충족 시 스캔 트리거
- 조건: current_person_count == 0 AND 마지막 모션 후 delay_sec 경과
- delay_sec: AI 서버 캐시에서 조회 (기본 5초, 관리자 변경 가능)
- 재진입 시: 진행 중 스캔 중단 → HOME 복귀 → 타이머 리셋

## 이유

### roi_id 제거, plotter_id 매핑으로 전환
- roi_id는 AI 서버 내부 개념 (카메라 시야 내 관심 영역 식별자)
- 클라우드가 roi_id를 직접 다루는 것은 AI 서버 내부 구현에 클라우드가 의존하는 구조
- plotter_id(선반 식별자)는 물리적 실체가 있어 변경 안정성이 높음

### AI 서버 캐시 동기화
- AI 서버가 매 이벤트마다 클라우드에 timezone/delay_sec를 조회하면
  네트워크 지연으로 딜레이 타이밍 오차 발생
- 캐시 + push/pull 동기화로 클라우드 의존성 제거

## 미결 / 해소 현황
- ~~POST /internal/ai/settings-sync 엔드포인트 미구현~~ ✅ ADR-034 B안으로 구현 완료
- ~~camera_roi_mappings roi_id 제거 + plotter_id 추가 DDL 미반영~~ ✅ DDL 반영 완료
- ~~`/motion/event` → `/event/access` 엔드포인트명 변경 미적용~~ ✅ ADR-033으로 확정·적용 완료

## 영향 범위
- ADR-026 일부 변경 (event_type, 매핑 방식)
- onpremise/embedded/device_control_api/app/api/v1/motion.py
- infra/mysql/init/01_ddl.sql (camera_roi_mappings roi_id 제거 예정)
- backend/app/api/v1/events.py
- onpremise/ai/ (AI팀 구현)
