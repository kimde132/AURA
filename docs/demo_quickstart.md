# AURA 데모 실행 Quick Start

> 로컬 PC에서 데모를 처음부터 끝까지 실행하는 **명령어 순서 가이드**입니다.
> 순서대로 복사-붙여넣기 하면 됩니다. 자세한 설명·문제 해결은 [`docs/runbooks/local_setup.md`](../docs/runbooks/local_setup.md) 참고.
>
> 환경: Windows + PowerShell 기준. (인프라 기동만 Git Bash 사용)

---

## 0. 필요한 것 (한 번만 설치)

| 프로그램 | 버전 | 비고 |
|---|---|---|
| Docker Desktop | 24+ | **실행 중이어야 함** (고래 아이콘 켜기) |
| Python | 3.11 | backend / DCA 실행 |
| Node.js | 20.x | frontend 실행 |
| Git Bash | - | 인프라 기동 스크립트용 |

---

## 1. 최초 1회만 — 설치 (이미 했으면 건너뛰기)

프로젝트 폴더 루트에서 실행합니다.

### 1-1. 환경설정 파일 복사

```powershell
Copy-Item infra\.env.local.example            infra\.env.local
Copy-Item backend\.env.example                 backend\.env
Copy-Item frontend\.env.example                frontend\.env
Copy-Item edge\device_control_api\.env.example edge\device_control_api\.env
```

### 1-2. MongoDB 키파일 생성 (Git Bash에서)

```bash
openssl rand -base64 756 > infra/mongodb/keyfile.local
```

### 1-3. Backend 설치

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..
```

### 1-4. DCA 설치

```powershell
cd edge\device_control_api
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\..
```

### 1-5. Frontend 설치

```powershell
cd frontend
npm install
cd ..
```

---

## 2. 매번 실행 — 서버 4개 띄우기

> 각 단계는 **별도의 터미널 창**에서 실행하고, 그 창은 계속 켜둡니다. (총 4개 창)

### 2-1. 인프라 (Git Bash 창)

```bash
bash infra/up.sh
```

> mongo / mysql / redis / mosquitto 4개 컨테이너 + 초기 데이터까지 자동 준비됩니다.
> `인프라 + Mongo 준비 완료` 메시지가 나오면 성공.

### 2-2. Backend (PowerShell 창)

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:socket_app --host 0.0.0.0 --port 8000
```

> `Application startup complete` 나오면 성공.

### 2-3. DCA (PowerShell 창)

```powershell
cd edge\device_control_api
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8801
```

> `Application startup complete` 나오면 성공.

### 2-4. Frontend (PowerShell 창)

```powershell
cd frontend
npm run dev
```

> `Local: http://localhost:3000/` 나오면 성공.

---

## 3. 접속

브라우저에서 **http://localhost:3000** 접속.

| 항목 | 값 |
|---|---|
| 아이디 | `admin` |
| 비밀번호 | `admin` |

---

## 4. 데모 재생

새 PowerShell 창에서 프로젝트 루트로 이동 후, **순서대로** 실행합니다.

### 4-1. 초기 상태로 리셋

```powershell
.\exec\demo\v3-setup-local.ps1
```

> `OK v3 setup done` 나오면 성공.

### 4-2. 데모 자동 재생

```powershell
.\exec\demo\v3-replay-local.ps1
```

> 작업자가 선반에 접근 → 재고를 꺼냄/채움 → 카메라가 스캔 → 알림 발생까지
> 자동으로 흘러갑니다. 진행되는 동안 브라우저 화면이 실시간으로 바뀝니다.

### (선택) 재생 속도 조절

발표 호흡에 맞춰 대기 시간을 줄일 수 있습니다.

```powershell
$env:DWELL_SEC=3; $env:SCAN_WAIT_SEC=45; .\exec\demo\v3-replay-local.ps1
```

> 기본값: `DWELL_SEC=6`(작업 시간), `SCAN_WAIT_SEC=90`(스캔 대기).

---

## 5. 데모를 다시 보고 싶을 때

[4-1] → [4-2] 를 다시 실행하면 깨끗한 상태에서 처음부터 재생됩니다.

---

## 6. 종료

- 각 서버 터미널 창에서 `Ctrl + C`.
- 인프라 컨테이너 정리 (Git Bash):

```bash
docker compose -f infra/docker-compose.local.yml down       # 데이터 유지
docker compose -f infra/docker-compose.local.yml down -v     # 데이터까지 삭제 (완전 초기화)
```

---

## 자주 막히는 것

| 증상 | 해결 |
|---|---|
| `docker ... Cannot connect` | Docker Desktop이 꺼져 있음. 실행 후 다시 시도. |
| Backend가 DB 접속 실패 | 인프라(2-1)가 먼저 떠 있어야 함. 순서 확인. |
| 화면은 뜨는데 일부 카드가 `HTTP 500` | DB 초기 데이터 문제. Git Bash에서 `bash infra/up.sh` 재실행. |
| 그 외 | [`docs/runbooks/local_setup.md`](../docs/runbooks/local_setup.md) "자주 막히는 함정" 절 참고. |

---

| 데모 화면별 클릭 흐름 | [`exec/demo_scenario.md`](demo_scenario.md) |
| 데모 시나리오 상세(무엇을 보여주는지) | [`docs/demo/demo_scenario_v3.md`](../docs/demo/demo_scenario_v3.md) |
