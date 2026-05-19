# ADR-037 ~ ADR-047 정본 파일 backfill 작업

> 작성일: 2026-05-19
> 상태: 협의 중 (작업 대기)
> 관련 문서: [`../project/07_decisions.md`](../project/07_decisions.md) (ADR 한 줄 요약), [`../adr/`](../adr/)

## 1. 배경

`docs/project/07_decisions.md`에는 **ADR-001 ~ ADR-047 한 줄 요약**이 있으나, `docs/adr/` 폴더의 **정본 파일은 ADR-036까지만 존재**. ADR-037 ~ ADR-047 **11개가 정본 파일 부재 상태**.

git log에서 ADR-039 / ADR-046 / ADR-047 등이 언급되는 커밋이 있으나, ADR 본문 파일은 함께 추가되지 않음. 결과적으로 ADR 인덱스(07_decisions)와 정본(`docs/adr/`)의 정합성이 깨진 상태.

### 영향
- 다른 문서(02_backend_structure, 03_db_schema, 04_api_endpoints, plan 파일들)에서 ADR-037~047을 참조할 때 정본 부재.
- ADR 한 줄 요약만으로는 결정의 배경·이유·영향 범위를 알 수 없음.
- 향후 인계·온보딩 시 결정 근거 추적 곤란.

## 2. 누락된 ADR 목록

