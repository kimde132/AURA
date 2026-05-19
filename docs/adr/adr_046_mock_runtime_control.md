# ADR-046: Mock 모드 제어 — 런타임 전환 + 시나리오 선택

## 날짜
2026-05-18

## 상태
확정

## 배경

초기 구조에서 SSS Mock 전환은 `ANALYSIS_MOCK_MODE=true|false` 환경변수로만 제어 가능했다. 그러나 운영 흐름에서 다음 한계가 드러남:
- 환경변수 변경은 **컨테이너 재시작**이 필요. 시연·디버깅 중 즉시 Mock/Real 전환 불가.
- Mock 시나리오를 단 한 가지(고정 응답)만 지원. 다양한 next_action 분기·retry 케이스·실패 케이스를 시뮬레이션하려면 코드 수정 필요.
- 시연·QA 단계에서 *원하는 시나리오*를 골라 실행하는 흐름이 빈번해짐.

## 결정

### 런타임 전환 — `/mock-control` 웹 페이지
- 환경변수 `ANALYSIS_MOCK_MODE`는 레거시로 표시(`docs/project/01_project_context.md`에 명시).
- DCA 컨테이너에 `/mock-control` 페이지 신설: Mock ON/OFF 토글 + 시나리오 선택 UI.
- 상태는 **메모리 기반** (`app/core/mock_state.py`) — DCA 재시작 시 Mock OFF로 초기화 (운영 안전).

### Mock 시나리오 6개
| 번호 | 시나리오 | 의도 |
|---|---|---|
| 1 | 즉시 성공 | SECTION_FINISH 즉시 응답, 모든 아이템 CONFIRMED |
| 2 | RETRY | retry_target_ids에 N개 ID, MAX_RETRY까지 시뮬레이션 |
| 3 | MOVE_UP_SECTION | XY 이동(상단 섹션) 후 재촬영 케이스 |
| 4 | MOVE_FRONT + RETRY | Z 근접 후 재촬영 + retry_target_ids 동반 |
| 5 | 일부 PENDING | save_status가 mixed (CONFIRMED + PENDING + RETRY_REQUIRED) |
| 6 | 전량 실패 | 모든 아이템 read_success=false, UNKNOWN 확정 |

### scan_id별 시나리오 단계 제어
- `scan_id`별 `call_count`를 메모리에서 관리 (`mock_state.increment_call`).
- 시나리오가 단계별 응답을 가지면 call_count에 따라 다음 단계 응답 반환.
- 예: 시나리오 2(RETRY)는 첫 호출에 MOVE_*+retry_target_ids, 다음 retry 호출에 SECTION_FINISH 등.

### 모듈 구성
| 파일 | 역할 |
|---|---|
| `app/core/mock_state.py` | Mock 활성화 여부, 시나리오 번호, scan_id별 call_count |
| `app/mock/scenarios.py` | 시나리오별 단계별 응답 정의 (AnalysisResponse 객체) |
| `app/api/v1/mock_control.py` | `/mock-control` 페이지 + Mock 상태 변경 API |

## 이유

- **시연·QA 효율**: 컨테이너 재시작 없이 시나리오를 즉시 전환. 발표·인계 시 빠른 흐름 시연.
- **운영 안전**: 메모리 기반이라 DCA 재시작 시 자동으로 Mock OFF. 운영 중 우발적 Mock 잔존 방지.
- **다양한 분기 시뮬레이션**: SSS의 실제 응답 패턴(MOVE_FRONT, retry_target_ids, UNKNOWN 등)을 골라가며 테스트 가능. 단일 응답 mock으로는 검증 불가능했던 흐름이 가능.
- **single source of truth**: Mock 활성/시나리오 상태가 `mock_state` 한 모듈에 집중 — 분기 오류 위험 ↓.

## 영향 범위

- `onpremise/embedded/device_control_api/app/core/mock_state.py` (신규)
- `onpremise/embedded/device_control_api/app/mock/scenarios.py` (신규)
- `onpremise/embedded/device_control_api/app/api/v1/mock_control.py` (신규)
- `onpremise/embedded/device_control_api/app/real/analysis_server_real.py` — `is_mock_enabled()` 체크 분기 추가
- `docs/project/01_project_context.md` — `ANALYSIS_MOCK_MODE` 레거시 표시
- `.env.example` — `ANALYSIS_MOCK_MODE` 코멘트 갱신

## 관계
- ADR-039 (SSS 연동 전략) → 본 ADR로 Mock/Real 전환 흐름 단순화
- ADR-024 (분석 서버 응답 처리) → 본 ADR의 시나리오가 ADR-024 처리 파이프라인을 검증
