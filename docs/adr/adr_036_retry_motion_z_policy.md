# ADR-036: 분석 서버 retry 이동 로직 + Z축 정책 확정

## 날짜
2026-05-15

## 상태
확정

## 배경
- 분석 서버(SSS) `analyze/retry` 결과로 반환되는 next_action 처리 방식이 코드와 문서에서 어긋나 있었음.
  - 코드: `next_action_mm` 값이 SSS 측 동적 계산값임에도 일부 경로에서 고정값(예: 50mm)으로 처리.
  - 문서: 이미지 좌표 ↔ 플로터 좌표 매핑 방향이 팀별로 다르게 해석.
- MOVE_FRONT/BACK 도입 이후 Z축 운영 기준이 사람마다 달라 close-up/overview 위치가 일관되지 않음.
- HW 팀이 2026-05-14에 실측 데이터를 회신하여 실제 px↔mm 변환계수와 이동 범위가 확정됨.

## 결정

### retry 이동 로직
- next_action 4종(MOVE_LEFT/RIGHT/UP/DOWN)은 SSS가 bbox 중심 오차 기반으로 동적 계산한 `next_action_mm`을 그대로 사용.
- Device Control API는 값 보정 없이 `goto_xy` 명령으로 전달.
- 이동 후 안정화 대기 → SSS가 `/shot-image`, `/analyze/retry` 직접 재호출 (ADR-029: SSS 루프 주도).
- ~~이동 후 `goto_settle_s = 2.0초` 안정화 대기 → snap → SSS `/analyze/retry` 재호출.~~
  (ADR-029: DCA가 snap·retry 루프를 구동하지 않음. SSS가 /shot-image, /analyze/retry 직접 재호출)
- ~~MAX_RETRY=3 초과 시 UNKNOWN 확정.~~
  (ADR-029: retry 횟수는 SSS가 결정. DCA는 retry_count를 Form 파라미터로만 수신)

### Z축 정책 (MOVE_FRONT/BACK)
- overview 촬영 위치: **Z = 30mm**
- close-up 촬영 위치: **Z = 0mm**
- MOVE_FRONT: 현재 Z에서 `next_action_mm`만큼 감소, **Z < 0 clamp** (firmware guard로 충돌 방지).
- MOVE_BACK: 현재 Z에서 `next_action_mm`만큼 증가, 안전 한계 **80mm** 초과 불가.
- 구현은 `move_z` 액션으로 단일화 (MOVE_FRONT → `-z`, MOVE_BACK → `+z`).

### 이미지 ↔ 플로터 방향 매핑
플로터 이동과 이미지 내 라벨 이동은 반대 방향. 라벨을 화면 중앙으로 모으는 기준:
- MOVE_RIGHT → 플로터 +X
- MOVE_LEFT  → 플로터 -X
- MOVE_UP    → 플로터 +Y
- MOVE_DOWN  → 플로터 -Y

## 실측값 (2026-05-14 HW팀 측정)

플로터 이동 범위
  X: 0 ~ 425mm
  Y: 0 ~ 610mm
  좌표계: 좌하단 (0,0), +X=오른쪽, +Y=위

카메라
  해상도: 1280 x 720 (HD 720p)
  이미지 좌표: 좌상단 (0,0), +u=오른쪽, +v=아래
  px/mm X축: 4.062 (mm/px: 0.246)
  px/mm Y축: 4.026 (mm/px: 0.248)
  카메라 시야: 가로 ≈315mm, 세로 ≈179mm

이동 안정화
  대기 시간: 2.0초
  도달 허용 오차: 1.0mm
  전체 timeout: 60.0초

Z축 운영 기준 (기업 문서 기준, HW 실측 보완)
  overview 촬영 위치: Z=30mm
  close-up 촬영 위치: Z=0mm
  최대 안전 거리: 80mm
  운영 권장 범위: 0~30mm (label 90% 이상 유지)
  Z < 0 금지 (충돌 방지, firmware guard)

복귀 정밀도
  XY 반복 정밀도: 평균 0.58mm, 최대 0.68mm
  Z 복귀 잔존: < 0.2mm

이미지 ↔ 플로터 방향 매핑 (실측 확정)
  플로터 +X → 이미지 라벨 왼쪽 이동 (Δu < 0)
  플로터 +Y → 이미지 라벨 아래 이동 (Δv > 0)
  → MOVE_RIGHT: 플로터 +X (target이 화면 오른쪽에 있을 때)
  → MOVE_LEFT:  플로터 -X
  → MOVE_UP:    플로터 +Y
  → MOVE_DOWN:  플로터 -Y

## 거부된 대안
- DCA 측에서 `next_action_mm`을 재계산: SSS가 보유한 픽셀 오차/모델 신뢰도를 DCA가 알 수 없어 부정확.
- Z 안전 범위 0~80mm를 클라이언트(SSS) 책임으로 두기: 펌웨어 가드 없이 운영하면 충돌 위험 → DCA + firmware 양쪽 clamp.

## 이유
- 실측 데이터 확보로 px↔mm 변환계수, 도달 정밀도, 시야 크기가 확정되어 SSS 동적 계산을 신뢰할 수 있음.
- Z=0 / Z=30 두 위치만 운영하면 close-up/overview 전환이 단순해지고, MAX_RETRY 흐름이 결정론적으로 동작.

## 영향 범위
- 분석 서버 SSS: next_action_mm 동적 계산 유지, 이미지 ↔ 플로터 매핑표 고정.
- Device Control API `motion_service.py`: goto_xy/goto_settle_s 적용, MOVE_FRONT/BACK clamp.
- 문서: `docs/api/mqtt_api.md` §7-4, §7-5, §7-6, `docs/api/enterprise_integration_spec.md`.
