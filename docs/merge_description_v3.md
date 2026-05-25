# MR: feat/dca-v3-multi-section-demo

> v3 multi-section narrative + data baseline 정합 + 시연 12시간 전 마지막 정리.
> 2026-05-25 ~ 2026-05-26 작업 결과 (~36 commits). 시연 일정 직전 안전한 머지를 위해
> **squash merge 권장** (GitLab MR 옵션 "Squash commits when merging" 사용).

## 핵심 변경 요약

### 1. DCA: per-section SSS mock cycle (multi-section narrative 기반)

- `edge/device_control_api/app/clients/analysis_server.py`: 단일 cycle → `_DEMO_CYCLES` per-section dict.
  cycle entry 에 `barcode` 추가 (section 별 SKU 매핑).
- `app/api/v1/debug.py`: `/debug/sss-mock/{state,advance,reset}` 가 `section_id` 쿼리 인자 지원
  (`/debug/sss-mock/state-all` 신규 — 전체 section state 조회).
- **v2 narrative 100% 호환**: section=1 cycle 데이터 v2 와 동일 ([(3, normal×3), (5, normal×3+1critical+1) × 3]).

### 2. Backend: demo baseline reset endpoint

- `backend/app/api/v1/demo.py` 신규 + `router.py` include.
- `POST /api/v1/demo/v3-baseline`: 한 번에 capacity_settings + batches + alerts close + redis dedup clear + DCA mock reset.
- sim 의 "↺ 초기 상태" 버튼이 호출 → ps1 수동 실행 불필요.

### 3. Frontend: v3 sim 시나리오 (10 phase, multi-section)

- `frontend/src/components/sim/SimPage.js`: v2 freeze 유지 + v3 narrative 신규 (`runScenarioV3` 10 phase).
  - Action 1: ENTER → s-1 박스 3개 꺼냄 + s-2 박스 1개 입고 → EXIT → multi-section scan [1,2] (TSP planner 활성)
  - Action 2: ENTER → s-1 보충 2개 (1개 critical expiry) → EXIT → scan [1] → expiry_critical
- 속도 튜닝: `SLOW(ms)*1.25` (0.8x 배속) + `ALERT(ms)*0.5` (알람 timing 빠르게)
- `↺ 초기 상태` 버튼 → backend `/api/v1/demo/v3-baseline` 호출 (DB+redis+mock 일괄 reset)
- 마운트 시 silent reset (로그 노이즈 제거)

### 4. Stock status threshold 완화 (5 파일 동기)

이전: critical<20 / warning<70 / watch<95 / normal≤105 / overstock>105 (정상 범위 좁음)
현재: critical<20 / warning<50 / watch<70 / **normal≤130** / overstock>130

영향 파일:
- backend: `core/alert_jobs.py`, `services/dashboard_service.py`, `services/inventory_service.py`
- frontend: `constants/stockStatusEnums.js`, `utils/stockStatus.js`

### 5. RBAC: super_admin = superuser bypass

- `backend/app/core/deps.py` `require_roles`: super_admin 자동 통과
- `frontend/src/core/router.js` `canAccess`: super_admin 모든 라우트 통과
- `frontend/src/constants/menu.js`: super_admin 사이드바 전체 메뉴 노출
- LoginPage 착지: super_admin → `/dashboard` (기존 /users)

### 6. DB 정합성 fix (3 단계 누적)

#### Phase A — sku_id 통일

- 모든 SKU id 가 **14자리 숫자** (`2076xxxxxxxxxx` 형식)
  - 시연 SKU: `20763000001136` (타이레놀), `20753000091136` (판콜에이 정 500mg)
  - 기존 시드: `sku-NNN` / `880xxxxxxxxxxx` (13자리) → `20760000000NNN` (14자리)
- FK 동기화: capacity_settings / refill_requests / monthly_consumption / Mongo batches / inventory_events

#### Phase B — 구조 단순화 + 증강

- zone-A section S-3 삭제 → s-1 (타이레놀 코너) + s-2 (감기약 코너) 만
- sku-001/002/003 zone-A → zone-B (S-4/5/6) 이동
- zone-C-001 신규 (정상 status zone) — 비타민C 정 + 오메가3 캡슐 + 비타민D + 프로바이오틱스
- zone-B 증강: 게보린, 훼스탈 플러스, 바이엘 아스피린, 텀스 제산제
- 28 SKU (site-001 18 + site-002 10)

#### Phase C — 시연용 데이터 튜닝 (2026-05-26)

- 한글 mojibake 수복 (utf8mb4 charset mismatch)
- 일부 SKU qty 조정 → 정상 / 관찰 다양성 (시연 zone-A 제외)
- 유통기한 임박 5건 (12~25d, warning level, no critical)
- 알림 cleanup: 789→395 (오래된 completed 50% 삭제) + zone-A 시연 SKU default close
- 과거 6일치 inventory_events 86건 추가 → "이전 기간 대비" 변화율 자연스럽게
- timestamp KST 보정 (+9h)