| # | 제목 (07_decisions 기준) | 핵심 결정 |
|---|---|---|
| 037 | DCA 큐 게이팅 범위 + MQTT 타임아웃 정책 확정 | `/set-position` 큐 게이팅 추가. 액션별 개별 타임아웃 도입 (goto_sec/goto_xy 60s 등). 기존 단일 10s 폐기 |
| 038 | GPU EC2 분석 서버 독립 배포 (레거시) | 폐기 — ADR-039로 대체. 자체 SSS의 GS1-128 판독 한계로 enterprise SSS 복귀 |
| 039 | SSS 연동 전략 | enterprise SSS 메인 연결. DCA 주도 루프. retry는 retry_target_ids 분기로 정정 ([`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md) 참조) |
| 040 | MySQL aura 유저 생성 방식 | init SQL + Jenkins 이중 방어 |
| 041 | 재고 관리 기준값 방식 전환 | depth delta 폐기, 스캔 절대값 기반. FEFO 감지(ADR-013) 유지. ADR-025 한 층 진열이 전제 |
| 042 | 초기 스캔 정책 (last_scanned_at) | NULL → 초기 스캔 판정. batches 초기화만, inventory_events 미생성 |
| 043 | GS1-128 바코드 파싱 정책 | AI(01) GTIN 추출. AI(17) 유통기한 추출. SSS expiry_date 우선, null 시 바코드에서 자동 추출 |
| 044 | batch 단위 유통기한별 확정 | batch = (section_id, sku_id, expiry_date) 단위. ADR-043 GS1-128 파싱의 논리적 완성 |
| 045 | MongoDB → MySQL 동기화 Post-MVP 확정 | E2E 안정화 이전에는 MongoDB 풍부 저장에 집중. Change Stream 동기화 보류 |
| 046 | Mock 모드 제어 방식 확정 | `/mock-control` 웹 페이지에서 ON/OFF + 시나리오 6개 선택. 런타임 전환. `ANALYSIS_MOCK_MODE` 레거시 |
| 047 | DCA DB 의존성 제거 (BE REST + asyncio) | section_repo_mysql.py → section_repo_http.py. Redis person_count → asyncio 변수 |

## 3. 작업 방식

### 3-1. ADR 작성 우선순위

| 순위 | ADR | 이유 |
|---|---|---|
| 1차 | 047 / 044 / 041 / 039 | 최근 결정 + 영향 범위 큼 (DCA/BE/DB 구조 변경) |
| 2차 | 037 / 042 / 043 / 046 | 보조 결정 (정책·운영 모드) |
| 3차 | 038 / 040 / 045 | 정리 (폐기 ADR, 인프라 보조, Post-MVP 보류) |

### 3-2. 한 ADR 작성 시 사용 자료

- **기본 골격**: 07_decisions 한 줄 요약
- **관련 plan**:
  - ADR-039 → [`scan_queue_retry_branch_alignment.md`](scan_queue_retry_branch_alignment.md) (retry 흐름 정정)
  - ADR-039 → [`sss_contract_alignment.md`](sss_contract_alignment.md) (SSS 컨트랙트)
  - ADR-039 → [`scan_image_upload_dca.md`](scan_image_upload_dca.md) (이미지 흐름)
  - ADR-041 → 관련 BE 코드 (`internal_service.py`)
  - ADR-044 → 관련 BE 코드 (batches reconcile 로직)
  - ADR-047 → DCA 코드 (`section_repo_http.py`, `queue_service.py`)
- **관련 코드 위치**: `git log -S <키워드>`로 도입 커밋 추적
- **번복/관계**: 07_decisions §"ADR 번복/수정 관계" 표 참조

### 3-3. ADR 템플릿 (ADR-036 등 기존 ADR 기준)

```markdown
# ADR-NNN: 제목

## 날짜
YYYY-MM-DD

## 상태
확정 / 폐기 / 번복(ADR-XXX로 대체) 등

## 배경
- 결정이 필요했던 상황·문제

## 결정
- 무엇을 어떻게 하기로 했는지

## 이유
- 왜 그 결정인지

## 영향 범위
- 코드/DB/문서/API 위치

## 폐기 처리 (해당 시)
- 폐기된 대안과 이유
```

## 4. 작업 단위 옵션

| 옵션 | 내용 | 장점 | 단점 |
|---|---|---|---|
| **(a)** | 한 번에 11개 모두 작성 | 일관성, 한 번에 정리 끝 | 검토 부담 큼, 한 커밋이 비대 |
| **(b)** | 단계적 작성 (4 + 4 + 3) | 검토 부담 분산, 1차 완료 시 가장 중요한 정본 확보 | 작업 분산, 다중 커밋 |
| **(c)** | 1차 4개만 작성, 나머지 후속 | 최소 분량으로 핵심 ADR 확보 | 2/3차 ADR은 한 줄 요약만 유지 — 불완전 |

**추천: (b) 4-4-3 분할**. 1차(047/044/041/039) 작성 → 검토 → 2차(037/042/043/046) → 3차(038/040/045) 순.

## 5. 검증

- 각 ADR 작성 후 07_decisions 한 줄 요약과 본문 내용 정합 확인
- ADR 본문이 다른 plan/문서에서 어떻게 참조되는지 cross-link 추가 (예: `scan_queue_retry_branch_alignment.md`가 ADR-039로 승격될 때 plan → ADR 링크 갱신)
- 폐기/번복 관계가 ADR 본문 §"상태"에 명시되는지 (예: ADR-038은 ADR-039로 대체)
- `docs/api/dca/http_api.md` §10 확정 사항 표의 ADR 번호 참조가 정본 파일과 연결되는지

## 6. 비고

- 본 작업은 코드 변경 없이 문서만 추가하므로 위험도 낮음.
- 1차 4개(047/044/041/039)는 최근 plan들과 직접 연결되므로 plan 본문을 ADR 본문 작성 시 활용 가능 — 작업 효율 ↑.
- 본 plan 자체도 작성 완료 시 [`README.md`](README.md) 인덱스에 자연스럽게 등재됨 (현재 plan README는 등재 표 없이 흐름만 정의 — 등재 표 추가는 별도 정리 작업).
- 모든 통합 기능이 안정화된 후([`section_mappings_invalidation_webhook.md`](section_mappings_invalidation_webhook.md) 보류 정책과 일관) ADR 작성도 진행할 수 있으므로, 본 plan은 우선순위가 가장 높지는 않음.
