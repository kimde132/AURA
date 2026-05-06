# Backend API 구조 재편 작업 지시서

> 대상: Claude Code
> 작업 디렉토리: backend/
> 작성 기준: 2026-05-06

---

## 프로젝트 컨텍스트

AI 비전 기반 지능형 재고 자율 운영 시스템 백엔드 API.
FastAPI + Motor(MongoDB) + SQLAlchemy(MySQL) + Redis 비동기 스택.

**기술 스택**
- Python 3.11
- FastAPI 0.115+
- Motor 3.6+ (MongoDB 비동기)
- SQLAlchemy 2.0+ async + aiomysql (MySQL)
- redis[hiredis] 5.0+ (Redis)
- pydantic-settings 2.6+
- python-jose (JWT)
- passlib[bcrypt] (비밀번호 해싱)

---

## 현재 구조 (변경 전)

```
backend/app/
  api/
    deps.py                    # 비어있음 (TODO만 있음)
    v1/
      __init__.py
      account.py               # 비어있음
      expiry.py                # 비어있음
      inventory.py             # 비어있음
      operation.py             # 비어있음
      router.py                # 라우터 등록만 있음
  application/                 # 삭제 대상
    account/service.py
    expiry/service.py
    inventory/service.py
    operation/service.py
  core/
    __init__.py
    config.py                  # 살릴 것 (MYSQL_DATABASE 수정 필요)
  domain/                      # 삭제 대상
    account/models.py, ports.py, schemas.py
    expiry/models.py, ports.py, schemas.py
    inventory/models.py, ports.py, schemas.py
    operation/models.py, ports.py, schemas.py
  infrastructure/
    database/
      mongodb.py               # 살릴 것 → core/database/로 이동
      mysql.py                 # 살릴 것 → core/database/로 이동
      redis.py                 # 살릴 것 → core/database/로 이동
    mqtt/
      client.py                # 삭제 대상
    repositories/              # 삭제 대상
  main.py                      # 살릴 것 (import 경로만 수정)
```

---

## 목표 구조 (변경 후)

```
backend/app/
  api/
    v1/
      __init__.py
      router.py
      auth.py
      dashboard.py
      inventory.py
      expiry.py
      analytics.py
      alerts.py
      monitoring.py
      admin.py
      internal.py
  services/
    __init__.py
    auth_service.py
    dashboard_service.py
    inventory_service.py
    expiry_service.py
    analytics_service.py
    alerts_service.py
    monitoring_service.py
    admin_service.py
    internal_service.py
  repositories/
    __init__.py
    inventory_repo.py
    expiry_repo.py
    analytics_repo.py
    alerts_repo.py
    monitoring_repo.py
    admin_repo.py
  models/
    __init__.py
    common.py
    inventory.py
    expiry.py
    analytics.py
    alerts.py
    monitoring.py
    admin.py
  core/
    __init__.py
    config.py
    database.py
    deps.py
    security.py
  main.py
```

---

## 작업 지시

### Step 1. 기존 파일 정리

**삭제할 디렉토리**
```
backend/app/application/
backend/app/domain/
backend/app/infrastructure/
```

**이동할 파일**
```
infrastructure/database/mongodb.py → core/database/mongodb.py
infrastructure/database/mysql.py   → core/database/mysql.py
infrastructure/database/redis.py   → core/database/redis.py
```

---

### Step 2. core/ 구성

**core/config.py 수정사항**
```python
# 변경
MYSQL_DATABASE: str = "aura"   # "inventory" → "aura"
MONGODB_DATABASE: str = "aura" # "inventory" → "aura"
```

**core/database.py 신규 생성**

mongodb.py, mysql.py, redis.py를 하나로 통합한 파일.
기존 connect/disconnect/get_* 함수를 모두 포함.

**core/security.py 신규 생성**

JWT 발급/검증, 비밀번호 해싱/검증 유틸리티.

```python
# 포함할 함수
create_access_token(data: dict) -> str
verify_token(token: str) -> dict
hash_password(password: str) -> str
verify_password(plain: str, hashed: str) -> bool
```

**core/deps.py 신규 생성**

FastAPI 의존성 주입 함수.

