# Backend 협의·확인 요청 모음 (Frontend → Backend)

> **백엔드 담당자께.** 아래 항목들은 frontend 가 모든 화면을 **mock-first 로 먼저 완성**해 둔 상태에서 발견·정리한 것입니다. 빠진 연결부는 frontend 가 **mock 으로 임시로 메워 둔** 덕분에 **데모/마감 일정은 막히지 않습니다.**
>
> ⚠️ 다만 **"안 막힘"이 "안 해도 됨"은 아닙니다.** mock 은 *임시 대체*일 뿐, 실제 연결·운영에는 결국 backend 의 구현/회신이 필요한 항목들입니다(일부는 진짜 Post-MVP·선택이라 그건 항목별로 명시). 정리해 전달드리는 이유도, frontend 의 현재 mock/폴백을 **실제로 어느 방향으로 연결·정합할지가 backend 의 실제 상태/계획에 달려 있기** 때문입니다. 그래서 "이렇게 해주세요"가 아니라 **"현재 FE 는 mock 으로 이렇게 동작 중이고, 그래서 backend 현황이 이런 점에서 중요한데, 가능한 선택지는 이렇습니다 — 편하신 방향으로 회신/반영 부탁드립니다"** 형태로 적었습니다.
>
> 읽는 법: 각 항목 = *배경 / 현재 FE(mock) 처리 / 여쭙는 것·선택지 / 우선순위*. 대부분 **협의·확인 톤, 데모 비차단**입니다. 부담되시면 **데모 일정 기준으로 순서를 미루셔도 됩니다** — 단 이는 *급하지 않다*는 뜻이지 *불필요하다*는 뜻이 아닙니다(항목 자체는 유효, mock 은 영구 대체 아님).
>
> ─ (내부 메타) **정식 전달 문서** (`requests/` — 2026-05-19 수집함에서 승격·정리). 작성 Frontend(BK), 갱신 2026-05-17~. 회신 합의 시 → `agreements/`.

---

## Q-1. 실 배포 TopBar scope 단일 — customer/region seed 필요

- **현상**: 실 배포(`k14s302.p.ssafy.io`) 로그인 시 breadcrumb 이 `DHL > Singapore > site-001` **단일**. mock(dev)은 `DHL > Singapore > Warehouse 1 > Zone A` 4단계.
- **원인** (frontend 코드 확인): `auth_service.py:113` `"customer_ids": [customer_id] if customer_id else None` — **user 에 `customer_id`/`region_id` 값이 있어야 응답에 담김**. 실 배포 DB user/site 에 미연결 → `/auth/me` 가 `customer_ids: null` 반환 → frontend 임시 분기(site 단일).
- **부탁드리고 싶은 것** (FE 는 site 단일 폴백으로 현재 정상 동작 — 실 배포 breadcrumb 4단계 복원만 backend 데이터에 달려 여쭙니다):
  - ① 실 배포 DB 에 customers/regions 데이터 + users·sites 에 `customer_id`/`region_id` 연결 **seed**
  - ② (코드/schema 변경 불필요 — 응답 필드·로직은 이미 있음. **데이터만**)
- **frontend 측**: 코드 정상. backend 가 값 채우면 자동 4단계(`TopBar.js:108-111`). 회신 후 audit §2.4 임시 분기 1줄 제거.
- **출처/추적**: [pending §2.55](../../../progress/pending_design_decisions.md) · `agreements/backend_api_audit_findings.md §2.4` 와 동일 라인
- **우선순위**: 데모 시 상단 노출. frontend 차단 아님(site 단일이라도 동작).

---

## Q-2. §6.5 scan 요약 4값 — frontend 노출 endpoint 필요

- **배경**: SSAFY §22-1 section 요약(전체 감지 / 식별 성공 / 식별 실패(UNKNOWN) / 이전 scan 대비 변화량 / 마지막 scan 시각)을 03-3 Section Detail 에 표시(§6.5).
- **backend 상태**: `scan_repo.py:30 scan_sessions` 컬렉션에 **데이터 존재**(upsert/update/get_scan_session). 단 **frontend 가 받을 경로 없음** — `GET /inventory/zones/{zone_id}/sections/{section_id}` 응답에 미포함(추정).
- **여쭙고 싶은 것 (선택지 — backend 편하신 쪽)**:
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
- **출처/추적**: [pending §2.52](../../../progress/pending_design_decisions.md) · 결정 5-A (BK 2026-05-18)
- **우선순위**: 낮음(동작 영향 없음, 문구 정합용).

