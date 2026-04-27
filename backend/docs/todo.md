# Claude Code 작업 지시서 — 백엔드 개발 환경 초기 구성
> Jira: S14P31S302-243 [BE] 백엔드 개발 환경 초기 구성  
> 브랜치: develop/be  
> 작업 범위: FastAPI 초기 세팅, 폴더 스켈레톤, requirements.txt, Dockerfile

---

## 프로젝트 개요

AI 비전 기반 지능형 재고 자율 운영 시스템.  
천장 고정 카메라(YOLO)로 사람의 Zone 진입을 감지하고, 플로터 카메라(Raspberry Pi)가 선반을 촬영하여 OCR로 유통기한을 인식하고 재고를 자동 관리하는 시스템.

---

## 기술 스택

```
언어/프레임워크  Python 3.11, FastAPI (Async)
아키텍처        Hexagonal Architecture (Ports & Adapters)
DB             MongoDB (이벤트·재고), MySQL 8 (집계·발주 이력), Redis (구역 캐시·중복 이벤트 방지)
통신            MQTT / Mosquitto (PC ↔ Raspberry Pi), Socket.io (서버 → 대시보드 실시간 Push)
인프라          AWS EC2, AWS S3, Docker
```

---

## 현재 상태

```
backend/
  docs/
    erd_mysql_v3_20260421.html
    mongodb_collections_v3_20260421.docx
```

docs 폴더만 존재. FastAPI 프로젝트 구조 없음.

---

## 작업 목표

아래 폴더 구조를 생성하고 각 파일의 기본 내용을 작성한다.

---

## 목표 폴더 구조

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                         # FastAPI 앱 진입점
│   │
│   ├── domain/                         # 도메인 레이어 (순수 비즈니스 로직)
│   │   ├── __init__.py
│   │   ├── inventory/                  # 재고 도메인
│   │   │   ├── __init__.py
│   │   │   ├── models.py               # 도메인 모델 (Pydantic BaseModel)
│   │   │   ├── schemas.py              # 요청/응답 스키마
│   │   │   └── ports.py                # 인터페이스 (ABC)
│   │   ├── expiry/                     # 유통기한 도메인
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── schemas.py
│   │   │   └── ports.py
│   │   ├── operation/                  # 운영 인텔리전스 도메인
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── schemas.py
│   │   │   └── ports.py
│   │   └── account/                    # 계정 관리 도메인
│   │       ├── __init__.py
│   │       ├── models.py
│   │       ├── schemas.py
│   │       └── ports.py
│   │
│   ├── application/                    # 유스케이스 레이어
│   │   ├── __init__.py
│   │   ├── inventory/
│   │   │   ├── __init__.py
│   │   │   └── service.py
│   │   ├── expiry/
│   │   │   ├── __init__.py
│   │   │   └── service.py
│   │   ├── operation/
│   │   │   ├── __init__.py
│   │   │   └── service.py
│   │   └── account/
│   │       ├── __init__.py
│   │       └── service.py
│   │
│   ├── infrastructure/                 # 인프라 레이어 (DB, 외부 연동)
│   │   ├── __init__.py
│   │   ├── database/
│   │   │   ├── __init__.py
│   │   │   ├── mongodb.py              # MongoDB 연결
│   │   │   ├── mysql.py                # MySQL 연결
│   │   │   └── redis.py                # Redis 연결
│   │   ├── repositories/               # DB 어댑터
│   │   │   ├── __init__.py
│   │   │   ├── inventory_repo.py
│   │   │   ├── expiry_repo.py
│   │   │   ├── operation_repo.py
│   │   │   └── account_repo.py
│   │   └── mqtt/
│   │       ├── __init__.py
│   │       └── client.py               # MQTT 클라이언트
│   │
│   └── api/                            # API 레이어 (FastAPI 라우터)
│       ├── __init__.py
│       ├── deps.py                     # 의존성 주입
│       └── v1/
│           ├── __init__.py
│           ├── router.py               # 전체 라우터 등록
│           ├── inventory.py            # 재고 API
│           ├── expiry.py               # 유통기한 API
│           ├── operation.py            # 운영 통계 API
│           └── account.py             # 계정 API
│
├── tests/
│   ├── __init__.py
│   └── test_main.py
│
├── docs/                               # 기존 문서 폴더 유지
│   ├── erd_mysql_v3_20260421.html
│   └── mongodb_collections_v3_20260421.docx
│
├── .env.example                        # 환경변수 예시
├── .gitignore
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## 각 파일 작성 지침

