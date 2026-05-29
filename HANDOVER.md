# AURA — 인수인계 빠른 시작

처음 받은 분이 zip을 풀고 5–10분 안에 시스템을 띄우고, 어떤 테스트가 살아 있는지 파악하기 위한 단일 진입점 문서입니다.
저장소 overview와 상세 문서 인덱스는 [`README.md`](README.md) 를 참고하세요.

---

## 1. 시스템 한눈에

AI 카메라가 선반 접근을 감지해 재고 변화를 자동 추적하고 유통기한(FEFO)을 관리하는 시스템.

```
[고정 카메라] ──▶ [action_recognition (YOLO+Pose)] ──▶ [DCA] ──▶ [SSS]
                                                          │
                                                          ▼
[Plotter (CoreXY + Z + 카메라)] ◀── MQTT ── [DCA] ── HTTP ──▶ [Backend]
                                                                   │
                                                                   ├─▶ MongoDB / MySQL / Redis
                                                                   └─▶ Socket.io ──▶ [Frontend Dashboard]
```

| 컴포넌트 | 위치 | 역할 |
|---|---|---|
| Backend | `backend/` | FastAPI · MongoDB · MySQL · Redis · Socket.io · S3 |
| Frontend | `frontend/` | Vite + vanilla JS 대시보드 |
| DCA | `edge/device_control_api/` | 플로터 제어 + AI ↔ BE 중계 (MQTT + HTTP) |
| Action Recognition | `action_recognition/` | 사람 감지·접근 인식·행동 분석 (YOLO + MediaPipe + VLM) |
| Plotter ROS2 | `edge/plotter_ws/` | CoreXY + Z 서보 + 카메라 + MQTT |
| Analysis Server (SSS) | 외부 enterprise | 박스 barcode/expiry OCR (인수자 자체 구현 가능 — `analysis_server/README.md` 참고) |

---

## 2. Prerequisites

| 항목 | 권장 버전 | 비고 |
|---|---|---|
| Docker | 24+ | 운영 EC2 배포 기본 |
| docker compose | v2 | `docker compose` (구 `docker-compose` 아님) |
| Python | 3.11 | action_recognition · e2e · backend 로컬 개발 시 |
| Node.js | 20+ | frontend 로컬 개발 시 |
| (선택) GPU | NVIDIA + CUDA 12.1+ | action_recognition VLM (없으면 CPU fallback, 매우 느림) |
| (선택) Jetson Orin | Humble ROS 2 | 실 플로터 운용 시 |

운영 가정: Ubuntu 22.04 + Docker. 로컬 검증은 Windows/macOS/Linux 모두 가능.

---

## 3. 5분 빠른 시작 (Docker Compose)

`.env` 셋팅 → 컨테이너 기동까지 한 번에.

### 3-1. clone + 위치 이동

```bash
git clone <your-git-host>/<your-repo>.git
cd <your-repo>
```

### 3-2. `.env` 작성

`.env.example` 들을 참고해 운영 `.env` 한 개를 만든다. 운영 EC2 가정 경로: `/home/ubuntu/app/.env`.

최소 필수 항목:

```dotenv
# DB
MYSQL_ROOT_PASSWORD=<strong-password>
MYSQL_DATABASE=aura
MYSQL_USER=aura
MYSQL_PASSWORD=<aura-password>
MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=<mongo-password>

# Backend
JWT_SECRET=<openssl rand -hex 32>
JWT_ALGORITHM=HS256

# MQTT (운영 시 반드시 명시 — 빈 값이면 익명 연결 시도, require_auth 브로커는 거절)
MQTT_USERNAME=<broker-user>
MQTT_PASSWORD=<broker-password>

# AWS S3 (스캔 이미지 저장)
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_S3_BUCKET_NAME=<your-bucket>
AWS_REGION=ap-northeast-2

# SSS (외부 분석 서버) — 없으면 stub 모드
SSS_BASE_URL=<sss-endpoint>
SSS_DEMO_STUB=true   # 외부 SSS 없을 때 mock 동작
BE_DEMO_STUB=false   # 운영은 false
```

상세 항목은 [`exec/porting_manual.md`](exec/porting_manual.md) §2 참조.

### 3-3. MongoDB keyfile 생성 (Replica Set 필수)

```bash
openssl rand -base64 756 | sudo tee /home/ubuntu/app/mongodb-keyfile > /dev/null
sudo chmod 400 /home/ubuntu/app/mongodb-keyfile
sudo chown 999:999 /home/ubuntu/app/mongodb-keyfile
```

### 3-4. nginx + mosquitto 설정 복사

```bash
sudo mkdir -p /home/ubuntu/app/nginx /home/ubuntu/app/mosquitto
sudo cp infra/nginx/default.conf /home/ubuntu/app/nginx/
sudo cp infra/mosquitto/mosquitto.conf /home/ubuntu/app/mosquitto/
```

