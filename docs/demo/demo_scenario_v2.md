# AURA 시연 walkthrough — v2 (라이브 scan + 실수 입고 expiry safety net)

> v1(4·3 무한반복)을 행동 기반 narrative 로 확장 — 갱신일 2026-05-24.
> v1: [`demo_scenario.md`](demo_scenario.md) — 시연 mock 4·3 토글 단순 반복.
> v2(본 문서): **라이브 박스 꺼냄 + 실수 expiry 입고 → 시스템이 즉시 잡음** 2-액션 narrative.

## 1. 한 줄 요약

```
시작 qty=6, standard=6, normal
[Action 1] 라이브 박스 3개 꺼냄          → 6→3 warning  → 알림 +1 (stock_warning)
[Action 2] 입고 2개 (1 정상 + 1 내일 만료) → 3→5 watch    → 알림 +1 (expiry_critical)
종료: 알림 2건 (stock_warning + expiry_critical) pending. 후속 폐기 SOP 로 자연 연결.
```

**핵심 메시지**: AURA 는 운영자의 expiry 입력 실수를 *입고 즉시* 잡음. Excel·일반 ERP 가 못 하는 부분.

## 2. 동작 환경 분기

| 환경 | SSS 상태 | mock 설정 | 차이 |
|---|---|---|---|
| **현재 시연** | down | `SSS_DEMO_STUB=true`, `BE_DEMO_STUB=true` | Action 1 의 reconcile 이 mock cycle 따라감 — `v2-mock-warmup.sh` 로 cycle 정렬. |
| **SSS 복구 후** | up | `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false` | mock 의존 없음. 실제 SSS 박스 감지로 자연스러운 6→3 reconcile. |

mock 시퀀스 코드: [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) `_DEMO_COUNT_CYCLE = [4, 3, 2, 4]`.

## 3. 사전 세팅 (시연 직전)

```bash
# v1 §4-1~§4-4 (박스 reset + 알림 close + redis flush + trigger-stock)
# 자세한 명령: docs/demo/demo_scenario.md §4

# v2 신규: 타이레놀 standard_qty=6 + total_qty=6 으로 임시 변경
bash exec/demo/v2-setup.sh

# (mock 환경) cycle 정렬
bash exec/demo/v2-mock-warmup.sh

# 시연 후 복원
bash exec/demo/v2-teardown.sh
```

시연 시작 직전 상태: 타이레놀 6/6 normal, 알림 0건.

## 4. 시연 흐름 (3~5분, 행동 2번)

### Step 0. 대시보드 진입

URL: `#/dashboard`

- 알림 0건
- 타이레놀 6/6 (normal)

**시연자 멘트**: "평상시 정상 상태입니다."

---

### Action 1 — 라이브 박스 3개 꺼냄 (재고 감소)

물리 행동:
- 타이레놀 박스 **3개**를 section 1 카메라 ROI 안에서 꺼냄

시스템 흐름:
1. 고정 카메라 → `PLOTTER_ENTER` → `PLOTTER_EXIT` → DCA `/scan-queue`
2. DCA → mock SSS (`detected_item_count=3`, cycle index 1)
3. BE `process_scan_result` → reconcile → `batches.total_qty: 6 → 3`
4. BE 자동 `check_stock_alerts` (`_classify_stock(3,6) = 0.5 → warning`)
5. **알림 발생** — "재고 부족: 타이레놀 500mg (현재 3/6)"
6. Change Stream → socket.io → FE 종 배지 **+1**

**예상 화면**:
- 우측 상단 종 배지: `1`
- 알림 카드: `재고 부족 — 타이레놀 500mg (3/6)` severity warning

---

### Step UX — 알림 종 → 알림 카드 → SKU 상세 진입

UI 행동 (액션 카운트 안 함):
1. 우측 상단 알림 종 클릭 → 알림 페이지 (`#/alerts`)
2. `재고 부족 — 타이레놀` 카드 클릭 → 상세 view
3. 상세 view 안의 SKU 링크 클릭 → SKU 상세 페이지 (`#/inventory/sku-detail?sku_id=tmp-20763000001136`)

**시연자 멘트**: "알림에서 SKU 상세로 1-click 동선. 책임자가 바로 액션 화면으로 갑니다."

---

### Action 2 — 입고 2개 (1 정상 + 1 내일 만료)

SKU 상세 페이지에서 입고 modal 을 **두 번** 호출. operator narrative 로는 한 번의 "보충" 행위.

