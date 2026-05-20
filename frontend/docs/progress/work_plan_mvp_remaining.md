# MVP 잔여 작업 계획 — 2026-05-16 ~ 05-18 (2일) · 🗂️ **ARCHIVED 2026-05-19**

> ✅ **스프린트 종료·§8 흡수 완료 (2026-05-19).** 본 문서는 2일 sprint backlog 였고 그 역할을 마쳤습니다. **지금부터 단일 진실은 아래 평소 추적 문서들** — 본 work_plan 은 *경위 추적용 archive*(참고)이며 신규 작업 진입의 기준 아님:
> - 확정/반영 → `page_data_requirements_checklist.md` (반영 상태)
> - 결정 보류 → `pending_design_decisions.md` §2.x
> - Post-MVP 이연 → `architecture/api_feedback/post_mvp_backlog.md` §1
> - backend 전달 → `architecture/api_feedback/requests/backend_followup_request.md`
>
> 종료 요약은 §7 참조. (그룹 A·C 전부 완료 / B-1 완료·B-3 backend대기 / D=Post-MVP 로드맵 / §9 결정잔여=pending 추적)
>
> ─ 작성: 2026-05-16 · 목적(원): Phase 6 후 frontend 미구현/보완 항목 sprint 큐. 출처: checklist·pending §2.42~§2.47·SSAFY §6·06_pending_tasks.

## 0. 작업 원칙 (2일 timeline 한정)

### 0.1 의사결정 — 절대 머뭇거리지 않기

**모든 결정 지점에서 다음 패턴을 강제 적용**:

```
1) 옵션 최소 2개 (가능하면 3개) 나열
2) 각 옵션의 장단점 분석
3) 추천 1개 명시 (근거 포함)
4) BK 가 선택 후 즉시 진입
```

이 패턴은 협업 도구(Claude)도 따르고, BK 본인도 따른다. **혼자 머릿속에서 고민 → 시간 소모 패턴 금지**. 막히면 적어 두고 옵션 표 만들어서 진행.

### 0.2 와이어프레임 / 캡처

- **와이어프레임 재작성 안 함.** 시간 제약상 Figma / Stitch에서 다시 그리지 않고 코드로 직접 수정.
- 작업 완료 후 스크린샷을 `wireframes/` 폴더에 보관하여 docs trace 유지.
- 캡처는 2일 작업 종료 후 한 번에 (작업 도중 진행 안 함).

### 0.3 시급도 / 작업 단위

- **시급도 순서**: 본격 frontend UI (그룹 A) 우선 → backend 협의 전달 (그룹 B) 병행 → 방안 검토 항목 (그룹 C) → 기획 재진입 (그룹 D)
- **작업 단위**: 페이지별로 묶어서 진입 (한 페이지에 여러 항목 있으면 한 turn 안에 처리)
- **테스트**: 작업 후 mock 모드 dev 서버에서 시각 확인, build 통과 검증

### 0.4 정신 부담 관리

- 2일 + 발표 1일 = 총 3일. frontend 가 visible한 결과물이라 부담 크나, 동시에 그만큼 임팩트도 큼.
- 완벽보다 **결정 → 진입 → 검증 사이클 빠르게** 가 핵심.
- 미완성 항목은 발표 슬라이드에 "Post-MVP 로드맵"으로 정리 — 그 자체로 가치.

---

## 1. 그룹 A — Frontend 단독 UI 작업 (7개, 본 2일 안에 진입 가능)

### 페이지별 그룹화

#### 02-1 SKU List (1 turn 예상)

- [ ] **F-009 컬럼 보강**: 약품 품목 / 현재 재고 / **금월 소모량** / Standard Qty / **Capacity 현황** (양수 초과 / 음수 부족) / 안전 재고 기준 / **부족 수량** — 신규 명세 컬럼 정렬에 맞춰 5개 컬럼 추가
- [ ] **F-011 변화량 컬럼**: "3 → 2" 형태 표기. 변화 없는 row는 비움
- 출처: checklist §3.2 F-009 / F-011

#### 02-2 SKU Detail (1 turn 예상)

- [ ] **F-014 수동 보정 입력 UI**: Validity Summary 옆 또는 새 카드. backend `POST /inventory/manual` 정합 (이미 구현됨)
- 출처: checklist §3.2 F-014(보정)

#### 03-3 Section Detail (1~2 turn 예상 — 가장 큰 작업)

- [ ] **§6.5 section_total KPI 4개**: 상단 KPI 행에 전체 감지 item / 식별 성공 / 식별 실패 / 이전 scan 대비 변화량 4개 추가. backend `scan_sessions` 응답에 이미 4개 필드 존재
- [ ] **§2.46 UNKNOWN 수량 표시**: SKU 표 마지막 row 또는 banner. 검토 후보 (A) row 방식 / (B) banner 방식 결정 필요
- [ ] **(snapshot 모달은 그룹 B로 분리)**
- 출처: checklist §6.5 / pending §2.46 / SSAFY 연동 §2-3 + §22.1

#### 04 Validity Tracking (1 turn 예상)

- [ ] **F-004 격리 / 출고 차단 표시**: 유통기한 만료 batch에 격리 플래그 + 별도 row 스타일
- 출처: checklist §3.1 F-004

#### 07 Operational Stats (별도 turn — Chart.js 호환 검증 선행)

- [ ] **F-017 Zone 접근 빈도 히트맵**: backend `zone_access_events` 의존. `dwell_time_sec` 미저장 이슈 (그룹 B로 일부 의존)
- 출처: checklist §3.3 F-017

### 그룹 A 요약

```
페이지 5개, 작업 7개, 총 5~6 turn 분량
- 02-1 SKU List:       1 turn
- 02-2 SKU Detail:     1 turn
- 03-3 Section Detail: 1~2 turn  ← 핵심 작업
- 04 Validity:         1 turn
- 07 Op Stats:         별도 (backend dwell_time_sec 의존)
```

---

## 2. 그룹 B — Backend 협의 / 미전달 제안서 (2개 + 2건의 미전달)

### 2.1 작성 완료, **BK 전달 액션 대기**

#### B-1. snapshot 미리보기 (§2.42) — ✅ 회신 도착, 작업 가능

- **합의 문서**: [agreements/backend_snapshot_agreements.md](architecture/api_feedback/agreements/backend_snapshot_agreements.md) §2 (request+response 합본)
- **상태**: ✅ **회신 도착·시나리오 A 확정·backend 배포(2026-05-16)**. 차단 해소, frontend 구현 가능
- **frontend 작업** (코드):
  - [ ] `zoneApi.fetchEventSnapshots(eventId)` + zoneMock `scan_id`·`detected_by`·snapshot
  - [ ] SectionDetailPage Recent Events **eye 버튼** (`scan_id==null` disabled — 필수)
  - [ ] snapshot 미리보기 **모달 신규** (lazy fetch, `snapshots:[]` 안전 표시)
  - [ ] (선택) `detected_by` 자동(`system`)/수동 구분
