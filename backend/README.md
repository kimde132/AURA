# Smart Inventory Backend

AI 비전 기반 지능형 재고 자율 운영 시스템의 FastAPI 백엔드.
천장 카메라(YOLO) 진입 감지 + 플로터 카메라(Raspberry Pi) OCR 유통기한 인식을 기반으로
재고를 자동 관리한다.

## 사전 요구사항

- Python 3.11+
- 외부 인프라(MongoDB / MySQL / Redis / Mosquitto)는 docker-compose 또는 로컬 설치로 준비
  - DB가 떠있지 않아도 앱은 기동된다(연결 실패는 lifespan에서 격리). 단 실제 API 호출은 실패함.

## 로컬 실행

```bash
# 1. 가상환경 생성 및 활성화
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1

# 2. 의존성 설치
pip install --upgrade pip
pip install -r requirements.txt

# 3. .env.example → .env 복사 후 값 입력
cp .env.example .env

# 4. 앱 실행 (개발 모드, 자동 리로드)
uvicorn app.main:app --reload
```

기동 후 확인:
- 헬스체크: `GET http://localhost:8000/`
- API 문서: `http://localhost:8000/docs` (Swagger UI)
- v1 라우터: `/api/v1/inventory`, `/api/v1/expiry`, `/api/v1/operation`, `/api/v1/account`

## 환경변수

`.env.example`을 그대로 복사하면 로컬에서 동작한다. 핵심 변수:

| 그룹 | 변수 | 비고 |
|---|---|---|
| MongoDB | `MONGO_INITDB_ROOT_USERNAME`, `MONGO_INITDB_ROOT_PASSWORD`, `MONGODB_HOST`, `MONGODB_PORT`, `MONGODB_DATABASE` | docker 배포 시 호스트는 `mongodb` |
| MySQL | `MYSQL_USER`, `MYSQL_ROOT_PASSWORD`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE` | docker 배포 시 호스트는 `mysql` |
| Redis | `REDIS_HOST`, `REDIS_PORT` | docker 배포 시 호스트는 `redis` |
| JWT | `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRE` | |
| MQTT | `MQTT_BROKER_HOST`, `MQTT_BROKER_PORT` | docker 배포 시 호스트는 `mosquitto` |
| AWS | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_BUCKET_NAME`, `AWS_REGION` | |

> 비밀번호 등은 EC2 `.env`로 오버라이드되어 같은 변수명을 docker-compose의 DB 컨테이너와 공유한다. SSOT(단일 진실 원천) 원칙.
> test3