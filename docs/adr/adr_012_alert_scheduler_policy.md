# ADR-012: 알림 스케줄러 정책

- **상태**: 확정 (2026-05-24 노트 추가 — reconcile-time fanout 도입)
- **날짜**: 2026-05-07

> **2026-05-24 갱신 노트** — 본 ADR이 정의한 cron 기반 스케줄러는 그대로 유효한 fallback. 그 위에 **reconcile-time fanout**이 추가됨:
> - `POST /internal/scan/result` 처리 후 `check_stock_alerts` + `check_expiry_alerts` 둘 다 fire-and-forget ([backend/app/api/v1/internal.py:85-87](../../backend/app/api/v1/internal.py#L85-L87))
> - `POST /inventory/inbound` 처리 후 동일 두 fanout ([backend/app/api/v1/inventory.py:324-326](../../backend/app/api/v1/inventory.py#L324-L326))
> - `POST /inventory/manual` 처리 후 stock만 fanout (qty만 바뀜)
>
> Daily cron은 누락 보정용 fallback으로 유지. 즉시 알림이 필요한 시연/실시간 흐름은 reconcile fanout이 담당.
> Background: SSS scan으로 새 batch가 critical expiry로 들어와도 cron 돌기 전까지 알림 안 뜨는 버그가 있었음 → fanout 도입으로 즉시성 보장.

## 배경

유통기한 임박/만료, 재고 부족/소진 알림을 자동으로 감지하고
alerts 컬렉션에 insert → Socket.io emit 하는 스케줄러 구현 필요.

---

## 결정 1. 유통기한 알림 기준 — SKU별 설정 + 기본값 fallback

### 배경

날짜 고정 방식(D-30, D-7)과 SKU별 설정 방식 중 선택 필요.

### 결정

**SKU별 설정 방식 채택 + NULL이면 alert_settings 기본값 사용**

### 이유

```
의약품 도메인 특성
  → 백신, 항생제, 일반 소화제가 같은 기준이면 안 됨
  → 제품마다 유효기간 관리 기준이 다름
    예: 백신 → D-90도 위험
        일반 소독약 → D-7이면 충분

점진적 도입 가능
  → 처음엔 전체 기본값으로 동작
  → 필요한 SKU만 개별 설정
  → alert_settings가 전체 기본값 SSOT 역할 유지

DHL 기업 인계 시 완성도
  → SKU별 유통기한 관리 불가는 WMS로서 치명적
```

### 구현

```sql
-- skus 테이블 컬럼 추가
ALTER TABLE skus
  ADD COLUMN warning_days  INT NULL DEFAULT NULL,  -- NULL이면 alert_settings 사용
  ADD COLUMN critical_days INT NULL DEFAULT NULL;  -- NULL이면 alert_settings 사용
```

```python
# 스케줄러 로직
warning_days = sku.get("warning_days") or alert_settings["expiry_warning"]
critical_days = sku.get("critical_days") or alert_settings["expiry_critical"]

if days_remaining <= 0:
    new_status = "expired"
elif days_remaining <= critical_days:
    new_status = "expiry_critical"
elif days_remaining <= warning_days:
    new_status = "expiry_warning"
else:
    new_status = "normal"
```

---

## 결정 2. 재고 알림 기준 — capacityRate 6단계

### 결정

**capacityRate 기반 6단계 유지**

```
out_of_stock:  qty == 0
critical:      0 < capacity_rate < 0.20
warning:       0.20 <= capacity_rate < 0.70
watch:         0.70 <= capacity_rate < 0.95
normal:        0.95 <= capacity_rate <= 1.05  (알림 없음)
overstock:     capacity_rate > 1.05
```

### 엣지케이스 처리

```python
# standard_qty 0 또는 미설정 시
if not standard_qty or standard_qty == 0:
    # 절대 수량으로만 판단
    stock_status = "out_of_stock" if qty == 0 else "normal"
else:
    capacity_rate = qty / standard_qty
    # 6단계 분류
```

### 미확정 사항 (HW팀 의존)

```
스캔 딜레이 정책
  → 피킹 후 이탈 감지 → 재진입 시 스캔 취소
  → 딜레이 몇 초 후 확정 처리
  → HW팀 정책 확정 후 추가 구현
```

---

## 결정 3. 스케줄러 실행 시각 — site별 timezone 기준 자정

### 배경

KST 고정이면 다국가 확장 시 문제 발생.
sites 테이블에 이미 timezone 컬럼 존재.

### 결정

**site별 timezone 기준 자정(00:00) 실행**

### 이유

```
sites.timezone VARCHAR(50) DEFAULT 'Asia/Seoul' 이미 설계됨
나중에 다른 나라 site 추가 시 해당 timezone으로 자동 적용
하드코딩 없이 확장 가능
```

### 구현

```python
import pytz
from datetime import datetime

async def run_scheduler():
    sites = await get_all_sites()
    for site in sites:
        tz = pytz.timezone(site["timezone"])
        now = datetime.now(tz)
        if now.hour == 0 and now.minute < 5:  # 자정 5분 이내
            await run_expiry_check(site["site_id"])
            await run_stock_check(site["site_id"])
```

---

## 결정 4. Redis 상태 변화 감지

### 결정

**Redis에 이전 상태 저장 → 변화 시에만 알림 발송**

```python
# Redis key 구조
expiry_status:{site_id}:{sku_id}:{batch_id}
  value: "normal" | "expiry_warning" | "expiry_critical" | "expired"
  TTL: 없음 (매일 스케줄러가 갱신)

stock_status:{site_id}:{sku_id}:{slot_id}
  value: "normal" | "watch" | "warning" | "critical" | "out_of_stock" | "overstock"
  TTL: 없음 (스캔 완료 시 갱신)
```

```python
# 중복 알림 방지 로직
prev_status = await redis.get(f"expiry_status:{site_id}:{sku_id}:{batch_id}")
if prev_status != new_status and new_status != "normal":
    # alerts 컬렉션 insert
    # Socket.io emit
await redis.set(f"expiry_status:{site_id}:{sku_id}:{batch_id}", new_status)
```

---

## 알림 발송 조건 정리

**유통기한**
```
normal → expiry_warning  : 알림 발송
normal → expiry_critical : 알림 발송
expiry_warning → expiry_critical : 알림 발송
any → expired            : 알림 발송
회복 (expired → normal)  : 알림 없음
```

**재고**
```
normal → watch           : 알림 없음 (관찰만)
watch → warning          : 알림 발송
warning → critical       : 알림 발송
critical → out_of_stock  : 알림 발송
any → overstock          : 알림 발송
회복 (critical → normal) : 알림 없음
```

---

## 미결 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| 스캔 딜레이 | 피킹 후 이탈 → 재진입 시 취소 정책 | HW팀 확정 후 BE 구현 |
| 회복 알림 | 재고 회복 시 알림 여부 | 운영 정책 확정 필요 |