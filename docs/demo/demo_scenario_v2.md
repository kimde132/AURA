# AURA 시연 walkthrough — v2 (라이브 scan + 실수 입고 expiry safety net)

> v1(4·3 무한반복)을 행동 기반 narrative 로 확장 — 갱신일 2026-05-24.
> v1: [`demo_scenario_v1.md`](demo_scenario_v1.md) — 시연 mock 4·3 토글 단순 반복 (v2 promote 후 deprecated, mock cycle 변경됨).
> v2(본 문서): **사람이 박스 꺼냄 + 사람이 실수 expiry 보충 → 시스템이 즉시 잡음** 2-액션 narrative.
>
> **호출 흐름은 production vision pipeline (master 브랜치 SSS-only mock 시연) 과 정확히 일치.**
> 각 access 이벤트와 scan-queue 가 *독립 fire-and-forget* 으로 발사 — vision 의 YOLO+pose 와
> joint detection 이 별개 compute path 라서. SimPage `#/sim` 자동 시연도 이 순서를 정확히 모사
> (DCA endpoint 직접 호출, `person_simulator` 의 4단계 묶음은 우회).
>
> **Hybrid 디지털 트윈 (박스 위치 + 색상 분리)**:
> - 박스 *위치* = 물리 layer (사람이 꺼내면 즉시 사라짐, 보충하면 즉시 등장)
> - 박스 *색상* = logical layer (vision scan 인식 결과)
>   - 🩶 회색 `unknown` — vision 미인식 (보충 직후, scan 전)
>   - 🔵 기본색 `normal` — scan 됨 + 정상
>   - 🟡 노랑 `warning` — scan 됨 + watch/warning (예약)
>   - 🔴 빨강 `critical` — scan 됨 + expiry critical / out_of_stock
> - 시연자 멘트: "박스 보충 직후엔 회색 — vision 이 아직 못 봤습니다. plotter scan 후에야 색이 변합니다."

## 1. 한 줄 요약

```
시작 qty=6, standard=6, normal
[Action 1] 사람이 박스 3개 꺼냄                       → 6→3 warning  → 알림 +1 (stock_warning)
[Action 2] 사람이 박스 2개 동시 보충 (1 내일 만료 + 1 정상)  → 3→5 watch  → 알림 +1 (expiry_critical)
   └ 보충 access 이벤트 → ADR-014 자동 plotter 재 scan → 5→5 변화 없음
종료: 알림 2건 (stock_warning + expiry_critical) pending. 후속 폐기·보충 행위로 자연 연결.
```

**핵심 메시지**: AURA 는 사람의 보충 시 expiry 입력 실수를 *입고 즉시* 잡음. Excel·일반 ERP 가 못 하는 부분.

## 2. 동작 환경 분기

| 환경 | SSS 상태 | mock 설정 | 차이 |
|---|---|---|---|
| **현재 시연** | down | `SSS_DEMO_STUB=true`, `BE_DEMO_STUB=true` | 두 번의 plotter scan (Action 1, Action 2 보충 후) 이 mock cycle 따라감 — `v2-warmup-ec2.sh` 로 cycle reset. |
| **SSS 복구 후** | up | `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false` | mock 의존 없음. 실제 SSS 박스 감지로 자연스러운 6→3 / 5→5 reconcile. |

mock 시퀀스 코드: [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) `_DEMO_SCENARIO_CYCLE = [(3, [180,180,180]), (5, [180,180,180,1,180]) × 3]` (count + per-box expiry delta).
- index 0 → Action 1 scan: count=3, expiry=[+180d]×3 (6→3 stock_warning)
- index 1 → Action 2 보충 후 scan: count=5, expiry=[+180,+180,+180, **+1d**, +180] (5 박스 중 1개가 critical expiry → `expiry_critical` 자동 발생)
- index 2~3 = index 1 반복 (안전망)

`days_from_today` 는 mock 응답 시점에 today + delta 로 ISO 변환 → 시연 환경 시간 흐름 자동 추종.

## 3. 사전 세팅 (시연 직전)

**환경별 절차 (각각 별도 runbook):**
- 로컬 풀스택: [`docs/runbooks/local_setup.md`](../runbooks/local_setup.md) — venv 구동부터 시작
- 운영 EC2 real mode: [`docs/runbooks/ec2_real_mode_demo.md`](../runbooks/ec2_real_mode_demo.md) — `.env` 변경 + jenkins workspace 통해 컨테이너 재생성 + helper 실행 + Action 1/2 검증 명령까지 step-by-step

기본 helper 스크립트는 환경 공통:

```bash
# v2 신규: 타이레놀 standard_qty=6 + total_qty=6 으로 임시 변경
bash exec/demo/v2-setup-ec2.sh

# (mock 환경) cycle reset — 첫 scan 부터 cycle index 0 = 3 (Action 1), 다음 = 5 (보충 후)
bash exec/demo/v2-warmup-ec2.sh

# 시연 후 복원 (standard_qty 4 로)
bash exec/demo/v2-teardown-ec2.sh
```

