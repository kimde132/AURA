# Post-MVP Backlog — Frontend 내부 회색지대 추적용

> **작성**: 2026-05-15 (Phase 5 audit 결과 기반), 2026-05-16 §0 발췌 이동
> **목적**: agreement 표에서 ⏳가 아니라 **deliberately 미룬 항목** / **부분 적용** 항목을 한 곳에 모아 추적. 거절도 아니고 합의 끝도 아닌 회색지대. MVP 동안 신경 안 써도 OK, Post-MVP 진입 시 재검토 트리거 명시.
>
> **단일 진실**: 본 문서는 agreements / requests / pending_design_decisions 의 항목을 cross-link만 합니다. 본문 변경은 원본 문서에서 진행.
>
> **갱신 정책**: 새 agreement 합의 시 Post-MVP 항목이 생기면 본 문서에 줄 추가. Post-MVP 항목이 MVP로 승격되면 줄 제거 + 적절한 agreement 표 update.
>
> **본 문서 성격**: **Frontend 내부 추적 전용**. backend에 직접 전달되지 않음. 이번 마일스톤 전 backend 협의 항목은 [requests/backend_milestone_request.md](requests/backend_milestone_request.md) 참조.

## 0. 발췌·이동 이력

| 발췌 일자 | 발췌 항목 | 이동 위치 | 비고 |
|---|---|---|---|
| 2026-05-16 | (구) §0.1 `GET /scope/zones` 500 fix | [requests/backend_milestone_request.md §2](requests/backend_milestone_request.md) | MVP 실 API 검증 차단 이슈 — 마일스톤 전 backend 전달용으로 분리 |

---

## 1. 항목 일람