```python
# 포함할 의존성
get_mongo_db() -> AsyncIOMotorDatabase
get_mysql_session() -> AsyncSession
get_redis() -> Redis
get_current_user(token: str) -> UserInDB   # JWT 검증 후 사용자 반환
require_roles(*roles: str)                  # 역할 기반 접근 제어
```

---

### Step 3. models/ 구성

각 도메인별 Pydantic 모델 정의. Request/Response 스키마 포함.

**models/common.py**
```python
# 공통 응답 모델
class SuccessResponse(BaseModel):
    success: bool = True
    data: Any = None
    message: str | None = None

class ErrorResponse(BaseModel):
    success: bool = False
    data: None = None
    message: str
```

**models/inventory.py**
```python
# 재고 관련 Request/Response 모델
# 06_api_spec.md 기준으로 작성
```

**models/expiry.py, analytics.py, alerts.py, monitoring.py, admin.py**
```python
# 각 도메인별 Request/Response 모델
# 06_api_spec.md 기준으로 작성
```

---

### Step 4. repositories/ 구성

MongoDB/MySQL 직접 쿼리 레이어. 비즈니스 로직 없음.

**inventory_repo.py 예시**
```python
class InventoryRepository:
    def __init__(self, db: AsyncIOMotorDatabase, session: AsyncSession):
        self.db = db
        self.session = session

    async def get_stock(self, site_id: str, zone_id: str | None) -> list:
        # MongoDB batches 컬렉션 조회
        ...

    async def get_monthly_consumption(self, site_id: str, sku_id: str) -> list:
        # MySQL monthly_consumption 테이블 조회
        ...
```

---

### Step 5. services/ 구성

비즈니스 로직 레이어. repository를 조합하여 응답 데이터를 조립.

**inventory_service.py 예시**
```python
class InventoryService:
    def __init__(self, repo: InventoryRepository):
        self.repo = repo

    async def get_dashboard_stock(self, site_id: str, zone_id: str | None) -> list:
        # repo 호출 + 데이터 가공
        ...
```

---

### Step 6. api/v1/ 구성

FastAPI 라우터. 의존성 주입으로 service를 받아 호출.

**router.py 수정**
```python
from app.api.v1 import (
    auth, dashboard, inventory, expiry,
    analytics, alerts, monitoring, admin, internal
)

api_router = APIRouter()
api_router.include_router(auth.router,       prefix="/auth",       tags=["auth"])
api_router.include_router(dashboard.router,  prefix="/dashboard",  tags=["dashboard"])
api_router.include_router(inventory.router,  prefix="/inventory",  tags=["inventory"])
api_router.include_router(expiry.router,     prefix="/expiry",     tags=["expiry"])
api_router.include_router(analytics.router,  prefix="/analytics",  tags=["analytics"])
api_router.include_router(alerts.router,     prefix="/alerts",     tags=["alerts"])
api_router.include_router(monitoring.router, prefix="/monitoring",  tags=["monitoring"])
api_router.include_router(admin.router,      prefix="/admin",      tags=["admin"])
api_router.include_router(internal.router,   prefix="/internal",   tags=["internal"])
```

**각 라우터 파일 예시 (auth.py)**
```python
from fastapi import APIRouter, Depends
from app.models.common import SuccessResponse
from app.services.auth_service import AuthService
from app.core.deps import get_mysql_session

router = APIRouter()

@router.post("/login", response_model=SuccessResponse)
async def login(request: LoginRequest, session=Depends(get_mysql_session)):
    service = AuthService(session)
    return await service.login(request)
```

---

### Step 7. main.py 수정

infrastructure import를 core로 변경.

```python
# 변경 전
from app.infrastructure.database import mongodb, mysql, redis

# 변경 후
from app.core.database import mongodb, mysql, redis
```

---

## API 명세 참조

각 엔드포인트 구현 시 아래 문서를 반드시 참조할 것.

```
docs/06_api_spec.md          — Backend API 전체 명세
docs/04_mongodb_collections.md — MongoDB 컬렉션 구조
docs/05_mysql_erd.md         — MySQL 테이블 구조
docs/03_기능_명세.md          — 기능 상세 명세
```

---

## 구현 우선순위

