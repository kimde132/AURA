# 알림 스케줄러 구현 작업 지시서

> 대상: Claude Code
> 작업 디렉토리: backend/
> 작성 기준: 2026-05-07
> 참조: docs/adr/adr_013_alert_scheduler_policy.md

---

## 컨텍스트

유통기한 임박/만료, 재고 부족/소진 알림을 자동 감지하는 스케줄러 구현.
감지된 알림은 MongoDB alerts 컬렉션에 insert → Socket.io emit.
Redis로 이전 상태를 저장해 상태 변화 시에만 알림 발송.

**기술 스택**
- APScheduler (비동기 스케줄러)
- Redis (상태 저장)
- MongoDB alerts 컬렉션 (알림 저장)
- Socket.io (실시간 Push)

---

## Step 1. requirements.txt 패키지 추가

```
APScheduler==3.10.4
pytz>=2024.1
```

---

## Step 2. DB 스키마 변경

**infra/mysql/init/01_ddl.sql — skus 테이블 수정**

```sql
-- warning_days, critical_days 컬럼 추가 (safety_stock 아래)
warning_days  INT NULL DEFAULT NULL,  -- NULL이면 alert_settings 기본값 사용
critical_days INT NULL DEFAULT NULL,  -- NULL이면 alert_settings 기본값 사용
```

**EC2 직접 반영 명령어**
```bash
docker exec -it mysql mysql -u root -p aura -e "
ALTER TABLE skus
  ADD COLUMN warning_days  INT NULL DEFAULT NULL AFTER safety_stock,
  ADD COLUMN critical_days INT NULL DEFAULT NULL AFTER warning_days;
"
```

**infra/mysql/init/02_data.sql — skus INSERT에 NULL 컬럼 추가**
```sql
-- warning_days, critical_days는 NULL로 유지 (alert_settings 기본값 사용)
```

---

## Step 3. core/scheduler.py 신규 생성

APScheduler 인스턴스 및 스케줄러 설정.

```python
"""알림 스케줄러.

APScheduler AsyncIOScheduler 기반.
site별 timezone 기준 매일 자정 실행.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler()
```

---

## Step 4. core/alert_jobs.py 신규 생성

스케줄러 실제 실행 로직.

### 4-1. 유틸 함수

```python
# alert_settings에서 threshold_value 가져오기
async def get_alert_threshold(redis, site_id: str, alert_type: str, default: int) -> int:
    """
    Redis 캐시 → 없으면 MySQL alert_settings 조회.
    key: alert_threshold:{site_id}:{alert_type}
    TTL: 1시간
    """
    ...

# Redis 이전 상태 조회/저장
async def get_prev_status(redis, key: str) -> str | None:
    ...

async def set_status(redis, key: str, value: str) -> None:
    ...

# alerts 컬렉션 insert + Socket.io emit
async def insert_alert_and_emit(db, sio, site_id: str, alert_doc: dict) -> None:
    await db.alerts.insert_one(alert_doc)
    await sio.emit(
        "alert",
        {"type": "alert", "data": _serialize(alert_doc)},
        room=f"site_{site_id}",
    )
```

### 4-2. 유통기한 알림 체크

```python
async def check_expiry_alerts(app) -> None:
    """
    매일 자정 실행.
    전체 batches 컬렉션 순회 → 각 batch의 유통기한 체크.

    알림 조건:
      normal → expiry_warning  : 발송
      normal → expiry_critical : 발송
      expiry_warning → expiry_critical : 발송
      any → expired            : 발송
      회복                     : 발송 없음 (상태만 갱신)

    Redis key: expiry_status:{site_id}:{sku_id}:{batch_id}
    """
    db = app.state.mongo_client[settings.MONGODB_DATABASE]
    redis = app.state.redis
    session_factory = app.state.mysql_session_factory

    # 1. 전체 sites 조회
    # 2. site별 alert_settings 조회 (expiry_warning, expiry_critical)
    # 3. batches 컬렉션 전체 순회
    # 4. 각 batch의 expiry_date → days_remaining 계산
    # 5. SKU별 warning_days/critical_days 조회 (NULL이면 alert_settings 기본값)
    # 6. 상태 분류
    #    expired:         days_remaining <= 0
    #    expiry_critical: 0 < days_remaining <= critical_days
    #    expiry_warning:  critical_days < days_remaining <= warning_days
    #    normal:          days_remaining > warning_days
    # 7. Redis 이전 상태와 비교
    # 8. 변화 시 alerts insert + Socket.io emit
    ...
```

