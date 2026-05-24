# Field Manager 시연 시나리오

> 작성: 2026-05-21
> 대상 role: **field_manager** (현장 매니저, 본인 zone 한정 권한)
> 시연 환경: https://k14s302.p.ssafy.io (실 BE 모드)
> 함께 보기: [presentation_outline.local.md](../presentation_outline.local.md), [presentation_script.local.md](../presentation_script.local.md)

발표 §4 라이브 시연 챕터 (~4:00) 의 **현장 매니저 동선** 파트. Ops Manager 동선([ops_manager.md](ops_manager.md)) 과 한 쌍.

---

## 0. 사전 준비 체크리스트

| 항목 | 확인 |
|---|---|
| 시연 PC 브라우저 | Chromium 계열, 1920×1080, 풀스크린 F11 |
| 시연 계정 | `field` / `Field1234!` (FE mock) — 실 BE 시연 시 사전 발급 계정 사용 |
| 사전 데이터 | 시연 zone(예: `zone-A`) 에 SKU·batch seed, pending 알림 1~2건, 유통기한 임박 batch 1건 |
| 캐시/세션 | 시크릿 모드 또는 hard reload (Ctrl+Shift+R) — 직전 시연 세션 잔존 차단 |
| 백업 환경 | 실 BE 장애 시 mock 모드 fallback (`.env.local` `VITE_USE_MOCK=true` 빌드 미리 준비) |

> **시연 시작 직전**: 로그인 화면에서 멈춰 두기. 클릭 한 번으로 진입.

---

## 1. 시나리오 흐름 — 총 4:00 / 6 step

| # | 단계 | 시간 | 누적 |
|---|---|---|---|
| 1 | 진입 + 메뉴 권한 확인 | 0:30 | 0:30 |
| 2 | 대시보드 — 본인 zone 상태 | 0:45 | 1:15 |
| 3 | 알림 응대 (pending → 처리) | 0:45 | 2:00 |
| 4 | SKU 보충 요청 | 0:45 | 2:45 |
| 5 | Zone / Section Detail — 재고 + 재스캔 | 0:45 | 3:30 |
| 6 | 유통기한 임박 확인 + 종료 | 0:30 | 4:00 |

---

## Step 1. 진입 + 메뉴 권한 확인 [0:00–0:30]

| sub | 행동 | 화면 변화 | 멘트 |
|---|---|---|---|
| 1.1 | URL 진입 → 로그인 화면 | TopBar 미렌더, Login form | "현장 매니저 동선을 보여드립니다." |
| 1.2 | `field` / `Field1234!` 입력 → 로그인 | 대시보드 진입, TopBar `field` 표시 | "현장 매니저 계정으로 들어왔습니다." |
| 1.3 | 좌측 사이드바 메뉴 강조 | 대시보드 / SKU 목록 / Zone 상세 / 유통기한 / 알림 목록 (알림 설정·운영통계·사용자관리 **없음**) | "현장 매니저는 본인 zone 만 보이고, 알림 임계값 설정·사용자 관리 같은 운영자 메뉴는 사전 차단되어 있습니다." |

> **포인트**: RBAC 사전 차단. ops_manager 동선과 메뉴 차이 시각화.

---

## Step 2. 대시보드 — 본인 zone 상태 [0:30–1:15]

| sub | 행동 | 화면 변화 | 멘트 |
|---|---|---|---|
| 2.1 | 대시보드 카드 4종 훑기 | 입고 / 출고 / 유통기한 / 재고 충족률 | "본인 권한 zone 만 집계되어 보입니다." |
| 2.2 | "재고 충족률" 의 Top 주의 목록 | belowStandard SKU 1~2개 노출 | "기준 미달 SKU 가 즉시 가시화됩니다." |
| 2.3 | TopBar 우상단 종 아이콘 (12) | 알림 N 건 배지 | "12 건의 pending 알림이 있습니다. 클릭해서 확인합니다." |

> **데이터 가정**: 본인 zone (e.g. zone-A) 의 belowStandardSkuCount ≥ 1, pending 알림 ≥ 1.

---

## Step 3. 알림 응대 [1:15–2:00]

| sub | 행동 | 화면 변화 | 멘트 |
|---|---|---|---|
| 3.1 | 종 아이콘 클릭 → AlertCenter 드롭다운 | 최근 알림 5건, 각 행 클릭 가능 | "각 알림은 자동으로 적절한 화면으로 안내합니다." |
| 3.2 | `out_of_stock` 알림 클릭 | SKU Detail 진입 (`#/inventory/sku-detail?id=...`) | "out_of_stock 알림은 SKU Detail 로 직접 이동합니다." |
| 3.3 | SKU Detail 의 Recent Stock Events 확인 | 최근 입출고 시각 + 변화량 | "최근 활동이 시각과 함께 한 표에 정리되어 있습니다." |
| 3.4 | 뒤로가기 → 알림 목록 진입 | `/alerts` 페이지, status 필터 pending | "전체 알림 목록에서도 같은 drill 이 동작합니다." |
| 3.5 | 알림 1건 상태 → `in_process` 변경 (옵션) | 알림 상세 모달 또는 상태 토글 | "현장 매니저는 알림을 처리 상태로 옮겨 후속을 가시화합니다." |

> **트러블 대비**: 알림 0건 시 — Step 3 skip, Step 4 로 직접 이동.

---

## Step 4. SKU 보충 요청 [2:00–2:45]