- **frontend 영향**: 03-3 Section Detail eye 버튼 — 차단 해소

##### B-1.1 detected_by 자동/수동 구분 — 구현 시 결정 (장단점)

> backend §3.2: `detected_by`="system"(스캔 자동) / user_id(수동). backend 가 **"선택"으로 명시**(필수 아님). 03-3 snapshot 구현(B-1) 시 함께 결정. ①②③④(eye/lazy fetch/빈배열/구분)는 구현 턴에 재논의 (BK 2026-05-17).

| 방식 | 장점 | 단점 |
|---|---|---|
| **A. 아이콘** (자동=스캔/카메라, 수동=손/사람) | Recent Events 표 공간 절약(컬럼 추가 X), 빠른 시각 구분, i18n 무관 | 아이콘 의미 학습 필요(범례 없으면 모호) |
| **B. 텍스트 칩** ("자동"/"수동") | 명시적, 학습 불필요 | 공간 차지, i18n 키 필요(ko/en) |
| **C. 생략** (MVP 미표시) | 작업 0. **`scan_id==null`→eye disabled 가 이미 "수동" 간접 신호** (scan_id↔detected_by 거의 1:1) | "자동/수동" 명시 정보 없음 — 단 eye disabled 로 간접 파악되어 실질 손실 작음 |

→ **권고: C(생략) 우선, 여유 시 A(아이콘).** 이유: backend 가 "선택"이라 했고, eye 버튼 disabled(scan_id null) 자체가 "수동=사진없음" 신호라 C 로도 운영 구분 가능. 운영자가 자동/수동 명시 구분을 강하게 원하면 A. **최종 결정은 B-1 snapshot 구현 턴에 BK 와.**

#### B-2. Device API 좌표 / 통신 protocol 정렬 (미확인)

- **문서**: [requests/backend_device_api_coordination_note.md](architecture/api_feedback/requests/backend_device_api_coordination_note.md)
- **상태**: 작성 완료, **backend에 미전달** (BK 의 2026-05-16 보고)
- **다음 액션** (BK):
  - [ ] 본문 검토
  - [ ] 회신 통로 결정 후 전달
- **frontend 영향**: 확인 필요 (문서 내용에 따라)

### 2.2 별도 backend 협의 필요 (frontend가 작성하지 않은 것)

#### B-3. `zone_access_events.dwell_time_sec` 저장 정책

- **출처**: `06_pending_tasks ⬜ zone_access_events access_confirmed / dwell_time_sec 필드 불일치 해소`
- **상태**: backend 측 미해결 (3 옵션 협의 필요 — A: 기본값 저장 / B: ZONE_EXIT 시 계산 / C: MVP 제외)
- **frontend 영향**: F-017 Zone 접근 빈도 히트맵의 dwell time 표시 차단
- **다음 액션**: backend 담당자가 결정. frontend는 결정 후 알림 받음

### 그룹 B 요약

```
3건 (B-1/B-2 BK 액션, B-3 backend 측 결정)
B-1, B-2: 2일 안에 BK 가 전달만 하면 진행. 회신은 backend 의존이라 frontend 작업 차단 가능
B-3:      backend 결정 대기. F-017 작업 진입 전 확인 필요
```

---

## 3. 그룹 C — 방안 검토 필요 (5개, "보류"가 아님)

> ⚠️ 어조 주의: 이 5개는 단순 보류가 아니라 **방안을 세워야 하는 결정 작업**. BK 가 2026-05-16 명시.

### C-1. §2.43 section 표시 라벨 정책 (ADR-030 후속) — ✅ RESOLVED (2026-05-18)

- **결정**: `section_name (section_code)` 병기. section_code 미수신 → `S-${section_id}` 파생 폴백(`sectionCode ?? 'S-'+id`, ADR-030 DDL 기본값 동일·backend 노출 시 자동 정합). 적용: 03-3 hero / 03-2 타일·패널·Recent Events selected. build✓
- **반영 문서**: `pending §2.43` RESOLVED · `backend_followup_request Q-4`(section_code 응답 노출, 우선순위 낮음)
- ~~방안 검토 / 다음 액션~~ → 종결. 잔여 트리거: backend가 section_code 커스텀 운영 시 Q-4 노출 필수화(폴백 자동 전환)

### C-2. §2.44 SSAFY §8 Section 등록 UI — ✅ RESOLVED (2026-05-19, mock-first)

- **결정**: 고객 요청(드래그 전제는 고객 철회·backend image_roi MVP제외) → 좌표/식별자 폼으로 **mock-first 풀구현**. `SectionRegisterModal.js`+`zoneApi.createSection`+`mockCreateSection`, 03-2 Zone Detail 헤더 `+ 섹션 등록`(OPS_MANAGER·SUPER_ADMIN 게이트). build✓
- **즉시연결 준비**: backend 회신 시 `createSection` http.post 1줄만 실 endpoint로(UI 변경 0). 계약 = `{zone_id,section_name,section_no,section_code?,x/y/z_mm?,camera_id?}`
- **반영 문서**: `pending §2.44` RESOLVED. backend 요청 = `backend_followup_request.md` **Q-6 등록**(협의 톤·필수아님·"현재좌표 자동저장" 갭 명시). 잔여: backend endpoint/계약 회신 시 실연결(코드 1줄)·HW 실측 시 좌표 실값
- ~~방안 검토 / 후보 A·B·C~~ → 종결

### C-3. §2.45 SSAFY §6 Scan 수동 트리거 — ✅ 완료 (2026-05-19, backend 확정 + FE mock-first 구현)

- **결정**: `agreements/backend_device_api_agreements.md` — ADR-029 폐기(→ADR-039 DCA 루프)로 충돌 해소. 수동 = **`POST /api/v1/scans {section_id}`** + Socket.io **`scan_state`** 채널. `trigger_source`=BE 강제. 옵션 A 단일.
- **FE 구현 완료**: `scanApi.js`(triggerScan, **SCAN_API_BACKEND_READY 가드**) · `scanMock.js` · `scanStore.js`(scan_state — mock 단계 시뮬레이션 + READY 시 `subscribeSocket('scan_state')` dormant) · 03-3 Section Detail `Rescan Now` 버튼(Refill 옆, **FIELD·OPS·SUPER** 게이트) + scan_state 칩. i18n/CSS. build✓
- **에러 0 보장**: READY=false 동안 prod 도 무조건 mock + 호출 graceful catch(`error` 칩) → 미구현 endpoint 노출 에러 없음. backend ship 시 `SCAN_API_BACKEND_READY=true` + `scanStore.wireSocket()` 한 줄
- **반영**: `pending §2.45` RESOLVED. §3.1~§3.6 후속 회차 분리(라이브뷰·Section CRUD 권한 등 = Q-6 연결, 미확정)

