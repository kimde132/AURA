# AURA 시연 walkthrough — v2 (라이브 scan + 실수 입고 expiry safety net)

> v1(4·3 무한반복)을 행동 기반 narrative 로 확장 — 갱신일 2026-05-24.
> v1: [`demo_scenario.md`](demo_scenario.md) — 시연 mock 4·3 토글 단순 반복.
> v2(본 문서): **라이브 박스 꺼냄 + 실수 expiry 입고 → 시스템이 즉시 잡음** 2-액션 narrative.

## 1. 한 줄 요약

```
시작 qty=4, standard=4, normal
[Action 1] 라이브 박스 2개 꺼냄         → 4→2 warning  → 알림 +1 (stock_warning)
[Action 2] 입고 1회 (qty=2, expiry=내일)  → 2→4 normal  → stock_warning auto-close
                                                       + expiry_critical 신규
종료: 알림 1건 (expiry_critical) pending. 후속 폐기 SOP 로 자연 연결.
```

**핵심 메시지**: AURA 는 운영자의 expiry 입력 실수를 *입고 즉시* 잡음. 그리고 *재고가 정상으로 회복되면 stock 알림 자동 close* — Excel·일반 ERP 가 못 하는 부분.

## 2. 동작 환경 분기

| 환경 | SSS 상태 | mock 설정 | 차이 |
|---|---|---|---|
| **현재 시연** | down | `SSS_DEMO_STUB=true`, `BE_DEMO_STUB=true` | Action 1 의 reconcile 이 mock cycle 따라감 — `v2-mock-warmup.sh` 로 cycle 정렬. |
| **SSS 복구 후** | up | `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false` | mock 의존 없음. 실제 SSS 박스 감지로 자연스러운 4→2 reconcile. |

mock 시퀀스 코드: [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) `_DEMO_COUNT_CYCLE = [4, 3, 2, 4]`.

## 3. 사전 세팅 (시연 직전)

```bash
# v1 §4-1~§4-4 그대로 — 박스 reset(qty=4) + 알림 close + redis flush + trigger-stock
# 자세한 명령: docs/demo/demo_scenario.md §4

# (mock 환경) cycle 정렬 — cycle index 2 = 2 매핑
bash exec/demo/v2-mock-warmup.sh
```

시연 시작 직전 상태: 타이레놀 4/4 normal, 알림 0건.

**별도 standard_qty 변경 없음** — default 4 그대로 사용해서 final 4/4 normal 도달 → stock close 자연스럽게 발생.

## 4. 시연 흐름 (3~5분, 행동 2번)

### Step 0. 대시보드 진입

URL: `#/dashboard`

- 알림 0건
- 타이레놀 4/4 (normal)

**시연자 멘트**: "평상시 정상 상태입니다."

---

### Action 1 — 라이브 박스 2개 꺼냄 (재고 감소)

물리 행동:
- 타이레놀 박스 **2개**를 section 1 카메라 ROI 안에서 꺼냄

시스템 흐름:
1. 고정 카메라 → `PLOTTER_ENTER` → `PLOTTER_EXIT` → DCA `/scan-queue`
2. DCA → mock SSS (`detected_item_count=2`, cycle index 2)
3. BE `process_scan_result` → reconcile → `batches.total_qty: 4 → 2`
4. BE 자동 `check_stock_alerts` (`_classify_stock(2,4) = 0.5 → warning`)
5. **알림 발생** — "재고 부족: 타이레놀 500mg (현재 2/4)"
6. Change Stream → socket.io → FE 종 배지 **+1**

**예상 화면**:
- 우측 상단 종 배지: `1`
- 알림 카드: `재고 부족 — 타이레놀 500mg (2/4)` severity warning

---

### Step UX — 알림 종 → 알림 카드 → SKU 상세 진입

UI 행동 (액션 카운트 안 함):
1. 우측 상단 알림 종 클릭 → 알림 페이지 (`#/alerts`)
2. `재고 부족 — 타이레놀` 카드 클릭 → 상세 view
3. 상세 view 안의 SKU 링크 클릭 → SKU 상세 페이지 (`#/inventory/sku-detail?sku_id=tmp-20763000001136`)

**시연자 멘트**: "알림에서 SKU 상세로 1-click 동선. 책임자가 바로 액션 화면으로 갑니다."

---

### Action 2 — 입고 modal: qty=2, expiry=*내일* (재고 회복 + expiry 실수)

