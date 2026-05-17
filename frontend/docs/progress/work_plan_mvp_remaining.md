# MVP 잔여 작업 계획 — 2026-05-16 ~ 05-18 (2일)

> 작성: 2026-05-16
> 목적: Phase 6 완료 시점에 frontend가 손대야 할 미구현/보완 항목을 페이지별 / 시급도별로 한 곳에 모은 작업 큐.
> 출처: `page_data_requirements_checklist.md` (F-ID 추적), `pending_design_decisions.md` §2.42~§2.47, SSAFY 연동 §6, `06_pending_tasks.md` (backend) 종합.
> 단일 진실 위치: 본 문서. 작업 진입 시 본 문서 체크리스트 갱신.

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

#### B-1. snapshot 미리보기 협의 (§2.42)

- **제안서**: [requests/backend_inventory_event_snapshot_request.md](architecture/api_feedback/requests/backend_inventory_event_snapshot_request.md)
- **상태**: 본문 작성 완료, **backend에 미전달**
- **다음 액션** (BK):
  - [ ] 제안서 §3 추천안에 빨간펜 (특히 §3.2 분석 서버 호스팅 / §3.4 보존 정책 — 확신도 낮음 표시)
  - [ ] 회신 통로 결정 (Slack / Jira / 직접)
  - [ ] backend / 분석 서버 / 임베디드 담당팀에 전달
- **frontend 영향**: Section Detail Recent Events eye 버튼 활성화 차단 (회신 도착 후 진행)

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

### C-1. §2.43 section 표시 라벨 정책 (ADR-030 후속)

- **방안 검토**: section_no(1) vs section_name("Section A1") vs section_code("S-1") 중 화면 어디에 무엇을 보일지
- **충돌 트리거**: AI / 임베디드 / SSS 팀이 자기들 통신에서 "S-1"로 부르다가 "웹에서 왜 다르지?" 라고 질문 들어올 가능성
- **현재 frontend**: `sectionName` 만 사용 중
- **다음 액션**: 다른 팀과 표기 통일 논의 필요 시 frontend 결정

### C-2. §2.44 SSAFY §8 Section 드래그 설정 UI

- **방안 검토**: backend가 image_roi 컬럼 Deprecated 처리 → 어떻게 section 등록할지
- 후보 A: 별도 관리자 페이지 (12 Section Management) 신설 — x_mm/y_mm/z_mm 직접 입력
- 후보 B: 11 Company Management 하위 탭
- 후보 C: admin SQL/Swagger 시드만 (MVP 시점 UI 없음)
- **현재**: backend admin seed 가정

### C-3. §2.45 SSAFY §6 Scan 수동 트리거

- **방안 검토**: ADR-029 자동 흐름과 SSAFY §21.2 수동 흐름의 충돌 해결
- 후보 A: 자동 흐름만 (수동 트리거 제거)
- 후보 B: 03-3 Section Detail 상단 `Rescan Now` 버튼 추가
- **다음 액션**: 운영 흐름 분석 / 사용자 인터뷰

### C-4. §2.47 SSAFY §17 Retry / 실패 항목 운영자 표시

- **방안 검토**: 운영자(non-AI-monitoring)가 retry 큐를 봐야 하는지
- 후보 A: 03-3 Section Detail에 "Failed Reads" 패널
- 후보 B: 별도 페이지
- 후보 C: Grafana 위임으로 충분 → MVP 제외
- **다음 액션**: Grafana 위임 검증 또는 운영자 인터뷰

### C-5. F-022 abnormal_access (이상행동 알림)

- **방안 검토**: backend가 발사 안 하는 상태 (Settings rule placeholder만 존재)
- 후보 A: backend 발사 구현 요청 → frontend 알림 흐름 정합 (Phase 6 socket에 추가)
- 후보 B: MVP 제외 → Settings UI에서 device_issue / abnormal_access 토글 hide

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

## 7. 진척 체크리스트 (작업 진입 시 갱신)

### 그룹 A
- [ ] 02-1 SKU List 컬럼 보강 (F-009 / F-011)
- [ ] 02-2 SKU Detail 수동 보정 UI (F-014)
- [ ] 03-3 Section Detail KPI 4개 (§6.5)
- [ ] 03-3 Section Detail UNKNOWN 표시 (§2.46)
- [ ] 04 Validity 격리 / 출고 차단 (F-004)
- [ ] 07 Op Stats F-017 히트맵 (backend 의존)

### 그룹 B
- [ ] B-1 snapshot 제안서 BK 전달
- [ ] B-2 device_api_coordination_note BK 전달
- [ ] B-3 dwell_time_sec backend 결정 대기

### 그룹 C (결정 가능 시점에)
- [ ] C-1 section 라벨 정책 결정
- [ ] C-2 ~ C-5 검토

### 그룹 D (Post-MVP 사이클)
- [ ] D-1 ~ D-5 기획 재진입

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

## 9. 부록 — 마감 (2026-05-21) 전 MVP 범위 결정 잔여 9건

