# Z 이동 후 snap 전 안정화 sleep 도입

> 작성일: 2026-05-19
> 상태: 협의 완료 — 구현 대기
> 보고: 임베팀 — Z 움직임과 snap 사이 텀이 짧아 플로터 흔들림 발생
> 관련 문서: [`../api/mqtt/protocol.md`](../api/mqtt/protocol.md) §3-8 (move_z), [`../api/dca/http_api.md`](../api/dca/http_api.md)

## 1. 배경

### 임베팀 보고
플로터가 Z 이동 직후 snap을 호출하면서 카메라가 흔들리는 상태로 촬영이 진행되어 SSS 분석 정확도에 영향. 텀이 너무 짧다는 지적.

### 코드 점검 결과 — 순서 보장 두 차원

| 차원 | 보장 여부 | 근거 |
|---|---|---|
| 코드 순서 (await sequential) | ✅ 보장 | Python asyncio 단일 이벤트 루프 |
| 물리적 순서 (모터 정지 후 촬영) | ❌ **보장 안 됨** | mqtt/protocol.md §3-8: *"`bool=true` = PWM 송출 완료. 물리적 도달 보증 아님 (인코더 없는 open-loop)."* |

Jetson은 PWM 송출 완료 시점에 MQTT 응답을 보내지만, 실제 모터 정지·안정화는 그 이후. DCA가 응답 받자마자 snap을 호출하면 모터가 아직 흔들리는 중.

### Z 이동 → snap 사이 안정화 sleep 현황

`scan_queue.py` 3개 분기 중 2개에 누락:

| 분기 | Z 이동 후 안정화 | 위치 |
|---|---|---|
| 첫 overview 촬영 | ❌ **없음** | `scan_queue.py:104-108` — `_move_z_safe(+z, 30mm)` 직후 `shot_image()` |
| MOVE_FRONT/BACK 재촬영 | ✅ 2초 (`asyncio.sleep(2.0)`) | `motion_service.py:220-221` `_handle_z_action` 내부 |
| XY 이동 분기 (재촬영) | ❌ **없음** | `scan_queue.py:180-181` — `_move_z_safe(+z, 30mm)` 직후 `shot_image()` |

→ XY 분기의 5초 sleep(`scan_queue.py:178`)은 `move()` 직후 XY 안정화용. 그 뒤 `move_z(+z, 30mm)`에 대해서는 별도 안정화 없음.

## 2. 결정 사항

### 2-1. `Z_SETTLE_SEC` 상수 도입
`scan_queue.py` 모듈 상단에 `_OVERVIEW_Z_MM = 30.0` 옆에 추가:
```python
_Z_SETTLE_SEC = 3.0  # Z 이동 후 모터 안정화 대기 (임베팀 측정 전 임시값)
```

### 2-2. 3분기 모두에 일관 적용
- 첫 overview (scan_queue.py:104-108) → `_move_z_safe(+z, 30mm)` 뒤에 `await asyncio.sleep(_Z_SETTLE_SEC)` 추가
- XY 분기 재촬영 (scan_queue.py:180-181) → 동일
- MOVE_FRONT/BACK (motion_service.py:221) → 기존 `asyncio.sleep(2.0)`을 `_Z_SETTLE_SEC` 상수 참조로 변경 (값도 3.0으로 통일)

### 2-3. 임시값 3.0초 채택
- 기존 MOVE_FRONT/BACK의 2.0초로는 흔들림 발생(임베팀 보고) → 0.5~1.0초 상향
- 정확한 값은 임베팀 실측 후 결정 (§4 TODO)
- 3.0초로 가도 한 섹션 스캔의 총 지연 영향 미미 (snap 횟수 평균 1~3회 가정 시 +3~9초)

## 3. 코드 변경 위치 요약

| 파일 | 변경 |
|---|---|
| `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py` | 상단 `_Z_SETTLE_SEC = 3.0` 상수 추가 + 2곳에 `await asyncio.sleep(_Z_SETTLE_SEC)` 삽입 |
| `onpremise/embedded/device_control_api/app/services/motion_service.py` | `asyncio.sleep(2.0)` → `asyncio.sleep(_Z_SETTLE_SEC)` (scan_queue에서 import 또는 settings로 이관) |

변경량: ~5 LOC. 단순.

### import 처리
`_Z_SETTLE_SEC`을 어디 두느냐 선택:
- **(α)** `scan_queue.py` 모듈 상수 — motion_service.py에서 import. 단점: 의존 방향 어색 (services → api)
- **(β)** `app/core/config.py` Settings에 추가 — 환경변수로도 조정 가능. 권장
- **(γ)** 별도 `app/core/constants.py` 신설 — 과한 분리

**추천: (β)** `Settings.Z_SETTLE_SEC: float = 3.0`. 운영 중 환경변수로 튜닝 가능.

## 4. 외부 의존·후속 작업

### 4-1. 임베팀 측정 (외부 의존)
- 실제 안정화에 필요한 시간 측정 (3.0초가 충분한지 / 더 줄여도 되는지)
- Z 이동 거리별 차이 측정 (30mm vs 더 짧은 거리)
- 측정 결과에 따라 `Z_SETTLE_SEC` 환경변수 조정

### 4-2. 장기 개선 — Jetson 응답 정의 변경 (임베팀 협의)
mqtt/protocol.md §3-8의 *"PWM 송출 완료 = bool true"* 정의 자체를 *"실제 모터 정지 + 안정화 완료 = bool true"*로 바꾸면 DCA 측 sleep이 불필요. 다만 Jetson 펌웨어 측 인코더/타이머 로직 추가 필요 — 임베팀 작업 범위. 본 plan에서는 명시만, 별도 협의 진행.

### 4-3. 적용 후 검증 메트릭
- `scan_state` push의 `current_action="snap"` 시점 ~ JPEG 도착 시점 간 지연 측정
- SSS 분석 결과 `read_success_count` / `read_fail_count` 추이 — 흔들림 개선 시 read_fail 감소 예상

## 5. 검증 시나리오

- **V1**: 첫 overview 촬영 흐름 — Z=0 → move_z(+z, 30mm) → sleep 3초 → snap. 로그에 `pre-snap settle 3s` trace 확인
- **V2**: XY 분기 재촬영 — move(XY) → 5초 sleep → move_z(+z) → **3초 sleep** → snap
- **V3**: MOVE_FRONT/BACK 재촬영 — 기존 2초 → 3초로 변경됨 확인
- **V4**: 임베팀 시각 확인 — 카메라 흔들림 보고 해소 여부 (정성 평가)
- **V5**: SSS `read_fail_count` 추이 — 적용 전/후 비교

## 6. 비고

- 본 plan은 DCA 측 단독 변경. BE/AI/SSS/FE 영향 없음.
- 외부 의존(임베팀 측정)이 있지만, 임시값 3.0초로 즉시 적용 가능 — 측정 결과를 기다리지 않음.
- 4-2 장기 개선(Jetson 응답 정의 변경)이 완료되면 본 plan의 sleep 제거 가능. 그때까지 본 plan이 안전망.