### 3-5. 기동

```bash
sudo docker compose up -d --build
sudo docker compose ps
```

순서는 의존성 자동: mongodb·mysql·redis·mosquitto → backend → device_control → nginx.

### 3-6. 로컬 검증 (개발 노트북)

운영 compose 는 EC2 절대경로(`/home/ubuntu/app/.env`)에 의존해서 로컬에서 그대로 안 돈다.
**인프라 4개만 로컬에서 띄우는** self-contained compose 가 있다:

```bash
docker compose -f infra/docker-compose.local.yml up -d
```

backend / device_control / frontend 는 호스트에서 venv·npm 으로 직접 실행 (아래 §5).

---

## 4. 서비스 접근 URL

| 서비스 | 운영 (EC2 + nginx) | 로컬 (docker-compose.local + 호스트 실행) |
|---|---|---|
| Frontend 대시보드 | `https://<your-domain>` | `http://localhost:3000` (vite dev) |
| Backend Swagger | `https://<your-domain>/api/v1/docs` | `http://localhost:8000/api/v1/docs` |
| DCA | (외부 노출 8001) `http://<your-domain>:8001` | `http://localhost:8001` |
| MQTT (Mosquitto) | TCP 1883 | TCP 127.0.0.1:1883 |
| MongoDB | 내부만 (27017) | 127.0.0.1:27017 |
| MySQL | 내부만 (3306) | 127.0.0.1:3306 |

초기 admin 계정은 시드 (`infra/mysql/init/02_data.sql`) 에 명시. 비밀번호는 시드에서 설정.

---

## 5. 로컬 개발 — 컴포넌트별 실행

### Backend (Python 3.11 + FastAPI)

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate          # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # 후 직접 편집
uvicorn app.main:socket_app --host 0.0.0.0 --port 8000 --reload
```

### Frontend (Node 20+ + Vite)

```bash
cd frontend
npm install
cp .env.example .env              # 후 직접 편집
npm run dev                       # http://localhost:3000
```

### Device Control API (Python 3.11 + FastAPI)

```bash
cd edge/device_control_api
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

### Action Recognition (Python 3.11 + GPU 권장)

상세는 [`docs/action_recognition/01_quick_start.md`](docs/action_recognition/01_quick_start.md). 요지:

```bash
cd action_recognition
py -3.11 -m venv venv             # Windows
.\venv\Scripts\activate
pip install -r requirements.txt
hf auth login                     # Hugging Face gated model (Cosmos-Reason2-2B)
cp .env.example .env              # ENABLE_DEVICE_CONTROL_API=false 권장 (로컬 단독)
python main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames
```

### Plotter ROS 2 워크스페이스

Jetson Orin Nano + Ubuntu 22.04 + ROS 2 Humble 환경 전용. 상세는 [`docs/edge/build_manual.md`](docs/edge/build_manual.md).

---

## 6. 테스트 — 어떤 게 살아 있는지

본 저장소의 회귀 테스트 현황을 솔직히 정리.

### 6-1. DCA 단위 테스트 (pytest)

```bash
cd edge/device_control_api
pytest tests/
```

| 파일 | 검증 항목 |
|---|---|
| `tests/test_queue_service_abort.py` | 인원 감지(PLOTTER_ENTER) 시 in-flight scan abort |
| `tests/test_scan_planner.py` | TSP planner (Held-Karp DP) optimal 순서 산출 |

### 6-2. AI 평가 (ground truth 기반)

```bash
cd action_recognition
pytest evaluation
```

118 cases. 단위 테스트 + 평가 스크립트 + ground truth CSV 7종 (`ground_truth_baseline`, `ground_truth_events`, `ground_truth_long_run`, …) 으로 final event 정확도 측정.

상세는 [`docs/action_recognition/07_evaluation_guide.md`](docs/action_recognition/07_evaluation_guide.md).

### 6-3. E2E (Playwright + pytest-playwright)

운영 환경에서 시연 흐름 회귀.

```bash
cd e2e
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
pytest                            # 전체
pytest -m smoke                   # smoke만
pytest --base-url=http://localhost      # 로컬 검증
```

| 파일 | 흐름 |
|---|---|
| `tests/test_01_login.py` | 로그인 |
| `tests/test_02_inventory_adjust_alert.py` | 재고 조정 → 알림 자동 발생 |
| `tests/test_03_inbound_alert_close.py` | 입고 등록 → 알림 자동 close |
| `tests/test_04_validity_filter.py` | 유통기한 필터 |
| `tests/test_05_last_scan_section.py` | 섹션 상세 Last Scan |

### 6-4. **테스트가 부재한 영역** (인수자 후속 작업 권장)