```
1순위 (먼저 구현)
  core/ 전체 (config, database, security, deps)
  models/common.py
  api/v1/router.py

2순위
  auth (POST /auth/login, /auth/logout, /auth/password)
  internal (POST /internal/scan/result, /internal/scan/item-update)

3순위
  inventory (GET /inventory/stock, /inventory/batches, ...)
  dashboard (GET /dashboard/inbound, /dashboard/outbound, ...)
  expiry (GET /expiry/batches, /expiry/fefo/*, ...)

4순위
  analytics, alerts, monitoring, admin
```

---

## 결과 기록

> 작업일: 2026-05-06
> 작업자: Claude Code

### 완료된 작업
- [x] Step 1. 기존 파일 정리 — `application/`·`domain/`·`infrastructure/` 삭제, DB 모듈 3개 이동
- [x] Step 2. core/ 구성 — `config.py`(MONGODB_DATABASE 수정), `database.py`(통합), `security.py`, `deps.py` 신규
- [x] Step 3. models/ 구성 — 7개 도메인 모델 + `common.py` (총 약 70개 클래스)
- [x] Step 4. repositories/ 구성 — 6개 레포지토리 (총 약 60개 메서드)
- [x] Step 5. services/ 구성 — 9개 서비스 (총 약 50개 메서드) + `inventory_repo` FEFO 필터/집계 확장
- [x] Step 6. api/v1/ 구성 — 10개 라우터 (총 41개 엔드포인트)
- [x] Step 7. main.py 수정 — Step 2와 함께 처리됨

### 변경된 파일 목록

**삭제**
```
backend/app/api/deps.py
backend/app/api/v1/account.py
backend/app/api/v1/operation.py
backend/app/application/                    # 디렉토리 전체 (9개 파일)
backend/app/domain/                         # 디렉토리 전체 (17개 파일)
backend/app/infrastructure/                 # 디렉토리 전체 (9개 파일, mongodb/mysql/redis는 이동)
```

**수정**
```
backend/app/core/config.py                  # MONGODB_DATABASE: "inventory" → "aura"
backend/app/main.py                         # infrastructure → core.database import 변경
backend/app/api/v1/router.py                # 9개 라우터 등록
backend/app/api/v1/inventory.py             # 기존 stub → 5개 엔드포인트 구현
backend/app/api/v1/expiry.py                # 기존 stub → 5개 엔드포인트 구현
```

**신규 (services/repositories/models/api 4개 영역)**
```
backend/app/core/database.py                # mongodb/mysql/redis 통합 (이전 분리 파일에서 함수명 변경: connect_mongo 등)
backend/app/core/deps.py                    # FastAPI 의존성 (DB 핸들 + JWT 인증/인가)
backend/app/core/security.py                # JWT + bcrypt 유틸

backend/app/models/__init__.py
backend/app/models/common.py                # SuccessResponse / ErrorResponse
backend/app/models/inventory.py             # /dashboard/* + /inventory/* (18 모델)
backend/app/models/expiry.py                # 10 모델
backend/app/models/analytics.py             # 12 모델
backend/app/models/alerts.py                # 5 모델
backend/app/models/monitoring.py            # 12 모델
backend/app/models/admin.py                 # 13 모델

backend/app/repositories/__init__.py
backend/app/repositories/inventory_repo.py  # 18 메서드
backend/app/repositories/expiry_repo.py     # 3 메서드
backend/app/repositories/analytics_repo.py  # 9 메서드
backend/app/repositories/alerts_repo.py     # 6 메서드
backend/app/repositories/monitoring_repo.py # 9 메서드
backend/app/repositories/admin_repo.py      # 16 메서드

backend/app/services/__init__.py
backend/app/services/auth_service.py        # 3 메서드
backend/app/services/dashboard_service.py   # 7 메서드
backend/app/services/inventory_service.py   # 5 메서드
backend/app/services/expiry_service.py      # 5 메서드
backend/app/services/analytics_service.py   # 6 메서드
backend/app/services/alerts_service.py      # 4 메서드
backend/app/services/monitoring_service.py  # 6 메서드
backend/app/services/admin_service.py       # 9 메서드
backend/app/services/internal_service.py    # 2 메서드

backend/app/api/v1/auth.py                  # 3 엔드포인트
backend/app/api/v1/dashboard.py             # 7 엔드포인트
backend/app/api/v1/analytics.py             # 6 엔드포인트
backend/app/api/v1/alerts.py                # 4 엔드포인트
backend/app/api/v1/monitoring.py            # 6 엔드포인트
backend/app/api/v1/admin.py                 # 9 엔드포인트
backend/app/api/v1/internal.py              # 2 엔드포인트
```

