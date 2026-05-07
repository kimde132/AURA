# Frontend API 피드백 반영 구현 작업 지시서

> 대상: Claude Code
> 작업 디렉토리: backend/
> 작성 기준: 2026-05-07
> 선행 작업: DB 스키마 변경 완료 (standard_qty, sku_name_en)

---

## 컨텍스트

프론트엔드 API 피드백을 반영하는 작업이다.
변경 전 구조는 이미 동작 중이며, 응답 스키마와 비즈니스 로직을 수정한다.

**참조 문서**
```
backend/docs/backend_refactor_task.md   — 전체 구조 설명
backend/docs/socketio_task.md           — Socket.io 구조
```

---

## 확정된 변경사항

### 거부 항목 (구현 불필요)
```
§1.1 meta envelope     → 프론트가 호출 시각 자체 기록
§2.3.5 is_stock_low    → 6단계 stock_status로 충분
```

---

## Step 2. core/ 공통 변경

### core/deps.py 수정

Accept-Language 헤더 의존성 추가.

```python
from fastapi import Header

def get_language(accept_language: str = Header(default="ko")) -> str:
    """Accept-Language 헤더로 언어 결정. en 포함 시 영어, 기본 한국어."""
    if accept_language and "en" in accept_language.lower():
        return "en"
    return "ko"
```

---

## Step 3. repositories/ 변경

### inventory_repo.py 수정

**find_skus_by_ids — sku_name_en 추가**
```python
# 변경 전
SELECT sku_id, sku_code, sku_name, ...

# 변경 후
SELECT sku_id, sku_code, sku_name, sku_name_en, ...
```

**find_capacity_settings — standard_qty로 변경**
```python
# 변경 전
SELECT sku_id, slot_id, capacity, updated_at

# 변경 후
SELECT sku_id, slot_id, standard_qty, updated_at
```

**get_sku, find_skus_by_ids, get_sku_by_code 모두 sku_name_en 포함하도록 수정**

**zones 조회 메서드 추가 (scope/zones용)**
```python
async def find_zones(self, site_id: str) -> list[dict[str, Any]]:
    """zones 테이블 전체 조회."""
    result = await self.session.execute(
        text("SELECT zone_id, zone_name FROM zones WHERE site_id = :site_id AND is_active = TRUE"),
        {"site_id": site_id},
    )
    return [dict(r) for r in result.mappings().all()]
```

### admin_repo.py 수정

**find_capacity_settings — standard_qty로 변경**
```python
# capacity → standard_qty 컬럼명 변경
SELECT cs.sku_id, s.sku_name, cs.slot_id, cs.standard_qty, cs.updated_at
```

**upsert_capacity — standard_qty로 변경**
```python
INSERT INTO capacity_settings (site_id, sku_id, slot_id, standard_qty, updated_by)
...
ON DUPLICATE KEY UPDATE standard_qty = VALUES(standard_qty), ...
```

### 새 파일: repositories/interfaces/scope_repo_interface.py

```python
from abc import ABC, abstractmethod
from typing import Any

class ScopeRepositoryInterface(ABC):

    @abstractmethod
    async def find_zones(self, site_id: str) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def find_batch_documents_by_zone(
        self, site_id: str, zone_id: str
    ) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    async def find_capacity_settings(self, site_id: str) -> list[dict[str, Any]]:
        ...
```

### 새 파일: repositories/scope_repo.py

```python
from app.repositories.interfaces.scope_repo_interface import ScopeRepositoryInterface

class ScopeRepository(ScopeRepositoryInterface):
    def __init__(self, db, session):
        self.db = db
        self.session = session

    async def find_zones(self, site_id: str) -> list[dict[str, Any]]:
        # MySQL zones 테이블 조회
        ...

    async def find_batch_documents_by_zone(
        self, site_id: str, zone_id: str
    ) -> list[dict[str, Any]]:
        # MongoDB batches 컬렉션 zone_id 기준 조회
        ...

    async def find_capacity_settings(self, site_id: str) -> list[dict[str, Any]]:
        # MySQL capacity_settings 조회 (standard_qty)
        ...
```

---

## Step 4. services/ 변경

### dashboard_service.py 수정

**_flow_kpi (get_inbound / get_outbound)**
```python
# 변경
- sparkline 제거
- compare_to에 "prev_period" 추가
  → prev_period: (end_date - start_date) 길이만큼 이전 기간
- change_rate 0~1 범위로 변환 (기존 * 100 → 제거)
```

**get_validity**
```python
# 변경
- new_since_yesterday → delta_count 로 명명 변경
- base_days 필드 추가 (alert_settings의 expiry_warning threshold_value, 기본 30)
- compare_to 파라미터 추가 (delta_count 계산 기준)
```

**get_capacity (대규모 재설계)**
```python
# 기존 응답 구조 → 새 구조
{
    "scope_summary": {
        "standard_coverage": float,     # sum(min(qty, std_qty)) / sum(std_qty), 0~1
        "below_baseline_count": int,    # standard_qty 미달 SKU 수
        "total_shortage_qty": int,      # 부족 수량 합계
    },
    "alert_summary": {
        "urgent_count": int,            # out_of_stock + critical 합
    },
    "top_attention_list": [             # out_of_stock, critical, warning, watch 순
        {
            "sku_id": str,
            "display_name": str,        # lang에 따라 sku_name_en or sku_name
            "stock_status": str,        # 6단계: out_of_stock/critical/warning/watch/normal/overstock
            "current_qty": int,
            "standard_qty": int,
            "capacity_rate": float,     # current_qty / standard_qty, 0~1+
            "section_id": str,
            "section_name": str,
            "zone_id": str,
            "zone_name": str,
        }
    ],
}

# stock_status 6단계 분류 (capacity_rate 기준)
out_of_stock:  qty == 0
critical:      0 < capacity_rate < 0.20
warning:       0.20 <= capacity_rate < 0.70
watch:         0.70 <= capacity_rate < 0.95
normal:        0.95 <= capacity_rate <= 1.05
overstock:     capacity_rate > 1.05

# top_attention_list 정렬
1. stock_status 위험도 (out_of_stock > critical > warning > watch)
2. capacity_rate 오름차순
3. overstock, normal 제외
```