| 영역 | 상태 |
|---|---|
| **Backend** | tests/ 디렉토리 없음. 단위 테스트 0건. 인수자 추가 필요. |
| **Frontend** | `package.json` 에 test script 없음. 단위·컴포넌트 테스트 0건. E2E 만으로 회귀 안전망. |

자세한 후속 정리 항목은 [`docs/project/refactoring_backlog.md`](docs/project/refactoring_backlog.md) §B5 참고.

---

## 7. 자주 발생하는 문제

| 증상 | 원인 후보 | 대응 |
|---|---|---|
| `docker compose up` 후 backend unhealthy | `.env` 누락 (`MYSQL_ROOT_PASSWORD`, `JWT_SECRET`) | `sudo docker logs backend --tail 30` 확인 → `.env` 보강 |
| MongoDB Change Stream 안 됨 | Replica Set 미초기화 | `infra/mongodb/init-replica.js` 가 컨테이너 최초 부팅 시 자동 실행. volume 삭제 후 재기동 시 다시 적용 |
| 한글 시드 mojibake | MySQL 시드를 latin-1 클라이언트로 적재 | 적재 시 `--default-character-set=utf8mb4` 명시 ([`exec/porting_manual.md`](exec/porting_manual.md) §4-2) |
| MQTT timeout | MQTT_USERNAME/PASSWORD 비어 있는데 broker 가 require_auth | `.env` 의 MQTT credential 명시 |
| Backend 시작 시 `JWT_SECRET must be set when DEBUG=False` | 운영 환경에 JWT_SECRET 누락 | `.env` 에 `JWT_SECRET=<openssl rand -hex 32>` |
| action_recognition VLM 로드 실패 | Hugging Face gated 미승인 또는 미로그인 | `hf auth login` + `nvidia/Cosmos-Reason2-2B` access request 승인 |
| DCA `SSS connection refused` | 외부 SSS 가용 안 함 | `.env` 의 `SSS_DEMO_STUB=true` 로 mock 모드 사용 |

운영 환경 상세 트러블슈팅은 [`exec/porting_manual.md`](exec/porting_manual.md) §10 참고.

---

## 8. 인수자 후속 작업 (우선순위 정리)

코드 리뷰에서 식별된 후속 리팩토링 항목은 [`docs/project/refactoring_backlog.md`](docs/project/refactoring_backlog.md) 에 정리되어 있습니다. 핵심 P1:

1. **DCA `config.py` module-level env 평가 제거** — `main.py` 의 `# noqa: E402` 무더기 root cause
2. **DCA `TimeoutError` 전역 핸들러 좁히기** — builtin TimeoutError catch 가 너무 넓음
3. **DCA `MotionService._handle_section_finish` public 노출** — 캡슐화 위반
4. **Backend / Frontend 단위 테스트 신설** (P2 — 회귀 안전망 우선)
5. **`scan_queue.py` 533 LOC 함수 분할** (P2 — 테스트 우선 후 진행)

---

## 9. 더 자세한 문서

| 알고 싶은 것 | 위치 |
|---|---|
| 인수인계 가이드 (5분 오리엔테이션 + 코드 워크스루) | [`docs/project/06_handover_guide.md`](docs/project/06_handover_guide.md) |
| 시스템 아키텍처 도식 | [`docs/diagrams/system_architecture.md`](docs/diagrams/system_architecture.md) |
| 스캔 E2E 시퀀스 | [`docs/diagrams/scan_e2e_sequence.md`](docs/diagrams/scan_e2e_sequence.md) |
| ERD (MySQL + MongoDB) | [`docs/diagrams/erd.md`](docs/diagrams/erd.md) |
| API 명세 (Backend REST · DCA · MQTT · SSS) | [`docs/api/`](docs/api/) |
| BE 구조 | [`docs/project/02_backend_structure.md`](docs/project/02_backend_structure.md) |
| DB 스키마 | [`docs/project/03_db_schema.md`](docs/project/03_db_schema.md) |
| 인프라 구성 | [`docs/project/05_infrastructure.md`](docs/project/05_infrastructure.md) |
| 빌드·배포 매뉴얼 | [`exec/porting_manual.md`](exec/porting_manual.md) |
| Docker 외 native 배포 | [`exec/RUNBOOK_NATIVE.md`](exec/RUNBOOK_NATIVE.md) |
| 시연 시나리오 | [`exec/demo_scenario.md`](exec/demo_scenario.md) |
| Action Recognition (AI) | [`docs/action_recognition/00_AI_README.md`](docs/action_recognition/00_AI_README.md) |
| Plotter 빌드 가이드 (ROS 2 + ESP32) | [`docs/edge/build_manual.md`](docs/edge/build_manual.md) |
| Frontend 매뉴얼 (role 별) | [`docs/frontend/manual/`](docs/frontend/manual/) |
| 후속 리팩토링 backlog | [`docs/project/refactoring_backlog.md`](docs/project/refactoring_backlog.md) |