> **분류 원칙 (BK 2026-05-16 명시)**: "발표 시 인지 가능" 같은 임의 기준 ❌. **프로젝트 마감 2026-05-21** 기준으로, MVP 범위에서 코드/문서/UX 에 영향이 남아있는 §2.x 결정 잔여 항목만 모은 부록.
>
> 본 9건은 모두 `pending_design_decisions.md` §2.x 에 이미 등록되어 있음 (별도 신규 등록 없음). 본 부록은 work_plan timeline 안에서 BK 가 "결정만 내리면" 작업 단위가 떨어지는 항목을 한 곳에 모은 인덱스 역할.
>
> **그룹 A/B/C/D 와의 차이**: 그룹 A/B/C/D 는 페이지/기능 단위 작업 큐. 본 부록은 **결정 잔여** 단위 — 결정 → 코드 영향 1줄 vs 다 페이지 영향 1턴까지 분량이 들쭉날쭉. 그래서 작업 큐 안에 섞지 않고 부록으로 분리.

### 9.1 인덱스 표

| § | 항목 | 미결정 핵심 | 마감 전 영향 | 결정 트리거 / 다음 액션 |
|---|---|---|---|---|
| §2.2 | Heading / 현재 위치 표시 | 좌측 navbar active vs 상단 노란색 영역 페이지 제목 중복 정리 | 페이지마다 제목/Scope breadcrumb 표시 불일치 — 데모 시 화면 일관성 ↓ | BK 가 "상단 = Scope breadcrumb only / 본문 = 페이지 업무명" 권장안 채택 여부 확정 → TopBar/PageHeader 조정 1턴 |
| §2.13 | picking/placing 이벤트 Alert 승격 조건 | 일반 이벤트가 Alert 로 승격되는 예외 룰 (e.g. 단시간 다량 picking) | Alert 룰 placeholder 상태 — 데모 시연 시 "왜 안 뜨지?" 질문 가능 | backend 룰 엔진 정합 (Settings rule placeholder 와 함께 결정). 결정만 내리면 frontend 영향 없음 (백엔드 발사 + Phase 6 socket 흡수) |
| §2.14 | Alert 상세 snapshot 필수 여부 | Alert detail 에서 snapshot 필수 표시 / optional 표시 / 없이 표시 | §2.42 snapshot 협의 결과에 종속 — backend 회신 도착 시 함께 결정 | §2.42 backend 회신 도착 후 frontend 결정. 회신 전엔 결정 불가 |
| §2.15 | Field Requests placeholder vs 실 데이터 | Ops Manager 의 Field Requests 카드 — placeholder UI 만 / 실 데이터 연동 | Ops Manager Dashboard 1 카드 — 데모 시 빈 카드 / placeholder 텍스트 노출 | BK 가 "placeholder 유지" 확정만 하면 작업 0턴 (현재 상태 그대로). 실 데이터 연동 결정 시 backend `/inventory/refill-requests?status=pending&assignee=*` 합의 필요 — 마감 전 비현실적 |
| §2.36 | Edit User Modal 수정 가능 필드 확장 | 현재 email 1개만 수정 가능. `display_name` 추가 여부 | 10-3 User Detail UX — email 하나만 보이면 "이게 다야?" 인상 | `backend_account_agreements §3.4` display_name 컬럼 회신 도착 후 결정. 회신 도착 시 frontend 1턴. 미도착이면 현 상태 유지 (email only) |
| §2.37 | TopBar Scope Breadcrumb depth | 페이지별 scope depth 분기 (현재 10/11 만 `scopeLevels: ['customer']`) | 07 Operational Stats / 09 Account Profile depth 미정 — 페이지 진입 시 breadcrumb 위계가 다른 페이지와 다르게 보일 수 있음 | 07 (warehouse vs zone) / 09 (hide vs 그대로) 결정만 내리면 `routes.js` scopeLevels 메타 1줄씩 |
| §2.38 | Password Reset 큐 처리 흐름 | 큐 노출 위치 (A 별도 화면 / B User Detail 패널 / C 둘 다) + 처리 UX | 10 User Management 진입 시 backend 신설된 `/admin/users/password-reset-requests` 가 frontend 미연결 — pending count chip 노출 X | BK 결정 (§2.38.1 A/B/C 중 1택). A 결정 시 신규 페이지 1턴, B 결정 시 User Detail 패널 보강 0.5턴, C 결정 시 1.5턴 |
| §2.40 | Op Stats KPI Trend 기간 필터 | Period selector (Today/7d/30d/Month) ↔ Chart.js X축 길이 정합 | 07 페이지 데모 시 30d 선택해도 7개 점만 그려질 가능성 — 시각 부정합 | backend `/analytics/summary` 응답이 period 별 다른 `kpi.days[]` 길이를 반환하는지 확인 (Swagger / 직접 호출). 확인만 끝나면 frontend Chart.js 갱신 0.5턴 |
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

