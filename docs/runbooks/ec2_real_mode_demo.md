# 운영 EC2 v2 narrative 시연 runbook (real mode)

> 운영 EC2 에서 v2 시연 narrative 를 real mode (`BE_DEMO_STUB=false`, real Jetson)
> 로 실행하는 절차. SSS 만 mock (`SSS_DEMO_STUB=true` — 외부 enterprise 가용 안 함).
> 작성 2026-05-24. 후속 변경 시 동일 흐름 유지면 본 runbook 우선 갱신.

관련 문서:
- [`docs/demo/demo_scenario_v2.md`](../demo/demo_scenario_v2.md) — narrative 정의 (Action 1/2, 알림 흐름)
- [`docs/runbooks/local_setup.md`](local_setup.md) — 로컬 풀스택 구동
- [`exec/demo/v2-setup-ec2.sh`](../../exec/demo/v2-setup-ec2.sh) / [`v2-warmup-ec2.sh`](../../exec/demo/v2-warmup-ec2.sh) / [`v2-teardown-ec2.sh`](../../exec/demo/v2-teardown-ec2.sh) — 시연 helper

---

## 0. 전제

- master 최신 배포 완료 (Jenkins build 성공). 운영 컨테이너 `backend` / `device_control` / `mongodb` / `mysql` / `redis` / `mosquitto` / `nginx` 모두 running.
- 실 Jetson + AI 카메라 연결 정상 (snap MQTT round-trip 정상).
- EC2 `.env` 위치: `/home/ubuntu/app/.env`.
- Jenkins workspace 위치 (host 직접 접근 불가): `/var/jenkins_home/workspace/S14P31S302/`.

## 1. SSH 접속 + 환경 점검

```bash
ssh ubuntu@<EC2-IP>
```

`.env` 현재 상태 확인:

```bash
grep -E '^(BE_DEMO_STUB|SSS_DEMO_STUB|PLOTTER_MOCK_MODE|DCA_ALLOWED_ORIGINS)' /home/ubuntu/app/.env
```

비어있으면 (2026-05-24 시점 default) 모든 변수 미설정 — 코드 default 동작:
- `BE_DEMO_STUB` 미설정 → 코드 default `true` (stub mode, real mode 아님)
- `SSS_DEMO_STUB` 미설정 → 코드 default `true` (mock, 시연 OK)
- `PLOTTER_MOCK_MODE` 미설정 → default `false` (real Jetson, OK)
- `DCA_ALLOWED_ORIGINS` 미설정 → default `*` (모든 origin, 보안 risk)

→ real mode 전환 + 보안 위해 **세 항목 명시 필요**.

## 2. `.env` 백업 + real mode 변수 추가

백업 (필수):

```bash
sudo cp /home/ubuntu/app/.env /home/ubuntu/app/.env.backup-$(date +%Y%m%d-%H%M%S)
ls -la /home/ubuntu/app/.env*
```

세 변수 append:

```bash
sudo tee -a /home/ubuntu/app/.env > /dev/null <<'EOF'

# === real mode 전환 (2026-05-24) ===
BE_DEMO_STUB=false
SSS_DEMO_STUB=true
DCA_ALLOWED_ORIGINS=https://k14s302.p.ssafy.io
EOF

sudo tail -10 /home/ubuntu/app/.env
```

`tail` 결과에 세 변수 + 헤더 주석 잘 들어갔는지 확인.

## 3. backend + device_control 컨테이너 재생성

`.env` 변경은 컨테이너 재생성으로만 적용됨 (단순 restart 불충분 — `env_file`은 container 생성 시점에 inject).

운영 EC2 의 compose 파일이 두 곳에 있음 (`docker compose ls` 로 확인):
- `/var/jenkins_home/workspace/S14P31S302/docker-compose.yml` — Jenkins workspace, **운영 정본**
- `/home/ubuntu/docker-compose.yml` — 옛 버전 (host 잔존, 사용 안 함)

host 에서는 jenkins workspace path 접근 불가 → Jenkins container 안에서 명령 실행:

```bash
sudo docker exec jenkins docker compose -f /var/jenkins_home/workspace/S14P31S302/docker-compose.yml up -d --force-recreate backend device_control
```

> 왜 jenkins 안에서 실행? Jenkins container 가 `/var/run/docker.sock` + `/home/ubuntu/app` 둘 다 host mount 한 상태. 즉 jenkins 안의 `docker` CLI 는 host docker daemon 에 명령 보내고, `env_file: /home/ubuntu/app/.env` 도 host 의 최신 파일을 그대로 읽음. 결과적으로 host 의 backend / device_control container 가 새 env 로 재생성됨.

