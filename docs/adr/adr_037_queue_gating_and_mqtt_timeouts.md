# ADR-037: DCA 큐 게이팅 범위 + 액션별 MQTT 타임아웃

## 날짜
2026-05-15

## 상태
확정

## 배경

### 큐 게이팅 누락
초기 구조에서 DCA의 인원 감지 큐 게이팅(person_count > 0이면 큐 대기)은 `/move`와 `/shot-image`에만 적용되어 있었다. `/set-position`(SECTION 이동, HOME 복귀)은 큐 게이팅이 빠져 있어 **인원 감지 중에도 플로터가 이동**할 수 있었다. 안전 정책상 모든 이동·촬영 요청은 큐 게이팅 대상이어야 한다.

### 단일 타임아웃의 정밀도 부족
기존 MQTT 응답 대기는 단일 `MQTT_RESPONSE_TIMEOUT=10.0s` 값 하나만 사용. 다음 두 문제:
- **이동 명령(goto_sec/goto_xy)** — 10초로 부족. 거리에 따라 30초 이상 걸리는 경우도 있어 정상 동작이 타임아웃으로 판정되는 케이스 발생.
- **즉시 응답 명령(stop, get_position)** — 10초까지 기다릴 필요 없음. 실패를 빨리 인지하지 못함.

## 결정

### 큐 게이팅 — `/set-position` 추가
- `/set-position`도 `/move`와 동일한 큐 게이팅 정책 적용.
- 인원 감지 중(`person_count > 0`)이면 큐 대기, 없으면 즉시 실행.
- 단 `position_type=HOME`은 안전 복귀 명령이므로 동일한 큐를 거치되 PLOTTER_EXIT 시점에 우선 실행.
- section 좌표 DB 조회는 큐 진입 *전* 수행(BE REST). 플로터 이동 명령만 큐로 게이팅.

### MQTT 액션별 개별 타임아웃
액션 특성을 반영한 개별 타임아웃 적용:

| 액션 | timeout | 비고 |
|---|---|---|
| `goto_sec` / `goto_xy` | 60s | XY 이동 + Z 이동 합산 |
| `homing` | 30s | (0,0) 절대 이동 |
| `snap` | 10s | MQTT 응답 + JPEG HTTP 업로드 시간 |
| `z_home` / `move_z` | 5s | Z축은 짧은 거리, PWM 송출 완료 시점 |
| `stop` / `set_home` / `get_position` | 3s | 즉시 응답 명령 |

기본값 `MQTT_RESPONSE_TIMEOUT=10.0s`는 위 표에 없는 액션에만 적용.

## 이유

- **큐 게이팅 누락 보완**: 사람이 zone에 있는데 플로터가 이동하는 안전 사고 가능성 제거.
- **타임아웃 정밀도**: 액션 특성에 맞춰 정상 동작 오인 방지 + 실패 빠른 감지. 인코더 없는 open-loop 모터 특성상 거리·축에 따라 응답 시간이 크게 다름.
- **운영 메트릭 정확도**: 타임아웃 오인이 줄어들어 실제 장애와 정상 지연이 구분됨.

## 영향 범위

- `docs/api/dca/http_api.md` §1, §8-1 — 큐 게이팅 정책 + 타임아웃 표
- `docs/api/mqtt/protocol.md` §5 — 타임아웃 권장값 표
- `onpremise/embedded/device_control_api/app/api/v1/plotter.py` — `/set-position` 큐 게이팅 적용
- `onpremise/embedded/device_control_api/app/services/queue_service.py` — 큐 enqueue 경로
- `onpremise/embedded/device_control_api/app/real/jetson_client_real.py` — 액션별 타임아웃 dict

## 관계
- ADR-014 (딜레이 정책) → 큐 게이팅 정책과 정합 (PLOTTER_EXIT 후 N초 + 큐 drain)
- ADR-031 (`/scan-queue` 분리) → `/set-position`은 SSS·관리자 수동 제어용으로 잔존, 큐 게이팅 동일 적용