---

## Q-4. frontend section API 응답에 `section_code` 포함 (ADR-030 정합)

- **배경**: ADR-030(확정)이 식별자 4종 분리 + **"프론트엔드 = `section_name` + `section_code` 표시"** 로 지정. 그러나 frontend용 쿼리(`inventory_repo.find_sections` / `find_sections_by_zone`)는 `section_id, section_name, zone_id, zone_name`만 SELECT → **`section_code` 미포함**(section_code는 `internal.py` AI settings-sync 에만 노출).
- **부탁드리고 싶은 것** (FE 는 `S-{id}` 파생 폴백으로 정상 동작 — backend 가 section_code 를 커스텀 값으로 운영할 계획일 때만 필수라, 그 계획 여부와 함께 여쭙니다): `/inventory/zones/{zone_id}/sections`, `/inventory/zones/{zone_id}/sections/{section_id}` 응답에 `s.section_code` 추가 (SELECT 한 컬럼 + 응답 모델 필드).
- **현재 frontend 처리(B)**: section_code 미수신이라 **`S-${section_id}` 파생**으로 `Sec-1 (S-1)` 표시 중. ADR-030 DDL 기본값(`CONCAT('S-', section_id)`)과 **동일값** → 화면 정상, 동작 차단 아님.
- **frontend 영향**: 코드는 `sectionCode ?? 'S-'+id` 폴백 형태라 **backend가 응답에 넣어주면 프론트 수정 0으로 자동 정합**. 안 넣어줘도 현 파생값으로 정상.
- **우선순위**: **낮음.** 파생값이 ADR-030 기본값과 일치하므로 동작상 무차단. 단 backend가 section_code 를 **커스텀 값으로 운영할 계획**이면 그땐 필수(파생값과 불일치 발생) → 노출 필요.
- **출처/추적**: ADR-030 · [pending §2.43](../../../progress/pending_design_decisions.md) · 결정 B (BK 2026-05-18)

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
- **frontend 측**: 코드 변경 0. 회신(emit 발화 OK) 시 [pending §2.51](../../../progress/pending_design_decisions.md) §2.8 종결.
- **출처/추적**: pending §2.51 §2.8 · `agreements/backend_api_audit_findings.md §2.8`
- **우선순위**: **낮음 · 데모 비차단.** dev mock 모드는 socketMock 으로 동작 + 코드 배선도 검증됨. 본 항목은 "실 배포 런타임 1회 확인"일 뿐 — **별도 seed 작업을 요구하는 게 아니라, 이미 seed/스크립트 보유 시 1줄 insert 로 끝나는 수준**의 확인 요청.

---

## Q-6. Section 등록 endpoint·계약 + "현재 장비좌표 자동 저장" 가능 여부 (협의 — 필수 구현 아님)

> 이 항목은 "이렇게 해주세요" 요구가 아니라, **고객 SSAFY §8 의 section 등록을 frontend가 현 가능 범위로 mock-first 구현했는데, 실 연결 endpoint·계약 + 더 나은 방식**에 대한 backend 의견 요청입니다.

- **배경 (고객 요청 + 그 변경)**: SSAFY §8 (line 418 "section 영역 드래그 후 **현재 장비 좌표와 함께 저장**", line 432 "section 드래그 설정") = 고객 요청. 단 **고객이 카메라-드래그 전제는 본인 오해라며 철회**. backend `image_roi` = MVP 제외 확정(`06_pending_tasks:517`). x/y/z_mm = HW 실측 전 NULL.
- **frontend 현 구현 (mock-first, 가짜 아님)**: 03-2 Zone Detail `+ Register Section` 모달(OPS_MANAGER·SUPER_ADMIN). 드래그 캔버스 아닌 **식별자/좌표 폼**. `zoneApi.createSection` → 현재 `mockCreateSection`. 계약:
  `POST { zone_id, section_name, section_no, section_code?(미지정 시 S-{no}), x_mm?, y_mm?, z_mm?, camera_id? }`