### 4-3. 재고 알림 체크

```python
async def check_stock_alerts(app) -> None:
    """
    스캔 완료 후 또는 매일 자정 실행.
    batches 컬렉션 순회 → capacityRate 기준 6단계 분류.

    알림 조건:
      watch → warning          : 발송
      warning → critical       : 발송
      critical → out_of_stock  : 발송
      any → overstock          : 발송
      normal, watch            : 발송 없음
      회복                     : 발송 없음 (상태만 갱신)

    Redis key: stock_status:{site_id}:{sku_id}:{slot_id}

    stock_status 6단계:
      out_of_stock:  qty == 0
      critical:      0 < capacity_rate < 0.20
      warning:       0.20 <= capacity_rate < 0.70
      watch:         0.70 <= capacity_rate < 0.95
      normal:        0.95 <= capacity_rate <= 1.05
      overstock:     capacity_rate > 1.05

    엣지케이스:
      standard_qty == 0 또는 None → out_of_stock (qty==0) / normal 으로만 판단
    """
    ...
```

### 4-4. alerts 도큐먼트 구조

```python
# 유통기한 알림
{
    "alert_id": f"alert_{uuid.uuid4().hex[:12]}",
    "site_id": site_id,
    "alert_type": "expiry_warning" | "expiry_critical" | "expired",
    "status": "unread",
    "target": {
        "sku_id": sku_id,
        "slot_id": slot_id,
        "batch_id": batch_id,
        "expiry_date": expiry_date,
        "days_remaining": days_remaining,
    },
    "message": f"유통기한 {days_remaining}일 남음",
    "created_at": datetime.now(timezone.utc),
}

# 재고 알림
{
    "alert_id": f"alert_{uuid.uuid4().hex[:12]}",
    "site_id": site_id,
    "alert_type": "stock_warning" | "stock_critical" | "out_of_stock" | "stock_overstock",
    "status": "unread",
    "target": {
        "sku_id": sku_id,
        "slot_id": slot_id,
        "current_qty": current_qty,
        "standard_qty": standard_qty,
        "capacity_rate": capacity_rate,
    },
    "message": f"재고 부족 (현재 {current_qty}/{standard_qty})",
    "created_at": datetime.now(timezone.utc),
}
```

---

## Step 5. main.py 수정

lifespan에 스케줄러 시작/종료 추가.

```python
from app.core.scheduler import scheduler
from app.core.alert_jobs import check_expiry_alerts, check_stock_alerts
import pytz
from datetime import datetime

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 기존 DB 연결 코드 유지
    ...

    # Change Stream 시작
    ...

    # 스케줄러 설정 및 시작
    # site별 timezone 기준 자정 실행
    # 단순화: 일단 UTC 00:00 실행 후 내부에서 timezone 체크
    scheduler.add_job(
        check_expiry_alerts,
        CronTrigger(hour=0, minute=0, timezone="UTC"),
        args=[app],
        id="expiry_alerts",
        replace_existing=True,
    )
    scheduler.add_job(
        check_stock_alerts,
        CronTrigger(hour=0, minute=5, timezone="UTC"),
        args=[app],
        id="stock_alerts",
        replace_existing=True,
    )
    scheduler.start()

    yield

    # 스케줄러 종료
    scheduler.shutdown(wait=False)

    # 기존 DB 연결 해제 코드 유지
    ...
```

---

## Step 6. repositories/ 변경

### inventory_repo.py 메서드 추가