**get_top_items**
```python
# 변경
- type 파라미터 제거
- inbound + outbound 단일 응답
- display_name 추가 (lang 파라미터)

# 응답 구조
{
    "inbound": [...],
    "outbound": [...],
}
```

**get_validity_list**
```python
# 변경
- slot_id 제거
- section_id, section_name 추가
- zone_name 추가
- qty → batch_qty
- days_remaining 음수 → 0 처리 (expired status)
- display_name 추가 (lang 파라미터)
```

**get_watchlist → 삭제**

### 새 파일: services/interfaces/scope_service_interface.py

```python
from abc import ABC, abstractmethod

class ScopeServiceInterface(ABC):

    @abstractmethod
    async def get_zones(self, site_id: str) -> dict:
        ...
```

### 새 파일: services/scope_service.py

```python
from app.services.interfaces.scope_service_interface import ScopeServiceInterface
from app.repositories.interfaces.scope_repo_interface import ScopeRepositoryInterface

class ScopeService(ScopeServiceInterface):
    def __init__(self, repo: ScopeRepositoryInterface):
        self.repo = repo

    async def get_zones(self, site_id: str) -> dict:
        """
        zone 목록 + 각 zone의 worst stock_status 계산.

        stock_status 계산:
          zone 내 모든 SKU의 capacity_rate 계산
          → 가장 위험한 status 대표값 반환
          → out_of_stock > critical > warning > watch > normal > overstock

        응답:
        {
            "zones": [
                {
                    "zone_id": str,
                    "zone_name": str,
                    "status": str,              # worst stock_status
                    "below_baseline_count": int,
                    "section_count": int,       # 추후 구현 (현재 0)
                }
            ]
        }
        """
        ...
```

---

## Step 5. api/v1/ 변경

### dashboard.py 수정

```python
# get_capacity
@router.get("/capacity", response_model=SuccessResponse)
async def get_capacity(
    zone_id: str | None = None,
    user: dict = Depends(get_current_user),
    db = Depends(get_mongo_db),
    session = Depends(get_mysql_session),
    lang: str = Depends(get_language),   # ← 추가
):
    data = await _service(db, session).get_capacity(
        site_id=user["site_id"], zone_id=zone_id, lang=lang
    )
    return SuccessResponse(data=data)

# get_top_items
@router.get("/top-items", response_model=SuccessResponse)
async def get_top_items(
    zone_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = 5,
    user: dict = Depends(get_current_user),
    db = Depends(get_mongo_db),
    session = Depends(get_mysql_session),
    lang: str = Depends(get_language),   # ← 추가
):
    # type 파라미터 제거, lang 추가

# get_watchlist → 엔드포인트 삭제
```

### 새 파일: api/v1/scope.py

```python
from fastapi import APIRouter, Depends
from app.core.deps import get_current_user, get_mongo_db, get_mysql_session
from app.models.common import SuccessResponse
from app.repositories.scope_repo import ScopeRepository
from app.services.scope_service import ScopeService

router = APIRouter()

def _service(db, session) -> ScopeService:
    return ScopeService(ScopeRepository(db, session))

@router.get("/zones", response_model=SuccessResponse)
async def get_zones(
    user: dict = Depends(get_current_user),
    db = Depends(get_mongo_db),
    session = Depends(get_mysql_session),
):
    data = await _service(db, session).get_zones(site_id=user["site_id"])
    return SuccessResponse(data=data)
```

### router.py 수정

```python
from app.api.v1 import scope

api_router.include_router(scope.router, prefix="/scope", tags=["scope"])
```

---

## Step 6. 검증

```
완료 후 아래 순서로 확인:

1. AST 파싱 에러 없는지 확인
2. uvicorn app.main:socket_app 기동 확인
3. Swagger 엔드포인트 목록 확인
   → /scope/zones 추가됨
   → /dashboard/watchlist 제거됨
   → /dashboard/top-items type 파라미터 없음

4. API 테스트
   GET /scope/zones                        → zone 목록 + status
   GET /dashboard/inbound                  → sparkline 없음, change_rate 0~1
   GET /dashboard/capacity                 → 새 응답 구조 확인
   GET /dashboard/top-items                → inbound + outbound 단일 응답
   GET /dashboard/validity-list            → batch_qty, section 정보
   GET /dashboard/capacity (Accept-Language: en) → display_name 영어
```

---

## 결과 기록

> 작업 완료 후 아래에 기록

### 완료된 작업
- [ ] Step 2. core/deps.py get_language 추가
- [ ] Step 3. repositories/ 수정 + scope_repo 신규
- [ ] Step 4. services/ 수정 + scope_service 신규
- [ ] Step 5. api/v1/ 수정 + scope.py 신규
- [ ] Step 6. 검증 완료

### 변경된 파일 목록
```
(작업 후 기록)
```

### 이슈 및 결정사항
```
(작업 후 기록)
```