# 로컬 셋업 매뉴얼 — venv · 설치 · 구동

> 운영 EC2 없이 노트북에서 풀스택을 띄워 시연 v2·디지털 트윈·E2E 모두 검증하는 절차.
> 통합 작업(`chore/post-demo-consolidation`) 결과물 검증용. 작성일 2026-05-22.

## 검증 상태 (2026-05-22 Windows 환경 실측)

| 섹션 | 상태 | 비고 |
|---|---|---|
| §3-1 env.local + keyfile | ✅ | `bash infra/setup.sh` 또는 PowerShell 수동 |
| §3-2 docker compose up | ⚠️ | Docker Desktop ON + `bash infra/up.sh` (또는 `-f infra/docker-compose.local.yml` 옵션 필수). ❌ `docker compose up -d` 단독은 루트 운영 compose 사용 → `/home/ubuntu/app/.env not found` fail |
| §3-3 mongo/mysql 검증 | ⚠️ | §3-2 의존 |
| §4 backend venv | ✅ | 60+ 패키지 설치 정상 (단 `PYTHONUTF8=1` 필수) |
| §5 DCA venv | ✅ | 40 패키지 설치 정상 |
| §6 frontend npm install + build | ✅ | 65 패키지 + 빌드 통과 (10.8s, `SimPage` 500 KB chunk) |
| §7 vision venv | 🟡 미실측 | 큰 의존성(torch, mediapipe) — 시간 큼 |
| §8 tools venv | ✅ 기검증 | pymupdf + cascadio + trimesh |
| §9 e2e venv + pytest collect | ✅ | 8 test collected, syntax OK. `playwright install chromium` 별도 |

## ⚠️ 가장 자주 막히는 함정 (먼저 읽기)

### 함정 1 — conda/miniforge Python으로 venv 생성

PATH 앞에 conda/miniforge3가 있으면 `python -m venv venv` 명령이 **conda Python으로 venv를 생성**한다.
이러면 venv를 활성화해도 `sys.executable` 은 conda Python을 가리키고, `pydantic-core` 같은 native binary 패키지에서 `ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'` 가 발생한다.

**진단**:

```bash
cat backend/venv/pyvenv.cfg
# home = ...miniforge3... 또는 ...anaconda3...   ← ❌ 이러면 재생성 필요
# home = ...Programs\Python\Python311            ← ✅ 정상
```

**예방** — venv 생성 시 시스템 Python 3.11 **절대경로** 사용:

```bash
# Windows (system Python 3.11 설치 가정)
"/c/Users/<USER>/AppData/Local/Programs/Python/Python311/python" -m venv venv

# 또는 py launcher 사용 + PATH 변경
py -3.11 -m venv venv      # 단 py 가 conda 우선이면 안 됨. py -0p 로 목록 확인.
```

### 함정 2 — conda base 자동 활성 (`(venv) (base)` 동시 표시)

```bash
conda deactivate              # 즉시 비활성
conda config --set auto_activate_base false   # 영구 끄기
```

### 함정 3 — `docker compose up` 단독 호출

루트 `docker-compose.yml` 은 EC2 절대경로 의존. **반드시** `bash infra/up.sh` 또는 `-f infra/docker-compose.local.yml` 명시.

### 함정 4 — `mysql:8` tag = 8.4 + aiomysql 호환 안 됨

`mysql:8` (또는 `mysql:latest`) 는 최신 minor 인 8.4 를 가져옴. `aiomysql 0.3.2 + pymysql 1.2.0` 의 caching_sha2 구현이 8.4 새 protocol 과 호환 안 돼 "Access denied" 로 fail.

**예방** — `infra/docker-compose.local.yml` 에 이미 `image: mysql:8.0` + `command: --default-authentication-plugin=mysql_native_password` 적용됨. 이전 mysql 8.4 volume 잔존 시 `bash infra/down.sh -v` + `docker volume rm aura-local_mysql_data` 로 강제 삭제.

### 함정 5 — backend 의 `MYSQL_PASSWORD` 누락

