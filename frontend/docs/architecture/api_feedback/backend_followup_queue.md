# Backend 전달 대기 큐 (수집함)

> **목적**: 마일스톤 진행 중 발견된 backend 요청·확인 사항을 **전달 전까지 모아두는 임시 수집함**.
> 어느 정도 쌓이면 정식 전달 문서(`requests/backend_*.md`)로 정리해 backend 에 한 번에 전달.
> 작성: Frontend (BK) · 갱신: 2026-05-17~
>
> ※ 이미 정식 전달된 협의는 `requests/` (전달 완료) · `agreements/` (회신 합의 완료) 참조.
> 본 파일은 **아직 안 보낸 것** 모음.

---

## Q-1. 실 배포 TopBar scope 단일 — customer/region seed 필요

- **현상**: 실 배포(`k14s302.p.ssafy.io`) 로그인 시 breadcrumb 이 `DHL > Singapore > site-001` **단일**. mock(dev)은 `DHL > Singapore > Warehouse 1 > Zone A` 4단계.
- **원인** (frontend 코드 확인): `auth_service.py:113` `"customer_ids": [customer_id] if customer_id else None` — **user 에 `customer_id`/`region_id` 값이 있어야 응답에 담김**. 실 배포 DB user/site 에 미연결 → `/auth/me` 가 `customer_ids: null` 반환 → frontend 임시 분기(site 단일).
- **backend 요청**:
  - ① 실 배포 DB 에 customers/regions 데이터 + users·sites 에 `customer_id`/`region_id` 연결 **seed**
  - ② (코드/schema 변경 불필요 — 응답 필드·로직은 이미 있음. **데이터만**)
- **frontend 측**: 코드 정상. backend 가 값 채우면 자동 4단계(`TopBar.js:108-111`). 회신 후 audit §2.4 임시 분기 1줄 제거.
- **출처/추적**: [pending §2.55](../../progress/pending_design_decisions.md) · `agreements/backend_api_audit_findings.md §2.4` 와 동일 라인
- **우선순위**: 데모 시 상단 노출. frontend 차단 아님(site 단일이라도 동작).

---

## Q-2. §6.5 scan 요약 4값 — frontend 노출 endpoint 필요

- **배경**: SSAFY §22-1 section 요약(전체 감지 / 식별 성공 / 식별 실패(UNKNOWN) / 이전 scan 대비 변화량 / 마지막 scan 시각)을 03-3 Section Detail 에 표시(§6.5).
- **backend 상태**: `scan_repo.py:30 scan_sessions` 컬렉션에 **데이터 존재**(upsert/update/get_scan_session). 단 **frontend 가 받을 경로 없음** — `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답에 미포함(추정).
- **backend 요청**:
  - 옵션 A: section detail 응답에 scan 요약 4값 + `last_scan_at` 포함
  - 옵션 B: 별도 `GET /scan-sessions?section_id=&latest=true`
  - backend 컨벤션 편한 쪽. (frontend 는 mock-first 로 화면 선행, 실 연결만 대기)
- **출처**: 고객 SSAFY §22-1 "권장 표시값"(위치 강제 X — frontend 는 recent events 위 작은 배너로 배치 예정). checklist §6.5.
- **frontend 측**: mock 4필드 추가 + 배너 구현은 회신 전 진행(mock-first). 실 API 경로만 본 회신 의존.
- **우선순위**: 그룹 A §6.5 작업과 병행. frontend 차단 아님(mock-first).

---

## Q-3. 수동 보정(`POST /inventory/manual`) 증가 정정 경로 — UX 의도 확인

- **배경**: F-014 02-2 SKU Detail 수동 보정 UI 진입(완료). `inventory_service.py:491 manual_adjust` 코드 확인 결과 **`delta>0`(증가)면 거절** ("수량 증가는 /inventory/inbound로 등록하세요"). 감소만 허용, 감소분은 batch FEFO(유통기한 임박순) 자동 차감.
- **현재 frontend 처리(5-A)**: 모달에서 입력값 > 현재면 inline 차단 + "증가는 New Inbound 사용" 안내. 우선 backend 현 계약대로 진행.
- **확인 요청 (의도 질문, 즉시 변경 요구 아님)**:
  - 실사 결과 **시스템보다 실재고가 많은 경우**(AI undercount)의 정정도 정상 운영 시나리오인데, 이를 `/inventory/inbound`(유효기간 필수 입력) 한 경로로만 받는 게 의도된 설계인지?
  - 그렇다면 그 양(+) 정정분의 `expiry_date`는 운영자가 실사 시 batch 라벨에서 확보한다는 전제인지? (frontend 안내 문구를 그 전제에 맞춰 다듬으려 함)
  - 별도 경로(예: manual 에 expiry 동반 +보정) 계획이 있는지, 아니면 inbound 겸용이 최종인지?
- **frontend 측**: 회신 무관하게 5-A로 진행(차단 아님). 회신에 따라 안내 문구만 1줄 조정.
- **출처/추적**: [pending §2.52](../../progress/pending_design_decisions.md) · 결정 5-A (BK 2026-05-18)
- **우선순위**: 낮음(동작 영향 없음, 문구 정합용).

## (이후 항목 여기 누적)