운영 EC2 에서는 `bash` 직접 호출 전에 jenkins workspace 에서 `/tmp/` 로 copy 필요 — 자세한 절차는 위 EC2 runbook 참조.

v1 시점 사전 세팅 (박스 reset + 알림 close + redis flush + trigger-stock) 명령: [`docs/demo/demo_scenario_v1.md`](demo_scenario_v1.md) §4.

시연 시작 직전 상태: 타이레놀 6/6 normal, 알림 0건.

## 4. 시연 흐름 (3~5분, 행동 2번)

### Step 0. 대시보드 진입

URL: `#/dashboard`

- 알림 0건
- 타이레놀 6/6 (normal)

**시연자 멘트**: "평상시 정상 상태입니다."

---

### Action 1 — 사람이 박스 3개 꺼냄 (재고 감소)

물리 행동:
- 사람이 타이레놀 박스 **3개**를 section 1 카메라 ROI 안에서 꺼냄

시스템 흐름 (production vision pipeline 호출 순서):
1. vision YOLO+pose 진입 감지 → DCA `POST /event/access` `PLOTTER_ENTER`
2. (visual: 사람 접근 → 손 들기 → 박스 꺼냄)
3. vision YOLO+pose 이탈 감지 → DCA `POST /event/access` `PLOTTER_EXIT`
4. vision joint detection compute lag (운영 ~수 초)
5. vision 의 scan-queue 발사 → DCA `POST /scan-queue` (section 1)
6. DCA → mock SSS (`detected_item_count=3`, cycle index 0)
7. BE `process_scan_result` → reconcile → `batches.total_qty: 6 → 3`
8. BE 자동 `check_stock_alerts` (`_classify_stock(3,6) = 0.5 → warning`)
9. **알림 발생** — BE message "재고 부족 (현재 3/6)"
10. Change Stream → socket.io → FE 종 배지 **+1**

**예상 화면**:
- 우측 상단 종 배지: `1`
- 알림 카드: `재고 주의 — 타이레놀 500mg (3/6)` severity warning  *(FE 렌더 title; BE message 는 "재고 부족 (현재 3/6)")*

---

### Step UX — 알림 종 → 알림 카드 → SKU 상세 진입

UI 행동 (액션 카운트 안 함):
1. 우측 상단 알림 종 클릭 → 알림 페이지 (`#/alerts`)
2. `재고 주의 — 타이레놀` 카드 클릭 → 상세 view
3. 상세 view 안의 SKU 링크 클릭 → SKU 상세 페이지 (`#/inventory/sku-detail?sku_id=20763000001136`)

**시연자 멘트**: "알림에서 SKU 상세로 1-click 동선. 책임자가 바로 액션 화면으로 갑니다."

---

### Action 2 — 사람이 박스 2개 동시에 보충 (1 내일 만료 + 1 정상)

같은 사람이 다시 등장해서 박스 **2개를 한 번에** 들고 와서 채워넣음. 사람의 물리 행동 1회 — **modal 수동 입력 없음**. SSS가 새 박스의 barcode/OCR을 EXIT 후 scan에서 읽고 batch 등록까지 자동 처리.

**보충 행위** (production vision pipeline 호출 순서):
1. vision ENTER 감지 → DCA `POST /event/access` `PLOTTER_ENTER`
2. (visual: 사람 박스 들고 등장 → 손 들기 → release × 2)
3. vision EXIT 감지 → DCA `POST /event/access` `PLOTTER_EXIT`
4. (compute lag, ADR-014) vision scan-queue 발사 → DCA `POST /scan-queue`
5. DCA → SSS mock (cycle index 1, count=5, expiry=[+180,+180,+180,**+1d**,+180]) → BE `POST /internal/scan/result`
6. BE `process_scan_result` → reconcile:
   - 기존 batch (qty=3, expiry=+180d) → 같은 expiry 박스 1개 추가 → qty `3→4`
   - **새 batch (qty=1, expiry=+1d) 자동 생성** ← critical
   - `total_qty: 3 → 5`