```python
async def find_all_batch_documents(self, site_id: str) -> list[dict]:
    """스케줄러용 전체 batches 조회."""
    cursor = self.db.batches.find({"site_id": site_id})
    return await cursor.to_list(length=None)

async def find_skus_with_expiry_settings(
    self, site_id: str, sku_ids: list[str]
) -> list[dict]:
    """warning_days, critical_days 포함 SKU 조회."""
    stmt = text("""
        SELECT sku_id, sku_name, warning_days, critical_days
        FROM skus
        WHERE site_id = :site_id AND sku_id IN :sku_ids
    """).bindparams(bindparam("sku_ids", expanding=True))
    result = await self.session.execute(stmt, {"site_id": site_id, "sku_ids": sku_ids})
    return [dict(r) for r in result.mappings().all()]

async def find_all_sites(self) -> list[dict]:
    """전체 sites 조회 (timezone 포함)."""
    result = await self.session.execute(
        text("SELECT site_id, timezone FROM sites WHERE is_active = TRUE")
    )
    return [dict(r) for r in result.mappings().all()]

async def find_alert_settings(self, site_id: str) -> list[dict]:
    """site의 alert_settings 조회."""
    result = await self.session.execute(
        text("""
            SELECT alert_type, threshold_value
            FROM alert_settings
            WHERE site_id = :site_id AND is_active = TRUE
        """),
        {"site_id": site_id},
    )
    return [dict(r) for r in result.mappings().all()]
```

---

## Step 7. 검증

```
1. AST 파싱 확인
2. uvicorn 기동 확인 (스케줄러 시작 로그)
3. 수동 테스트
   → check_expiry_alerts, check_stock_alerts 직접 호출
   → MongoDB batches에 유통기한 임박 데이터 있으면 alerts 생성 확인
   → Socket.io 테스트 페이지에서 alert 이벤트 수신 확인

4. Redis 상태 확인
   docker exec -it redis redis-cli
   KEYS expiry_status:*
   KEYS stock_status:*
```

---

## 수동 테스트용 엔드포인트 (개발용, 배포 전 제거)

```python
# api/v1/internal.py에 임시 추가
@router.post("/trigger/expiry-check")
async def trigger_expiry_check(request: Request):
    """개발용 수동 트리거. 배포 전 제거."""
    from app.core.alert_jobs import check_expiry_alerts
    await check_expiry_alerts(request.app)
    return {"status": "ok"}

@router.post("/trigger/stock-check")
async def trigger_stock_check(request: Request):
    """개발용 수동 트리거. 배포 전 제거."""
    from app.core.alert_jobs import check_stock_alerts
    await check_stock_alerts(request.app)
    return {"status": "ok"}
```

---

## 결과 기록

> 작업일: 2026-05-07
> 작업자: Claude Code

### 완료된 작업
- [x] Step 1. requirements.txt 패키지 추가 — `APScheduler==3.10.4`, `pytz>=2024.1` (`# Scheduler` 섹션)
- [x] Step 2. DDL 변경 — `skus.warning_days`, `skus.critical_days` 추가 (둘 다 `INT NULL DEFAULT NULL`). EC2 ALTER 명령은 사용자에게 인계
- [x] Step 3. core/scheduler.py 신규 — `AsyncIOScheduler()` 인스턴스 노출
- [x] Step 4. core/alert_jobs.py 신규 — Redis 헬퍼 + 분류기 + 발송조건 + `check_expiry_alerts`/`check_stock_alerts`
- [x] Step 5. main.py 수정 — lifespan에 스케줄러 시작/종료 + 잡 2개 등록
- [x] Step 6. repositories/ 메서드 추가 — `inventory_repo` + 인터페이스에 4개 메서드
- [x] Step 7. 검증 — AST 파싱 + 인터페이스↔구현 매칭 + 수동 트리거 엔드포인트 2개

### 변경된 파일 목록

**신규**
```
backend/app/core/scheduler.py            # AsyncIOScheduler 인스턴스
backend/app/core/alert_jobs.py           # 알림 잡 본체 (insert만, emit은 Change Stream에 위임)
```

**수정**
```
backend/requirements.txt                                          # APScheduler, pytz 추가
infra/mysql/init/01_ddl.sql                                       # skus.warning_days/critical_days 컬럼
backend/app/main.py                                               # CronTrigger import + lifespan 스케줄러 등록/종료
backend/app/api/v1/internal.py                                    # /trigger/expiry-check, /trigger/stock-check (배포 전 제거 대상)
backend/app/repositories/interfaces/inventory_repo_interface.py   # 4 추상 메서드 추가
backend/app/repositories/inventory_repo.py                        # 4 구현 메서드 추가
```