### 7. Demo helper 스크립트 명명 통일

Pattern: `<scope>-<action>-<env>.<ext>`

| 새 이름 | 환경 | 용도 |
|---|---|---|
| `v2-setup-ec2.sh` / `v2-warmup-ec2.sh` / `v2-teardown-ec2.sh` / `v2-replay-ec2.sh` | EC2 bash | v2 narrative |
| `v3-setup-local.ps1` / `v3-replay-local.ps1` | Local PS | v3 narrative |
| **`v3-setup-ec2.sh` / `v3-replay-ec2.sh`** (신규) | EC2 bash | v3 narrative |
| `demo-reset-local.ps1` | Local PS | 일반 reset |
| `demo-check-alerts-ec2.sh` | EC2 bash | 알림 검증 |

### 8. Docs / Schema

- `docs/demo/demo_scenario_v3.md` 신규 — 10 phase narrative 정의 + 시연자 멘트
- `docs/runbooks/local_setup.md` §10 갱신 — v3 / v2 흐름 분리
- `docs/runbooks/ec2_real_mode_demo.md` §9-quater — EC2 v3 흐름 추가
- `docs/schema_review_2026-05-25.md` 신규 — 정규화 적절성 / FK 무결성 / backlog
- `exec/db_dumps/aura_mysql_demo_v3.sql` + `mongodump_demo_v3/` — fresh baseline (옛 dumps 는 `legacy_*` archive)
- `exec/db_dumps/README.md` 갱신 — SKU 매핑 표 (28 SKU) + 복원 절차

### 9. 기타 UI fix

- Section 용량 progress bar 색상 = stockStatus 동적 (정상 녹색 / 관찰 파랑 / 부족 노랑 / 심각 빨강).
  이전 항상 DHL red 고정 — 정상 상태에서도 빨강이라 혼동.

## 머지 후 EC2 적용

```bash
# Jenkins 자동 빌드 트리거 → backend, device_control 컨테이너 재배포

# 시연 직전 baseline (Jenkins workspace 의 스크립트 host /tmp 로 복사):
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v3-setup-ec2.sh /tmp/
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v3-replay-ec2.sh /tmp/
sudo bash /tmp/v3-setup-ec2.sh

# (선택) 자동 narrative replay
sudo bash /tmp/v3-replay-ec2.sh
```

## 테스트 가이드

### 로컬

```bash
cd backend && source venv/Scripts/activate && export PYTHONUTF8=1
uvicorn app.main:socket_app --host 127.0.0.1 --port 8000

cd edge/device_control_api && source venv/Scripts/activate && export PYTHONUTF8=1
uvicorn app.main:app --host 127.0.0.1 --port 8801 --log-level info

# Frontend Ctrl+F5 → admin / Admin1234! 로그인
# /#/sim → "↺ 초기 상태" (v3) → "▶ 재생" 클릭
# /#/dashboard 에서 결과 확인
```

기대:
- v3 narrative 10 phase 완주
- 사이드바 모든 메뉴 노출 (super_admin)
- 대시보드 입출고 / 유통기한 / 관심 리스트 자연스러운 데이터

### EC2 (real mode)

`docs/runbooks/ec2_real_mode_demo.md` §9-quater 참조.

## Breaking changes

- DB 데이터: 모든 SKU id 변경 (`sku-NNN` / `tmp-` → 14자리). 운영 EC2 DB 에 동일 변경 필요.
  - `exec/demo/rename-to-2076-format.sql` 적용 (FK 동기화 포함)
  - 또는 `infra/mysql/init/02_data.sql` 기반으로 `down -v && up` (데이터 초기화 OK 시)
- Stock status threshold 변경: 기존에 "관찰" 이던 SKU 가 "정상" 으로 표시될 수 있음 (의도된 완화).

## Commit summary (squash 시 무시 가능)

총 ~36 commits — 시연 12시간 전 작업이 누적되어 많음. **머지 시 squash 권장**.
주요 카테고리:
- feat: per-section mock, v3 sim scenario, backend demo endpoint, super_admin RBAC, sim menu, EC2 v3 scripts
- chore: SKU rename, zone restructure, DB dump baseline, naming unification
- fix: SimPage 로그 / 알람 timing / 회색 박스 일관성 / threshold 완화 / dashboard 통계 정합
- docs: demo_scenario_v3 신규, runbook 갱신, schema review

## TODO (post-merge backlog)

- `_classify_stock` 임계값 5 파일 하드코딩 → alert_settings 테이블 동적 로드
- Auto-resolve alerts (재고 보충 시 stock_warning 자동 close — `_should_close_alert` 호출 path 검증)
- TSP planner 시각화 (sim 화면에 plotter 경로 화살표 overlay)
- Phase 2a 임베팀 실측값 시 `time_cost` 활성화