UI 행동:
1. **입고 등록** 버튼 → New Inbound modal
2. 입력:
   - qty: `2`
   - expiry_date: **내일 날짜** (시연자가 *모르고* 잘못 입력했다는 narrative — "이 배치 2개가 사실 임박품")
3. **저장**

시스템 흐름 (한 액션이 두 효과):
1. BE `register_inbound` → batches[] push (qty=2, expiry=내일), total_qty `2 → 4`
2. BE 자동 `check_stock_alerts` (`_classify_stock(4,4) = normal`)
   - `_should_close_alert(warning, normal) = True` → **stock_warning 자동 close** ✓
3. BE 자동 `check_expiry_alerts` ([backend/app/api/v1/inventory.py:323](../../backend/app/api/v1/inventory.py#L323))
   - `days_remaining = 1` → `new_status = expiry_critical`
   - `_should_alert_expiry(None, expiry_critical) = True` → **expiry_critical 알림 신규 생성** ✓
4. Change Stream → socket.io → FE 종 변화:
   - 종 `−1` (stock_warning 사라짐) → `+1` (expiry_critical 발생) → 1초 안에 연속 표시
   - 결과: 종 `1` 유지, alert type 만 바뀜

**시연자 멘트**: "재고 보충했더니 stock 알림은 자동으로 사라졌습니다. 그런데 *방금 입고한 배치의 expiry 가 1일밖에 안 남았다는 것* 을 시스템이 즉시 잡았습니다. Excel 이었다면 다음 점검 때까지 모르고 지나갈 부분입니다."

**예상 화면**:
- 알림 카드 1건만 표시: `유통기한 임박 — 타이레놀 500mg (batch_xxx, 1일 남음)` severity critical
- stock_warning 카드는 *자동 사라짐*

---

### 종료 상태

- 타이레놀 total_qty `4` (normal — 4/4)
- 알림 1건: expiry_critical pending
- 후속 운영자 SOP (해당 batch 폐기 + 정상 batch 추가 보충) 로 자연 연결.
- 시연은 "*system 이 stock 회복 + expiry 실수 동시 처리*" 에서 종료.

## 5. mock cycle warm-up (SSS_DEMO_STUB=true 환경)

mock 시퀀스 `[4, 3, 2, 4]` 의 index 2 = 2 가 필요 (박스 2개 빠진 효과). `v2-mock-warmup.sh` 가 cycle reset → advance n=2 으로 정렬.

```bash
bash exec/demo/v2-mock-warmup.sh
```

수동 트러블슈팅:

```bash
curl -s http://localhost:8001/debug/sss-mock/state
curl -s -X POST http://localhost:8001/debug/sss-mock/reset
curl -s -X POST 'http://localhost:8001/debug/sss-mock/advance?n=2'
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
| Action 1 후 reconcile 가 4→3 (2 아님) | mock cycle warm-up 부족 | `bash exec/demo/v2-mock-warmup.sh` 또는 `ADVANCE=2` 수동 |
| Action 1 후 알림 안 뜸 | qty=4 reset 누락 (이전 시연 잔여) | v1 §4-1 mongo reset 재실행 |
| Action 2 후 expiry 알림 안 뜸 | BE `register_inbound` 가 `check_expiry_alerts` 미트리거 | [backend/app/api/v1/inventory.py:321-326](../../backend/app/api/v1/inventory.py#L321-L326) 확인 |
| FE 가 "내일 날짜" 입력 막음 | timezone 경계 | "모레" 시도. days_remaining 1~7 이면 expiry_critical |
| stock 알림이 close 안 됨 | final qty 가 4 미만 (예: 박스 3개 꺼냄 후 +2 = 3, 3/4=watch) | 박스 *2개만* 꺼내고 *qty=2* 입고로 정확히 4/4 normal 도달 필요 |
| expiry 알림 duplicate | Redis `expiry_status:*` 키 잔존 | `docker exec redis redis-cli --scan --pattern 'expiry_status:*' \| xargs -r docker exec redis redis-cli DEL` |

## 8. 관련 문서

- [`demo_scenario.md`](demo_scenario.md) — v1 walkthrough (4·3 무한반복)
- [`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) — mock 끄고 real SSS 시연
- [`exec/demo_scenario.md`](../../exec/demo_scenario.md) — 평가관용 단일 진입점
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS HTTP 컨트랙트
