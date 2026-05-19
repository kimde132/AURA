# ADR-039: SSS 연동 전략 — enterprise 메인 + DCA 주도 루프

## 날짜
2026-05-15 (최초) · 2026-05-19 (retry 분기 정정)

## 상태
확정

## 배경

자체 SSS(`onpremise/analysis`, ADR-038)를 GPU EC2에 배포해 운영했으나 GS1-128 바코드 판독 한계가 확인되어 기업 측 SSS로 복귀해야 함이 명확해짐. 동시에 SSS 주도 루프(SSS가 매 분기마다 DCA에 motion 명령을 보내는 구조)는 SSS-DCA 왕복 지연·동기화 복잡도를 키우므로 루프 주체를 누가 가져야 하는지도 함께 결정해야 했다.

또한 SSS 응답의 retry 표현(`next_action == "RETRY"` 값이 실제로 사용되지 않고 `retry_target_ids` 필드로 표현됨)이 코드와 어긋난 상태로 남아 있어 본 ADR을 갱신해 정합을 명시한다.

## 결정

### SSS 백엔드 — enterprise 메인
- `SSS_MODE=enterprise`(`http://paymentinapp.iptime.org:9000`)를 기본 운영 연결로 사용.
- `SSS_MODE=local`(`http://52.78.20.134:9000`, GPU EC2)은 ADR-038 자체 SSS 흔적으로 남기되 운영 트래픽 미사용. 코드는 `feature/sss-self-impl` 브랜치에 보존.
- `SSS_BASE_URL` 직접 지정 시 SSS_MODE 무시(테스트 환경 대응).

### 루프 주체 — DCA
DCA가 다음 시퀀스를 주도한다.

```
/scan-queue 수신
  ↓
goto_sec → snap(1회) → z_home → analyze/overview (최초 forward)
  ↓
next_action 분기:
  SECTION_FINISH        → 종료
  MOVE_FRONT/BACK       → Z 이동 후 재촬영 + 후속 분석 (frame_id++)
  MOVE_LEFT/RIGHT/...   → XY 이동 후 재촬영 + 후속 분석 (frame_id++)
  그 외(미정의값)        → unknown 분기 강제 종료
```

### retry 분기 — `retry_target_ids` 기반 (2026-05-19 정정)
- SSS 응답에는 `next_action == "RETRY"` 값이 존재하지 않는다. retry 의도는 응답의 `retry_target_ids: list[int]` 필드로 표현된다.
- **재촬영 후** 호출 엔드포인트는 `retry_target_ids` 유무로 분기:
  - 비어있음 → `analyze_overview` 계속
  - 있음 → 각 `target_item_id`별로 `analyze_retry` 호출 (MAX_RETRY=3, ADR-036 §retry 흐름)
- 상세 결정 항목·근거(P1~P6)는 [`docs/plan/scan_queue_retry_branch_alignment.md`](../plan/scan_queue_retry_branch_alignment.md) §3 참조.

### Mock 전환
`ANALYSIS_MOCK_MODE` 환경변수는 레거시. 런타임 전환은 `/mock-control` 페이지에서 ON/OFF + 시나리오 선택 (ADR-046).

## 이유

- **enterprise 채택**: 자체 SSS의 GS1-128 판독 한계로 운영 정확도 미달 (ADR-038 폐기 사유).
- **DCA 주도**: SSS는 stateless로 유지(이미지 받아 분석·next_action만 반환). 루프 상태(섹션 큐, person_count 게이팅, scan_state push)는 DCA가 단일 소유. SSS-DCA 왕복 지연 감소 + Mock 전환 단순화.
- **retry_target_ids 분기**: deterministic AI 특성상 같은 이미지를 다시 보내는 retry는 의미 없음. SSS는 *다른 시야로 재시도*를 의도하므로 MOVE_* 이동 + 재촬영 + `analyze_retry` 호출이 본질. 이전 코드(`next_action == "RETRY"`)는 죽은 분기였음.

## 영향 범위

- `onpremise/embedded/device_control_api/app/api/v1/scan_queue.py` — `_scan_section` 루프, retry 분기 (RETRY 죽은 코드 제거 + `_run_post_recapture_analysis` helper)
- `onpremise/embedded/device_control_api/app/services/motion_service.py` — `execute_analyze_overview` / `execute_analyze_retry`
- `onpremise/embedded/device_control_api/app/real/analysis_server_real.py` — SSS HTTP multipart
- `docs/api/sss/external_api.md` — SSS 컨트랙트 정본
- `docs/api/mqtt/protocol.md` §4-3 — retry 흐름 다이어그램
- `docs/plan/scan_queue_retry_branch_alignment.md` — 분기 정합 plan

## 폐기 처리

- ADR-038 (자체 SSS GPU EC2 독립 배포) → 본 ADR로 대체.
- 자체 SSS 코드는 `feature/sss-self-impl` 브랜치 보존, master에서는 삭제.