| sub | 행동 | 화면 변화 | 멘트 |
|---|---|---|---|
| 4.1 | 사이드바 "재고 → SKU 목록" 클릭 | `/inventory/skus` 진입, 본인 zone SKU 목록 | "본인 zone 의 SKU 만 표시됩니다." |
| 4.2 | "정렬 기준: 용량 비율 asc" 확인 | 부족 SKU 가 상단에 모임 | "위험도 높은 SKU 가 상단에 자동 정렬됩니다." |
| 4.3 | 부족 SKU 1~2개 체크박스 선택 | "보충 요청" 버튼 활성화 (overstock 행은 자동 비활성) | "overstock 인 행은 보충 대상에서 자동 제외됩니다." |
| 4.4 | "보충 요청" 클릭 → 모달 진입 | RefillRequestModal, 수량 입력 prefill | "현재 부족 수량이 자동으로 채워집니다." |
| 4.5 | 수량 확인 후 제출 | 성공 토스트, 모달 닫힘 | "보충 요청이 운영자에게 전달됩니다." |

> **연동 endpoint**: `POST /inventory/refill-requests` (body: `{ items: [{sku_id, requested_qty}] }`)

---

## Step 5. Zone / Section Detail — 재고 + 재스캔 [2:45–3:30]

| sub | 행동 | 화면 변화 | 멘트 |
|---|---|---|---|
| 5.1 | 사이드바 "Zone 상세" 클릭 | `/zone` Overview, zone 카드 | "본인 zone 만 노출됩니다." |
| 5.2 | zone 카드 클릭 → Zone Detail 진입 | Section 그리드 (S-1, S-2, S-3 …), 우측 패널 비어 있음 | "Section 은 코드 숫자 오름차순으로 정렬되어 있습니다." |
| 5.3 | Section 카드 클릭 (예: critical 상태) | 우측 패널 활성화 (SKU 리스트 + Last Scan 4값 + 관련 알림) | "선택한 Section 의 SKU 4개와 마지막 스캔 정보가 한 패널에 묶여 있습니다." |
| 5.4 | "Section 상세 보기" 진입 (`/zone/section?zone=...&id=...`) | Section Detail 풀 화면 + Last Scan + 최근 이벤트 표 | "마지막 스캔 시각과 정량 4값(감지/식별성공/식별실패/이전대비)이 즉시 보입니다." |
| 5.5 | events 표의 "모든 이벤트 보기" 클릭 → 모달 | SectionEventsModal, 12개씩 페이지네이션 | "전체 이벤트는 모달에서 시간순으로 페이징됩니다." |
| 5.6 | 이벤트 행의 snapshot(눈) 아이콘 클릭 | SnapshotModal, 스캔 시점 이미지 표시 | "각 자동 스캔 이벤트는 그 시점의 카메라 이미지가 함께 보관됩니다." |
| 5.7 | (옵션) "지금 재스캔" 클릭 | scan_state 토스트 / TopBar 상태 변화 (accepted → moving → scanning → analyzing → finished) | "현장 매니저는 본인 권한 zone 에 한해 수동 재스캔도 트리거할 수 있습니다." |

> **트러블 대비**: snapshot URL 만료(1h) — 모달 다시 열기. 재스캔 미동작 — 권한/장비 점검 후 step 5.7 skip.

---

## Step 6. 유통기한 임박 확인 + 종료 [3:30–4:00]

| sub | 행동 | 화면 변화 | 멘트 |
|---|---|---|---|
| 6.1 | 사이드바 "유통기한 추적" 클릭 | `/validity` 페이지, 임박 batch 리스트 | "유통기한 임박 batch 가 일자 기준으로 정렬됩니다." |
| 6.2 | 색상 강조 행 (expired / critical) 짚기 | 빨강/주황 뱃지 | "만료된 batch 와 7일 이내 임박 batch 가 색으로 구분됩니다." |
| 6.3 | 한 행 클릭 → ValidityDetailModal | 해당 batch 의 SKU·section·잔량·만료일 | "현장 매니저는 위험 batch 를 즉시 식별할 수 있습니다." |
| 6.4 | (마무리) 좌하단 user 아이콘 → 로그아웃 | 로그인 화면으로 복귀 | "여기까지가 현장 매니저 동선입니다. 이어서 운영자 동선을 보시겠습니다." |

---

## 핵심 차별 포인트 (발표 멘트 풀)

| 포인트 | 한 문장 |
|---|---|
| **권한 사전 차단** | "운영자 메뉴는 노출 자체를 차단해 잘못된 클릭/요청을 사전에 막습니다." |
| **자동 정렬** | "SKU 목록·Section 그리드 모두 위험도 높은 항목이 상단에 자동으로 모입니다." |
| **알림 → drill 자동 연결** | "어떤 알림이든 클릭 한 번으로 정확한 후속 화면으로 안내됩니다." |
| **스캔 이미지 보관** | "재고 변화의 근거가 그 시점의 카메라 이미지로 함께 남아 있습니다." |

---

## 트러블슈팅 fallback

| 상황 | 대처 |
|---|---|
| 실 BE 응답 0건 | 시연 직전 데이터 seed 확인. 0건이면 mock 모드 백업 빌드로 즉시 교체 |
| 종 아이콘에 0 배지 | Step 3 (알림 응대) 건너뛰고 Step 4 부터 진행 |
| Zone Detail 데이터 없음 | 본인 zone 의 batch_documents 누락. BE 측 seed 재확인 또는 mock 백업 |
| Snapshot 이미지 broken | presigned URL 1h 만료 — 모달 닫고 다시 열기 |
| 재스캔 미동작 | Step 5.7 skip, 멘트 "권한 zone 에 한해 트리거 가능" 만 짚고 다음 진행 |
| URL 어색함 (`/path#/path`) | 무해. 시연 영향 없음. 새로고침 시 router.init 가 자동 정리 |

---

## 변경 이력

| 일자 | 변경 | 작성 |
|---|---|---|
| 2026-05-21 | 초안 작성 (4:00 시연 기준) | FE |