7. BE 자동 fanout ([backend/app/api/v1/internal.py:85-87](../../backend/app/api/v1/internal.py#L85-L87)):
   - `check_stock_alerts` → `5/6 = 0.83 → watch` (warning 보다 약함, `_should_alert_stock` False, `_should_close_alert` 도 False → 기존 stock_warning 그대로 pending)
   - **`check_expiry_alerts` → 새 batch `days_remaining=1 → expiry_critical` 신규 알림** ✓
8. Change Stream → socket.io → 종 배지 **+1** (총 2)

**예상 화면**:
- 알림 카드 2건:
  - `재고 주의 — 타이레놀 500mg (5/6)` severity warning  *(Action 1 발생, qty 갱신만 됨)*
  - `유통기한 위험 — 타이레놀 500mg (batch_xxx, 1일 남음)` severity critical  *(FE 렌더 title; alertDisplay i18n template 적용)*

**시연자 멘트**: "사람이 박스 2개를 한 번에 보충했는데, 그중 하나의 expiry 가 1일밖에 안 남은 걸 시스템이 즉시 잡았습니다. 다른 박스는 정상이라 추가 알림 없음. Excel 이었다면 다음 점검 때까지 모르고 지나갈 부분입니다."

**Hybrid 디지털 트윈 색상 갱신** — snap 직후 (위 step 5) vision 이 새 박스 인식:
- 새 박스 index 3 (expiry=내일) → **🔴 빨강 (critical)**
- 새 박스 index 4 (expiry=미래) → **🔵 기본색 (normal)**
- 보충 직후의 회색 박스가 비로소 색이 변하는 transition — AURA 의 자동 인식 가치 시각화. SSS scan 응답에 expiry 정보까지 들어오니 인식 즉시 critical 분류.

**시연자 멘트** (선택): "사람이 보충하러 들어왔다 나갔으니 플로터가 자동으로 확인합니다. snap 한 순간 박스 색이 바뀌죠 — 빨강은 만료 임박, 기본색은 정상. 시스템이 expiry까지 보고 즉시 잡았습니다."

---

### 종료 상태

- 타이레놀 total_qty `5` (watch — standard 6 기준 5/6)
- 알림 2건:
  - `재고 주의` (Action 1, pending)
  - `유통기한 위험 1일` (Action 2 첫 보충, pending)
- 후속 폐기·추가 보충 행위로 자연스럽게 연결됨. 시연은 "*시스템이 둘 다 잡았다*" 에서 종료.

## 5. mock cycle warm-up (SSS_DEMO_STUB=true 환경)

mock 시퀀스 `_DEMO_SCENARIO_CYCLE = [(3, [180,180,180]), (5, [180,180,180,1,180]) × 3]`. 첫 호출 index 0 = count 3 (Action 1), 두 번째 index 1 = count 5 + 박스 1개가 today+1d expiry (Action 2 보충 후, expiry_critical 자동 발생). `v2-warmup-ec2.sh` 가 cycle reset 만 함 (advance 안 함, ADVANCE=0 default).

```bash
bash exec/demo/v2-warmup-ec2.sh
```

수동 트러블슈팅:

```bash
curl -s http://localhost:8001/debug/sss-mock/state
curl -s -X POST http://localhost:8001/debug/sss-mock/reset
```

SSS 복구 후 (`SSS_DEMO_STUB=false`) 에는 warm-up 불필요.

## 6. SSS 복구 후 v2 (mock-off)

- env: `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false`
- 시나리오 §4 그대로
- 차이점:
  - mock cycle warm-up 불필요
  - SSS 가 실제 박스 감지 + 바코드 OCR
  - reconcile 정확도 ↑

[`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) §4 참고.

## 7. 트러블슈팅

| 증상 | 원인 | 대응 |
|---|---|---|
| Action 1 후 reconcile 가 6→3 이 아님 | mock cycle reset 미적용 (이전 시연의 call_count 잔존) | `bash exec/demo/v2-warmup-ec2.sh` 재실행 |
| Action 2 보충 후 scan reconcile 가 5→5 이 아님 (예: 5→3) | mock cycle 의 index 1 이 5 가 아님 (cycle 수정 누락 또는 이전 호출로 cycle 어긋남) | DCA 재기동 또는 reset + 시연 처음부터 |
| Action 1 후 알림 안 뜸 | standard_qty 가 4 인 채로 시연 시작 (overstock 표시) | `bash exec/demo/v2-setup-ec2.sh` 로 standard_qty=6 |
| Action 2 후 expiry 알림 안 뜸 | BE `process_scan_result` 후 `check_expiry_alerts` 미트리거 | [backend/app/api/v1/internal.py:85-87](../../backend/app/api/v1/internal.py#L85-L87) 확인 (scan/result fanout). Manual modal path는 [inventory.py:321-326](../../backend/app/api/v1/inventory.py#L321-L326). |
| FE 가 "내일 날짜" 입력 막음 | timezone 경계 — 자정 직전 입력 시 today 로 인식 | "모레" 시도. days_remaining 이 1~7 사이면 expiry_critical |
| Action 2 후 expiry 알림 duplicate | Redis `expiry_status:*` 키 잔존 | `docker exec redis redis-cli --scan --pattern 'expiry_status:*' \| xargs -r docker exec redis redis-cli DEL` |
| 시연 후 정리 잊음 | v2-teardown 미실행 | `bash exec/demo/v2-teardown-ec2.sh` 로 standard_qty=4 복원 |

## 8. 관련 문서

- [`demo_scenario_v1.md`](demo_scenario_v1.md) — v1 walkthrough (4·3 무한반복)
- [`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) — mock 끄고 real SSS 시연
- [`exec/demo_scenario.md`](../../exec/demo_scenario.md) — 평가관용 단일 진입점
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS HTTP 컨트랙트
