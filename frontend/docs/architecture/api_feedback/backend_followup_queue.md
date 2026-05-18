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

---

## Q-4. frontend section API 응답에 `section_code` 포함 (ADR-030 정합)

- **배경**: ADR-030(확정)이 식별자 4종 분리 + **"프론트엔드 = `section_name` + `section_code` 표시"** 로 지정. 그러나 frontend용 쿼리(`inventory_repo.find_sections` / `find_sections_by_zone`)는 `section_id, section_name, zone_id, zone_name`만 SELECT → **`section_code` 미포함**(section_code는 `internal.py` AI settings-sync 에만 노출).
- **요청**: `/inventory/zones/{zone_id}/sections`, `/inventory/zones/{zone_id}/sections/{section_id}` 응답에 `s.section_code` 추가 (SELECT 한 컬럼 + 응답 모델 필드).
- **현재 frontend 처리(B)**: section_code 미수신이라 **`S-${section_id}` 파생**으로 `Sec-1 (S-1)` 표시 중. ADR-030 DDL 기본값(`CONCAT('S-', section_id)`)과 **동일값** → 화면 정상, 동작 차단 아님.
- **frontend 영향**: 코드는 `sectionCode ?? 'S-'+id` 폴백 형태라 **backend가 응답에 넣어주면 프론트 수정 0으로 자동 정합**. 안 넣어줘도 현 파생값으로 정상.
- **우선순위**: **낮음.** 파생값이 ADR-030 기본값과 일치하므로 동작상 무차단. 단 backend가 section_code 를 **커스텀 값으로 운영할 계획**이면 그땐 필수(파생값과 불일치 발생) → 노출 필요.
- **출처/추적**: ADR-030 · [pending §2.43](../../progress/pending_design_decisions.md) · 결정 B (BK 2026-05-18)

---

## Q-5. socket.io 실시간 push 런타임 합동 검증 (양측 코드 검증 완료 — 1줄 확인만 요청)

- **검증 완료(frontend)**: 양측 socket 코드 배선 확인 — backend `core/changestream.py`(`inventory_events`/`batches`/`alerts` watch → `sio.emit("inventory_update"|"alert", room=site_{site_id})`) + frontend `core/socket.js`(`subscribeSocket` 리스너, `auth:{site_id}` room join). **코드상 파이프라인 완결**.
- **frontend 단독 런타임 검증 불가 사유**(코드로 확인):
  - socket emit 은 컬렉션 쓰기(Change Stream)로만 발화. `register_inbound`(`inventory_service.py:556`)·`manual_adjust` 둘 다 **선행 Mongo `batches` 문서**(`get_batch_document`) 요구.
  - admin Swagger(`POST /admin/skus`·`PATCH /admin/capacity-settings`)는 MySQL 만 — Mongo `batches` 생성 경로 아님. batches 생성 = `/internal/scan/result`(분석서버 모방) 또는 seed 스크립트뿐.
  - 실 배포(`k14s302`) `GET /inventory/stock` = `items:[], total_count:0` → 트리거할 데이터 자체 없음.
- **backend 요청 (1줄 · 즉시 변경 요구 아님)**: seed 된 환경에서 로그인 site 와 동일 `site_id` 로
  `db.inventory_events.insertOne({ site_id:"<site>", event_type:"picking", zone_id:"<zone>", section_id:<int>, sku_id:"<sku>", before_qty:.., after_qty:.., delta_qty:.., created_at:ISODate() })`
  → backend 콘솔/소켓에서 `inventory_update` emit 발화 1회 확인. alert 채널은 동일 코드 경로라 함께 검증된 것으로 간주.
- **frontend 측**: 코드 변경 0. 회신(emit 발화 OK) 시 [pending §2.51](../../progress/pending_design_decisions.md) §2.8 종결.
- **출처/추적**: pending §2.51 §2.8 · `agreements/backend_api_audit_findings.md §2.8`
- **우선순위**: **낮음 · 데모 비차단.** dev mock 모드는 socketMock 으로 동작 + 코드 배선도 검증됨. 본 항목은 "실 배포 런타임 1회 확인"일 뿐 — **별도 seed 작업을 요구하는 게 아니라, 이미 seed/스크립트 보유 시 1줄 insert 로 끝나는 수준**의 확인 요청.

## (이후 항목 여기 누적)
