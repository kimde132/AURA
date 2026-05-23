# AURA 시연 walkthrough — v2 (라이브 scan + 실수 입고 expiry safety net)

> v1(4·3 무한반복)을 행동 기반 narrative 로 확장 — 갱신일 2026-05-24.
> v1: [`demo_scenario.md`](demo_scenario.md) — 시연 mock 4·3 토글 단순 반복.
> v2(본 문서): **라이브 박스 꺼냄 + 실수 expiry 입고 → 시스템이 즉시 잡음** 2-액션 narrative.

## 1. 한 줄 요약

```
[Action 1] 라이브 박스 꺼냄 (vision DCA)   → 재고 부족 알림
[Action 2] 입고 modal: 오늘 expiry 입력     → 재고 회복 + expiry 실수 즉시 발견
```

**핵심 메시지**: AURA 는 운영자의 expiry 입력 실수를 *입고 즉시* 잡아서 알림. Excel·일반 ERP 가 못 하는 부분.

## 2. 동작 환경 분기

| 환경 | SSS 상태 | mock 설정 | 차이 |
|---|---|---|---|
| **현재 시연** | down | `SSS_DEMO_STUB=true`, `BE_DEMO_STUB=true` | Action 1 의 reconcile 이 mock cycle (`[4,3,2,4]`) 따라감 — 시연자가 cycle 시작점 의식해야. |
| **SSS 복구 후** | up | `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false` | mock 의존 없음. 실제 SSS 박스 감지로 자연스러운 4→3 reconcile. |

mock 시퀀스 코드: [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) `_DEMO_COUNT_CYCLE = [4, 3, 2, 4]`.

## 3. 사전 세팅 (시연 직전 1회)

기존 v1 사전 세팅 ([`demo_scenario.md` §4](demo_scenario.md)) 그대로 — **mongo seed 추가 없음**.

- §4-1 박스 4개 `qty=4` reset
- §4-2 pending stock 알림 close
- §4-3 Redis stock-status 캐시 flush
- §4-4 admin `trigger-stock` 으로 baseline 동기화

시작 상태: 타이레놀 qty=4 normal, 알림 0건.

## 4. 시연 흐름 (3~5분, 행동 2번)

### Step 0. 대시보드 진입

URL: `#/dashboard`

- 알림 0건
- 타이레놀 4/4 (normal)

**시연자 멘트**: "평상시 정상 상태입니다. 알림 없음."

---

### Action 1 — 라이브 박스 꺼냄 (재고 감소)

물리 행동:
- 타이레놀 박스 1개를 section 1 카메라 ROI 안에서 **물리적으로 꺼냄**

시스템 흐름:
1. 고정 카메라 → `PLOTTER_ENTER` → `PLOTTER_EXIT` → DCA `/scan-queue`
2. DCA → mock SSS (`detected_item_count=3`)
3. BE `process_scan_result` → reconcile → `batches.total_qty: 4 → 3`
4. BE 자동 `check_stock_alerts` (`_classify_stock(3,4) = watch`)
5. **알림 발생** — "재고 부족: 타이레놀 500mg (현재 3/4)"
6. Change Stream → socket.io → FE 알림 종 **+1** (F5 없음)

**시연자 멘트**: "박스를 꺼냈더니 카메라가 즉시 인식하고 재고 부족 알림이 떴습니다."

**예상 화면**:
- 우측 상단 종 배지: `1`
- 알림 카드: `재고 부족 — 타이레놀 500mg (현재 3/4)` severity warning

---

### Action 2 — 입고 modal: 오늘 expiry 입력 (재고 회복 + expiry 실수)

UI 행동:
1. 사이드바 → 재고 관리 → 타이레놀 클릭 → SKU 상세 페이지
2. **입고 등록** 버튼 → New Inbound modal
3. 입력:
   - qty: `1`
   - expiry_date: **오늘 날짜** (시연자가 *모르고* 잘못 입력했다는 narrative)
4. **저장**

시스템 흐름 (한 액션이 두 효과):
1. BE `register_inbound` → batches[] push (qty=1, expiry=오늘), total_qty `3 → 4`
2. BE 자동 `check_stock_alerts` (`_classify_stock(4,4) = normal`)
   - `_should_close_alert(watch, normal) = True` → **stock low 알림 auto-close** ✓