### main.py
```
- FastAPI 앱 생성
- CORS 미들웨어 설정 (개발 환경 기준 전체 허용)
- v1 라우터 등록 (/api/v1)
- 헬스체크 엔드포인트 추가 (GET /)
- lifespan 이벤트로 DB 연결/해제 처리
```

### domain/*/models.py
```
- Pydantic BaseModel 기반 도메인 모델
- 실제 구현 내용은 비워두고 TODO 주석으로 표시
- 예: class SKU(BaseModel): ...
```

### domain/*/ports.py
```
- ABC(Abstract Base Class) 기반 인터페이스 정의
- 실제 구현은 infrastructure/repositories에서 담당
- 예: class InventoryRepository(ABC): ...
```

### infrastructure/database/mongodb.py
```
- motor (AsyncIOMotorClient) 사용
- 환경변수에서 MONGODB_URL 읽기
- get_database() 함수 제공
```

### infrastructure/database/mysql.py
```
- SQLAlchemy async 사용
- 환경변수에서 MYSQL_URL 읽기
- get_session() 함수 제공
```

### infrastructure/database/redis.py
```
- aioredis 사용
- 환경변수에서 REDIS_URL 읽기
- get_redis() 함수 제공
```

### api/v1/router.py
```
- 각 도메인 라우터를 prefix와 tags로 등록
- /inventory, /expiry, /operation, /account
```

### .env.example
```
# DB
MONGODB_URL=mongodb://localhost:27017
MYSQL_URL=mysql+aiomysql://user:password@localhost:3306/inventory
REDIS_URL=redis://localhost:6379

# JWT
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# MQTT
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883

# AWS
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_S3_BUCKET_NAME=
AWS_REGION=ap-northeast-2
```

### requirements.txt
```
# Web Framework
fastapi
uvicorn[standard]

# DB
motor                   # MongoDB async
sqlalchemy[asyncio]     # MySQL ORM
aiomysql                # MySQL async driver
aioredis                # Redis async

# Auth
python-jose[cryptography]   # JWT
passlib[bcrypt]             # 비밀번호 해싱

# MQTT
paho-mqtt

# AWS
boto3

# Utils
python-dotenv
pydantic-settings

# Dev
pytest
pytest-asyncio
httpx
```

### Dockerfile
```
- Python 3.11 slim 베이스 이미지
- 작업 디렉토리 /app
- requirements.txt 먼저 복사 후 설치 (레이어 캐시 활용)
- 소스 코드 복사
- uvicorn으로 실행 (포트 8000)
- 개발용 --reload 옵션 포함 (운영 시 제거)
```

### README.md
```
- 프로젝트 개요 (1~2줄)
- 로컬 실행 방법
  1. 가상환경 생성 및 활성화
  2. pip install -r requirements.txt
  3. .env.example → .env 복사 후 값 입력
  4. uvicorn app.main:app --reload
- Docker 실행 방법
- 환경변수 설명 테이블
```

---

## 작업 완료 기준

```
[ ] backend/ 하위 전체 폴더 구조 생성
[ ] main.py 실행 시 FastAPI 앱 정상 구동
[ ] GET / 헬스체크 엔드포인트 응답 확인
[ ] 각 도메인 라우터 등록 확인 (/api/v1/inventory 등)
[ ] requirements.txt 설치 오류 없음
[ ] Dockerfile 빌드 성공
[ ] .env.example 작성 완료
[ ] README.md 작성 완료
```

---

## 주의사항

```
1. 실제 DB 연결 로직은 환경변수 기반으로 작성하되
   연결 실패 시 앱이 죽지 않도록 예외 처리

2. 각 도메인 서비스/레포지토리는 스켈레톤(빈 구조)만 작성
   실제 구현은 이후 도메인별 티켓에서 진행

3. Hexagonal Architecture 원칙
   domain → application → infrastructure 방향으로만 의존
   역방향 의존 금지 (infrastructure가 domain을 import하는 건 OK,
   domain이 infrastructure를 import하는 건 금지)

4. 모든 파일에 한국어 주석으로 역할 설명 추가
```