`backend/app/core/config.py` 는 `MYSQL_URL` 빌드에 `MYSQL_USER + MYSQL_PASSWORD` 를 사용 (NOT `MYSQL_ROOT_PASSWORD`). `backend/.env` 에 `MYSQL_PASSWORD` 가 빠지면 default(`aura_pass`) 사용 → mysql 의 실제 user 비밀번호와 mismatch → "Access denied".

**예방** — `backend/.env` 에 `MYSQL_USER=root` + `MYSQL_PASSWORD=local_dev_pw` (infra/.env.local 의 `MYSQL_ROOT_PASSWORD` 와 동일 값) 둘 다 명시.

### 함정 6 — mysql root 가 외부(`172.18.0.1`) 에서 접근 거부

`mysql:8` default 는 `root@localhost` 만 생성. host 의 backend 가 docker bridge 통해 외부 IP 로 접속 시 거부. `infra/.env.local` 에 `MYSQL_ROOT_HOST=%` 추가 + volume reset.

---

## 0. 전제

| 도구 | 버전 | 비고 |
|---|---|---|
| Git | 최신 | gitlab.com/s14-final/S14P31S302 |
| Python | **3.11.x** | 모든 venv 공통 |
| Node.js | 20.x LTS | FE dev / 빌드 |
| Docker Desktop | 최신 | infra(mongo·mysql·redis·mosquitto·backend·dca) |
| (선택) `playwright` 브라우저 | chromium | E2E 테스트 시 |

운영체제 별 PATH 가정:
- Windows: PowerShell + Git Bash 혼용 (본 문서 명령은 양쪽 호환 가능 한 쪽으로 표기)
- Linux/macOS: bash

## 1. Clone + 브랜치

```bash
git clone https://lab.ssafy.com/s14-final/S14P31S302.git
cd S14P31S302
git checkout chore/post-demo-consolidation     # 통합 작업 결과물
```

또는 freeze 본을 그대로 재현:

```bash
git checkout release/demo-2026-05-22           # 또는 demo-frozen-2026-05-22 tag
```

## 2. 디렉토리 한눈에

```
backend/                  # FastAPI 백엔드 (Python)
frontend/                 # Vite + Vanilla JS (Node)
edge/
  ├── device_control_api/ # DCA (Python)
  └── plotter_ws/         # ROS2 (별도 시스템, 로컬 검증 외)
action_recognition/       # AI/비전 (Python)
infra/                    # Docker compose 보조 파일 (mongo init, nginx 등)
exec/                     # 시연·제출 자료 (db_dumps, infra-frozen)
docs/                     # cross-cutting docs
tools/                    # 유틸 (PDF render, STEP CAD 추출 — Python)
e2e/                      # Playwright E2E (Python)
```

## 3. 인프라 (Docker) — 가장 먼저

> ⚠️ **루트 `docker-compose.yml` 은 운영 EC2 전용** — `/home/ubuntu/app/.env` ·
> mongo keyfile · nginx conf · letsencrypt 등 절대경로에 의존해서 로컬에선 그대로 안 돈다.
> 로컬 노트북 검증용으로는 **`infra/docker-compose.local.yml`** 을 별도로 둠.

### 3-1. 사전 준비 (한 번만)

**가장 쉬운 방법** — wrapper 스크립트 (`infra/setup.sh` 가 .env.local + keyfile 자동 생성):

```bash
# Linux/macOS/Git Bash
bash infra/setup.sh
```

**수동 (PowerShell)**:

```powershell
Copy-Item infra\.env.local.example infra\.env.local
$bytes = New-Object byte[] 756
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
[Convert]::ToBase64String($bytes) | Set-Content -NoNewline infra\mongodb\keyfile.local
```

### 3-2. 띄우기 ⚠️ **반드시 `-f` 옵션** 또는 wrapper 사용

루트 `docker-compose.yml` 은 EC2 전용. 로컬엔 `infra/docker-compose.local.yml` 사용 필수.

**가장 쉬운 방법** — wrapper:

```bash
bash infra/up.sh                # 띄우기 + ps 자동
bash infra/down.sh              # 정지 (데이터 유지)
bash infra/down.sh -v           # 정지 + 데이터 삭제 (재시드)
```

**수동** — `-f` 옵션 꼭 붙이기:

```bash
docker compose -f infra/docker-compose.local.yml up -d
docker compose -f infra/docker-compose.local.yml ps
```

❌ **틀린 명령** (루트 compose 사용돼서 EC2 경로 fail):

```bash
docker compose up -d mongodb mysql redis mosquitto   # ← /home/ubuntu/app/.env not found
```

- `aura-local-mongo`     : `localhost:27017`  (replica set rs0, Change Stream 활성)
- `aura-local-mysql`     : `localhost:3306`
- `aura-local-redis`     : `localhost:6379`
- `aura-local-mosquitto` : `localhost:1883` (+ 9001 WebSocket)

mongo init 스크립트(`init-replica.js` + `init-data.js`)가 최초 부팅 시 자동 실행.
mysql init은 `infra/mysql/init/*.sql` 자동 적재.

### 3-3. 검증

```bash
# mongo
docker compose -f infra/docker-compose.local.yml exec mongodb \
  mongosh aura --quiet -u admin -p local_dev_pw --authenticationDatabase admin \
  --eval 'db.batches.countDocuments()'
# → 시드 batches 18 docs

# mysql
docker compose -f infra/docker-compose.local.yml exec mysql \
  mysql -uroot -plocal_dev_pw aura -e 'SELECT COUNT(*) FROM users;'
# → 시드 users 다수
```

### 3-4. 다시 시드

```bash
# wrapper
bash infra/down.sh -v && bash infra/up.sh

# 또는 수동
docker compose -f infra/docker-compose.local.yml down -v
docker compose -f infra/docker-compose.local.yml up -d
```

## 4. Backend (venv)

> ⚠️ **Windows 사용자**: 모든 Python 단계에 `PYTHONUTF8=1` 또는 `python -X utf8` 적용.
> requirements.txt의 한글 주석을 pip이 기본 cp949 로 디코드하다 `UnicodeDecodeError`.
> 본 매뉴얼은 Git Bash 기준 `PYTHONUTF8=1` 표기. PowerShell 사용 시 `$env:PYTHONUTF8="1"`.

```bash
cd backend

# venv 생성 — 시스템 Python 3.11 절대경로 권장 (conda 충돌 회피, 함정 1 참고)
"/c/Users/<USER>/AppData/Local/Programs/Python/Python311/python" -m venv venv
# 또는 (PATH가 system Python 우선이라고 확신할 때만): py -3.11 -m venv venv

# 활성화
.\venv\Scripts\Activate.ps1     # Windows (PowerShell)
# source venv/Scripts/activate  # Windows (Git Bash)
# source venv/bin/activate      # Linux/macOS

# 검증 — pyvenv.cfg 의 home 이 miniforge/anaconda 가리키면 함정 1로 가서 재생성
cat venv/pyvenv.cfg | grep home

PYTHONUTF8=1 pip install --upgrade pip
PYTHONUTF8=1 pip install -r requirements.txt   # ← UTF-8 필수 (한글 주석)

cp .env.example .env
# .env에서 MONGODB_HOST=localhost, MYSQL_HOST=localhost, REDIS_HOST=localhost로
# JWT_SECRET 동일하게 채움 (32자 이상 임의 문자열)
# MONGO_INITDB_ROOT_USERNAME / MONGO_INITDB_ROOT_PASSWORD 는 infra/.env.local 과 동일하게
# MYSQL_ROOT_PASSWORD 도 infra/.env.local 과 동일하게
# BE_DEMO_STUB=true (기본 — mock 흐름 유지)

uvicorn app.main:socket_app --reload --host 0.0.0.0 --port 8000
```

> ⚠️ **`socket_app` (not `app`)** — Socket.io ASGI wrap 된 진입점.
> `app.main:app` 으로 띄우면 `/socket.io/*` 가 404 라 실시간 알림 push 안 됨.
> 운영 Dockerfile CMD 도 `app.main:socket_app` 사용.