3. BE 자동 `check_expiry_alerts` (NEW — [backend/app/api/v1/inventory.py:323](../../backend/app/api/v1/inventory.py#L323))
   - `days_remaining = 0` → `new_status = expired`
   - `_should_alert_expiry(None, expired) = True` → **expired 알림 신규 생성** ✓
4. Change Stream → socket.io → FE 종 변화:
   - 1초 내: 종 `−1` (stock 사라짐) → `+1` (expired 새로) 연속 표시
   - 결과: 종 `1`, alert type 만 바뀜

**시연자 멘트**: "재고 보충하려고 입고를 등록했는데, 시스템이 expiry 날짜 입력 실수를 *즉시* 잡았습니다. Excel 이라면 다음 점검 때까지 모르고 지나갈 부분입니다."

**예상 화면**:
- 알림 카드: `유통기한 만료 — 타이레놀 500mg (batch_xxx, 오늘 만료)` severity critical
- SKU 상세 Validity Summary 탭: 새 batch row 가 빨갛게 (expired) 표시

---

### 종료 상태

- 타이레놀 total_qty `4` (normal)
- 알림 1건 (expired) — 운영자 후속 SOP (Validity 페이지에서 폐기) 로 자연스럽게 연결됨.
- *데모는 "시스템이 잡았다" 메시지에서 종료* — 폐기 처리는 별도 시나리오 또는 멘트로 마무리.

## 5. mock cycle warm-up (SSS_DEMO_STUB=true 환경)

mock 시퀀스 `[4, 3, 2, 4]` 은 매 SSS 호출마다 한 칸씩 진행. cycle index 0 (첫 호출) 은 `4` 반환이라 Action 1 이 그대로 호출되면 `4→4` reconcile (변화 없음 ✗). cycle 을 index 1 (`3` 반환) 로 정렬해두어야 함.

**권장 — wrapper 스크립트 한 줄**:

```bash
bash exec/demo/v2-mock-warmup.sh
```

내부 동작:
1. DCA `/debug/sss-mock/state` 로 stub 활성 확인 (false 면 no-op exit)
2. DCA `/debug/sss-mock/reset` → call_count 0
3. DCA `/debug/sss-mock/advance?n=1` → call_count 1 (cycle index 1 = `3` 반환)

이후 Action 1 의 라이브 scan 이 `detected=3` 으로 반환 → reconcile `4→3`.

**수동 트러블슈팅** (스크립트 안 통할 때):

```bash
curl -s http://localhost:8001/debug/sss-mock/state
curl -s -X POST http://localhost:8001/debug/sss-mock/reset
curl -s -X POST 'http://localhost:8001/debug/sss-mock/advance?n=1'
```

SSS 복구 후 (`SSS_DEMO_STUB=false`) 에는 이 warm-up 불필요 — 실제 SSS 가 박스 수를 정확히 셈.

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
| Action 1 후 재고 부족 알림 안 뜸 | mock cycle warm-up 누락 | §5 권장 hack 수행 후 재시도 |
| Action 2 후 expired 알림 안 뜸 | BE `register_inbound` 가 `check_expiry_alerts` 트리거 안 함 | [backend/app/api/v1/inventory.py:323](../../backend/app/api/v1/inventory.py#L323) 확인 — 두 줄 `asyncio.create_task` 있어야 함 |
| FE 가 "오늘 날짜" 입력을 막음 | `NewInboundModal` 의 `d < today` 검증 (line 182). 같은 날은 통과 — 막힌다면 timezone 문제 | 한 칸 뒤 날짜 (내일) 로 시도, BE 는 `days_remaining=0` 이상이면 알림 생성 안 함 — 따라서 *오늘* 이 정답 |
| 알림이 사라졌다가 다시 나타남 | socket.io 가 stock close 이벤트와 expiry 발생 이벤트를 따로 전송 | 정상 동작. 1초 안에 종 배지 `1 → 0 → 1` 깜빡임 — narrative 강조 포인트 |
| Action 2 후 expired alert duplicate | Redis `expiry_status:*` 키 중복 | `docker exec redis redis-cli --scan --pattern 'expiry_status:*' \| xargs -r docker exec redis redis-cli DEL` 후 재시도 |

## 8. 관련 문서

- [`demo_scenario.md`](demo_scenario.md) — v1 walkthrough (4·3 무한반복)
- [`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) — mock 끄고 real SSS 시연
- [`exec/demo_scenario.md`](../../exec/demo_scenario.md) — 평가관용 단일 진입점
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS HTTP 컨트랙트