### 이슈 및 결정사항

**구조적 결정**
- `core/database/`(디렉토리)로 Step 1에서 이동했다가 Step 2에서 단일 `core/database.py` 파일로 통합. 함수명은 `connect_mongo / disconnect_mongo / get_mongo_db` 형태로 prefix 부여하여 한 모듈 내 충돌 방지.
- `dashboard.py` 모델 파일이 task 스펙에 없어 `/dashboard/*` 응답 모델은 `models/inventory.py`에 합쳐 정의. 라우터는 분리 (`api/v1/dashboard.py`).
- Repository 생성자: 두 DB 모두 사용하는 repo만 `(db, session)`, 한쪽만 쓰는 repo는 필요한 핸들만 받음 (불필요한 결합 회피).
- ~~`InternalService`는 `scan_sessions / scan_items / scan_logs` 컬렉션을 위한 별도 repo가 없어 `inventory_repo.db`를 통해 직접 접근.~~ **ScanRepository 분리 완료 (해결됨)** — Step 8 후속 작업으로 `ScanRepository` 신설, `InternalService`는 `(inventory_repo, scan_repo)` 두 인터페이스를 주입받아 `repo.db` 직접 접근 0건.

**의도적 미구현 (기능 인계)**
- `AuthService.logout`: 무상태 JWT — Redis blacklist 미구현. 무효화는 후속 작업.
- `InternalService.process_scan_result`: 스캔 ingestion(scan_sessions/items/logs)만 구현. Depth Map → 수량 delta → batches 갱신 → inventory_events 자동 생성은 별도 단계로 분리 (스펙 step 4-7).
- OCR 보조 매핑: barcode 실패 시 `ocr_text` 기반 SKU 매핑은 `inventory_repo`에 해당 메서드(`find_skus_by_name_keyword`) 미존재로 미구현. 1차는 barcode만 시도.
- `zones` 테이블 repo 미정의: `AnalyticsService.get_zone_access`에서 `zone_name`을 `zone_id`로 폴백.
- `/internal/*` 인증: 현재 무인증(네트워크 신뢰 가정). API key/mTLS 도입 필요.
- `AdminService.create_user`의 `is_first_login=True`로 강제 설정되며, 임시 비밀번호는 `secrets.token_urlsafe(8)` 생성. 메일 발송은 미구현.

**보안·트랜잭션**
- 모든 SQL은 named bind parameter 사용. `IN :sku_ids`는 `bindparam(..., expanding=True)`.
- 쓰기 service 메서드는 `await session.commit()` 명시 호출. 부분 실패 시 자동 롤백은 deps의 session close에 의존 — 명시적 `rollback` 미구현.

**검증**
- 모든 44개 `.py` 파일 AST 파싱 통과.
- 프로젝트 내부 import 정합성(44개 모듈, `from app.X import Y`) 정적 검증 통과.
- 외부 의존성을 포함한 런타임 부트는 컨테이너(`docker compose up backend`) 또는 venv 환경에서 검증 필요.
- `requirements.txt`는 사용자가 직접 freeze하기로 합의 — 본 작업에서 추가 패키지는 도입하지 않음 (모두 기존 requirements 범위 내: fastapi/motor/sqlalchemy/redis/python-jose/passlib/pydantic-settings).

---

## 추가 작업 지시 (인터페이스 + DB 연결 개선)

> 기존 Step 1~7 완료 후 추가 작업
> 커밋 전 완료 필요

---

### Step 8. Repository 인터페이스 추가

`repositories/interfaces/` 디렉토리를 생성하고 각 Repository의 ABC 인터페이스를 정의한다.

**디렉토리 구조**
```
backend/app/repositories/
  interfaces/
    __init__.py
    inventory_repo_interface.py
    expiry_repo_interface.py
    analytics_repo_interface.py
    alerts_repo_interface.py
    monitoring_repo_interface.py
    admin_repo_interface.py
  inventory_repo.py       ← 인터페이스 구현하도록 수정
  expiry_repo.py
  ...
```