### C-4. §2.47 SSAFY §17 Retry / 실패 항목 운영자 표시 — ✅ RESOLVED (2026-05-19, MVP 제외 → Post-MVP)

- **결정**: 후보 C 채택 — MVP 제외, Post-MVP 재검토. **코드 0** (최소 인지형 = Section Detail Last Scan 패널 `unknown`+▲recheck-needed 기존 구현으로 충족).
- **사유**: ① 고객 SSAFY retry=권장 구조·비강제(연동문서 line 48 "구현 범위·우선순위 조정 가능", retry는 SSAFY 현장장비측 구현 대상이지 운영자 화면 요구 아님) ② backend `agreement §4 §3.5` "retry=DCA 내부 루프, FE 노출 후속 회차 분리" → retry 큐 받을 FE endpoint 없음 ③ Grafana 위임(§2.20/§3.20)으로 AI모니터링 영역 커버 ④ 운영자 인터뷰 마감(05-21) 내 불가
- **반영 문서**: `pending §2.47` RESOLVED · `post_mvp_backlog §1 #14`(Post-MVP 인덱스). 재검토 트리거 = 운영자 인터뷰 / Grafana 위임 검증
- ~~방안 검토 / 후보 A·B·C~~ → 종결

### C-5. F-022 abnormal_access (이상행동 알림) — ✅ RESOLVED (2026-05-19, mock-first 시연 구현)

- **결정**: 후보 A·B 폐기. **mock-first 데모 구현** 채택 (제외 X — 발표 임팩트 기능). 근거: alert 파이프(`/alerts`+`alert` socket)가 실배포·제네릭이라 abnormal_access는 별도 API/READY-가드 불필요 = *구조적으로 이미 연결*. 빠진 건 데이터 생산자(ML)뿐 → mock seed가 데모용으로 메움.
- **FE 구현 완료**: `alertsMock.js` abnormal_access alert 2건 seed(critical/pending·warning/in_process, target에 `snapshot_url`/`event_id`/`detected_at`) · `AlertDetailModal.js` 스냅샷 이미지 블록(`targ.snapshotUrl` 있을 때만, 없으면 안전 숨김) + i18n `alertDetail.field.snapshot` + CSS. Settings/필터/API **무수정**(필터 `[]`→fallback이 이미 정상, 06 Settings 토글 기존 존재). build✓
- **정직 표기**: 데모는 시뮬레이션 데이터 — "AI 비정상 접근 감지(로드맵)" 프레이밍. 실 기능인 척 X.
- **후속 (2026-05-19, BK dev 검증)**: ① Issue-1 — `ALERT_TYPE_CATEGORY`에 `abnormal_access` 누락으로 Type이 "Stock Shortage"로 폴백되던 버그 수정(`alertConstants.js`). ② 전역 alert 표시 i18n — `alertDisplay()` 신설로 title/message를 `alertType`+`target` 렌더 i18n 생성(AlertList·Modal), `alert.tpl.*` 9종 ko/en. mock 한국어 문자열은 죽은 폴백 → 데이터층(mock/실 API) 분기 0. → **post_mvp_backlog #8 해소**. mock EN/KO 정상 BK 검증·커밋 완료. build✓
- **실 연결 갭(Post-MVP, backend 신규 요청 0 — commitment 없는 ML이라 핑/요청 안 함)**: ① backend ML 이상행동 감지 활성화 ② 고정카메라 감지프레임 S3 이미지 파이프 — **B-1 `scan-images`(플로터 선반 스캔)와 별개 테마**. snapshot_url은 backend_alerts_agreements §C145 합의 스키마에 이미 포함 → 신규 요청 아님, ML 활성화 시 동반.
- **반영 문서**: `post_mvp_backlog #2` 보강(실연결 = ML + 고정카메라 S3 별도). C-5 전용 pending §2.x 없음 → 결정 본문은 본 §C-5.
- ~~방안 검토 / 후보 A·B~~ → 종결

### 그룹 C 요약

```
5건. 모두 BK 가 다른 팀과 논의 / 사용자 분석 후 결정.
2일 안 결정 가능 항목: C-1 (라벨), C-5 (abnormal_access 켤지 끌지)
2일 안 결정 어려운 항목: C-2 (UI 형태), C-3 (운영 흐름), C-4 (운영자 인터뷰 필요)
```

---

## 4. 그룹 D — Post-MVP였지만 다시 기획 진입 (5개)

> ⚠️ 어조 주의: BK 가 2026-05-16 "이제 슬슬 기획을 다시 해야 함" 명시. 더 이상 단순 이연 아님.

| # | F-ID | 기능 | 기획 재진입 시 검토 항목 |
|---|---|---|---|
| D-1 | F-021 | 소비 패턴 예측 + 사전 알림 (PyTorch 시계열) | 예측 모델 정확도 / UI 위치 / 알림 카테고리 |
| D-2 | F-023 | 자동 발주 문서 생성 | F-021 트리거 흐름 / 발주 form schema |
| D-3 | F-024 | 발주 승인 워크플로 | 검토 → 승인/거부/부분 수정 승인 UI |
| D-4 | F-034 | 자동화 전후 효율 비교 | 비교 baseline 정의 / 측정 기간 |
| D-5 | F-035 | AI 시스템 성능 비교 (CPU/Traffic/Precision/Latency) | 4 지표 source 결정 / 시계열 위치 |

### 그룹 D 요약

```
5건 모두 큰 기능. 2일 timeline에는 무리. 
순서 권장: D-1 (예측) → D-2/D-3 (발주 흐름) → D-4/D-5 (효율 측정)
다음 큰 기획 사이클에서 진입.
```

---

## 5. Git 워크플로 (Day 0 — 작업 시작 전)