- **확인 요청 (의견 부탁, 즉시 변경 요구 아님)**:
  - section 등록/수정 frontend endpoint 경로·응답 계약을 위 payload 기준으로 확정 가능한지? (backend 컨벤션 편한 형태 우선 — 위는 출발 제안)
  - 원안의 "**드래그 시점 현재 플로터 좌표 자동 저장**"을, 현 구현은 *좌표 수동 입력*으로 대체했음. 향후 backend/장비가 **현재 장비 좌표를 조회/주입**해줄 수 있는 경로가 있으면 그 흐름(등록 시 현재 좌표 자동 채움)으로 정합 가능 — 그런 경로/계획이 있는지? 없으면 수동 입력 + HW 실측 후 갱신으로 갑니다.
  - 권한선(현 OPS_MANAGER·SUPER_ADMIN)·section_code 자동(S-{no}) 정책이 backend 와 어긋나지 않는지?
- **frontend 측**: 회신 무관하게 mock-first 로 동작·데모 가능. 회신 시 `zoneApi.createSection` 의 `http.post` 한 줄만 실 경로로 = UI/검증/계약 변경 0.
- **출처/추적**: 고객 SSAFY §8 · [pending §2.44](../../../progress/pending_design_decisions.md) · 결정 C-2 (BK 2026-05-19)
- **우선순위**: 중 — **필수 구현 기능 아님**(고객도 드래그 철회, MVP=admin seed 로도 동작). frontend 차단 아님.
- **[2026-05-19 갱신]** `agreements/backend_device_api_agreements.md §4` 에서 **§3.4 "Section CRUD 권한" = 후속 회차 분리**로 backend 가 명시 인지함(이번 device 회차 §3.0 scan 트리거만 확정). → 본 Q-6 = **backend 가 후속 회차 대상으로 인지된 상태, 계약 미확정 유지**. C-2 frontend mock-first 그대로 동작·데모 가능. 후속 device 회차 회신 시 endpoint·권한·계약 확정 → `zoneApi.createSection` http.post 1줄만 교체.

## Q-7. (가벼운 확인) §3.0 scan 트리거 endpoint 배포 시점 — 결정 요청 아님

> 새로 정해달라는 게 **아닙니다.** `agreements/backend_device_api_agreements.md §1·§2` 에서 이미 backend 가 확정해 주신 계약(`POST /api/v1/scans` + Socket.io `scan_state`)의 **구현/배포 시점만** 부담 없이 알고 싶은 가벼운 확인입니다.

- **상태**: 계약 확정 완료(재논의 불필요). frontend 는 mock-first 로 이미 구현·동작 — 회신 없어도 데모 정상.
- **확인하고 싶은 것 (한 줄)**: 위 endpoint·`scan_state` 가 MVP 데모(05-21) 전 배포될지 / 아니면 데모는 frontend mock 으로 가도 되는지 — **둘 중 무엇이든 frontend 는 차단 없음**, 일정만 참고하려는 것.
- **frontend 측**: backend ship 시 `scanApi.js` `SCAN_API_BACKEND_READY = true` + `scanStore.wireSocket()` 2줄만 → 실 연결(UI 변경 0).
- **출처/추적**: agreement §1·§2·§3 · [pending §2.45](../../../progress/pending_design_decisions.md) · 결정 C-3 (BK 2026-05-19)
- **우선순위**: 낮음 — 차단 아님, 부담 주지 않는 일정 핑.

---

## Q-8. `POST /api/v1/scans` 인가 role 상수 레거시 — 현 4역할 전원 403 (Q-7 동반 처리)

