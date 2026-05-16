# onpremise/embedded/ 커밋 정책

> 어떤 파일을 git에 올리고 어떤 파일은 올리지 말아야 하는지 정리한 문서.
> 운영 매뉴얼은 `README.md`, 본 문서는 트래킹 규칙만 다룬다.

---

## TL;DR

| 영역 | 트래킹? | 비고 |
|---|---|---|
| `onpremise/embedded/README.md`, `CONTRIBUTING.md` | ✅ | 본 문서 포함 |
| `onpremise/embedded/docs/**` | ✅ | API 명세 등 |
| `onpremise/embedded/device_control_api/app/**` | ✅ | FastAPI 소스 |
| `onpremise/embedded/device_control_api/Dockerfile`, `requirements.txt`, `.env.example` | ✅ | |
| `onpremise/embedded/plotter_ws/src/**` | ✅ | ROS2 패키지 소스·launch·config |
| `onpremise/embedded/plotter_ws/build/**` | ❌ | colcon 빌드 산출물 (자동 무시) |
| `onpremise/embedded/plotter_ws/install/**` | ❌ | colcon install 산출물 (자동 무시) |
| `onpremise/embedded/plotter_ws/log/**` | ❌ | colcon 빌드 로그 (자동 무시) |
| `__pycache__/`, `*.pyc` | ❌ | 자동 무시 |
| `venv/`, `.venv/` | ❌ | 자동 무시 |
| `.env`, `*.local` | ❌ | 자동 무시 (비밀 값) |

---

## 1. ✅ 트래킹하는 것 (커밋 OK)

### `onpremise/embedded/docs/`
- `mqtt_api.md` 등 백엔드 협의·외부 인터페이스 문서

### `onpremise/embedded/device_control_api/`
ADR-016 기준 별도 FastAPI 서버.

```
device_control_api/
├── Dockerfile                  ✅
├── requirements.txt            ✅ (버전 핀 없이 패키지명만)
├── .env.example                ✅
└── app/
    ├── main.py, core/, api/, services/, mock/, real/    ✅ 전체
```

비밀이 들어가는 `.env` 자체는 절대 커밋하지 않는다 — `.env.example`만 트래킹.

### `onpremise/embedded/plotter_ws/src/`
ROS2 colcon 워크스페이스의 **소스 디렉토리**. 각 패키지마다:

```
plotter_motor/
├── package.xml          ✅
├── CMakeLists.txt       ✅
├── setup.py             ✅ (Python pkg)
├── plotter_motor/       ✅ Python 모듈 소스
├── src/                 ✅ C++ 소스
├── include/             ✅ 헤더
├── launch/*.launch.py   ✅
├── config/*.yaml        ✅ 기본/예시 설정
└── snapshot/            ⚠️ (회색 영역 — §3 참조)
```

`plotter_section_interfaces/` 같은 메시지 패키지는 `msg/`, `srv/` 디렉토리까지 모두 트래킹.

---

## 2. ❌ 트래킹 안 하는 것 (자동 무시)

`.gitignore` 에 등록되어 있으므로 신규 빌드 후 `git status` 에 노출되지 않는다.

### colcon 산출물 (가장 흔한 실수)
```
onpremise/embedded/plotter_ws/build/      — colcon build 출력 (CMake 캐시, 오브젝트 파일 등)
onpremise/embedded/plotter_ws/install/    — colcon install 결과 (setup.bash 등)
onpremise/embedded/plotter_ws/log/        — 빌드 로그
```

`colcon build` 를 돌리면 위 3개 디렉토리가 자동 생성된다. 이미 `.gitignore` 에 등록되어 있어 그냥 빌드해도 `git status` 에 안 나타난다.

### Python 캐시·가상환경
```
__pycache__/        *.pyc       *.pyo
.venv/              venv/       venv.bak/
pyvenv.cfg
```

### 운영체제·에디터 산출물
```
.DS_Store           Thumbs.db
.vscode/            .idea/      *.iml
```

### 비밀 값 / 로컬 오버라이드
```
.env                .env.local      .env.*.local
*.local
```

루트 `.gitignore` 와 `onpremise/embedded/` 영역에 모두 적용된다.

---

## 3. ⚠️ 회색 영역 — 정책 결정 필요한 파일들

상태에 따라 트래킹 여부가 달라지는 파일들. 본 문서에서 한 번 결정해두고 일관되게 처리한다.