```
1) 현재 feature 브랜치 → master MR + 머지
   (BK 가 직접 올림. frontend 혼자 쓰니 충돌 거의 없음)

2) 머지 후 frontend 자동 배포 확인
   (dev 환경에 Phase 6 + AlertList 정리 반영되는지)

3) 옛 브랜치 삭제 (로컬 + 원격)
   git branch -d <old-branch>
   git push origin --delete <old-branch>

4) master 최신화
   git checkout master
   git pull origin master
   (backend 변경 흡수. frontend 영역 충돌 거의 없을 듯)

5) 새 브랜치 생성
   git checkout -b feature/fe-checklist
   git push -u origin feature/fe-checklist

6) 협의 문서 backend 전달
   - 분할 1 (즉시 차단 해소용): backend 담당자에게 Slack / Jira / 직접 전달
   - 분할 2 (2일 후 재정립): 본 plan 끝나고 다시 작성
```

## 6. 추천 작업 순서 (2일 timeline)

### Day 1 (2026-05-17)

```
오전:
  ✦ 02-1 SKU List 컬럼 보강 (F-009 / F-011) — 1 turn
  ✦ 02-2 SKU Detail 수동 보정 UI (F-014) — 1 turn

오후:
  ✦ 03-3 Section Detail KPI 4개 + UNKNOWN 표시 (§6.5 + §2.46) — 1~2 turn
  ✦ B-1 / B-2 제안서 검토 + backend 전달 (BK 액션) — 병행
```

### Day 2 (2026-05-18)

```
오전:
  ✦ 04 Validity 격리 표시 (F-004) — 1 turn
  ✦ C-1 section 라벨 정책 결정 (다른 팀과 논의) — 결정만

오후:
  ✦ 07 Op Stats F-017 히트맵 진입 시도 (B-3 미해결 시 partial)
  ✦ Day 1 완료분 통합 검증 + dev 서버 시연
  ✦ 와이어프레임 스크린샷 캡처 → docs/wireframes/ 갱신
```

### 우선순위 외 ( 2일 후로 )

- C-2 / C-3 / C-4 / C-5: 결정 보류 또는 backend 협의 진행
- 그룹 D: 다음 기획 사이클

---

## 7. 진척 체크리스트 — ✅ **2026-05-19 스프린트 종료 (§8 흡수 완료)**

> ⚠️ 본 §7 박스는 2일 sprint 추적용이었음. **단일 진실 = `page_data_requirements_checklist.md`(반영 상태) / `pending_design_decisions.md`(§2.x) / `post_mvp_backlog.md`(§1)**. 아래는 종료 시점 요약(참고용).

### 그룹 A — ✅ 전부 완료 (§12.2 ①~⑦, 2026-05-18)
- [x] 02-1 F-009/F-011 · 02-2 F-014 · 03-3 §6.5 KPI · 03-3 §2.46 UNKNOWN · 04 F-004 · F-008 · 07 F-017

### 그룹 B
- [x] B-1 snapshot — 구현 완료 (2026-05-19 코드 검증: fetchEventSnapshots·SnapshotModal·eye 버튼)
- [x] B-2 device_api note — agreement 흡수·원본 삭제 완료
- [ ] B-3 dwell_time_sec — **backend-side 결정 대기** (FE 무관·비차단; ⑦ F-017은 accessCount로 구현)

### 그룹 C — ✅ C-1~C-5 전부 RESOLVED (2026-05-18~19)
- [x] C-1 라벨 · C-2 섹션등록 mock-first · C-3 스캔트리거 mock-first · C-4 retry(MVP제외) · C-5 abnormal_access(mock-first)

### + 후속 (2026-05-19) — ✅ 완료
- [x] R-1 Recent Zone Events · F-008 반응형 2열 split · SKU/FEFO sku_id 폴백·링크 · 전역 alert i18n · followup queue→`requests/` 정식 요청 문서 승격

### 그룹 D — Post-MVP (발표 "로드맵" 슬라이드 行, 코드 아님)
- [ ] D-1 ~ D-5 다음 기획 사이클

---

## 8. 본 문서 갱신 / 흡수 정책

- 작업 진입 시: 해당 항목 체크 + 완료 시각 추가
- 새 항목 발생 시: 그룹 분류 후 추가
- 그룹 D 진입 결정 시: 별도 기획 문서로 split (본 문서는 MVP 범위 한정)
- **2026-05-18 종료 시 (발표 전날)**: 본 문서를 다음 패턴으로 흡수 후 archive
  - ✅ 완료 항목 → `page_data_requirements_checklist.md` 의 "반영 상태" 컬럼 → "반영"으로 갱신
  - ⏳ 미완 항목 (방안 정해진 것) → `page_data_requirements_checklist.md` 의 "보완 필요" 컬럼 또는 §7 갭 표
  - 🟢 결정 보류 항목 → `pending_design_decisions.md` §2.x (작업 진입 시점에 다시 결정)
  - 🔵 Post-MVP 항목 → `architecture/api_feedback/post_mvp_backlog.md` §1 (회색지대 추적)
  - **본 문서는 archive 또는 삭제**. work_plan 역할은 2일짜리 sprint backlog였고, 끝나면 평소 추적 문서로 회귀.
- **발표 시점에는**: checklist + pending + post_mvp_backlog 만 살아 있음 (확정/보류/이연 3 카테고리). 임시 sprint 문서는 흔적 없음.

---

## 9. 부록 — 마감 (2026-05-21) 전 MVP 범위 결정 잔여 9건 · ✅ **9/9 전부 종결 (2026-05-19)**

> ✅ **전건 종결.** §2.2·§2.14·§2.15·§2.37·§2.38·§2.43 = 사전 해소(C-1 등) / §2.40·§2.36·§2.13 = 2026-05-19 §9(a) 일괄 결정 A로 종결. **공통 결론: 9건 모두 frontend 신규 작업 0** — (i) 이미 구현·결정됨 or (ii) backend/타팀 정책 영역(FE 무관, Post-MVP `post_mvp_backlog #16·#17·#18`). 단일 진실 = pending §2.x RESOLVED / post_mvp / checklist. 마감 결정 잔여 **없음**.

> **분류 원칙 (BK 2026-05-16 명시)**: "발표 시 인지 가능" 같은 임의 기준 ❌. **프로젝트 마감 2026-05-21** 기준으로, MVP 범위에서 코드/문서/UX 에 영향이 남아있는 §2.x 결정 잔여 항목만 모은 부록.
>
> 본 9건은 모두 `pending_design_decisions.md` §2.x 에 이미 등록되어 있음 (별도 신규 등록 없음). 본 부록은 work_plan timeline 안에서 BK 가 "결정만 내리면" 작업 단위가 떨어지는 항목을 한 곳에 모은 인덱스 역할.
>
> **그룹 A/B/C/D 와의 차이**: 그룹 A/B/C/D 는 페이지/기능 단위 작업 큐. 본 부록은 **결정 잔여** 단위 — 결정 → 코드 영향 1줄 vs 다 페이지 영향 1턴까지 분량이 들쭉날쭉. 그래서 작업 큐 안에 섞지 않고 부록으로 분리.