**인터페이스 예시**
```python
# repositories/interfaces/inventory_repo_interface.py
from abc import ABC, abstractmethod

class InventoryRepositoryInterface(ABC):

    @abstractmethod
    async def get_stock(self, site_id: str, zone_id: str | None) -> list:
        ...

    @abstractmethod
    async def get_monthly_consumption(self, site_id: str, sku_id: str) -> list:
        ...
```

**구현체 수정 예시**
```python
# repositories/inventory_repo.py
from app.repositories.interfaces.inventory_repo_interface import InventoryRepositoryInterface

class InventoryRepository(InventoryRepositoryInterface):
    def __init__(self, db, session):
        self.db = db
        self.session = session

    async def get_stock(self, site_id: str, zone_id: str | None) -> list:
        ...
```

모든 Repository 클래스가 대응하는 인터페이스를 구현하도록 수정할 것.

---

### Step 9. Service 인터페이스 추가

`services/interfaces/` 디렉토리를 생성하고 각 Service의 ABC 인터페이스를 정의한다.

**디렉토리 구조**
```
backend/app/services/
  interfaces/
    __init__.py
    auth_service_interface.py
    dashboard_service_interface.py
    inventory_service_interface.py
    expiry_service_interface.py
    analytics_service_interface.py
    alerts_service_interface.py
    monitoring_service_interface.py
    admin_service_interface.py
    internal_service_interface.py
  auth_service.py       ← 인터페이스 구현하도록 수정
  ...
```

**인터페이스 예시**
```python
# services/interfaces/inventory_service_interface.py
from abc import ABC, abstractmethod

class InventoryServiceInterface(ABC):

    @abstractmethod
    async def get_stock(self, site_id: str, zone_id: str | None) -> list:
        ...

    @abstractmethod
    async def get_batches(self, site_id: str, zone_id: str | None) -> list:
        ...
```

**구현체 수정 예시**
```python
# services/inventory_service.py
from app.services.interfaces.inventory_service_interface import InventoryServiceInterface
from app.repositories.interfaces.inventory_repo_interface import InventoryRepositoryInterface

class InventoryService(InventoryServiceInterface):
    def __init__(self, repo: InventoryRepositoryInterface):  # 인터페이스 타입으로 주입
        self.repo = repo
```

모든 Service 클래스가 대응하는 인터페이스를 구현하도록 수정할 것.
Service 생성자의 repo 파라미터 타입도 구현체 → 인터페이스로 변경할 것.

---

### Step 10. DB 연결 app.state 방식으로 변경

전역 변수(`_client`) 대신 FastAPI `app.state`에 DB 연결을 바인딩한다.
테스트 환경에서 앱 인스턴스별 격리가 가능해진다.

**core/database.py 수정**
```python
from fastapi import FastAPI

# MongoDB
async def connect_mongo(app: FastAPI) -> None:
    app.state.mongo_client = AsyncIOMotorClient(settings.MONGODB_URL)

async def disconnect_mongo(app: FastAPI) -> None:
    app.state.mongo_client.close()

# MySQL
async def connect_mysql(app: FastAPI) -> None:
    app.state.mysql_engine = create_async_engine(settings.MYSQL_URL)
    app.state.mysql_session_factory = async_sessionmaker(
        app.state.mysql_engine, expire_on_commit=False, class_=AsyncSession
    )

async def disconnect_mysql(app: FastAPI) -> None:
    await app.state.mysql_engine.dispose()

# Redis
async def connect_redis(app: FastAPI) -> None:
    app.state.redis = from_url(settings.REDIS_URL, decode_responses=True)

async def disconnect_redis(app: FastAPI) -> None:
    await app.state.redis.close()
```

**main.py lifespan 수정**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    for name, connector in (
        ("MongoDB", connect_mongo),
        ("MySQL",   connect_mysql),
        ("Redis",   connect_redis),
    ):
        try:
            await connector(app)
        except Exception as exc:
            logger.warning("%s 연결 실패: %s", name, exc)
    yield
    for name, disconnector in (
        ("MongoDB", disconnect_mongo),
        ("MySQL",   disconnect_mysql),
        ("Redis",   disconnect_redis),
    ):
        try:
            await disconnector(app)
        except Exception as exc:
            logger.warning("%s 연결 해제 실패: %s", name, exc)