로그에 `MongoDB`/`MySQL`/`Redis` 연결 성공 메시지 확인.

확인:

```bash
curl http://localhost:8000/api/v1/health
```

## 5. DCA — Device Control API (venv)

> ⚠️ **Windows port 충돌**: 8001 은 svchost(IIS / WSL / Hyper-V dynamic) 가
> reserve 했을 가능성 큼 (`WinError 10013`). 로컬 default 를 **8801** 로 사용.
> 운영(docker network) 은 컨테이너 내부 :8001 그대로 — 영향 없음.

```bash
cd edge/device_control_api
python -m venv venv
.\venv\Scripts\Activate.ps1     # Windows (PowerShell)
# source venv/Scripts/activate  # Windows (Git Bash)
# source venv/bin/activate      # Linux/macOS

PYTHONUTF8=1 pip install --upgrade pip
PYTHONUTF8=1 pip install -r requirements.txt   # ← UTF-8 필수 (§4 동일)

cp .env.example .env
# .env에서:
#   MQTT_BROKER_HOST=localhost (또는 mosquitto 컨테이너 IP)
#   BACKEND_URL=http://localhost:8000
#   SSS_DEMO_STUB=true (기본)
#   PLOTTER_MOCK_MODE=true ← local 에서 mosquitto/plotter 없을 때 필수.
#                            JetsonClient 가 MQTT round-trip 우회하고 canned 응답.

uvicorn app.main:app --reload --host 0.0.0.0 --port 8801
```

> Backend 의 `.env` 에 `DCA_URL=http://localhost:8801` 도 같이 둬야 backend → DCA
> 호출이 새 port 로 간다. 운영 default(`http://device_control:8001`) 와 다름.

확인:

```bash
curl http://localhost:8801/api/v1/health
```

## 6. Frontend (Node)

```bash
cd frontend
npm install
# Vite dev 서버
npm run dev
```

브라우저: `http://localhost:3000`

로컬 BE 사용 시 `frontend/vite.config.js` 의 proxy 또는 `/api` base URL 환경변수 확인 필요.
운영 endpoint 그대로 쓰려면 변경 불필요.

확인 페이지:
- `/#/login` — `admin` / `admin`
- `/#/dashboard` — 18 SKU + 알림 카드
- **`/#/sim` — 플로터 디지털 트윈** (Three.js)

## 7. Vision (venv)

> 풀스택 검증에는 vision 단독 실행 불필요 (DCA가 SSS mock 모드라 vision 없이도 흐름 동작).
> 실제 카메라 트리거 시연하려면 [`docs/action_recognition/01_quick_start.md`](../action_recognition/01_quick_start.md) 참고.

```bash
cd action_recognition
py -3.11 -m venv venv          # Windows
# python3 -m venv venv         # Linux/macOS

# activate (shell 별)
.\venv\Scripts\Activate.ps1    # Windows (PowerShell)
# source venv/Scripts/activate # Windows (Git Bash)
# source venv/bin/activate     # Linux/macOS

PYTHONUTF8=1 pip install --upgrade pip
PYTHONUTF8=1 pip install -r requirements.txt   # ← UTF-8 필수 (§4 동일)

# 모델 weight 배치
#   weights/yolox_s.pth
#   weights/pose_landmarker_full.task

cp .env.example .env
# .env에서 ENABLE_DEVICE_CONTROL_API=true (로컬 풀스택 모드)
# DEVICE_CONTROL_URL=http://localhost:8001

python main.py --source video --video-path test_videos/01_baseline.mp4 --video-mode all-frames --log-level INFO
```

## 8. Tools (venv) — PDF 렌더 / STEP CAD 추출

`tools/` 는 일회성 유틸. 풀스택 시연에 불필요. 통합 작업 검증 시만:

```bash
# 프로젝트 루트에서
python -m venv tools/venv

# activate (shell 별)
.\tools\venv\Scripts\Activate.ps1              # Windows (PowerShell)
# source tools/venv/Scripts/activate           # Windows (Git Bash)
# source tools/venv/bin/activate               # Linux/macOS

PYTHONUTF8=1 pip install -r tools/requirements.txt   # ← UTF-8 필수 (§4 동일)

# PDF → PNG 렌더 예시
tools/venv/Scripts/python tools/scripts/render_pdf.py \
  "docs/edge/Plotter/CoreXY Plotter 3D설계 정리본.pdf" tools/scratch/

# STEP CAD 부품 치수 추출
PYTHONIOENCODING=utf-8 tools/venv/Scripts/python -X utf8 tools/scripts/extract_step_dims.py
```

## 9. E2E (venv) — Playwright

```bash
cd e2e
python -m venv venv
.\venv\Scripts\Activate.ps1                    # Windows (PowerShell)
# source venv/Scripts/activate                 # Windows (Git Bash)
# source venv/bin/activate                     # Linux/macOS
PYTHONUTF8=1 pip install -r requirements.txt   # ← UTF-8 필수 (§4 동일)
playwright install chromium                    # 브라우저 binary 다운로드

cp .env.example .env
# .env에서 E2E_BASE_URL 설정
#   로컬: E2E_BASE_URL=http://localhost:3000
#   운영: E2E_BASE_URL=https://k14s302.p.ssafy.io

# smoke만
pytest -m smoke

# 전체 + headed (화면 띄우기)
pytest --headed
```

## 10. 시연 흐름 검증 (mock-on)

### 10-1. v3 narrative (multi-section TSP, 2026-05-26 기준 메인 시나리오)

0. (로컬) `/#/sim` 페이지의 **↺ 초기 상태** (v3 카드) 클릭 — backend `/api/v1/demo/v3-baseline` 호출
   → MySQL capacity_settings + sections 좌표 보정 + Mongo batches baseline + alerts close + redis dedup clear + DCA mock cycle reset 일괄
   (CLI 대안: `.\exec\demo\v3-setup-local.ps1`)
1. `/#/login` → admin / Admin1234!
2. `/#/dashboard` → 알림 0건. zone-A 타이레놀 6/6 + 판콜에이 5/6
3. `/#/sim` → **▶ 재생** (v3 시나리오, 초록 카드) → Action 1 (multi-section [1,2]) + Action 2 (single [1]) 자동
4. `/#/alerts` → 시연 종료 시 알림 2건:
   - `stock_warning` (타이레놀 3/6, Action 1)
   - `expiry_critical` (타이레놀 보충 박스 1일 남음, Action 2)
5. (선택) `/#/inventory/sku-detail?sku_id=20763000001136` → batches 5/6 + expiry=내일 batch 확인

상세: [`docs/demo/demo_scenario_v3.md`](../demo/demo_scenario_v3.md).

### 10-2. v2 narrative (단일 section, 기존 narrative — freeze 유지)

`/#/sim` → **▶ 재생** (v2 카드, 파랑) — Action 1 + Action 2 모두 section 1 만, 타이레놀 단일 SKU.

상세: [`docs/demo/demo_scenario_v2.md`](../demo/demo_scenario_v2.md).

### 10-3. 운영 EC2 시연

본 runbook 대신 [`ec2_real_mode_demo.md`](ec2_real_mode_demo.md) — `.env` 변경 + jenkins workspace 통한 컨테이너 재생성 + Action 1/2 검증 명령까지 step-by-step.

### Demo helper 스크립트 명명 (2026-05-26 통일)

패턴: `<scope>-<action>-<env>.<ext>`

| 파일 | 환경 | 용도 |
|---|---|---|
| `v2-setup-ec2.sh` / `v2-warmup-ec2.sh` / `v2-teardown-ec2.sh` | EC2 (bash) | v2 시연 baseline / mock cycle / teardown |
| `v2-replay-ec2.sh` | EC2 (bash) | v2 narrative 자동 replay (vision 없이 curl 트리거) |
| `v3-setup-local.ps1` / `v3-replay-local.ps1` | Local (PowerShell) | v3 시연 baseline / replay |
| `demo-reset-local.ps1` | Local (PowerShell) | Mongo + Redis + DCA mock 일괄 reset |
| `demo-check-alerts-ec2.sh` | EC2 (bash) | mongo batches + alerts 빠른 검증 |

