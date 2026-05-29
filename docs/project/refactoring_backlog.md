# Refactoring Backlog

인수인계 시점(2026-05-29) 기준 코드 리뷰에서 식별된 항목 중,
회귀 위험·작업량을 고려해 **인수자에게 후속 작업으로 넘긴** 리팩토링 목록.

이번 `delivery/handover` 브랜치에서 같이 적용한 fix 목록은 git log 참고:
- 보안 default 정리 (`MQTT_USERNAME` / `MQTT_PASSWORD` / `JWT_SECRET` 운영 검증)
- 사장 reference 제거 (`docs/plan/` 폴더는 본 브랜치에서 삭제됨)
- docs path 정합화 (`vision → action_recognition`, `ai/ → action_recognition/`)

---

## P1 — 시니어 입장 즉시 후속 작업 권장

### B1. `edge/device_control_api` — module-level env 평가 제거

**위치:** [`edge/device_control_api/app/core/config.py:18`](../../edge/device_control_api/app/core/config.py#L18), [`edge/device_control_api/app/main.py:14`](../../edge/device_control_api/app/main.py#L14)

**현상:**
- `config.py` 가 module load 시점에 `_PLOTTER_MOCK = os.getenv(...)` 평가
- 이 때문에 `main.py` 가 *모든 import 이전에* `load_dotenv()` 를 강제 호출
- 결과적으로 main.py 상단이 `# noqa: E402` 무더기로 덮임

**시니어 관점:**
이는 깨끗한 import 순서를 망가뜨리는 hack. root cause 는 config 의 module-level env 평가.

**권장 fix:**
- `_PLOTTER_MOCK` 평가를 `Settings` 클래스 안의 `model_validator(mode="after")` 또는 `computed_field` 로 이동
- `main.py` 의 `load_dotenv()` 강제 호출 + `# noqa: E402` 제거
- pydantic-settings 의 `env_file=".env"` 자동 로드만으로 충분

**리스크:** 작음. mock 모드 동작 회귀 테스트 필요.

---

### B2. `edge/device_control_api` — TimeoutError 전역 핸들러 좁히기

**위치:** [`edge/device_control_api/app/main.py:61-66`](../../edge/device_control_api/app/main.py#L61-L66)

**현상:**
`@app.exception_handler(TimeoutError)` 가 Python builtin `TimeoutError` 를 catch.
MQTT 외부에서 발생한 timeout 도 동일하게 504 로 변환됨 → 디버깅 어렵게 만듦.

**권장 fix:**
- 명시적 예외 클래스 정의: `class MqttResponseTimeout(TimeoutError): ...`
- `JetsonClient` / `MqttPublisher` 가 timeout 시 이 예외 raise
- 핸들러를 `MqttResponseTimeout` 으로 좁힘

**리스크:** 작음. 호출처 grep 후 일괄 변경.

---

### B3. `edge/device_control_api` — `MotionService._handle_section_finish` 캡슐화

**위치:** [`edge/device_control_api/app/api/v1/scan_queue.py`](../../edge/device_control_api/app/api/v1/scan_queue.py) (L233, L250, L261, L286, L305, L327, L342)

**현상:**
`motion_svc._handle_section_finish(...)` private method (underscore prefix) 를
`scan_queue.py` 가 7곳에서 직접 호출 — 캡슐화 위반.

**권장 fix:**
- `MotionService.finalize_section(...)` public method 노출
- scan_queue.py 호출처 7곳 일괄 변경

**리스크:** 매우 작음. 단순 rename.

---

## P2 — 인수자 판단 영역 (큰 작업, 회귀 위험)

### B4. `scan_queue.py` 함수 분할

**위치:** [`edge/device_control_api/app/api/v1/scan_queue.py`](../../edge/device_control_api/app/api/v1/scan_queue.py) (533 LOC)

**현상:**
- `_scan_section()` 한 함수가 ~200줄
- snap → z_home → analyze → next_action 분기 → MOVE_FRONT/BACK → MOVE_XY → unknown → max_iter 모든 분기가 한 함수에 평탄화
- 같은 패턴 (snap + z_home_safe + emit + analyze) 이 MOVE_FRONT/BACK 분기와 MOVE_XY 분기에 중복

**권장 fix 후보:**
- `_recapture_and_analyze(...)` helper 추출 (MOVE 분기 공통화)
- `_handle_z_move()`, `_handle_xy_move()` 분리
- non_finish_count 시연 hotfix → 명시적 policy class 또는 settings 항목

**리스크:** 큼. 충분한 e2e 테스트 (현재 부재) 없이 진행 시 회귀.

---

### B5. DCA 단위 테스트 부재

**위치:** `edge/device_control_api/` 전체

**현상:**
- `tests/` 디렉토리 없음
- 단위·통합 테스트 0건
- 동시성·상태기계·외부 IO 결합도가 높은 코드 (motion_service / queue_service / scan_planner) 에 안전망 부재

**권장 fix:**
1. `scan_planner.plan_path()` (Held-Karp) 부터 — 순수 함수, 테스트 쉬움
2. `queue_service` 큐잉/draining 상태 전이
3. `motion_service` mock JetsonClient + MockAnalysisServer 로 e2e 시나리오

**리스크:** 없음. 회귀 안전망 자체.

---

### B6. 시연 hotfix 정착

**위치:** [`edge/device_control_api/app/api/v1/scan_queue.py:202-238`](../../edge/device_control_api/app/api/v1/scan_queue.py#L202-L238)

**현상:**
`non_finish_count > NON_FINISH_LIMIT` (2회) 시 강제 SECTION_FINISH —
"시연 시간 보호용" 코멘트와 함께 본 코드에 박혀 있음.

**시니어 관점:**
hotfix 자체는 합리적 (무한 분기 방어) 이지만, 본문 정착을 위해서는
- 정책 상수 (`SCAN_NON_FINISH_LIMIT`) 를 `Settings` 로 이동
- "시연 시간 보호" 표현 → "SSS 무한 분기 방어 정책" 으로 일반화

**리스크:** 매우 작음.

---

## P3 — 미세 정리

### B7. config.py — mock settle 분기 중복

**위치:** [`edge/device_control_api/app/core/config.py:51-57 + 74-84`](../../edge/device_control_api/app/core/config.py#L51-L84)

mock 분기를 두 곳에 동일하게 적용 — default 값과 `_force_zero_settle_on_mock` validator.
한 곳으로 모아도 됨.

### B8. motion_service.py — f-string logging 일관성

**위치:** [`edge/device_control_api/app/services/motion_service.py:68`](../../edge/device_control_api/app/services/motion_service.py#L68)

`log.info(f"[handle_event] type={event_type} ...")` 한 곳이 f-string,
다른 곳은 모두 `%` format. f-string 은 항상 평가됨 (DEBUG level 이라도).
`log.info("[handle_event] type=%s ...", event_type, ...)` 형식으로 통일.

### B9. main.py — inline `import os` 제거

**위치:** [`edge/device_control_api/app/main.py:47`](../../edge/device_control_api/app/main.py#L47)

module 상단으로 옮김. B1 fix 시 자연스럽게 같이 정리됨.

---

## 별도 영역 — backend

### B10. backend도 동일 패턴 점검

본 backlog 는 DCA 위주. backend (`backend/app/`) 도 동일 관점에서 점검 필요.
특히 `backend/app/services/expiry_service.py` (FEFO) 등 도메인 핵심 로직의
테스트 커버리지와 결합도 검토 가치 있음.

---

## 별도 영역 — 잔존 깨진 docs reference

본 브랜치에서 `docs/plan/` · `docs/adr/` · `docs/demo/` · `docs/project/07_decisions.md` 폴더·파일이 의도적으로 정리됐다. 인수자 정식 진입점(`docs/runbooks/` · `exec/` · `e2e/`) 의 깨진 link 는 함께 정리했으나, 다음 위치의 깨진 link 는 영향도 낮다고 판단해 그대로 둠. 다음 정리 라운드 시 일괄 fix 권장.

| 위치 | 깨진 reference | 영향 |
|---|---|---|
| [`action_recognition/sim/README.md:4,105`](../../action_recognition/sim/README.md) | `docs/plan/virtual_demo_simulators.md` | sim 시뮬레이터 설계 doc — 인수자 첫 진입점 아님 |
| [`frontend/src/components/sim/README.md:4`](../../frontend/src/components/sim/README.md) | `docs/plan/plotter_digital_twin.md` | FE sim 컴포넌트 설계 doc |
| [`docs/diagrams/erd.md:338`](../diagrams/erd.md) | `docs/plan/sections_normalization.md` (history note 안) | F3 정합 이슈 history — 본 issue 는 해소됨 |
| [`docs/frontend/specs/page_layout_outline.md:480`](../frontend/specs/page_layout_outline.md) | `docs/demo/demo_scenario_v2.md` | spec 본문 내 narrative 참조 |
| [`docs/frontend/architecture/socket_io_guide.md:83`](../frontend/architecture/socket_io_guide.md) | `07_decisions §알림 발송 조건` (텍스트 인용) | 결정 요약 doc 제거됨 |
| [`docs/submission/requirements_spec.md:266-267,404`](../submission/requirements_spec.md) | `docs/adr/`, `docs/plan/`, `docs/demo/` | **보존 의도** — 제출 시점 history record |

---

## 진행 가이드

- **순서 권장:** B5 (테스트) → B1, B2, B3 (P1) → B7, B8, B9 (P3) → B4, B6 (P2)
  테스트 없이 B4 부터 손대면 회귀 위험.
- **브랜치 전략:** 각 항목은 `refactor/<scope>` 브랜치로 분리 권장
  (`refactor/dca-config-validator`, `refactor/dca-mqtt-timeout` 등).
- **리뷰 기준:** P1 항목은 단순 fix 이므로 단일 PR.
  P2 항목은 RFC 또는 ADR 형태로 의도 정리 후 진행.