```

**core/deps.py 수정**
```python
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

def get_mongo_db(request: Request):
    return request.app.state.mongo_client[settings.MONGODB_DATABASE]

def get_mysql_session(request: Request) -> AsyncSession:
    return request.app.state.mysql_session_factory()

def get_redis(request: Request):
    return request.app.state.redis
```

---

### 추가 작업 결과 기록

> 작업일: 2026-05-06
> 작업자: Claude Code

#### 완료된 작업
- [x] Step 8. Repository 인터페이스 추가 — 7개 ABC 인터페이스(총 68개 추상 메서드) 신규, 7개 구현체에 상속 추가 (ScanRepository 후속 분리 포함)
- [x] Step 9. Service 인터페이스 추가 — 9개 ABC 인터페이스(총 48개 추상 메서드) 신규, 9개 구현체에 상속 + 생성자 repo 타입을 인터페이스로 변경
- [x] Step 10. DB 연결 app.state 방식 변경 — 모듈 전역 상태 4개 제거, lifespan/deps에서 `request.app.state` 경유 접근

#### 변경된 파일 목록

**신규 (Step 8 — Repository 인터페이스 + ScanRepository 분리, 9 파일)**
```
backend/app/repositories/interfaces/__init__.py
backend/app/repositories/interfaces/inventory_repo_interface.py    # 17 추상 메서드
backend/app/repositories/interfaces/expiry_repo_interface.py       # 3
backend/app/repositories/interfaces/analytics_repo_interface.py    # 9
backend/app/repositories/interfaces/alerts_repo_interface.py       # 6
backend/app/repositories/interfaces/monitoring_repo_interface.py   # 9
backend/app/repositories/interfaces/admin_repo_interface.py        # 18
backend/app/repositories/interfaces/scan_repo_interface.py         # 6 추상 메서드
backend/app/repositories/scan_repo.py                              # ScanRepository(ScanRepositoryInterface)
```

**신규 (Step 9 — Service 인터페이스, 10 파일)**
```
backend/app/services/interfaces/__init__.py
backend/app/services/interfaces/auth_service_interface.py          # 3 추상 메서드
backend/app/services/interfaces/dashboard_service_interface.py     # 7
backend/app/services/interfaces/inventory_service_interface.py     # 5
backend/app/services/interfaces/expiry_service_interface.py        # 5
backend/app/services/interfaces/analytics_service_interface.py     # 6
backend/app/services/interfaces/alerts_service_interface.py        # 4
backend/app/services/interfaces/monitoring_service_interface.py    # 6
backend/app/services/interfaces/admin_service_interface.py         # 10
backend/app/services/interfaces/internal_service_interface.py      # 2
```

**수정 (Step 8 — Repository 구현체, 6 파일)**
```
backend/app/repositories/inventory_repo.py    # InventoryRepository(InventoryRepositoryInterface)
backend/app/repositories/expiry_repo.py       # ExpiryRepository(ExpiryRepositoryInterface)
backend/app/repositories/analytics_repo.py    # AnalyticsRepository(AnalyticsRepositoryInterface)
backend/app/repositories/alerts_repo.py       # AlertsRepository(AlertsRepositoryInterface)
backend/app/repositories/monitoring_repo.py   # MonitoringRepository(MonitoringRepositoryInterface)
backend/app/repositories/admin_repo.py        # AdminRepository(AdminRepositoryInterface)
```

**수정 (Step 9 — Service 구현체, 9 파일)**
```
backend/app/services/auth_service.py          # AuthService(AuthServiceInterface) + repo: AdminRepositoryInterface
backend/app/services/dashboard_service.py     # 3 repo 파라미터 모두 인터페이스 타입
backend/app/services/inventory_service.py     # repo: InventoryRepositoryInterface
backend/app/services/expiry_service.py        # 2 repo 파라미터 인터페이스 타입
backend/app/services/analytics_service.py     # 3 repo 파라미터 인터페이스 타입
backend/app/services/alerts_service.py        # 2 repo 파라미터 인터페이스 타입
backend/app/services/monitoring_service.py    # repo: MonitoringRepositoryInterface
backend/app/services/admin_service.py         # repo: AdminRepositoryInterface
backend/app/services/internal_service.py      # ScanRepository 주입으로 repo.db 직접 접근 완전 제거 (# type: ignore 0건)
backend/app/api/v1/internal.py                # InternalService 생성 시 ScanRepository 동시 생성
```

**수정 (Step 10 — DB 연결, 3 파일)**
```
backend/app/core/database.py    # 모듈 전역(_mongo_client/_mysql_engine/_mysql_session_factory/_redis_client) 4개 제거
                                #   → connect_*/disconnect_*가 (app: FastAPI) 인자 받아 app.state.* 바인딩
                                #   get_mongo_db/get_mysql_session/get_redis 함수 삭제 (deps.py가 직접 처리)