`depends_on` 체인으로 `mongodb` / `mysql` 도 함께 recreate 됨 (data 는 volume mount 라 유지). `redis` / `mosquitto` 는 running 유지.

`orphan containers ([grafana prometheus])` warning 은 host 옛 compose 잔존 — 무시.

## 4. env 적용 확인

```bash
sudo docker exec backend env | grep -E 'BE_DEMO_STUB|SSS_DEMO_STUB'
```

기대:
```
BE_DEMO_STUB=false
SSS_DEMO_STUB=true
```

```bash
sudo docker exec device_control env | grep -E 'SSS_DEMO_STUB|PLOTTER_MOCK_MODE|DCA_ALLOWED_ORIGINS'
```

기대:
```
DCA_ALLOWED_ORIGINS=https://k14s302.p.ssafy.io
SSS_DEMO_STUB=true
```

`PLOTTER_MOCK_MODE` 안 보이는 게 정상 — 미설정 = default `false` (real Jetson).

## 5. 시연 helper 스크립트 호스트로 복사

`exec/demo/v2-*.sh` 는 Jenkins workspace 안에 있음. host 에서 직접 실행하려면 `/tmp/` 로 복사:

```bash
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v2-setup-ec2.sh /tmp/v2-setup-ec2.sh
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v2-warmup-ec2.sh /tmp/v2-warmup-ec2.sh
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v2-teardown-ec2.sh /tmp/v2-teardown-ec2.sh
```

## 6. baseline setup (시연 직전)

### 6-1. `v2-setup-ec2.sh` — 타이레놀 6/6 normal 시작 상태

```bash
sudo bash /tmp/v2-setup-ec2.sh
```

기대 결과:
- `capacity_settings.standard_qty = 6` (UPDATE 결과)
- `batches.total_qty = 6`, single `batch-v2-baseline` (expiry 2026-12-31, qty 6)

### 6-2. `v2-warmup-ec2.sh` — DCA SSS mock cycle reset

```bash
sudo bash /tmp/v2-warmup-ec2.sh
```

기대 결과:
- `call_count = 0`
- `next_count = 3`, `next_days = [180, 180, 180]` (cycle index 0)

이전 시연/테스트 잔여 `call_count` 가 있으면 reset 으로 0 으로 돌림.

### 6-3. (옵션) vision 없이 narrative 자동 replay

실 vision 카메라/Jetson 트리거 대신 curl 로 ENTER/EXIT/scan-queue 시퀀스 자동 발사. 시연 reproduce, 신규 환경 검증, race case test 등 활용:

```bash
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v2-replay-ec2.sh /tmp/
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/demo-check-alerts-ec2.sh /tmp/

bash /tmp/v2-replay-ec2.sh    # Action 1 + Action 2 자동 발사 (~30s)
bash /tmp/demo-check-alerts-ec2.sh           # mongo batches + alerts 검증
```

옵션 환경변수: `DCA_URL` (default `http://localhost:8001`), `PLOTTER_ID`, `SECTION_ID`, `DWELL_SEC` (default 3s), `SCAN_WAIT_SEC` (default 10s).

## 7. Action 1 — 박스 3개 꺼냄

**Physical action**: plotter section 1 (타이레놀) 에서 박스 **3개 꺼냄**.

자동 흐름:
1. AI 카메라 사람 진입/이탈 감지 → DCA `POST /event/access` (PLOTTER_ENTER, PLOTTER_EXIT)
2. DCA `POST /scan-queue` (vision 측 compute lag 후 자동 trigger)
3. DCA → mock SSS (cycle index 0, count=3, expiry=[+180d]×3) → BE `POST /internal/scan/result`
4. BE `process_scan_result` → reconcile `6→3` → `check_stock_alerts` + `check_expiry_alerts` fanout
5. `stock_warning` 신규 알림 → mongo `alerts` insert → Change Stream → socket.io → FE

대기 후 (5~10초) 검증:

```bash
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p $(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2) \
  --authenticationDatabase admin --eval \
  "const b = db.batches.findOne({site_id:'site-001', sku_id:'20763000001136'});
   print('total_qty=' + b.total_qty);
   print('stock pending = ' + db.alerts.countDocuments({status:'pending', alert_type:'stock_warning', 'target.sku_id':'20763000001136'}));"
```

기대: `total_qty=3`, `stock pending = 1`. FE 종 배지 +1.

## 8. Action 2 — 박스 2개 보충 (fanout fix 검증 핵심)

**Physical action**: 같은 section 에 박스 **2개 채워넣음**. modal 입력 없음 (v2 narrative — SSS 가 expiry 자동 읽음).