### 9.1 인덱스 표

| § | 항목 | 미결정 핵심 | 마감 전 영향 | 결정 트리거 / 다음 액션 |
|---|---|---|---|---|
| §2.2 | Heading / 현재 위치 표시 | 좌측 navbar active vs 상단 노란색 영역 페이지 제목 중복 정리 | 페이지마다 제목/Scope breadcrumb 표시 불일치 — 데모 시 화면 일관성 ↓ | BK 가 "상단 = Scope breadcrumb only / 본문 = 페이지 업무명" 권장안 채택 여부 확정 → TopBar/PageHeader 조정 1턴 |
| §2.13 ✅**종결** | 이벤트 Alert 승격 기준 | ~~승격 룰값~~ | — | ✅ **2026-05-19 종결**: FE 잔여 0 — 승격 룰값=backend 룰엔진+운영정책(타팀)→`post_mvp #18`, confidence 미표시(C-4·§2.46 정합), timeline 현 구현 확정. pending §2.13 RESOLVED |
| §2.14 | Alert 상세 snapshot 필수 여부 | Alert detail 에서 snapshot 필수 표시 / optional 표시 / 없이 표시 | §2.42 snapshot 협의 결과에 종속 — backend 회신 도착 시 함께 결정 | §2.42 backend 회신 도착 후 frontend 결정. 회신 전엔 결정 불가 |
| §2.15 | Field Requests placeholder vs 실 데이터 | Ops Manager 의 Field Requests 카드 — placeholder UI 만 / 실 데이터 연동 | Ops Manager Dashboard 1 카드 — 데모 시 빈 카드 / placeholder 텍스트 노출 | BK 가 "placeholder 유지" 확정만 하면 작업 0턴 (현재 상태 그대로). 실 데이터 연동 결정 시 backend `/inventory/refill-requests?status=pending&assignee=*` 합의 필요 — 마감 전 비현실적 |
| §2.36 ✅**종결** | Edit User Modal 수정 필드 | ~~display_name 추가 여부~~ | — | ✅ **2026-05-19 종결**: MVP=email-only 확정(FE 이미 backend 계약 정합 구현, 코드 0). display_name 확장=backend §3.4 종속 → `post_mvp_backlog #17`. pending §2.36 RESOLVED |
| §2.37 | TopBar Scope Breadcrumb depth | 페이지별 scope depth 분기 (현재 10/11 만 `scopeLevels: ['customer']`) | 07 Operational Stats / 09 Account Profile depth 미정 — 페이지 진입 시 breadcrumb 위계가 다른 페이지와 다르게 보일 수 있음 | 07 (warehouse vs zone) / 09 (hide vs 그대로) 결정만 내리면 `routes.js` scopeLevels 메타 1줄씩 |
| §2.38 | Password Reset 큐 처리 흐름 | 큐 노출 위치 (A 별도 화면 / B User Detail 패널 / C 둘 다) + 처리 UX | 10 User Management 진입 시 backend 신설된 `/admin/users/password-reset-requests` 가 frontend 미연결 — pending count chip 노출 X | BK 결정 (§2.38.1 A/B/C 중 1택). A 결정 시 신규 페이지 1턴, B 결정 시 User Detail 패널 보강 0.5턴, C 결정 시 1.5턴 |
| §2.40 ✅**종결** | Op Stats KPI Trend 기간 필터 | ~~Period↔enum 부정합~~ | — | ✅ **2026-05-19 종결**: enum 부정합=§3.40 해소 / 잔여 3 polish=`post_mvp_backlog #16`(발표후·비차단). pending §2.40 MVP 종결 명시 |
| §2.43 | section 표시 라벨 정책 (ADR-030 후속) | section_no(1) / section_name("Section A1") / section_code("S-1") 중 어디서 무엇 표시 | 현재 frontend 는 `sectionName` 만 사용. AI / 임베디드 / SSS 팀 통신과 표기 불일치 시 데모 중 "왜 다르지?" 발생 가능 | 다른 팀 (AI / 임베디드 / SSS) 합의. BK 가 표기 통일 합의 가져오면 frontend 1턴. 합의 못하면 현 sectionName 유지 (현 상태도 깨지진 않음) |

### 9.2 마감 전 처리 가능성 매트릭스

```
즉시 결정 가능 (BK 단독, 작업 0~1턴):
  §2.15 (placeholder 유지 확정)
  §2.37 (07/09 scope depth 결정)
  §2.2  (heading 권장안 채택)

외부 회신 대기 (마감 전 도착 시 1턴):
  §2.14 (§2.42 snapshot 회신 종속)
  §2.36 (backend §3.4 display_name 회신 종속)

backend 1번 호출/확인이면 끝 (BK + 1행위):
  §2.40 (Swagger 또는 직접 호출로 period 별 응답 확인)

다른 팀 합의 필요 (마감 전 비현실적):
  §2.13 (룰 엔진 + 백엔드 발사)
  §2.43 (AI/임베디드/SSS 표기 합의)

결정 분기 큰 항목 (BK 결정 → 0.5~1.5턴):
  §2.38 (큐 노출 위치 A/B/C)
```

### 9.3 본 부록의 work_plan 와의 관계

- 본 부록은 그룹 A/B/C/D 의 **작업 진입 우선순위에 영향 주지 않음**. 그룹 A (frontend 단독 UI 작업 7건) 이 여전히 최우선.
- 본 부록 9건은 **그룹 A 작업 사이 자투리 시간에 "결정만" 박아두는 용도**. 결정만 내리면 코드는 마감 다음 sprint 에 흡수 가능 (한 항목당 0~1.5턴이라 큰 비용 X).
- 본 부록은 **2026-05-18 종료 시 흡수 정책**(§8) 에서 별도 흡수 대상 아님 — §2.x 가 이미 단일 진실 위치이므로, 본 부록은 archive 시 그냥 삭제.

---

## 10. Phase 정합 점검 (2026-05-17)

> 목적: "Phase 7 까지 끝났다"는 표현 ↔ 실제 미완 사이 갭을 두 관점으로 점검. (2.a) architecture_plan §8 Phase **단계** 완료기준 ↔ 실제 / (2.b) checklist "부분 반영" **기능(F-ID)** ↔ work_plan 그룹 A 추적 여부.
>
> ⚠️ 한계: checklist "부분 반영" 라벨이 Phase 5 차트(5.4/5.5/5.6)로 이미 해소됐을 가능성 있음(라벨 stale). 아래 누락 후보는 "라벨 기준 1차 식별"이며, 각 F-ID 실제 frontend 구현 정밀 확인은 별도.