backend/app/core/deps.py        # Request 파라미터 추가, request.app.state.{mongo_client, mysql_session_factory, redis} 경유
                                #   미연결 시 503 (이전 RuntimeError 500 → HTTPException 503)
backend/app/main.py             # lifespan에서 connector(app)/disconnector(app)로 호출 (인자 1개 추가)
```

#### 이슈 및 결정사항

**구조적 결정**
- **인터페이스 디렉토리 위치**: `repositories/interfaces/`, `services/interfaces/`로 도메인 코드 옆에 배치. 별도 패키지 분리 검토했으나 import 경로가 길어져 기각.
- **Helper 메서드 인터페이스 제외**: `_build_event_filter`, `_build_filter`, `_build_log_filter`, `_flow_kpi`, `_fetch_monthly_consumption` 등 underscore-prefix 메서드는 구현 디테일로 인터페이스에서 제외.
- ~~**`InternalService.repo.db` 접근**: `InventoryRepositoryInterface`에는 `db` 속성이 선언되어 있지 않음. 구현체(`InventoryRepository`)만 안전하게 받을 수 있으며, `# type: ignore[attr-defined]` 주석으로 mypy 경고 억제. 향후 `ScanRepository` 분리 시 해소.~~ **해결됨** — `ScanRepository` + `ScanRepositoryInterface`(6 메서드)를 분리하여 `InternalService`는 `(inventory_repo, scan_repo)` 두 인터페이스를 주입. `repo.db` 직접 접근과 `# type: ignore` 주석 모두 제거.
- **Service write 메서드의 `self.repo.session.commit()` / `self.admin_repo.session.commit()`**: `session`은 repo 구현체 속성이라 인터페이스 타입 기준 mypy 경고 발생. 런타임은 정상. 트랜잭션 경계를 service 외부(deps/UoW 패턴)로 이전하면 깔끔히 해소됨.
- **`app.state` 미연결 503**: 이전 `RuntimeError("MongoDB가 아직 연결되지 않았습니다")` → 라우터에서 500이 발생했으나, 신규 deps에서는 `HTTPException(503)`으로 명확히 매핑. lifespan이 부분 실패해도 클라이언트가 의미 있는 코드를 받을 수 있음.

**검증 결과 (실제 venv + uvicorn)**
- 임시 venv(`/tmp/venv-backend`)에 pip 부트스트랩 후 `requirements.txt` 전량 설치하여 실제 부팅 확인.
- `uvicorn app.main:app` 정상 기동, OpenAPI 45 paths 노출.
- `GET /` (health) → 200, `GET /docs` → 200 (Swagger UI), `GET /api/v1/inventory/stock` (no token) → 401 (JWT 가드 정상).
- `POST /api/v1/auth/login` → 500 (로컬에 MySQL 미기동 — 코드 결함이 아닌 환경 이슈. lifespan → app.state.mysql_session_factory → repo까지 정상 연결됨 확인).
- 정적 검증: 63 파일 AST 파싱 0에러, 프로젝트 내부 cross-module import 0에러.
- 인터페이스 ↔ 구현체 메서드 1:1 매칭: repository(7쌍 합계 68 메서드) + service(9쌍 합계 48 메서드) 모두 누락·extra 없음.
- `# type: ignore` 잔존: 0건.

**최종 파일 수**
- 총 63 `.py` 파일 (Step 7 종료 시점 44 파일 → +19: repository 인터페이스 7 + service 인터페이스 9 + interfaces/__init__.py 2 + ScanRepository 1)
- 라우트 53개 등록 (헬스 1 + Mounted endpoints, GET·POST·PATCH·DELETE 메서드 분포 포함)