자동 흐름:
1. AI 카메라 ENTER/EXIT 감지 → DCA `POST /event/access`
2. compute lag 후 DCA `POST /scan-queue`
3. DCA → mock SSS (cycle index 1, count=5, expiry=`[+180, +180, +180, +1d, +180]`) → BE
4. BE reconcile:
   - 기존 batch `qty 3→4` (정상 expiry 박스 1개 합쳐짐)
   - **새 batch `qty=1, expiry=+1d` 등록** ← critical
   - `total_qty: 3 → 5`
5. fanout 두 알림 동시:
   - `check_stock_alerts` → `5/6=watch` (warning 보다 약함 → 기존 stock_warning 그대로 pending)
   - **`check_expiry_alerts` → `expiry_critical` 1건 신규** (1일 남음)

대기 후 (5~10초) 검증:

```bash
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p $(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2) \
  --authenticationDatabase admin --eval \
  "const b = db.batches.findOne({site_id:'site-001', sku_id:'20763000001136'});
   print('total_qty=' + b.total_qty);
   b.batches.forEach(x => print('  ' + x.batch_id + ' qty=' + x.qty + ' expiry=' + x.expiry_date));
   print('');
   print('=== expiry_critical pending ===');
   db.alerts.find({status:'pending', alert_type:'expiry_critical', 'target.sku_id':'20763000001136'},
     {alert_type:1, 'target.batch_id':1, 'target.expiry_date':1, 'target.days_remaining':1, message:1})
     .forEach(a => print(JSON.stringify(a, null, 2)));"
```

기대:
- `total_qty=5`
- 기존 batch (qty=4, expiry +180d)
- 새 batch (qty=1, expiry +1d)
- `expiry_critical` 1건 신규, `days_remaining=1`, `message="유통기한 1일 남음"`

FE 종 배지 +1 (총 2건 pending).

### fanout fix 효과 검증

`expiry_critical` 의 `created_at` 이 scan 직후 (수초 내) 인지 확인:

```bash
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p $(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2) \
  --authenticationDatabase admin --eval \
  "const a = db.alerts.findOne({status:'pending', alert_type:'expiry_critical', 'target.sku_id':'20763000001136'});
   print('alert created_at = ' + a.created_at);
   print('지금          = ' + new Date());"
```

→ 두 값 차이가 수초면 fanout fix (`backend/app/api/v1/internal.py:85-87`) 정상 동작.

이전 (fix 전) 에는 `check_expiry_alerts` 호출 누락이라 daily cron 돌기 전까지 안 떴음 — 운영 환경 사용자 체감의 가장 큰 변화.

## 9. 시연 후 복원

```bash
sudo bash /tmp/v2-teardown-ec2.sh
```

- `capacity_settings.standard_qty = 4` 로 복원 (기본)
- (선택) alerts pending 모두 close, redis status 키 flush 는 별도 명령

## 9-bis. nginx config 변경 시 (`infra/nginx/default.conf`)

Jenkinsfile `Reload Infra` stage 가 config file 을 `/home/ubuntu/app/nginx/` 로 cp 한 후 `docker compose up -d --no-recreate` 실행. 단 `--no-recreate` 라 **nginx container 가 자동 reload 안 함** — config 갱신을 적용하려면 수동 reload 필요:

```bash
sudo docker exec nginx nginx -s reload
```

graceful reload (기존 연결 유지). 확인:

```bash
sudo docker exec nginx cat /etc/nginx/conf.d/default.conf | grep -A3 "새 location"
curl -I https://k14s302.p.ssafy.io/<새-경로>
```

> 추가: `landing.html` 같은 빌드 산출물은 frontend image 에 들어가야 nginx 가 서빙 가능. frontend 변경이 있었다면 Jenkinsfile `Deploy Frontend` stage 가 image rebuild + nginx 재배포까지 처리. 단순 nginx config 변경 (`infra/**`) 만이면 container 그대로 + `nginx -s reload` 만 필요.

## 9-ter. 통합 검증 시나리오 (phase 1 완성 후)

4 MR 머지 (`fix/nginx-landing-route` + `feat/dca-scan-planner-tsp` + `feat/dca-plotter-emergency-stop` + `feat/demo-replay-scripts`) 후 한 번에 phase 1 검증.

### Step A — nginx /landing (1분)

```bash
sudo docker exec nginx nginx -s reload
curl -I https://k14s302.p.ssafy.io/landing    # 200 OK + Content-Length ~21KB
```

