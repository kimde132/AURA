# DCA 매직 넘버 .env 외부화

> 작성일: 2026-05-19
> 상태: 후속 작업 대기 (우선순위 낮음)
> 배경: 임베팀이 물리적 조정으로 Z 흔들림 해결 완료. 향후 다른 sleep/상수 튜닝 시 코드 수정 없이 가능하도록 .env 분리.

## 1. 배경

`Z_SETTLE_SEC`은 이미 `Settings`로 분리되어 `.env`에서 튜닝 가능한 상태 ([`z_settle_before_snap.md`](z_settle_before_snap.md) 적용). 그러나 DCA에 남아있는 다른 매직 넘버들은 여전히 코드에 박혀 있어 운영 중 튜닝 시 컨테이너 재빌드 필요.

운영 중 튜닝 가치가 큰 항목을 `.env`로 외부화해 운영 부담을 줄이는 것이 본 plan의 목표.

## 2. 분리 후보

| # | 위치 | 현재 값 | 의미 | 튜닝 가치 |
|---|---|---|---|---|
| C1 | `scan_queue.py:100` | `asyncio.sleep(5.0)` | goto_sec 후 XY 이동 안정화 | 🟡 중간 — 큰 섹션 이동 시 부족 가능 |
| C2 | `scan_queue.py:116` | `asyncio.sleep(2.0)` | z_home 후 안정화 (snap 직후) | 🟢 낮음 — 분석 호출 전이라 영향 작음 |
| C3 | `scan_queue.py:260` | `asyncio.sleep(5.0)` | XY `move()` 후 재촬영 전 안정화 | 🟡 중간 — XY 이동 거리별 차이 |
| C4 | `scan_queue.py:26` | `_OVERVIEW_Z_MM = 30.0` | overview 촬영 Z 높이 (mm) | 🟢 낮음 — calibration 단계 정책 |
| C5 | `scan_queue.py:25` | `MAX_ITERATIONS = 20` | next_action 분기 루프 최대 횟수 | 🟢 낮음 — 운영 시 변경 거의 없음 |
| C6 | `backend_client.py:18` | `_TIMEOUT = 5.0` | BE 업로드 타임아웃 | 🟢 낮음 — 영상 도입 시 재검토 |

## 3. 결정 사항

### 3-1. 우선순위 1차 (튜닝 가치 중간) — sleep 3종
- **C1 `XY_SETTLE_SEC`** (기본 5.0) — `goto_sec` 후 안정화
- **C2 `Z_HOME_SETTLE_SEC`** (기본 2.0) — `z_home` 후 안정화
- **C3 `XY_MOVE_SETTLE_SEC`** (기본 5.0) — `move(XY)` 후 안정화 (C1과 분리: goto_sec과 move는 거리·정밀도 특성 다름)

### 3-2. 우선순위 2차 (튜닝 가치 낮음) — 정책 상수
- **C4 `OVERVIEW_Z_MM`** (기본 30.0) — 운영 정책으로 한 번 정해지면 자주 바뀌지 않음
- **C5 `MAX_ITERATIONS`** (기본 20) — 디버깅·테스트 시 임시 변경 가치
- **C6 `BACKEND_UPLOAD_TIMEOUT_SEC`** (기본 5.0) — 영상 업로드 도입 시 재검토

### 3-3. 작업 방식
1. `app/core/config.py`의 `Settings`에 항목 추가 (이미 있는 `Z_SETTLE_SEC` 옆에 묶음 정리)
2. `.env.example`에 예시·코멘트 추가
3. 호출 위치(`scan_queue.py` 외)에서 `motion_svc.settings.{이름}` 또는 `settings.{이름}`로 참조
4. 모듈 상단 상수(`_OVERVIEW_Z_MM`, `MAX_ITERATIONS`)는 settings 참조 패턴으로 교체

## 4. 우선순위·진행 시점

- **현재 운영 상황**: 임베팀 물리 조정으로 흔들림 해소. 즉시 튜닝 필요 없음.
- **본 plan 진행 시점 후보**:
  - 운영 중 다른 안정화 sleep도 임베팀 조정 vs 코드 sleep 튜닝 비교 검토할 때
  - 영상 업로드 도입(`BACKEND_UPLOAD_TIMEOUT_SEC` 재검토 시기)
  - 다른 plan들 정리 후 코드 정합 작업과 함께
- **우선순위**: 🟢 낮음. 통합 기능 안정화·다음 PR 이후 한가할 때.

## 5. 작업 분량 예상

- 1차(sleep 3종): `config.py` 3줄 추가 + `.env.example` 3줄 + 호출처 3곳 교체 = ~10 LOC
- 2차(C4~C6): 추가 ~10 LOC
- 전체: 20 LOC 안쪽, 30분 안쪽 작업

## 6. 비고

- 본 plan은 **선택적 후속 작업**. 운영상 시급한 트리거 없으면 진행 안 해도 무방.
- 임베팀이 향후 sleep 시간 추가 조정을 요청하면 본 plan 즉시 진행 (각 항목별 .env로 즉시 튜닝 가능해짐).
- `Z_SETTLE_SEC`이 이미 분리된 선례를 그대로 따르면 됨 — 새 패턴·결정 사항 없음.
