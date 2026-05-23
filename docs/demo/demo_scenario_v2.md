# AURA 시연 walkthrough — v2 (expired + replenish 다단 스토리)

> v1(4·3 무한반복)을 다단 스토리로 확장 — 작성일 2026-05-22.
> v1: [`demo_scenario.md`](demo_scenario.md) — 시연 mock 4·3 토글 단순 반복.
> v2(본 문서): 박스 꺼냄 → expired 발견 → 폐기 → replenish → 회복 의 4-step 스토리.

## 1. 시나리오 한 줄 요약

```
시작: 4개 (그 중 1개 expired)
  ↓ 박스 1개 꺼냄
중간: 3개 (expired 1개 잔존) → 알림 2건 (stock low + expired)
  ↓ 운영자: expired 폐기
중간: 2개 → expired 알림 close
  ↓ 운영자: replenish 2개 입고
끝: 4개 → stock low 알림 close → 평상시 복귀
```

## 2. 동작 환경 분기

| 환경 | SSS 상태 | mock 설정 | v2 동작 방식 |
|---|---|---|---|
| **현재 시연** | down | `SSS_DEMO_STUB=true`, `BE_DEMO_STUB=true` | mock 시퀀스 [4,3,2,4] 매 스캔마다 한 칸씩 진행 |
| **SSS 복구 후** | up | `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false` | 실제 SSS 감지 + 실제 batches reconcile |

mock 시퀀스 코드: [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) `_DEMO_COUNT_CYCLE = [4, 3, 2, 4]`.

## 3. 사전 세팅 (시연 직전 1회)

기존 v1 사전 세팅 ([`demo_scenario.md` §4](demo_scenario.md)) 그대로 + **expired batch 1개 추가**.

### 3-1. 시연 SKU 4개 normal 상태로 복귀

[`demo_scenario.md` §4-1](demo_scenario.md) 명령 그대로.

### 3-2. v2 신규 — 타이레놀(section 1)에 expired batch 1개 추가

```bash
MPASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)

sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MPASS" --authenticationDatabase admin --eval '
const skuId = "tmp-20763000001136";  // 타이레놀
const today = new Date();
const expiredAt = new Date(today.getTime() - 3 * 24 * 60 * 60 * 1000);  // 3일 전
const expiredStr = expiredAt.toISOString().slice(0, 10);

db.batches.updateOne(
  { site_id: 1, sku_id: skuId },
  {
    $push: {
      batches: {
        batch_id: "batch-demo-expired-001",
        expiry_date: expiredStr,
        qty: 1,
        registered_at: today,
        source: "demo-v2-seed",
      }
    },
    $inc: { total_qty: 1 },
    $set: { fefo_status: "expired", last_updated_at: today },
  }
);

const after = db.batches.findOne({ sku_id: skuId }, { sku_id: 1, total_qty: 1, batches: 1 });
print(JSON.stringify(after, null, 2));
'
```

기대 결과: 타이레놀 `total_qty=5` (기존 4 + expired 1), `batches[]`에 `batch-demo-expired-001` 추가, `fefo_status=expired`.

> **시연 시작 시점에 expired 1개가 보이는 상태**. v2 시연자는 마치 진열대에 있는 것처럼 처리한다 (실제 박스는 4개만 있어도 됨 — UI상으로 expired 표시되면 충분).

### 3-3. 알림 큐 비우기

```bash
TOKEN=$(curl -s -X POST https://k14s302.p.ssafy.io/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' | jq -r '.data.access_token')

curl -X POST https://k14s302.p.ssafy.io/api/v1/admin/alerts/trigger-stock \
  -H "Authorization: Bearer $TOKEN"
```

## 4. 시연 흐름 (5~7분)

### Step 0. 대시보드 진입 — 알림 1건 자동 발생 (expired)

URL: `#/dashboard`

위 §3-2 expired batch 추가 후 대시보드 진입하면 운영 BE의 알림 잡이 **expired 알림**을 자동 생성.
- 우측 상단 알림 종 배지 +1
- 알림 카드: "유통기한 만료 — 타이레놀 500mg (1개 expired, 3일 전 만료)"

**시연자 멘트**: "현재 타이레놀이 5개인데, 그 중 1개가 만료됐습니다. 시스템이 자동으로 감지해서 알림을 띄웠습니다."

### Step 1. 박스 1개 꺼냄 → stock low 알림 추가 발생

물리 액션:
- 카메라 ROI 안에서 타이레놀 박스 1개 꺼내기

시스템 흐름:
1. 고정 카메라(vision) → `PLOTTER_EXIT` → DCA `/scan-queue`
2. DCA → mock SSS (`detected_item_count=3`, cycle index 1)
3. BE `process_scan_result` → reconcile: total `5 → 4` (꺼낸 1개 + expired 1개는 그대로 남아있는 상태로 표시)

> ⚠️ **mock-on의 한계**: mock의 detected_count=3이라 BE는 total=3으로 reconcile.
> 실제 잔여 4(정상 3 + expired 1)와 mismatch 가능. 시연 시 멘트로 "expired 1개는 카메라로 셀 수 없어 운영자가 수동 확인" 로 풀어준다.
> mock-off / SSS 복구 후에는 SSS가 expired 박스도 감지하므로 자연스럽게 4 잔여 반환.

4. BE 알림 잡 → 신규 **stock low 알림** 생성 (현재 total < standard_qty=4)
5. 알림 카드 2건 (expired + stock low) 동시 표시

**시연자 멘트**: "박스 1개를 꺼냈더니 재고가 부족해졌고, 만료된 박스도 그대로 남아있어 알림이 2건입니다."

### Step 2. 알림 페이지 확인 (30초)

URL: `#/alerts`