## 11. mock 토글

| Env | 위치 | 효과 | default |
|---|---|---|---|
| `SSS_DEMO_STUB` | edge/device_control_api/.env | DCA → SSS HTTP 우회 mock | true |
| `BE_DEMO_STUB` | backend/.env | BE _map_sku 강제 + Last Scan mock | true |
| `PLOTTER_MOCK_MODE` | edge/device_control_api/.env | JetsonClient MQTT round-trip 우회 (local 검증용) | false |

- `SSS_DEMO_STUB` / `BE_DEMO_STUB` 둘 다 `false` → real SSS 호출 (SSS 복구 환경).
- `PLOTTER_MOCK_MODE=true` → mosquitto/plotter 없이 DCA 스캔 흐름 검증 가능. 한계: paho callback threading + T_ID 매칭은 우회됨. 운영 EC2 에선 반드시 `false`.

## 12. 정지 / 정리

```bash
# 각 venv 비활성
deactivate

# Docker
docker compose down
# (volume까지 삭제하려면 -v)
docker compose down -v

# 다음 실행 시 다시 docker compose up -d ...
```

## 13. 트러블슈팅

| 증상 | 대응 |
|---|---|
| `docker compose up` 시 mongo 컨테이너 즉시 종료 | replica set keyfile 권한 문제. [`infra/mongodb/README.md`](../../infra/mongodb/README.md) 참고 |
| backend 부팅 시 `connection refused` | docker 컨테이너 healthy 대기 (start_period 30s) 후 재시도 |
| FE에서 `/api/v1/*` 404 | vite.config.js proxy 또는 frontend/.env의 `VITE_API_BASE_URL` 확인 |
| `/#/sim` 빈 화면 | `npm install` 후 `three` 모듈 설치됐는지 확인. browser console 에러 확인 |
| Playwright `browser not found` | `playwright install chromium` 다시 실행 |
| 시드 데이터 사라짐 | `docker compose down -v` 했으면 다음 부팅 시 init-data.js 자동 재시드 |
| Korean filename 한글 깨짐 (CAD 추출 등) | `PYTHONIOENCODING=utf-8 python -X utf8 ...` 으로 실행 |
| `UnicodeDecodeError: 'cp949' codec ...` (pip install) | requirements.txt 한글 주석 때문. `PYTHONUTF8=1 pip install -r ...` (또는 PowerShell `$env:PYTHONUTF8="1"`) |
| `cp .env.example .env` (PowerShell) 명령 없음 | PowerShell: `Copy-Item .env.example .env`. Git Bash/Linux/macOS는 `cp` 사용 가능 |
| openssl 명령 없음 (Windows native PowerShell) | §3-1의 PowerShell `RandomNumberGenerator` 명령 사용 |
| `ModuleNotFoundError: No module named 'pydantic_core._pydantic_core'` | **함정 1** — venv가 conda/miniforge Python으로 생성됨. `cat venv/pyvenv.cfg` 확인 후 시스템 Python 3.11 절대경로로 venv 재생성 |
| 에러 trace에 `miniforge3/Lib/importlib` 등장 | 위와 동일 — venv base interpreter가 conda. 재생성 필요 |
| `(venv) (base)` 두 환경 동시 표시 | `conda deactivate` (즉시) + `conda config --set auto_activate_base false` (영구) |
| mongo 로그에 `permissions on /etc/mongodb/keyfile are too open` | Windows Docker Desktop이 bind mount keyfile 권한을 too open으로 노출. `infra/docker-compose.local.yml` 의 entrypoint wrapper(`install -m 400 -o mongodb`)가 컨테이너 내부에서 권한 정정. fix 미적용 환경이면 `git pull` 후 `bash infra/down.sh -v && bash infra/up.sh` |
| backend에서 `inventory_events/alerts/batches Change Stream 오류: connection closed` | mongo가 keyfile 권한 문제로 시작 못함. 위 항목 참조 + `docker logs aura-local-mongo --tail 30` 확인 |
| backend MySQL `Access denied for user 'root'@'172.18.0.1' (using password: YES)` | (1) mysql:8 default 는 root@localhost 만 → `MYSQL_ROOT_HOST=%` env 추가 (또는 즉시 `CREATE USER 'root'@'%'`). (2) **`mysql:8` tag 가 8.4 받음 — aiomysql/pymysql caching_sha2 호환 안 됨**. compose 에서 `mysql:8.0` 으로 pin (이미 적용됨). |
| backend `caching_sha2_password_auth` 에서 read_packet 실패 | (1) mysql 8.4 와 aiomysql 0.3.2 / pymysql 1.2.0 protocol mismatch → `image: mysql:8.0` 명시. (2) mysql 8.0 도 default plugin 이 caching_sha2 라 Windows docker bridge 외부 IP 환경에서 fail 가능 → compose 에 `command: --default-authentication-plugin=mysql_native_password` 추가. 즉시 fix: `ALTER USER 'root'@'%' IDENTIFIED WITH mysql_native_password BY 'local_dev_pw'; FLUSH PRIVILEGES;` |
| mongo 로그에 반복되는 `ReadConcernMajorityNotAvailableYet` / backend 가 연결되지만 Change Stream 안 됨 | replica set 미초기화 (rs.initiate 안 됨). `bash infra/up.sh` 가 자동 호출하지만 옛 버전이라면 수동: `docker exec aura-local-mongo mongosh ... --eval 'rs.initiate({_id:"rs0", members:[{_id:0, host:"localhost:27017"}]})'` |
| 시드 데이터 0건 (`db.batches.countDocuments() === 0`) | mongo:6 의 init-data.js 자동 실행이 standalone 모드라 replSet 인증 흐름에서 fail. `bash infra/up.sh` 최신 버전이 자동 처리. 수동: `docker exec -i aura-local-mongo mongosh aura ... < infra/mongodb/init-data.js` |
| uvicorn 띄울 때 `WinError 10013 액세스 권한에 의해 숨겨진 소켓에 액세스` | Windows excluded port range (svchost/IIS/WSL/Hyper-V dynamic). `netsh interface ipv4 show excludedportrange protocol=tcp` 로 확인 + 자유 port 로 변경 (예: 8001 → 8801). DCA 의 경우 backend `.env` 의 `DCA_URL` 도 같이 갱신 |
| backend log `Connection refused: http://localhost:8001` | DCA 가 8801 로 떠 있는데 backend 가 8001 로 부름. `backend/.env` 의 `DCA_URL=http://localhost:8801` 설정 + backend 재시작 |