| # | 항목 | 분류 | 출처 | 트리거 / 메모 |
|---|---|---|---|---|
| 1 | **account §3.2 password-reset-requests 임시 비밀번호 자동 발송 정책** | 🔵 Post-MVP | [backend_account_agreements §3.2](agreements/backend_account_agreements.md#L94) | backend endpoint는 적용 완료 (단순 기록). 자동 이메일 발송은 정책 미정 → Post-MVP에 정책 + 메일링 인프라 결정 후 도입 |
| 2 | **alerts `abnormal_access` 알림 활성화** | 🔵 Post-MVP | [backend_alerts_agreements §C.142-148](agreements/backend_alerts_agreements.md), [기능명세 F-022](../../03_기능_명세.md), work_plan §C-5 | alert schema 정의됨, 활성화 보류. **2026-05-19 C-5: FE mock-first 시연 구현 완료**(alertsMock seed + 상세 스냅샷 블록). 실 연결 = ① backend ML 이상행동 감지 활성화 ② **고정카메라 감지프레임 S3 이미지 파이프** — B-1 `scan-images`(플로터 선반)와 **별개 테마**. snapshot_url은 §C145 합의 스키마에 이미 포함(신규 요청 아님, ML 활성화 시 동반). backend 신규 요청·핑 0(commitment 없는 ML) |
| 3 | **dashboard `/scope/zones` 응답에 `section_count` 필드 추가** | Post-MVP | [backend_dashboard_agreements §1](agreements/backend_dashboard_agreements.md#L23) | Zone 카드에 section 수 표시 시 필요. 현재는 frontend가 별도 계산하거나 미표시 |
| 4 | **inventory `shortage_qty` 명명 / 의미 layer 분리** (§3.2.1) | 이연 → 06 Alert Settings | [backend_inventory_agreements §3.2.1](agreements/backend_inventory_agreements.md#L200) | 현재 `MAX(0, safety_stock - current)` 공식 유지. 의미 정합 (Alert Settings의 standard_qty와 분리)는 Alert Settings 합의 시점에 재검토 |
| 5 | **user_mgmt §3.4 흐름 A UI 흡수** (self-service reset 흐름) | 🔵 Post-MVP | [backend_user_management_agreements §3.4](agreements/backend_user_management_agreements.md#L181) | account §3.2 self-service 진입 시 같이. backend 추가 요청 3건 (list 배지, detail 메타, 자동 마킹 검증) 예정 |
| 6 | **11 Company Management 페이지 전체** | 🔵 Post-MVP 이연 | [pending §2.29](../../pending_design_decisions.md), [backend_user_management_agreements §1](agreements/backend_user_management_agreements.md#L22) | MVP 페이지 카탈로그에서 제외. SaaS 회사 관리 페이지 별도 인프라 작업 |
| 7 | **user_mgmt §3.4 흐름 A 정책 차이** (자동 마킹 vs 명시 마킹) | ✅ 해소 (2026-05-19) | [pending §3.38](../../pending_design_decisions.md) | §2.38 결정·구현 완료 — ①B(User Detail 패널 + 글로벌 큐 client 필터, List 배지) ②C(자동 마킹 chain + 수동 안전망). frontend 워크플로우 확정·연결 완료. backend endpoint 기존 완비 |
| 8 | **alerts §3.2.D title/message 정책** | ✅ 해소 (2026-05-19) | [backend_alerts_agreements §3.2.D / §5.1](agreements/backend_alerts_agreements.md), work_plan §C-5 후속 | ~~hybrid~~ → **C-5 후속에서 종착점 구현**: `alertDisplay()` 가 backend title/message 무시하고 `alert_type`+`target` 으로 렌더 i18n 재구성(`alert.tpl.*` 9종 ko/en). mock/실 API 동일 경로, 데이터층 표시문자열 의존 0. **(N1/N1-b 2026-05-19: socket critical-toast(`alertsStore.handleSocketAlert`) + AlertCenter 벨 드롭다운(`AlertCenter.renderItem`) 두 call site 가 raw title/message 사용 잔존 갭 → 둘 다 `alertDisplay()` 경유로 보정. 표시면 전수[List/Detail/Toast/벨] #8 적용, 잔존 갭 0)** (SKU category/uom 단일언어 = #9 별개 잔존) |
| 9 | **Mock i18n parity** — `inventoryMock.SKU_MASTER`의 `category` / `uom` 단일 언어 (현재 English) | Post-MVP (mock 한정) | [`src/mocks/inventoryMock.js`](../../src/mocks/inventoryMock.js) | backend는 `Accept-Language` 헤더로 `sku_name_en` vs `sku_name_ko` 분기 (`auth_service.py:88`). mock도 동일하게 lang에 따라 다른 필드 반환하도록 정리 필요. MVP는 영어 단일로 충분 (와이어프레임 정합) |
| 10 | **`/inventory/events` 전용 페이지 (SKU별 전체 이벤트 history)** | Post-MVP | [`SkuDetailPage.js`](../../src/components/inventory/SkuDetailPage.js) | 02-2 SKU Detail의 "View All Events" 진입점 제거 (2026-05-15) — 별도 페이지 없음. 필요 시 별도 turn에 신설 (라우트 + 페이지 + 페이지네이션). 현재는 최근 10건만 표시 |
| 11 | **Refill Requests inbox `assignee` 필터 / 처리(handle) 액션** | 🔵 Post-MVP | [pending §3.15](../../pending_design_decisions.md), `backend inventory.py:198` | 2026-05-18 §2.15 해소로 07 OpStats 읽기전용 inbox 구현. backend `GET /inventory/refill-requests` 는 site-wide + `status` 만 (assignee 파라미터 없음). assignee별 분배 뷰 + 요청 처리 액션은 backend `assignee` 필터 / 처리 endpoint 합의 선행 후 Post-MVP |
| 12 | **페이지 본문 제목 카피 — 메뉴명 단순 반복 → 구체적 업무 설명** | Post-MVP (polish) | [pending §3.2](../../pending_design_decisions.md) | §2.2 권장안의 soft 제안. 현 본문 `<h1>` 이 메뉴명과 동일 글자(`운영 통계`=`운영 통계`). 구조 권장안은 충족 — 페이지별 카피라이팅(주관적)이라 polish. 데모 비차단 |
| 13 | **Alert 상세 — snapshot 링크 + 처리 감사 필드(handled_by/at/memo)** | 🔵 Post-MVP | [pending §3.14](../../pending_design_decisions.md), `backend app/models/alerts.py:16` | backend `AlertItem`=id/type/severity/title/message/target/status/created_at 만. 이미지·처리자·메모 없음, `PATCH /alerts/{id}`=status 만. alert↔scan event snapshot 링크(target 기반) + 처리 감사 필드는 backend 모델 확장 합의 선행 |
| 14 | **Retry / 실패 항목 운영자 표시 (retry 큐 / Failed Reads 패널)** | 🔵 Post-MVP | [pending §2.47](../../pending_design_decisions.md), work_plan §C-4 | 2026-05-19 MVP 제외 결정(C-4). 사유: 고객 SSAFY retry=권장구조·비강제 / backend agreement §4 §3.5 retry=DCA 내부·FE 노출 후속분리(FE endpoint 없음) / Grafana 위임. 최소 인지형(Section Detail Last Scan `unknown`+▲recheck-needed)은 MVP 기존 구현. 재검토 트리거: 운영자 인터뷰 / Grafana 위임 검증 |
| 15 | **`/inventory/events` 응답에 SKU 표시명 denormalize** | 🔵 Post-MVP (backend) — **요청 큐 등록됨** | [followup Q-10](requests/backend_followup_request.md), work_plan §10.4 R-1, [backend_inventory_agreements §naming 수렴](agreements/backend_inventory_agreements.md) | 실 `inventory_events` 스키마(followup Q-5)=`sku_id`만, 상품명 없음. R-1 Recent Zone Events·03-3 Section Events 실 API 시 SKU 칸=raw `sku_id`, 같은 화면 FEFO(`sku_name`)와 좌우 비대칭. **2026-05-19 BK 결정 변경: Post-MVP 이연 → `backend_followup_request Q-10` 정식 요청 추가**(`display_name` denormalize 또는 최소 FEFO 와 일관). FE 현재=`sku_id` 표시+클릭 SKU Detail 이동(graceful). 회신 시 렌더 `?? skuName` 1줄 전환 |
| 16 | **07-R 운영 리포트 `AI 원인분석` 단락 활성화** (LLM endpoint 의존) | 🔵 Post-MVP (backend) — **요청문서 발송 대상** | [requests/backend_analytics_report_request.md](requests/backend_analytics_report_request.md), [`OperationalStatsReportPage.js`](../../src/components/operationalStats/OperationalStatsReportPage.js) | 리포트 본문(P1 정형 + P2 선형회귀 예측 + PDF/CSV) = MVP 출시 완료. **AI 자연어 원인분석 단락만 backend 신설 endpoint(`POST /api/v1/analytics/report`) + 유료 LLM 키 의존이라 Post-MVP**. FE 코드 = 이미 staged: `AI_REPORT_BACKEND_READY=false` 플래그 + `renderAiSection()` 함수 1개로 격리. **2026-05-20 BK 결정: backend 미ship 동안 섹션·placeholder·"준비 중" 안내 전부 비표시** (사용자에게 미완 노출 X). backend 가 endpoint+키 ship → 활성 트리거 = ① 플래그 `true` 로 1줄 ② `renderAiSection()` 안에 `fetch + narrative` 렌더 + i18n `opStatsReport.section.aiAnalysis` 등 dormant 키 재사용. backend 작업 정의·프롬프트·Pydantic 스키마·curl 검증·키 보관 정책 = 위 요청문서에 paste-ready 로 모두 박혀 있음. |
| 16 | **07 OpStats KPI Trend 시각 polish 3건** | 🔵 Post-MVP (FE polish · 발표후) | [pending §2.40](../../progress/pending_design_decisions.md), §3.40 | 결정부(period↔enum)=§3.40 종결. 잔여 = ① 30d→30점 X축 정합(backend KPI snapshot days 거동 확인) ② Today(1점) line chart 가드(숨김/"기간 짧음") ③ 30점 라벨 가독성(Chart.js auto-skip). **MVP 비차단·backend 떠넘김 아님·발표 후 frontend turn**. 재진입: 발표 후 OpStats 개선 |
| 17 | **10 Edit User Modal — `display_name`(실명) 수정 필드 추가** | 🔵 Post-MVP (backend 종속) | [pending §2.36](../../progress/pending_design_decisions.md), [backend_account_agreements §3.4](agreements/backend_account_agreements.md) | 현 MVP=email-only 확정(backend `UpdateUserRequest`=email+is_active만, FE 이미 정합). `users.display_name` 컬럼은 DB에 존재하나 backend `UpdateUserRequest` 미허용 + `account_agreements §3.4`(컬럼 추가/노출 정책) 회신 미확인. 회신 시 EditUserModal 입력칸 + UserList 표시(`displayName ?? username`) + mock 일괄 신설(+1턴). phone/department=DB 부재 별도 Post-MVP |
| 18 | **이벤트→Alert 승격 룰 (룰엔진 + 운영정책)** | 🔵 Post-MVP (backend + 타팀/운영정책) | [pending §2.13](../../progress/pending_design_decisions.md), backend 룰엔진(`alert_jobs.py` placeholder) | 일반 picking/placing 이벤트가 *언제* `abnormal_access`/`abnormal_motion` 등 Alert로 승격되는지 기준값/조건(예: 운영시간 외 / 단시간 대량). = **backend 룰엔진 + 사업·운영 정책(타팀)** 영역. **FE 코드 0** — 기존 Alert 파이프(Phase6 socket+Alert List)가 backend 발사분 무조건 흡수. 마감 전 정책 합의 비현실, FE 무관. 재진입: backend 룰엔진 정책 확정 시 |
| 19 | **06 Alert Settings — expiry 기준일(warning_days/critical_days) 설정 UI** | 🔵 Post-MVP (**backend 의존**) | work_plan §10.3 F-002 _(archived 2026-05-20)_, [backend_alerts_agreements §3.5](agreements/backend_alerts_agreements.md) | 04 Validity 3단계 색상 분류 ✅ 동작(backend 기본값 warning=30·critical=7). *운영자가 임계일 *수정*하는 UI*만 미구현. **backend PATCH `/alerts/settings/{alert_type}` body 시그니처 = `{threshold_value, is_active}` 단일값** → expiry 룰의 2값(warning_days+critical_days) 수용 불가 → **backend PATCH body 확장 선행 필요**. FE 단독 처리 불가, 발표 후 backend 협의 후 06 폼 추가. (frontend-only 문서, followup queue 미등록 = BK 결정 2026-05-20) |
| 20 | **08 AI Monitoring — 방안 B(POST→DB→API) 구현** | 🔵 Post-MVP (3자 합의 + 멀티 구현) | [pending §2.20·§3.20](../../progress/pending_design_decisions.md), [backend_followup_agreements Q-11](agreements/backend_followup_agreements.md) | backend 회신: **방안 B 선호 확정** (Pushgateway·Grafana 인프라 변경 회피·다른 BE-FE 패턴 정합). 마감 후 일정: ① POST 응답 형식 3자 합의(FE+BE+AI, 출발 스키마=`{ ts, fps, vlm_queue, pipeline_error_total, last_scan_ok, last_scan_fail }`) ② AI측 `POST /internal/ai/status` 구현 ③ BE 수신 핸들러 + 최근 1행 보관 ④ FE `GET /internal/ai/status` fetch + 패널 wiring. **FE 사전 세팅 = 0** (스키마 확정 전 speculative 회피, 08 골격은 `VITE_GRAFANA_URL` graceful 이미 ship). 트리거: 형식 합의 도착 → FE 0.5턴 |
| 21 | **소비 패턴 예측 + 사전 알림 (F-021)** | 🔵 Post-MVP (AI + 발표 임팩트) | work_plan §4 D-1 _(archived 2026-05-20)_, [기능명세 F-021](../../03_기능_명세.md) | PyTorch 시계열(LSTM/Transformer) — 과거 소비 패턴 학습 → 부족 시점 D-N 사전 알림. **UI 위치 = 07 Operational Stats 의 "AI 분석" 요소로 통합 (BK 2026-05-20)** — #16 AI 자연어 원인분석 단락과 동선 겹쳐 한 섹션에 묶음. 검토: 예측 모델 정확도 / 알림 카테고리(기존 alert 파이프 재사용) / cold-start 처리(데이터 부족 시 룰 기반 폴백). 발표 슬라이드 "확장성" 항목으로 BK 선정 |
| 22 | **자동 발주 문서 생성 (F-023)** | 🔵 Post-MVP (발주 자동화 1단계 · 발표 임팩트) | work_plan §4 D-2 _(archived 2026-05-20)_, [기능명세 F-023](../../03_기능_명세.md) | F-021 예측 결과(또는 부족 알림) 트리거 → 발주서 자동 생성. 단계: ① 발주 form schema 합의(품목·수량·공급사·기한) ② 자동 생성 로직(예측치 + safety stock 가중) ③ 운영자 미리보기 ④ #23 승인 워크플로 연결. **확장 정점 = 외부 발주 시스템(공급사 ERP) API 연결**(BK 2026-05-20 발표 슬라이드 항목). FE = 발주서 미리보기/편집 모달 + 진입점 |
| 23 | **발주 승인 워크플로 (F-024)** | 🔵 Post-MVP (발주 자동화 2단계 · #22 후속) | work_plan §4 D-3 _(archived 2026-05-20)_, [기능명세 F-024](../../03_기능_명세.md) | **현 MVP Refill Request(수동 생성/조회)와 다른 layer** — Refill Request = 운영자가 *수동 생성*, F-024 = 시스템 *자동 생성* 발주서를 운영자가 *승인/거부/부분 수정*. 워크플로: ① 자동 생성 대기열(#22 산출물) ② 운영자 검토 화면(품목별 ✓/✗/수량 수정) ③ 부분 승인 처리(승인분만 외부 발주, 거부분 사유 기록) ④ 처리자/시각/사유 감사 로그. 확장성: **권한별 분기**(예: 일정 금액↑ 추가 결재자) + **#13 Alert 처리 감사 필드 패턴 재사용**(handled_by/at/memo). FE = 승인 대기열 페이지 신설(라우트 추가) + 처리 액션 모달 |
| 26 | **Alert 메시지 section 라벨 통일** (notice) | 🔵 Post-MVP (트리거 의존 · FE polish) | [pending §2.43](../../progress/pending_design_decisions.md), work_plan §C-1·§11.1 (archived) | **현재 의도된 비통일**: 화면 본문(03-2/03-3) = `section_name (section_code)` 병기 / Alert 메시지 = backend 텍스트 그대로(보통 `section_name` 만). **사유**: ① alertDisplay() 안에서 section lookup 추가 = 복잡도 폭증 + mock/실 API 두 layer 분기 ② alert 메시지에서 section 라벨이 핵심인 케이스 적음(SKU·시각·심각도 위주) ③ backend i18n 단일 진실 유지. **재검토 트리거**: 운영 중 *"alert section 표기와 화면 본문이 다르다"* 혼란 신호 발생 시. 재검토 작업: `alertDisplay()` 안에서 section 라벨 조립 + section 캐싱(~+1턴) |
| 27 | **backend `inventory.py` 보조 응답에 `section_code` 추가** (notice) | 🔵 Post-MVP (backend · 커스텀 운영 시 필수) | [pending §2.43](../../progress/pending_design_decisions.md), ADR-030, `backend/app/models/inventory.py:61/92/118` | **현재 부분 노출**: 핵심 응답(BatchInfo L160-188 등)엔 Q-4 회신으로 `section_code` 추가됨 ✅, 보조 응답(L61/92/118 stock/dashboard 인접)엔 미추가. **FE 무영향**: 폴백 `'S-' + sectionId` 가 ADR-030 DDL 기본값(`CONCAT('S-', section_id)`)과 동일이라 운영자 표시 동일. **재검토 트리거**: backend 가 `section_code` 를 *커스텀* (예: `LAB-A1`) 으로 운영 시작 시 보조 응답에도 노출 필수. 추가 시 **FE 코드 수정 0** (폴백이 자동 실값 전환) |
| 28 | **02-4 New Inbound Modal 400 분기 — BE `error_code` 필드 추가** | 🔵 Post-MVP (backend 의존, FE polish) | [pending §3.41](../../progress/pending_design_decisions.md) (§2.41 (d) 종결), [`NewInboundModal.js:322-323`](../../../src/components/inventory/NewInboundModal.js), `backend/app/services/inventory_service.py:643` | 현 FE 가 BE 한국어 메시지 (`"섹션 정보가 등록되어 있지 않습니다. 먼저 섹션·SKU 매핑이 필요합니다."`) 문자열 `includes` 매치로 i18n 친절안내(`newInbound.error.noBatchDoc`) 치환. BE 메시지 변동 시 분기 깨짐 → graceful fallback (일반 에러 메시지). **재검토 트리거**: BE 가 `error_code` 필드(e.g. `SECTION_NOT_REGISTERED`) 추가 시 → FE 시그니처 매치 폐기 + error_code 분기로 전환(~10줄). **MVP 비차단**, 사용자 차단 없음 |
| 24 | **Alert 응답의 다국어 미적용** — `target.display_name` + unknown type 의 raw title/message 가 BE 에 *저장된 한국어 값* 으로 박제, Accept-Language 무시 | 🔵 Post-MVP (backend 의존) · **우선순위 낮음** | #8 잔존 갭, 본 세션 시각 검증 (2026-05-20), [`backend/app/services/auth_service.py:88 _resolve_display_name`](BE 기존 패턴 참조) | **증상**: EN UI 에서 Alert List 메시지의 SKU 명(`리시노프릴 10mg`/`아스피린 500mg` 등)이 KO 그대로. 추가로 알 수 없는 alert_type 의 title/message(`스캔 이상`/`운영 정상` 등 자유텍스트) 도 KO 박제. **원인**: alerts collection 에 target.display_name·title·message 가 *저장 시점* 한국어 값으로 박제 → `get_alerts` 가 Accept-Language 무시하고 그대로 반환. **FE 측 완료**: `alertDisplay()` 9 known type i18n 재구성 + lang 토글 재요청(11 페이지+TopBar) + Accept-Language 자동 전송 + 8 store/15 fetch race 차단. 단 target 안 저장값은 FE 가 못 건드림. **BE 요청**: ① get_alerts 응답 생성 시 target.display_name 을 Accept-Language 따라 sku 마스터에서 재해석(이미 `_resolve_display_name` 인프라 보유) ② unknown type 의 title/message 도 lang 분기 emit (또는 코드+params 구조로 변경). **우선순위 낮음 — 시연 임팩트만 영향, 동작 차단 0**. FE 워크어라운드(SKU 마스터 매핑 별도 fetch+캐시) 가능하나 부담↑ 비추 |

---

## 2. 분류 의미

- **🔵 Post-MVP**: MVP 완전 종료 후 시작. backend 작업 또는 운영 정책 결정 선행 필요.
- **🟡 부분 적용**: MVP에 일부 들어갔으나 합의·기능 측면에서 불완전. 후속 결정 필요.
- **이연 → {도메인}**: 특정 도메인 작업 진입 시점에 재검토. 트리거 명확.
- **하이브리드**: 합의 wording과 실제 구현 차이를 frontend가 흡수해 운영 중. 추가 backend 요청 없음.

---

## 3. 운영 가이드

### 본 문서에 항목 추가하는 시점

새 agreement 합의 진행 중 다음 케이스가 발생하면 본 문서에 줄 추가:

- backend가 "Post-MVP에 도입 예정"이라고 회신한 항목
- backend가 frontend 요청과 다른 방식으로 구현해서 후속 정리 필요한 항목
- 의도적으로 MVP 범위 밖으로 이연된 항목 (Company Management 같은 페이지 단위 포함)

### 항목 제거 시점

- Post-MVP 항목이 MVP에 승격되거나
- 후속 결정이 완료되어 agreement 표에 ✅로 반영되거나
- 항목 자체가 영구 폐기될 때

→ 변경 즉시 agreement 원본 문서도 갱신.

### 본 문서를 보지 않아도 되는 항목

agreement 표가 ✅ / ❌ / N/A로 명확히 끝난 항목은 본 문서에 들어오지 않음. 본 문서는 회색지대 추적 전용.

---

## 4. 변경 이력

| 일자 | 내용 | 작성자 |
|---|---|---|
| 2026-05-15 | 초안 작성 — Phase 5 audit 결과 기반 8 항목 식별. agreements 4 파일 / pending 2 항목 cross-link | Frontend (BK) |
| 2026-05-15 | 실 API 차단 이슈 추가 — `GET /scope/zones` 500 원인: 백엔드 쿼리는 `sections.site_id`를 기대하지만 현 DDL은 `zones.site_id`를 통해 site를 유도하는 구조. | Frontend (BK) |
| 2026-05-18 | §2.15 해소 — Refill Requests inbox 실데이터 구현 (07 OpStats). 항목 #11 추가 (assignee 필터 / 처리 액션 Post-MVP) | Frontend (BK) |
| 2026-05-18 | §2.2 해소 — Heading 권장안 채택(현 구현 일치). 본문 제목 카피 개선 #12 추가 | Frontend (BK) |
| 2026-05-18 | §2.14 해소 — Alert 상세 현 MVP 확정. snapshot 링크+처리 감사 #13 추가 | Frontend (BK) |
| 2026-05-19 | §2.38 해소 — Password Reset 큐 ①B+②C 구현·연결. #7 ✅ 해소 처리 | Frontend (BK) |
| 2026-05-20 | 07-R 운영 리포트 본문 구현(P1 정형 + P2 선형회귀 + PDF/CSV 다운로드). #16 추가 — AI 원인분석 단락은 backend `POST /api/v1/analytics/report` 신설 의존 Post-MVP. backend 미ship 동안 섹션 자체 비표시(BK 결정) | Frontend (BK) |
| 2026-05-20 | work_plan §4 그룹 D 흡수 — #21 F-021 소비패턴 예측, #22 F-023 자동 발주 문서 생성, #23 F-024 발주 승인 워크플로(현 Refill Request와 다른 layer 명시). 발표 슬라이드 "확장성" 항목 = #16(상) AI 원인분석 + #22 자동발주 외부 ERP 연결(BK 선정). D-4 F-034 효율비교 = 도입 전 baseline 부재 한계로 보류, D-5 F-035 AI 성능 = Grafana 위임 영역으로 FE 별도 행 불필요 | Frontend (BK) |
| 2026-05-20 | work_plan §11.1 §2.43 Section 라벨 RESOLVED 마킹 — 2026-05-18 C-1 결정 B(`section_name (section_code)` 병기 + 폴백) 이미 적용·동작 검증. 잔여 notice 2건 추가: #24 Alert 메시지 라벨 통일(트리거 의존 polish), #25 backend `inventory.py` 보조 응답 section_code 노출(backend 커스텀 운영 시 필수). 둘 다 FE 코드 0 | Frontend (BK) |
| 2026-05-20 | #24 추가 — Alert 응답의 다국어 미적용(target.display_name + unknown type 의 raw title/message 가 BE 저장 시점 KO 박제). FE = alertDisplay 9 type + lang 재요청 + Accept-Language + race 차단 완료. BE = get_alerts 응답에서 Accept-Language 따라 재해석 필요(`_resolve_display_name` 인프라 재사용). 우선순위 낮음 — 시연 임팩트만, 동작 차단 0. BK 결정 (API 모드 검증 turn) | Frontend (BK) |