### 10.1 (2.a) architecture_plan §8 Phase 완료기준 ↔ 실제

| Phase | 완료 기준 | 실제 | 근거 |
|---|---|---|---|
| 0 의존성 / 1 인프라셸 / 2 공통레이아웃 / 3 Dashboard E2E | 각 §8 정의 | ✅ 완료 | core/router/authStore 존재, TopBar scopeStore 동기화(§69/70), Dashboard 실 API+socket master 머지 |
| **4 도메인 확장(mock)** | 22p mock 동작 + 종료 체크리스트 | ⚠️ **부분** | 페이지 mock 동작 O. "후반에 채움" 미완(Recent Stock Events 실데이터·F-014 보정 UI). 종료 체크리스트(src-v1 폐기 §2.25) 미확인 |
| 5 차트+Blinking | ChartCanvas+도메인차트+Blinking | ✅ 대체로 | Phase 5.4/5.5/5.6 완료(checklist line 382). Blinking 뱃지 미확인 |
| 6 실시간 연동 | socket+notification fan-out | ✅ 완료 | Phase 6 Socket+벨+Toast(§69) |
| **7 실 API 전환(Dashboard 외)** | api 토글+authStore mock 제거+도메인 socket | ⚠️ **부분/진행** | 토글 구조 O. 실 API 갭 6/8 반영(audit findings). `?role=` dev 보조 잔존. 도메인별 실 API 정합 미완 존재 |
| Post-MVP | requiresScope·한국어·overstock 등 | ⬜ 의도된 미진입 | — |

→ **Phase 0~3·5·6 완료. Phase 4·7 만 "부분".** "Phase 7 끝"은 파이프라인 단계 완료지 화면 기능 100% 아님. Phase 4 "후반에 채움" 미룬 디테일이 그룹 A 로 빠진 게 미완의 정체.

### 10.2 (2.b) checklist "부분 반영" ↔ work_plan 그룹 A — 누락 후보 (checklist 기준)

| F-ID | checklist 보완 | 그룹 A | 판정 |
|---|---|---|---|
| F-009 / F-011 / F-014보정 / F-004 / F-017 | 각 보완 | 02-1/02-2/04/07 ✅ | ✅ 추적됨 (checklist 교정·§2.50~2.53) |
| **F-001** 유통기한 배치 단위 노출 | 부분 반영 | ❌ 04는 F-004만 | ⚠️ **누락 후보** |
| **F-002** 위험품목 3단계 색상·기준일 UI | 부분 반영 | ❌ | ⚠️ **누락 후보** (06 Alert Settings 일부 가능) |
| **F-005/006/008** FEFO 도넛·Bar·ROI | 부분 반영 | ❌ 07엔 F-017만 | ⚠️ **누락 후보** (Phase 5 차트 일부 가능) |
| **F-010** Section worst-case 점검·Ctrl+F | 부분 반영 | ❌ | ⚠️ **누락 후보** |
| **F-019** Recent Section Events event_type 라벨 매핑 | 부분 반영 | △ 03-3 §6.5 일부 | ⚠️ **부분 누락** |
| F-015/016/018 07 OpStats 잔여 | 부분 반영 | △ | Phase 5 차트 일부 (checklist 교정 추적) |
| F-037 / NF-001 | Console·정확도 | — | Grafana 위임 영역 |

→ **누락 후보 = checklist 기준** (architecture_plan Phase 와 무관). "checklist 는 미완이라 보는데 work_plan 그룹 A 가 작업 항목으로 안 잡은 갭" 5건: **F-001 / F-002 / F-005·006·008 / F-010 / F-019**. → §10.3 에서 정밀 검증 완료.

### 10.3 (가) 누락 후보 정밀 검증 결과 (2026-05-17)

§10.2 5건을 frontend 코드로 정밀 검증. **결과: §10.2 는 over-report — 진짜 미완은 F-008 1건 + 미세 잔여 3건. F-001/F-019 는 라벨 stale(이미 반영).**

| F-ID | 코드 확인 | 판정 | 후속 |
|---|---|---|---|
| F-001 유통기한 배치 | ValidityListPage batch row+색상+상태필터 | ✅ **stale → 반영** | checklist 갱신 완료 |
| F-019 Section Events 라벨 | `getEventLabel()` + snapshot 버튼(line 349/353) | ✅ **stale → 반영** | checklist 갱신 완료 (ADR-033 신규 event_type 라벨 커버 점검만 미세) |
| F-002 위험품목 3단계 | 색상 ✅ / "기준일 설정 UI" ❌ | △ 미세 잔여 | 기준일 UI = 06 Alert Settings 영역 |
| F-005/006 FEFO | `complianceRate` bar ✅ (명세는 "도넛") | △ 형태 차이 | 기능 OK, 도넛↔bar 형태는 후순위 |
| F-010 Zone+Ctrl+F | Section tile 시각화 ✅ / Ctrl+F 의도 미구현 | ✅ **MVP 제외 결정 (2026-05-20, BK + backend 합의)** | Ctrl+F SKU 빠른검색 = **SKU List 검색 흐름으로 대체** 결정. 미세 잔여 아님 — 의도된 제외. 브라우저 기본 Ctrl+F 텍스트 검색은 동작 |
| **F-008 ROI FEFO** | ZoneDetailPage `fefo`/`roi` 0건 | ❌ **진짜 미완** | **그룹 A 편입 후보 (BK 판단)** |

→ **진짜 미완 = F-008 (03-2 Zone Detail ROI FEFO 준수율) 1건.** ✅ F-008 = 2026-05-19 R-1/F-008 split 으로 완료. 미세 잔여 = **2건(F-002 기준일UI / F-005·6 도넛 형태)** — 후순위·비차단. **F-010 Ctrl+F = MVP 제외 결정 (2026-05-20, SKU List 흐름 대체)** — 미세 잔여 아님(의도 제외). F-001/F-019 → checklist "반영" 갱신 완료.

### 10.4 Placeholder 전수 점검 (2026-05-18)

> BK 요청 — 웹 전체 미구현/placeholder UI 재스캔. **신규 추적 1건(R-1) 외 나머지는 의도된 placeholder(기존 추적)로, 액션 불필요**.