브라우저 https://k14s302.p.ssafy.io/landing (트레일링 슬래시 X — `=` 정확 매칭). landing 페이지 표시 확인.

### Step B — helper 스크립트 복사 (한 번만)

머지 후 새 스크립트 `v2-replay-ec2.sh`, `demo-check-alerts-ec2.sh` 가 jenkins workspace 에 들어감.

```bash
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v2-replay-ec2.sh /tmp/
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/demo-check-alerts-ec2.sh /tmp/
```

### Step C — baseline → narrative end-to-end (~3분)

```bash
sudo bash /tmp/v2-setup-ec2.sh        # baseline 6/6
sudo bash /tmp/v2-warmup-ec2.sh  # mock cycle reset
sudo bash /tmp/v2-replay-ec2.sh   # Action 1 + 2 자동 (~30s)
sudo bash /tmp/demo-check-alerts-ec2.sh    # 결과 검증
```

기대: `total_qty=5`, batches 2개 (qty=4 +180d, qty=1 +1d), `stock_warning pending = 1`, `expiry_critical pending = 1`. **이 검증으로 fanout fix (alert 즉시 발생) + SSS mock cycle 다양화 (+1d 박스) 둘 다 운영 정상 작동 확인**.

### Step D — TSP planner (multi-section, 옵션)

vision pipeline 이 자연 발생시키지 않으면 강제 trigger:

```bash
# 실 Jetson + 다른 section 좌표 등록되어 있는 경우만
curl -s -X POST http://localhost:8001/scan-queue \
  -H "Content-Type: application/json" \
  -d '{"sections":[1,2,3],"plotter_id":"plotter-001","trigger_source":"access"}'

# 로그 확인 — 단 default 운영 로그 레벨 (WARNING) 에선 plan_path 가 INFO 라 안 보임.
# 시연 시 청중에게 보여줄 경우 device_control 컨테이너 command 임시 override:
#   command: ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001", "--log-level", "info"]
# docker compose up -d --force-recreate device_control 로 적용.
# 운영 verbose 감수 가능하면 영구 반영도 무방 (mock 호출 다소 늘어남).
sudo docker logs device_control --tail 30 | grep -E "TSP planner|plan_path"
```

기대: `[run_scan] TSP planner: current=(x,y) sections=[1,2,3] → ordered=[...] cost=...` 메시지.

(section 좌표 미등록이면 fallback 으로 원본 순서 사용 — 정렬 안 함. ADR-048 의 safety first 정책)

### Step E — Emergency stop (race case, 옵션)

scan 진행 중 ENTER 강제 발사:

```bash
sudo bash /tmp/v2-replay-ec2.sh &
sleep 2
curl -s -X POST http://localhost:8001/event/access \
  -H "Content-Type: application/json" \
  -d "{\"event_type\":\"PLOTTER_ENTER\",\"camera_id\":\"camera-001\",\"plotter_id\":\"plotter-001\",\"current_person_count\":1,\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}"

# 로그 확인
sudo docker logs device_control --tail 30 | grep -E "abort_active_scans|aborted by"
```

기대 로그:
```
[abort_active_scans] plotter=plotter-001 — N active scan(s) 감지, emergency stop
[abort_active_scans] jetson.stop() OK
[run_scan] aborted by PLOTTER_ENTER emergency stop
[run_scan] aborted — home() skip
```

### Step F — 시연 후 복원

```bash
sudo bash /tmp/v2-teardown-ec2.sh
```

---

전체 통합 검증 ~15분. Step A, C 가 필수. D, E 는 phase 1 fix 운영 검증 (race/multi-section 발생 시 정상 작동) 보강용.

## 9-quater. v3 narrative — multi-section TSP 가시화 (옵션 / phase 2 진입)

**개념** — v2 (단일 section 행동 2회) 와 차별점:

- 작업자가 plotter zone 1회 ENTER → s-1 + s-2 둘 다 방문 → EXIT
- 한 multi-section scan (`sections=[1,2]`) 으로 s-1 stock_warning + s-2 expiry_critical 동시 발화
- TSP planner 실제 발동 (n=2, Held-Karp DP, 좌표 기반 정렬)
- v2 freeze 유지 — v3 는 v2 와 별개로 선택 가능

**전제 (EC2 적용 시 backporting 필요)**

본 commit (2026-05-25 `feat/dca-v3-multi-section-demo`) 머지 후 EC2 backend·DCA 컨테이너 재배포 되면:

- DCA mock SSS per-section cycle 지원 적용됨 — section=1 cycle 은 v2 와 동일하게 동작, section=2 cycle 신규 (판콜에이 critical expiry)
- `20753000091136` (판콜에이) SKU + section=2 capacity_settings 가 운영 DB 에 있어야 함 (DB dump 에 이미 존재 — local 만 fresh init 시 누락 가능)
- sections 테이블의 section_id=1,2 에 x_mm/y_mm 값 필요 (NULL 이면 TSP skip). 미설정이면:
  ```sql
  UPDATE sections SET x_mm = 100.0, y_mm = 200.0 WHERE section_id = 1 AND x_mm IS NULL;
  UPDATE sections SET x_mm = 300.0, y_mm = 200.0 WHERE section_id = 2 AND x_mm IS NULL;
  ```

**현재 상태**: EC2 bash 스크립트 작성 완료 (2026-05-26).

**로컬 검증 흐름**

```powershell
# (Windows) DCA + backend 로컬 구동 후
.\exec\demo\v3-setup-local.ps1
.\exec\demo\v3-replay-local.ps1
# 결과 — Mongo batches: s-1 6→3, s-2 5→6 (Action 1) → s-1 3→5 + critical batch (Action 2)
# 알림 — Action 1 후 stock_warning, Action 2 후 expiry_critical
```

**EC2 시연 흐름**

```bash
# Jenkins workspace 에서 helper script copy (1회):
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v3-setup-ec2.sh /tmp/
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/v3-replay-ec2.sh /tmp/
sudo docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/exec/demo/demo-check-alerts-ec2.sh /tmp/

# baseline + replay
sudo bash /tmp/v3-setup-ec2.sh    # SKU + capacity + batches + sections coords + alerts close + redis flush + DCA mock reset
sudo bash /tmp/v3-replay-ec2.sh   # 자동 narrative (Action 1 multi-section + Action 2 single, ~3분 소요)
sudo bash /tmp/demo-check-alerts-ec2.sh   # 검증
```

기대 결과:
- Mongo batches s-1: total_qty=5, batches 안 1개에 expiry=오늘+1일
- Mongo batches s-2: total_qty=6
- pending alerts: stock_warning(s-1) + expiry_critical(s-1 critical batch)

## 10. 트러블슈팅

| 증상 | 원인 | 대응 |
|---|---|---|
| Action 1 후 알림 안 옴 | Jetson snap timeout / busy (race condition) | DCA 로그 확인 `sudo docker logs device_control --tail 50`. snap 정상 동작 후 재시도 |
| `total_qty` reconcile 안 됨 | `_map_sku` 가 barcode 인식 못 함 (real mode 에서 BE_DEMO_STUB=false 인데 SKU 등록 미흡) | MySQL `skus` 테이블에 barcode `20763000001136` 등록 확인 |
| Action 2 후 `expiry_critical` 안 뜸 | (1) mock cycle 이 index 1 에 도달 안 함 (2) fanout fix 미배포 | `curl http://localhost:8001/debug/sss-mock/state` 로 `call_count` 확인. backend image 가 `df9533e` 이후 빌드인지 확인 |
| `Container backend Recreated` 로그 이후 backend 가 unhealthy | `.env` 의 잘못된 값 (오타) | `sudo docker logs backend --tail 30` 으로 startup 에러 확인 |
| Jetson `snap in progress (busy)` 도배 | AI 가 짧은 시간에 scan-queue 두 번 trigger | 시연자 액션 사이 5초+ 간격 둠. 또는 DCA `scan_queue.py` 의 동시 처리 serialize 보강 (별도 task) |
| `docker compose -f /home/ubuntu/app/docker-compose.yml ...` → `no such file or directory` | host 의 compose 파일 위치 다름 | `sudo docker compose ls` 로 실제 위치 확인. 운영 정본은 jenkins workspace |

## 11. 핵심 변경 reference

| 변경 | 위치 | 효과 |
|---|---|---|
| `check_expiry_alerts` fanout 추가 | [`backend/app/api/v1/internal.py:85-87`](../../backend/app/api/v1/internal.py#L85-L87) | scan result 후 expiry 알림 즉시 발생 (cron 대기 X) |
| SSS mock cycle 박스별 expiry 다양화 | [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) `_DEMO_SCENARIO_CYCLE` | 보충 cycle 에서 +1d 박스 1개 → expiry_critical narrative 자동 작동 |
| DCA CORS env-driven | [`edge/device_control_api/app/main.py`](../../edge/device_control_api/app/main.py) `DCA_ALLOWED_ORIGINS` | 운영 origin 제한 가능 |
| backend 안전 default | [`backend/app/services/s3_service.py`](../../backend/app/services/s3_service.py) | S3 credential 미설정 시 skip mode (운영 credential 정상이면 real upload) |