- **발견 (frontend 역할 게이팅 #1 audit, 2026-05-19)**: backend `app/api/v1/scans.py` `_MANUAL_TRIGGER_ROLES = {"operation_admin","site_admin"}` = **현 JWT role 코드와 불일치**. 현 role(`models/admin.py`) = `super_admin / ops_manager / field_manager / ai_monitor` → 매핑 부재로 **수동 스캔 트리거가 4역할 전원 403**.
- **frontend 측**: 인가는 backend 책임 — 프론트 코드로 못 고침. 현재 scanApi `SCAN_API_BACKEND_READY=false` → mock 반환이라 **지금은 라이브 무해**(데모 정상). **ship 시점(가드 true)에만** 전원 차단으로 드러남.
- **교정 부탁드립니다** (인가는 backend 영역이라 FE 코드로는 못 고치는 부분이고, 현재는 mock 가드로 무해해 급하지 않습니다): `_MANUAL_TRIGGER_ROLES` 를 현행 role 코드로 (정책상 허용 role, 예: `ops_manager`/`super_admin` 등). **Q-7(같은 endpoint 배포 시점)과 묶어** 보시면 됩니다.
- **출처/추적**: #1 audit (bk_agent §73.17) · Q-7 · scanApi ship-time 노트(§73.15/16). **우선순위 낮음 · ship-time** (mock 가드로 현재 무해, frontend 차단 아님).

---

## Q-9. 11 Company Management — 향후(여유 시점) scope/company 도메인 의견 (진짜 Post-MVP · 우선순위 최하 · 지금 할 일 0)

> 먼저 말씀드리면, **이건 지금 무엇도 부탁드리는 항목이 아닙니다.** 11 Company Management 는 `pending §2.29` 에서 이미 Post-MVP 로 합의된 화면이고, frontend 가 mock-first read-only 로 **이미 완성·동작**합니다(신규 backend 0건 — 개념상 기존 `/scope/zones`·`/admin/users` 재사용). 데모·마감과 **완전히 무관**합니다. 아래는 "나중에 multi-tenant 가 실제로 필요해지는 그날" 을 위해, 그때 backend 가 처음부터 고민 안 하셔도 되도록 frontend 가 미리 정리해 둔 메모일 뿐입니다. 읽고 "그때 가서 보죠" 하고 넘기셔도 전혀 문제 없습니다.

- **배경**: site-001 단일 운영에선 company 도메인 가치가 낮아 11 은 Post-MVP 로 이연됨(`pending §2.29`). 현재 화면은 회사/시설 구조·배정 운영자를 **조회만** 합니다. 편집(회사 추가·시설 구조 편집)은 backend scope/company CRUD 가 없어 의도적으로 안내 토스트 처리(파괴 동작 0).
- **언젠가 multi-tenant 가 필요해지면 (그때) 검토 부탁드릴 후보 — 지금 결정 X**:
  - ① 조회 통합 endpoint `GET /companies/overview → { company, warehouses[], operators[] }` *또는* 기존 `/scope/zones`+`/admin/users` 조합 유지 — **backend 편한 쪽이면 됩니다** (frontend 는 어느 쪽이든 흡수 가능).
  - ② 편집이 실제 필요해질 때만: company/warehouse/zone **등록·수정** (이게 신설 영역 — DDL/모델/endpoint). 그 시점에 `pending §2.29` 의 작업량 추정과 함께 정식 논의.
- **multi-warehouse 표시 (`pending §2.49` 와 한 묶음)**: frontend 는 응답이 `warehouses[]`(각 warehouse 가 zones 소유) + `operator.scope[]`(warehouse 단위 그룹) 형태면 **창고 복수 표시를 이미 자동 처리하도록 만들어 뒀습니다**. 즉 multi-warehouse 를 backend 가 도입하실 때 응답을 그 형태로만 주시면 **frontend 표시 코드 수정 0**. (현재는 1 warehouse 단일 원소라 화면은 단순)
- **frontend 측**: mock-first 로 완전 동작. backend 가 훗날 scope/company 도메인을 ship 하시면 `companyApi.js` 의 `COMPANY_API_BACKEND_READY` 한 줄 `true` + 편집 모달 추가만 하면 됨. 응답 형태만 위 ①/multi-warehouse 에 맞춰 주시면 조회 표시는 자동 정합.
- **출처/추적**: [pending §2.29](../../../progress/pending_design_decisions.md)(11 Post-MVP) · [pending §2.49](../../../progress/pending_design_decisions.md)(multi-warehouse Post-MVP) · bk_agent §74
- **우선순위**: **최하 · 데모/마감 완전 무관 · 지금 backend 액션 0.** multi-tenant 가 실제 사업 요구로 들어오는 시점에 ②부터 정식 논의 시작하면 되는, 그 전까지는 "인지만" 항목입니다.

---

## Q-10. `/inventory/events` 응답에 SKU 표시명 denormalize — 같은 화면 FEFO 와 일관 (협의 · 즉시 변경 아님)

> 부담 드리려는 게 아니라, **같은 화면 좌우가 비대칭이라** 정합을 여쭙는 협의입니다. frontend 는 회신 없어도 graceful 하게 이미 동작합니다.

- **위치/상황**: 03-2 Zone Detail 하단(R-1 `Recent Zone Events`) + 03-3 Section Detail `Recent Events` 가 `GET /inventory/events` 사용. 그런데 `inventory_events` 스키마(followup **Q-5** 확정)는 `sku_id`만, **상품명 없음**. 반면 **같은 03-2 화면 좌측 FEFO 카드**(`GET /expiry/fefo/by-zone`)는 `sku_name` 반환(audit findings §202-208 = `analytics_service.py` 검증 패턴). → 한 화면에서 **좌(FEFO=상품명) / 우(이벤트=`sku-001`) 비대칭**.
- **현재 frontend 처리(graceful)**: 이벤트 SKU 칸 = `sku_id` 표시 + 클릭 시 `#/inventory/sku-detail?id=` 이동(이름 몰라도 진입 가능). FEFO = `sku_name ?? sku_id링크 ?? '—'` 방어. 회신 무관 동작·데모 정상(mock 은 이름 표시).
- **확인 요청 (의견 부탁)**: `GET /inventory/events` 응답 item 에 SKU 표시명 denormalize 가능한지? 명칭은 **`display_name`**(backend_inventory_agreements §naming 수렴 합의 정합) 우선, backend 편의상 `sku_name` 도 수용 가능. 어렵다면 최소한 **FEFO 와 동일 필드명/유무로 일관**만 맞춰 주셔도 좌우 대칭은 해결됨.
- **frontend 측**: 회신 시 렌더 `?? skuName` 우선 1줄로 이름 표시 전환(UI/계약 변경 0). 미회신이어도 현 `sku_id` 링크 유지.
- **출처/추적**: work_plan §10.4 R-1 · post_mvp_backlog #15 · followup Q-5(inventory_events 스키마) · backend_inventory_agreements §naming 수렴 · audit findings §202-208(FEFO=`sku_name` 근거)
- **우선순위**: **낮음 · 데모 비차단**(mock 이름 정상). 실 API 시 좌우 비대칭 미관 정합 목적. 2026-05-19 BK 결정(post_mvp 이연 → 큐 정식 추가).
- **BK 코멘트 (요청 톤 정리)**: FEFO 는 이름을 주고 Recent Zone Events 는 id 를 주는데, 두 카드가 **같은 화면 좌우에 나란히** 놓여 있어 그 대칭 때문에 신경 쓰입니다. 일단 프론트는 **받는 값 그대로**(FEFO=이름 / events=id) 띄워 두었습니다. 통일성을 고려해 이 부분(둘 다 이름, 혹은 식별 형태 일치)을 맞춰 주시면 좋겠습니다. **다만 바쁘시면 안 하셔도 됩니다 — 필수 아닙니다.** 현재 graceful 처리(id 클릭 시 SKU Detail 이동)로 데모·동작에는 지장 없습니다.

## Q-11. 08 AI Monitoring 데이터를 서버에 띄우는 법 — 프론트가 AI측과 같이 고민해 본 두 방안 (제안 · 부담 0)

> **절대 부담 드리려는 게 아닙니다.** "AI 현황을 서버에서 보고 싶은데 로컬이라 어렵다"는 보류 건을, 프론트가 인프라 흔적·AI측 확인까지 같이 찾아보며 **"이렇게 하면 되지 않을까" 두 가지를 정리**한 것입니다. 결정·구현은 서버담당자/AI측/팀 몫이고, frontend 는 회신 없어도 graceful 하게 이미 동작합니다(08 = `VITE_GRAFANA_URL` 미설정 시 "미구성" 안내).

### 배경 — 왜 "로컬은 되는데 서버는 어렵다"였나 (원인 규명됨)

- AI측 확인: 초안은 **Prometheus pull(scrape)** 로 EC2 에 올리려 했으나 보류. 원인 = **Prometheus 가 EC2 에서 AI 로컬 노트북(:9101)으로 *접속해서 긁는* 구조인데, 노트북은 공인 IP 없이 NAT/방화벽 뒤라 EC2→노트북 inbound 가 불가**. (게으름이 아니라 구조적 벽 — "로컬은 됨/서버는 어려움"의 정확한 이유)
- AI측 의견 (가능성 언급 — **구현·확약 아님**): "Grafana 가 직접 긁지 않아도 **POST 로 보내는 것 자체는 가능은 하다**." 단 **현재 POST 경로가 만들어져 있는 게 아니고**, 받는 DB/데이터 형식이 미정이라 진행 안 됨. → 즉 *"AI측이 이미 가능하게 해둔 것"이 아니라 "구조상 가능하다는 의견 + 받는 형식 미정"*. 형식이 합의되면 그때 AI측 구현이 필요함.
- 인프라 흔적 (스캐폴드는 됨):
  - `docker-compose.yml` — `prometheus`·`grafana` 서비스 작성돼 있으나 **주석(미가동)**. **`pushgateway` 만 가동** + 주석 "On-Premise 에서 메트릭 Push 받는 포트, 9091 을 On-Prem IP 로만 허용".
  - `infra/prometheus/prometheus.yml` — Prometheus 가 **`pushgateway:9091` 을 이미 scrape**("On-Premise(Motion Inference PC…) 메트릭 수집").
  - `infra/grafana/provisioning/` — datasource+dashboard provider 이미 작성. `docs/project/06_pending_tasks.md:473-478` — Grafana/`/metrics` = **명시적 이연 태스크**.
  - AI 착수 최종본 §1 — *"EC2 Grafana=웹/서버 모니터링용, 로컬 노트북=AI용, 둘은 직접 연결 안 함"* (설계 의도).
- **현재 frontend 구현 현황 (이미 ship·커밋됨)**: 08 = **외부 링크 런처로 빼둔 상태**. Grafana URL 을 `VITE_GRAFANA_URL` env 로 주입받는 형태이고, 미설정이면 "미구성" graceful 안내(지금 화면이 정확히 그 상태). 즉 **프론트는 "받을 준비"만 해두고 빠져 있음** — URL/방안이 정해지면 그 값만 받으면 됨(코드 0). 본 Q-11 은 그 "무엇을 줄지"를 같이 정하자는 협의.

### 우리가 같이 고민해 본 두 방안 (둘 다 제시 — 선택은 팀/서버담당자)

**[방안 A] pull→push 뒤집기 — 이미 깔린 Pushgateway 재사용 (보류 초안의 부활 경로)**

```
AI 노트북 ──(바깥으로 push, outbound 라 방화벽 통과)──► EC2 Pushgateway:9091
                                                          │ (이미 가동 중)
                         EC2 Prometheus ──(같은 EC2 내부 scrape)──┘ (이미 설정됨)
                                                          │
                         EC2 Grafana(주석 해제) ──► 프론트 08 (VITE_GRAFANA_URL 1줄)
```
- 작업 분담: **AI측** = `prometheus_client.push_to_gateway()` 주기 호출 추가(소, AI 착수문서 0/2/3 에 이미 pushgateway 언급됨) / **서버담당자** = compose 의 prometheus·grafana 주석 해제 + 9091 보안그룹(On-Prem IP) + Grafana nginx URL·인증·`:3000` 충돌 회피 / **프론트** = env 1줄(코드 0).
- 장점: 보류 초안 그대로 부활, 인프라 8할 기존. 단점/함정: **Pushgateway 는 마지막 값을 영구 보관 → AI 앱 꺼져도 Grafana 가 옛 값을 "live"처럼 표시**. `last_push_timestamp` 동반 push 해서 "AI offline / N분 전" 표시 필요. 또 이건 **엔지니어 성능지표(FPS/VRAM)** 라 운영자 가치는 제한적.

**[방안 B] DB-native — AI가 POST → 형식 합의 → 프론트가 일반 API로 표시 (네트워킹·Grafana 0)**

```
AI 노트북 ──(POST — AI측 "가능은 하다" 의견·경로 미구현)──► 백엔드 수신 endpoint ──► DB(예: Mongo)
                                                                  │
                              프론트 08 ──(일반 API, Q-2 패턴)──────┘  네이티브 패널 렌더
```
- 미정 사항("받는 DB/형식")이 **이 방안의 핵심 결정 1건**: *무엇을(어떤 필드)·어디로(endpoint·스키마)* POST 할지 = 프론트+백엔드+AI **3자 형식 합의** → 합의 후 **AI측 POST 구현 필요**(현재는 "가능은 하다"는 의견까지만, 미구현).
- 출발 제안(편한 대로 조정): `POST /internal/ai/status { ts, fps, vlm_queue, pipeline_error_total, last_scan_ok, last_scan_fail, ... }` → 백엔드가 가장 최근값 1행 보관 → 프론트 `GET`. (운영 신호 일부는 이미 Mongo `scan_sessions` 에 있어 followup **Q-2** 와도 연결.)
- 장점: 네트워킹/Pushgateway/Grafana 전부 불필요·프로젝트 기존 패턴 정합·AI측 "Grafana 로컬" 설계와 충돌 0·마감 안전. 단점: 엔지니어 FPS/VRAM 풀 대시보드는 호스팅 안 됨(그건 로컬 유지 — AI측 의도와 일치).

### 프론트 관점 추천 (참고용 · 강요 아님)

- "운영자가 AI 동작 여부를 본다" 가 08 목적이면 → **방안 B** (리스크 최저·인프라 0·형식 합의 1건). "AI-monitor 롤에게 엔지니어 성능 대시보드를 띄운다" 가 목적이면 → **방안 A**(Pushgateway 가 unlock, post-MVP).
- 어느 쪽이든 **frontend 작업은 거의 0**(B=일반 fetch 패널, A=env 1줄). 그래서 부담 없이 편하신 방향 고르셔도 됩니다.

### 여쭙고 싶은 것 (의견·결정, 즉시 구현 아님)

1. 방안 A/B 중 어느 쪽이 팀·서버담당자·AI측에 현실적인지 (혹은 둘 다 post-MVP 로 두고 08=graceful 유지).
2. 방안 B 라면: POST 받는 **형식/endpoint 를 같이 정할** 의향 (프론트가 출발 스키마 제안 가능).
3. 방안 A 라면: compose prometheus/grafana 활성화 + Grafana URL·인증 일정 감 (강요 아님).

- **frontend 측**: 코드 0. URL/형식/결정 도착 시 — A=env 1줄 / B=fetch+패널 소작업, UI 골격 그대로. 회신 없어도 데모·동작 정상.
- **출처/추적**: [pending §2.20·§3.20](../../../progress/pending_design_decisions.md) · bk_agent §74 · `docker-compose.yml`(monitoring 스택·pushgateway) · `infra/prometheus/prometheus.yml` · `infra/grafana/provisioning` · `docs/project/05_infrastructure.md` · `06_pending_tasks.md:473-478` · AI 착수 최종본 §1·초안 0·수정본 2 · AI 일기 `26.05.07` · `onpremise/ai/monitoring/metrics.py`(현재 pull-only) · followup Q-2(scan 요약)
- **우선순위**: **낮음 · 데모/마감 비차단**(graceful 동작). 본 항목 = **"우리가 이렇게 같이 고민해봤다"는 제안**이지 배포·구현 강요가 전혀 아님.

## (이후 항목 여기 누적)
