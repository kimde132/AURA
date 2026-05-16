# Zone 도메인 — Backend API 합의 결과

> **작성**: Frontend (BK), 최초 2026-05-11
> **합의 정착일**: 2026-05-14 (Backend 신설 완료 사항 반영)
> **이동**: 2026-05-16 — requests/ → agreements/ (합의 완료 정착으로 분류 전환)
> **커버 페이지**: 03-1 Zone Overview / 03-2 Zone Detail / 03-3 Section Detail

본 문서는 03 Zone 도메인 페이지 작업 진입을 위해 frontend 시점에서 제기한 backend API 갭 5건의 합의 결과 요약입니다. 본격 협의 본문 + 옵션 비교는 git history 또는 [`pending_design_decisions.md`](../../../progress/pending_design_decisions.md) 의 관련 §x 참조.

---

## 1. 합의 결과 요약

| 항목 | Backend 반영 | Frontend 정합 검증 |
|---|---|---|
| §3.1 `/scope/zones` 응답 보강 (3 필드: section_count / low_stock_section_count / below_standard_sku_count) | ✅ 적용 | 검증 필요 (`pending §2.48` 와 별개 — 차후 실 API 모드 검증) |
| §3.2 `GET /inventory/zones/{zone_id}/sections` 신설 | ✅ 적용 | 검증 필요 |
| §3.3 `GET /inventory/zones/{zone_id}/sections/{section_id}` 신설 | 🟡 부분 적용 (endpoint + skus[] + open_alert_count ✅ / Section-level 4 필드 미적용) | 옵션 A (frontend 우회) 채택 — `zoneApi.js` 합성 코드 운영 중 |
| §3.4 `/inventory/events` 에 `section_id` query 추가 | ✅ 적용 (backend 4-layer 모두 반영 확인) | ⚠️ **Frontend type mismatch 발견** — `pending §2.48` 추적 |
| §3.5 Section 좌표 (x/y/width/height) | 🔵 Post-MVP | frontend config (`src/config/sectionLayout.js`) MVP 운영 |

---

## 2. 진행 중 추적 항목

### §3.4 frontend type mismatch (2026-05-16 발견)

Backend `section_id: int` 기대 vs frontend mock `'sec-A1'` string 형태 불일치. backend 코드는 정상 반영되어 있으나 frontend 측 type 정합으로 인해 실 API 호출 실패. 자세한 검증 결과 + 해결 방안 3개는 [`progress/pending_design_decisions.md §2.48`](../../../progress/pending_design_decisions.md) 참조.

**Frontend 측 액션 필요**:
- 단기: `zoneApi.js:68` 에 `parseSectionId` 헬퍼 적용 (1줄)
- 중기: mock 데이터 INT 일괄 변환 (실 API 검증 turn)

### §3.1 ~ §3.2 — backend 반영 ✅, frontend 검증 미실행

backend는 다음을 반영했다고 명시했으나 frontend 실 API 모드 검증을 아직 끝까지 돌리지 못한 상태. `pending §2.48` 의 type mismatch 가 cascade 영향 줄 가능성 있으므로 함께 점검 필요.

### §3.3 — 부분 적용, frontend 우회 운영 중

Section-level 4 필드 (`pending_count`, `in_process_count`, `critical_count`, `last_event_at` 등 합의 항목) 미적용. frontend가 `zoneApi.js` 합성으로 우회 중. backend가 4필드 추가 시 합성 코드 제거 + 1줄 전환.

---

## 3. 변경 이력

| 일자 | 내용 |
|---|---|
| 2026-05-11 | 최초 요청 작성 (frontend) |
| 2026-05-14 | Backend §3.1 / §3.2 / §3.4 적용 완료. §3.3 부분 적용. |
| 2026-05-16 | requests/ → agreements/ 이동. §3.4 frontend type mismatch 발견 → `pending §2.48` 분리 추적. |

---

## 4. 단일 진실 / 추가 트래킹

본 문서는 합의 완료 요약입니다. 다음 항목은 별도 위치에서 추적:

- frontend type mismatch 검증: [`pending §2.48`](../../../progress/pending_design_decisions.md)
- 실 API 모드 검증 결과 (전반): work_plan 진척 / agreements 표의 "Frontend 정합 검증" 컬럼
- backend Post-MVP 후속: [`post_mvp_backlog.md`](../post_mvp_backlog.md)