- **알림 1** (severity warning, status pending): `재고 부족 — 타이레놀 500mg (현재 3/4)`
- **알림 2** (severity critical, status pending): `유통기한 만료 — 타이레놀 500mg (batch-demo-expired-001, 3일 전)`

각 카드 클릭 → 상세 view → target section 정보 + 책임자(운영자) 표시.

### Step 3. expired batch 폐기 → expired 알림 close

URL: `#/inventory/sku-detail?sku_id=tmp-20763000001136`

1. SKU 상세 → "Validity Summary" 탭
2. `batch-demo-expired-001` 행의 **폐기** 버튼 클릭 → 확인 modal
3. 사유: `expired 자동 폐기 — 시연` 입력 → 저장
4. BE: `batches[batch-demo-expired-001].qty: 1 → 0` (또는 batches[] 배열에서 제거)
5. BE: total_qty 4 → 3 (이미 mock의 reconcile로 3이었던 경우는 3 그대로 — mock-off일 때는 4 → 3)
6. BE 알림 잡: expired 알림 → `close` (no more expired batch in this sku)

**확인 포인트**:
- 알림 카드 2건 중 expired 카드 **자동 사라짐**
- 남은 stock low 알림은 계속 표시 (total 여전히 < 4)

### Step 4. replenishment 2개 입고 → stock low 알림 close

URL: `#/inventory/sku-detail?sku_id=tmp-20763000001136`

1. **입고 등록** 버튼 → New Inbound modal
2. 입력:
   - qty: `2`
   - expiry_date: `2026-12-31` (미래, 약 7개월 후)
   - source: `replenishment`
3. 저장
4. BE: 새 batch 추가 `batch-demo-replenish-XXX`, total_qty `3 → 5` (mock-off 환경) 또는 mock cycle 다음 값 `4` (mock-on, cycle index 3 = 4)
5. BE 알림 잡: stock low 알림 → `close` (total ≥ standard_qty)

**확인 포인트**:
- 두 알림 모두 **자동 사라짐** ✅
- 대시보드 SKU 카드: 타이레놀 normal 상태 복귀

### Step 5. 라이브 스캔 1회 더 — cycle 안정 확인

물리 액션: 박스 꺼냈다 다시 진열

mock 흐름:
- 스캔 → mock cycle index 다음 → count 4 (cycle index 3 = 4)
- BE reconcile: 4 → 4 (변화 없음)
- 알림 없음

**시연자 멘트**: "한 사이클 완료 — 시스템이 평상시로 복귀했습니다."

## 5. mock cycle 동작 메커니즘

```python
_DEMO_COUNT_CYCLE = [4, 3, 2, 4]
# call 1 (initial scan)      → 4
# call 2 (Step 1, 꺼냄)       → 3
# call 3 (Step 3 후 재스캔?)  → 2  (또는 step 3은 수동 BE 액션이라 scan 없음)
# call 4 (Step 4 후 재스캔)   → 4
# call 5 (다음 사이클 시작)    → 4
# call 6                      → 3
# ...
```

**주의**: mock cycle은 매 SSS 호출(`analyze_overview` / `analyze_retry`) 시 1회씩 진행.
운영자 UI 액션(폐기, 입고)은 SSS 호출 트리거 안 함. mock이 정확히 cycle index를 맞추려면 시연자가 **각 step 사이에 박스 꺼냈다 다시 진열**해서 스캔을 한 번씩 발생시켜야 함.

또는 시연자가 admin `trigger-scan` API로 수동 트리거:

```bash
curl -X POST https://k14s302.p.ssafy.io/api/v1/admin/scan/trigger \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"section_id": 1}'
```

(실제 endpoint 존재 여부는 `backend/app/api/v1/admin/` 확인 — 없으면 박스 물리 액션으로만 진행)

## 6. SSS 복구 후 v2 (mock-off)

- env: `SSS_DEMO_STUB=false`, `BE_DEMO_STUB=false`
- 시나리오는 위 §4 그대로
- 차이점:
  - mock cycle 의존 없음
  - SSS가 실제로 박스 감지·바코드 OCR
  - expired batch 표시는 실제 batches.expiry_date 기준 (mock 별도 필요 없음)
  - reconcile 정확도 ↑ (실제 잔여 박스 카운트)

[`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) §4 참고.

## 7. 트러블슈팅

| 증상 | 원인 | 대응 |
|---|---|---|
| Step 0에서 expired 알림 안 뜸 | §3-2 사전 세팅 누락 | mongo 명령 다시 실행 + admin/alerts/trigger-stock |
| Step 1 박스 꺼냄 후 알림 1건만 표시 | expired batch이 cleanup된 상태 (qty=0) | §3-2 expired batch qty=1로 다시 set |
| mock cycle이 안 맞아 보임 (count가 예상과 다름) | `_DEMO_CALL_COUNT`가 시연 사이클 중간에서 시작 | BE/DCA 재시작 (call_count = 0 초기화) |
| Step 3 폐기 버튼이 안 보임 | FE의 SKU 상세 페이지 Validity Summary 탭 미구현 | mongo 직접 명령으로 batch qty=0 set + alerts/trigger-stock |
| Step 4 입고 후에도 stock low 알림 잔존 | 알림 잡 polling 주기 차이 (~10s) | 잠시 기다리거나 alerts/trigger-stock 재호출 |

## 8. 관련 문서

- [`demo_scenario.md`](demo_scenario.md) — v1 walkthrough (4·3 무한반복)
- [`vision/docs/10_real_sss_walkthrough.md`](../../vision/docs/10_real_sss_walkthrough.md) — mock 끄고 real SSS 시연
- [`exec/demo_scenario.md`](../../exec/demo_scenario.md) — 평가관용 단일 진입점
- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS HTTP 컨트랙트