| # | 화면 surface | 종류 | 판정 |
|---|---|---|---|
| **R-1** | **03-2 Zone Detail "Recent Section Events"** | Phase-6 placeholder, 데이터 미연결 | **신규 추적 (아래 상세) — BK 오늘 처리** |
| R-2 | 07 OpStats `Create Purchase Order` 버튼 | click → alert "PO API 미연동(MVP 자리표기)" | 의도된 MVP scope (외부 PO API 미연동). 버튼 자리만 — 정상 |
| R-3 | 07 OpStats `Refill Requests inbox` | click → alert "Post-MVP" | 의도된 Post-MVP |
| R-4 | 07 OpStats `LIVE FEED` 배지 | 정적 표기 (Phase 6 socket 시 의미) | 경미·의도됨 |
| R-5 | 01 Dashboard `custom` 기간 | 최근 10일 hardcode, date picker 없음 | 기능 placeholder. **후속(후순위, 마감 비차단) — 추적만** |
| R-6 | 08 AI Monitoring 페이지 | 전체 createPlaceholder | 의도 — Grafana 위임 (pending §3.20) |
| R-7 | Company Mgmt 3페이지(List/Scope/OperatorAssign) | 전체 createPlaceholder | 의도 — Post-MVP (pending §2.29) |
| R-8 | 06 AlertSettings `Action channels` chip | disabled chip | 의도 — Post-MVP |

> 부수 확인: 03-3 SectionDetail "Recent Section Events" 는 **실데이터 테이블 렌더**(mock, `renderEvents`) — placeholder 아님. `sectionDetail.events.subtitle/body` i18n 키만 stale·미사용(무해). `opStats.kpi.placeholderNote` 도 미렌더(Chart.js Phase5 완료) stale 키.

**R-1 상세 — 03-2 Zone Detail 하단 영역 (BK 2026-05-18 설계 확정)**
- 현재: `ZoneDetailPage.renderRecentEvents(selected)` = 선택 섹션 1개 기준 placeholder("Phase 6 socket fan-out 시 연결"). §10.1 Phase 6 ✅ 완료 표기였으나 이 영역은 그 작업에 안 엮인 orphan.
- **설계 (BK)**: 03-2 는 **Zone overview** 성격. *섹션 단위* 이벤트는 03-3 Section Detail 에 이미 있으므로 **여기서 섹션별 이벤트를 중복 노출하지 않음**. 우측 패널(Selected Section)이 03-3 진입 경로 역할. → 하단 영역은 **zone 단위 집계 overview** 로 재정의, 명칭 `Recent Section Events` → **`Recent Zone Events`**.
- 데이터: backend `GET /inventory/events?zone_id=` (zone 스코프). backend 신규 없음. 03-3 events 렌더 패턴 재사용.
- 규모: frontend ~0.5턴 (events api zone 필터 + 렌더 + i18n + ADR-033 event_type 매핑 §11.2 동선 겹침).
- **✅ 구현 완료 (2026-05-19)**: `zoneApi.fetchZoneEvents`(기존 `/inventory/events`에 `zone_id` 필터, backend 신규 0) · `mockZoneEvents`(zone→section 병합·occurred_at desc) · `zoneStore.recentEvents` 슬라이스+`fetchRecentEvents` · `ZoneDetailPage.renderRecentEvents` placeholder→zone 이벤트 테이블(03-3 패턴 재사용, 4열 Time/Event/SKU/Change, action/snapshot 열 제외=overview 성격) · i18n `zoneDetail.events.title`→"Recent Zone Events/최근 구역 이벤트" · Phase6 socket refetch 포함. build✓. 잔여: `zoneDetail.events.selected/selectFirst/placeholder` i18n 키 dead(무해, 정리 선택). 검증=BK dev.
- **[2026-05-19 BK 결정] SKU 칸 처리**: 실 `inventory_events`엔 상품명 없음(`sku_id`만, followup Q-5). → SKU 칸 = `sku_id` 표시 + 클릭 시 `#/inventory/sku-detail?id=` 이동(이름 몰라도 id로 진입 가능, mock/실API 일관). 상품명 backend 요청 = **[2026-05-19 BK 결정 변경] Post-MVP 이연 → `backend_followup_request Q-10` 정식 추가**(같은 화면 FEFO=`sku_name` 와 좌우 비대칭이라 정합 요청; `display_name` denormalize 또는 최소 FEFO 일관). post_mvp_backlog #15 동기화. 03-3 Section Events도 동일 갭(일관).
- **[2026-05-19 BK go] F-008 FEFO 카드 동일 방어처리(A)**: `/expiry/fefo/by-zone` violations 계약상 `sku_name`이나 독립 backend 문서 미검증 + `renderFefoCard`에 폴백 없어 실 API 시 SKU 빈칸 위험 → `v.skuName ?? v.skuId(링크) ?? '—'` 적용(R-1 events와 동일 패턴). 이름 오면 이름, sku_id 오면 클릭 링크, 둘 다 없으면 '—'. 날짜는 기존 `?? '' → '—'` 폴백 이미 안전. build✓.
- **[이벤트 트리거] R-1 해소 시 → ⑥ F-008 카드 배치 재검토**: R-1(=`Recent Zone Events`, zone 집계)이 구현되면 zone-scope 통일로 "scope 혼선" 무효 → F-008 카드를 **2a(풀폭 스택) → Recent Zone Events 와 좌우 split** 전환 재검토. R-1 미구현 동안은 **2a 유지**(빈 placeholder 옆 배치 금지).
- **✅ 트리거 해소 (2026-05-19)**: R-1 구현됨 → BK 검토 후 **옵션2(반응형 2열 split) 채택·구현**. `.zone-detail-main` 안 FEFO+Recent Zone Events를 `.zone-detail-zonewide-grid`(grid `1fr 1fr`)로 래핑, `.zone-detail-body`와 동일 1100px 브레이크포인트서 함께 1열 스택(중간 깨짐 방지). 옵션1(스택)/옵션3(항상2열) 비교 후 "넓은 화면 균등 + 좁으면 안전 스택" 사유로 옵션2. build✓. 검증=BK dev.

---

## 11. 🔴 즉시 결정·점검 1순위 (2026-05-17 승격)

> BK 지시: 블록 cross-check 결과 work_plan 과 정합 안 된 2건을 pending(메모장)에만 두지 않고 work_plan 1순위로 승격. work_plan = "꼭 짚을 1순위", pending = 메모장 원칙.

### 11.1 §2.43 Section 표시 라벨 정책 (ADR-030 후속) — 🔴 결정 필요