### 이슈 및 결정사항

**Socket.io emit 중복 방지 — Change Stream 단일 경로 채택**
- 기존 `app/core/changestream.py::watch_alerts`가 `alerts` 컬렉션 insert를 이미 Socket.io `alert` 이벤트로 emit.
- 작업지시서 4-1의 `insert_alert_and_emit`을 그대로 구현하면 클라이언트가 동일 알림을 2회 수신.
- → `alert_jobs`는 `alerts.insert_one`만 수행하고 emit은 생략. emit 단일 진실 공급원은 Change Stream.

**타임존 처리 — UTC 단일 트리거 + 잡 본문 site별 timezone 계산**
- `CronTrigger(hour=0, minute=0, timezone="UTC")`로 1일 1회 트리거.
- 잡 본문은 `pytz.timezone(site["timezone"])`로 site별 `today_local`을 만들고 `days_remaining = expiry_local_date - today_local`.
- ADR-012 결정 3의 "site별 timezone 자정"을 정확한 자정 시각이 아닌 "site 기준 일자 경계로 days_remaining 계산"으로 해석. 작업지시서에서 명시한 단순화안을 따름.

**alert_settings pre-load (get_alert_threshold 헬퍼 대체)**
- 작업지시서 4-1의 `get_alert_threshold(redis, ...)` Redis 캐시 헬퍼는 미구현.
- 잡 시작 시 site별 `find_alert_settings(site_id)` 1회 호출로 `threshold_map` 구성 → batch 순회 시 메모리 lookup.
- N(batch)·M(SKU) 곱만큼 Redis 조회 발생을 방지. 현재 SSOT는 MySQL이므로 캐시 미스 fallback 자체가 핫패스가 아님.

**find_all_batch_documents 시그니처**
- 작업지시서대로 `(site_id) -> list`로 인터페이스 추가.
- 기존 `find_batch_documents(site_id)`와 동작은 동일하지만 스케줄러 의도 명시 + 향후 site_id 없이 전체 순회로 확장 시 단일 진입점 확보 목적.

**검증 결과 (정적)**
- 변경 파일 6개 AST 파싱 0에러.
- `InventoryRepositoryInterface`(22 추상) ↔ `InventoryRepository`(24, +`__init__`/`_build_event_filter`) 메서드 매칭, 추상 누락 0건.
- 런타임 검증(uvicorn 기동, 수동 트리거, Redis KEYS, Socket.io 수신)은 EC2 배포 후 진행 예정.

**수동 트리거 (배포 전 제거)**
```
POST /api/v1/internal/trigger/expiry-check
POST /api/v1/internal/trigger/stock-check
```
운영 배포 직전 `app/api/v1/internal.py`의 `# ===== 개발용 수동 트리거` 섹션 통째로 삭제 필요.

### 사용자 작업 필요 항목

```bash
# EC2 MySQL ALTER (Step 2 인프라 반영)
docker exec -it mysql mysql -u root -p aura -e "
ALTER TABLE skus
  ADD COLUMN warning_days  INT NULL DEFAULT NULL AFTER safety_stock,
  ADD COLUMN critical_days INT NULL DEFAULT NULL AFTER warning_days;
"

# EC2 검증
docker compose up backend             # 로그에 "알림 스케줄러 시작" 확인
curl -X POST http://<host>/api/v1/internal/trigger/expiry-check
curl -X POST http://<host>/api/v1/internal/trigger/stock-check
docker exec -it redis redis-cli
> KEYS expiry_status:*
> KEYS stock_status:*
```

### 미결 / 후속
- ADR-012 미결 사항(스캔 딜레이 정책, 재고 회복 알림 여부)은 그대로 미결.
- 수동 트리거 엔드포인트 2개는 운영 배포 직전 제거.
- 알림 폭주 제어(레이트 리미트, dedup 윈도우)는 미도입 — Redis 상태 기반 변화 감지로 1차 방어만 수행.