### `onpremise/embedded/plotter_ws/src/plotter_camera/snapshot/`
**현재 상태**: 트래킹 중 (jpeg만, 2026-05-14부터 depth 미생성)
**성격**: `/plotter/snap` 호출 시마다 동적 생성되는 산출물 (캡처 직후 Device Control API로 업로드되므로 ROS 측 사본은 디버그용)
**README 명시**: "자동 정리 정책 ❌ (현재 무한정 누적)"

**권장**: `.gitignore` 에 `snapshot/` 추가 + 기존 트래킹 파일은 `git rm --cached -r` 로 정리.
운영 중 무한정 늘어나는 디렉토리는 트래킹 대상이 아님. 샘플 이미지가 필요하다면 `sample/` 같은 별도 폴더에 소수만 보관.

**조치 시점**: 별도 commit으로 정리 (본 문서로는 권장만).

### `onpremise/embedded/plotter_ws/src/plotter_section/config/sections.yaml`
**현재 상태**: 1개 트래킹 중
**성격**: `autosave: true` 일 때 섹션 CRUD 호출마다 갱신됨

선택지:
- **A) 초기 시드로만 트래킹** — 운영 중 변경되는 yaml은 별도 폴더(`var/` 등)로 분리. 초기값 변경 시 명시적으로 commit.
- **B) 시드도 별도 관리** — `config/sections.example.yaml` 만 트래킹, 실제 `sections.yaml` 은 `.gitignore` 추가.

**권장**: A 채택 (현재 상태 유지). 운영 중에 실수로 `git add` 하지 않도록 주의.

### `onpremise/embedded/plotter_ws/src/**/test/` 결과물
`pytest` / `colcon test` 산출물. `test/` 디렉토리 안의 **테스트 소스는 트래킹**, `.pytest_cache/` 같은 캐시는 무시.

---

## 4. 새 ROS2 패키지 추가 시 체크리스트

`onpremise/embedded/plotter_ws/src/<new_pkg>/` 추가할 때:

- [ ] `package.xml`, `CMakeLists.txt` (또는 `setup.py`) — 트래킹
- [ ] 소스 디렉토리 (`<new_pkg>/`, `src/`, `include/`) — 트래킹
- [ ] `launch/`, `config/` — 트래킹
- [ ] `colcon build` 후 `git status` 깨끗한지 확인 (`build/install/log` 가 안 나타나야 정상)
- [ ] 만약 빌드 산출물이 untracked 로 노출되면 `.gitignore` 누락 확인
- [ ] 동적 산출물 폴더(이미지·로그)는 패키지 README 에 정책 명시 + `.gitignore` 추가 검토

---

## 5. 우발적으로 빌드 산출물을 커밋한 경우 정리 절차

`.gitignore` 만 추가하면 **이미 트래킹된 파일은 무시되지 않는다.** 인덱스에서 제거해야 한다.

```bash
# 1. .gitignore 에 경로 추가 (이미 있을 가능성 높음)
#    예: onpremise/embedded/plotter_ws/build/

# 2. 인덱스에서만 제거 (디스크 파일 보존)
git rm --cached -r onpremise/embedded/plotter_ws/build onpremise/embedded/plotter_ws/install onpremise/embedded/plotter_ws/log

# 3. commit
git commit -m "chore: ROS2 colcon 빌드 산출물 트래킹 해제"

# 4. push 후 팀원은 pull 시 해당 파일이 "untracked" 로 보일 수 있음
#    .gitignore 가 적용되어 status 에는 안 나타남
```

이 작업은 2026-05-11 commit `7108fe3` 에서 한 번 수행됨. 향후 재발 시 동일 절차.

---

## 6. .gitignore 위치 정리

본 정책은 루트 `.gitignore` 에 작성되어 있다. 발췌:

```
# (루트 .gitignore — 약 280~291 줄)
build/                                  # 범용 Python 빌드 (전체에 적용)
__pycache__/
.venv
venv/

### ROS2 / colcon workspace (onpremise/embedded/plotter_ws) ###
onpremise/embedded/plotter_ws/build/
onpremise/embedded/plotter_ws/install/
onpremise/embedded/plotter_ws/log/
```

`onpremise/embedded/` 만의 별도 `.gitignore` 는 두지 않는다 — 루트에 집중하여 정책 분산을 방지.

---

## 7. 변경 이력

| 일자 | 내용 |
|---|---|
| 2026-05-11 | 초안 작성 — `7108fe3` 빌드 산출물 정리 직후 정책 명문화 |