**입고 1 — 내일 만료 batch (실수)**:
1. **입고 등록** 버튼 → New Inbound modal
2. 입력:
   - qty: `1`
   - expiry_date: **내일 날짜** (시연자가 *모르고* 잘못 입력했다는 narrative)
3. **저장**

시스템 흐름:
- BE `register_inbound` → batches[] push, total_qty `3 → 4`
- BE 자동 `check_stock_alerts` (`3→4: 0.67 = warning → 0.67 = warning`. 같음 → no change)
- BE 자동 `check_expiry_alerts` ([backend/app/api/v1/inventory.py:323](../../backend/app/api/v1/inventory.py#L323))
  - `days_remaining = 1` → `new_status = expiry_critical`
  - `_should_alert_expiry(None, expiry_critical) = True` → **expiry_critical 알림 신규 생성** ✓
- 종 배지 **+1** (총 2)

**예상 화면**:
- 알림 카드 2건:
  - 재고 부족 — 타이레놀 500mg (4/6)
  - 유통기한 임박 — 타이레놀 500mg (batch_xxx, 1일 남음) severity critical

**입고 2 — 정상 batch**:
1. 다시 **입고 등록** 버튼 → New Inbound modal
2. 입력:
   - qty: `1`
   - expiry_date: 미래 날짜 (예: 6개월 후)
3. **저장**

시스템 흐름:
- batches[] push, total_qty `4 → 5`
- check_stock: `5/6 = 0.83 watch` (warning 보다 약함 — 알림 갱신 없음, 그대로 pending)
- check_expiry: 미래 batch → no alert
- 종 배지 변화 없음 (2 유지)

**시연자 멘트**: "재고 보충하는데 첫 박스의 expiry 가 1일밖에 안 남은 걸 시스템이 즉시 잡았습니다. 두 번째 박스는 정상이라 추가 알림 없음. Excel 이었다면 다음 점검 때까지 모르고 지나갈 부분입니다."

---

### 종료 상태

- 타이레놀 total_qty `5` (watch — standard 6 기준 5/6)
- 알림 2건:
  - `재고 부족` (Action 1, pending)
  - `유통기한 임박 1일` (Action 2 첫 modal, pending)
- 후속 운영자 SOP (해당 batch 폐기 + 추가 보충) 로 자연스럽게 연결됨. 시연은 "*시스템이 둘 다 잡았다*" 에서 종료.

## 5. mock cycle warm-up (SSS_DEMO_STUB=true 환경)

mock 시퀀스 `[4, 3, 2, 4]` 의 index 1 = 3 이 필요 (박스 3개 빠진 효과). `v2-mock-warmup.sh` 가 cycle reset → advance n=1 으로 정렬.

```bash
bash exec/demo/v2-mock-warmup.sh
```

수동 트러블슈팅:

```bash
curl -s http://localhost:8001/debug/sss-mock/state
curl -s -X POST http://localhost:8001/debug/sss-mock/reset
curl -s -X POST 'http://localhost:8001/debug/sss-mock/advance?n=1'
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
| Action 1 후 reconcile 가 6→4 (3 이 아님) | mock cycle warm-up 미적용 | `bash exec/demo/v2-mock-warmup.sh` |
| Action 1 후 알림 안 뜸 | standard_qty 가 4 인 채로 시연 시작 (overstock 표시) | `bash exec/demo/v2-setup.sh` 로 standard_qty=6 |
| Action 2 후 expiry 알림 안 뜸 | BE `register_inbound` 가 `check_expiry_alerts` 미트리거 | [backend/app/api/v1/inventory.py:321-326](../../backend/app/api/v1/inventory.py#L321-L326) 확인 |
| FE 가 "내일 날짜" 입력을 막음 | timezone 경계 — 자정 직전 입력 시 today 로 인식 | 한 칸 뒤 (모레) 시도. days_remaining 이 1~7 사이면 expiry_critical |
| Action 2 후 expiry 알림 duplicate | Redis `expiry_status:*` 키 잔존 | `docker exec redis redis-cli --scan --pattern 'expiry_status:*' \| xargs -r docker exec redis redis-cli DEL` |
| 시연 후 정리 잊음 | v2-teardown 미실행 | `bash exec/demo/v2-teardown.sh` 로 standard_qty=4 복원 |

## 8. 관련 문서

- [`demo_scenario.md`](demo_scenario.md) — v1 walkthrough (4·3 무한반복)
- [`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) — mock 끄고 real SSS 시연
- [`exec/demo_scenario.md`](../../exec/demo_scenario.md) — 평가관용 단일 진입점
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS HTTP 컨트랙트