## 14. 관련 문서

- [`README.md`](../../README.md) — 프로젝트 개요
- [`backend/README.md`](../../backend/README.md) (있다면)
- [`frontend/src/components/sim/README.md`](../../frontend/src/components/sim/README.md) — 디지털 트윈 FE
- [`docs/action_recognition/01_quick_start.md`](../action_recognition/01_quick_start.md) — action_recognition 단독
- [`docs/action_recognition/10_real_sss_walkthrough.md`](../action_recognition/10_real_sss_walkthrough.md) — mock 끄고 real SSS 시연
- [`e2e/README.md`](../../e2e/README.md) — Playwright E2E
- [`tools/README.md`](../../tools/README.md) — 유틸 venv
- [`exec/db_dumps/README.md`](../../exec/db_dumps/README.md) — DB 시드/복원
- [`exec/infra-frozen/README.md`](../../exec/infra-frozen/README.md) — freeze 인프라 재배포
- [`docs/demo/demo_scenario_v2.md`](../demo/demo_scenario_v2.md) — v2 시연 walkthrough
- [`docs/plan/plotter_digital_twin.md`](../plan/plotter_digital_twin.md) — 디지털 트윈 design
- [`docs/plan/sss_partial_result_memory.md`](../plan/sss_partial_result_memory.md) — row/col grid memory design