- **결정할 것**: `section_no`(int 1) / `section_name`("Section A1") / `section_code`("S-1") 중 화면 어디에 무엇을 표시할지
- **영향 화면**: 03-2 Zone Detail / 03-3 Section Detail / 02-1 SKU List Location
- **현재**: frontend 는 `sectionName` 만 사용. AI/임베디드/SSS 팀 통신은 다른 표기 가능 → 데모/협업 시 "왜 다르지" 충돌 우려
- **의존**: 다른 팀(AI/임베디드/SSS) 표기 통일 합의 — BK 가 합의 가져오면 frontend 1턴. frontend 단독으로는 못 정함
- **상태**: BK "뭔 소리인지 잘 모르겠음 → 일단 승격, 추후 재고". 상세 = pending §2.43
- ⚠️ 블록의 "Phase 6 전 결정 권장" 은 **stale** (Phase 6 완료). 현 트리거 = 타 팀 표기 불일치 발생 또는 BK 재고 시

### 11.2 ADR-033 event_type i18n 라벨 점검 — 🔴→낮음 (거의 해소)

- **점검할 것**: backend ADR-033 신규 `event_type`(`PLOTTER_ENTER`/`PLOTTER_EXIT`/`ZONE_EXIT`, `ZONE_ENTER` 제거)를 frontend i18n + `getEventLabel()` 이 다 커버하는지
- **영향 화면**: 03-3 Section Detail Recent Events 표 라벨
- **상태**: §10.3 정밀검증서 `getEventLabel()` 구현 확인됨 → 블록의 🔴 에서 **"미세 점검"으로 격하**. `PLOTTER_*` i18n 키 존재 여부만 확인하면 종결 (누락 시 키 추가, ~0.3턴)
- **트리거**: 03-3 snapshot 구현(B-1) 진입 시 Recent Events 표 손볼 때 함께 점검 (작업 동선 겹침)

---

## 12. 우선순위 재정립 + F-009 도식 합의 결과 (2026-05-17)

### 12.1 F-009/F-011 도식 합의 결과 — 02-1 SKU List 실제 추가 = 2개뿐

명세 7컬럼을 하나씩 따진 결론:

| 명세 컬럼 | 결정 | 위치 / 사유 |
|---|---|---|
| 약품품목·현재재고 | 이미 있음 | 02-1 기존 |
| **Standard Qty** | ✅ **02-1 추가 ①** | 현재재고 옆 `13/20`(현재/기준) 동반표기 |
| **부족 문구**(backend §3.2 target_shortage) | ✅ **02-1 추가 ②** | `7 short` 보조 텍스트 |
| 금월 소모량 | ❌ 02-1 X | → 02-2 SKU Detail (위치는 F-021 시계열 때 확정, 보류) |
| 부족 수량 | ❌ 02-1 X | §2.53 — SkuDetail "below standard" 이미 구현 |
| F-011 변화량 | ❌ 02-1 X | §2.50 — 03-3 Change 컬럼이 충족 |
| Capacity 현황 | ❌ 별도컬럼 X | `capacity_rate(%)` 로 대체 |
| 안전재고 raw | ❌ 02-1 X | 06 Alert Settings 이연 |

→ **02-1 F-009 실제 작업 = Standard Qty 동반표기 + 부족 문구 2개.** 도식 합의 끝, 바로 구현 가능.

### 12.2 우선순위 재정립

```
[가치 최우선] end-to-end 데모 — backend §3.0(device_api_note) 회신 의존
              → 회신 전 진입 불가 = 대기 (frontend 0.5턴, ② socket→대시보드는 Phase6 완료)

[지금 실행 1순위] 그룹 A (backend 무관, 새 브랜치 feature/fe-ui-supplement)
  ① 02-1 F-009          ✅ 완료 (2026-05-17, Standard 동반 `2/20`. 부족문구는 Detail 중복→제외. build✓)
  ② 03-3 §6.5           ✅ mock-first 완료 (2026-05-17, Section Info→Last Scan 패널. 실API=followup Q-2. BK dev 확인 대기)
  ③ 02-2 F-014 수동보정   ✅ 완료 (2026-05-18, P2 헤더 [✎ 재고 보정] 버튼+모달. 감소전용·사유필수·FEFO. AdjustStockModal 신규. mock-first, 실API=POST /inventory/manual 정합. §2.52 RESOLVED, 증가정정 의도=followup Q-3. build✓)
  ④ 03-3 §2.46 UNKNOWN  ✅ 완료 (2026-05-18, A·B·A+B 비교 → 인라인 ▲ recheck needed 채택: Last Scan 패널 Unidentified 값 옆, unknown>0 시만, 숫자 좌측·회색끼 글씨. 배너 X(중복)·고객은 "표기만" 요청이라 행동지침 아닌 가벼운 힌트. §2.46 RESOLVED. build✓)
  ⑤ 04 F-004 격리/출고차단 ✅ 완료 (2026-05-18, expired row 옅은빨강 배경 + `출고 차단/Hold` 뱃지(연회색칩) + FEFO 뱃지 어두운회색 재색상 + Qty 좌정렬·열폭 정리. 파생 시각만(status==expired), 동작·데이터 무변경. build✓)
  ⑥ F-008 ROI FEFO     ✅ 완료 (2026-05-18, 03-2 Zone Detail 풀폭 `Zone FEFO Compliance` 카드: 준수율%+위반N+위반목록 top5. zoneStore fefo 슬라이스, mock+실API `/expiry/fefo/by-zone` 정합. 배치=2a, 좌우 split = §10.4 R-1 트리거(BK 선호 강함). build✓. + Zone Detail 레이아웃 토대 70/30·API섹션그리드 동반)
  ⑦ 07 F-017          ✅ 완료 (2026-05-18, 재확인 결과 "보류 아님". A+ Zone 접근 히트맵 = 07 Op Stats Zone Activity, 비율폭 색타일(폭·색강도 ∝ accessCount, 1D, backend 추가 불필요). Op Stats 하단 4카드 **고정 2×2 그리드**(KPI·ZoneActivity / Consumption·Events) → zone 선택 reflow 0. 단일 zone: KPI Trend `전체 기준` 태그 + Zone Activity 색타일자리 min-height 고정+안내(숨김 X). "Full Heatmap →" 링크 제거(가짜 약속 회피). 트리맵·2D 시간매트릭스 = pending §2.57 Post-MVP. 날짜필터=실API 유효·mock period무시(문서화·정상). build✓)

진행 원칙: ①(합의 끝)부터 → 빠른 1건 완료로 흐름. ③④⑤⑥은 도식 합의(BK 결정) 선행. **그룹 A ①~⑦ 전부 완료(2026-05-18).**
```

### 12.3 backend 회신 대기 (frontend 차단 아님 — 추적만)

- `device_api_note §3.0` — 웹 수동 스캔 트리거 (end-to-end 데모 병목)
- `pending §2.55` — 실 배포 scope 단일 = backend customer/region seed 필요 (frontend 정상)
- `pending §2.54` — master pull 후 backend event_type/snapshot schema 재확인

