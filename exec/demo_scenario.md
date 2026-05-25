# AURA 시연 시나리오

> 시연 평가관용 — site 화면별·실행별 상세 클릭 흐름.
> 운영자 walkthrough는 [`docs/demo/demo_scenario_v1.md`](../docs/demo/demo_scenario_v1.md) 참조.

## 1. 시연 환경

| 항목 | 값 |
|---|---|
| FE URL | https://k14s302.p.ssafy.io |
| 브라우저 | Chrome / Edge 최신 (Safari 가능, IE 비호환) |
| 시연 계정 | `admin` / `admin` (super_admin 권한) |
| 보조 계정 | `ops_manager_001` / `aura1234!`, `field_001` / `aura1234!` |
| 시연 박스 | 타이레놀 500mg(section 1), 판콜에이(section 2) |

## 2. 시연 흐름 (5~7분, site 화면 순)

> **§2 status**: 본 §2 (Step 1-9) 는 modal 수동 조작으로 화면 walkthrough 하는 v1 시각 기준 흐름. v2 라이브 narrative (사람 행동 + SSS auto reconcile) 는 §3 (라이브 스캔) + §5 (v2 흐름) 참고.
> v2 정상 시나리오에서는 Step 4 (Adjust Stock modal) / Step 6 (Inbound modal) 가 **fallback 경로**로만 사용됨 — SSS가 박스 expiry까지 자동 등록.

### Step 1. 로그인 (30초)

1. `https://k14s302.p.ssafy.io` 접속
2. 로그인 화면:
   - 아이디: `admin`
   - 비밀번호: `admin`
   - **로그인** 버튼 클릭
3. → 자동으로 `#/dashboard`로 이동

**확인 포인트**:
- 좌측 사이드바에 한글 메뉴 표시 (관리자, 대시보드, 재고 관리, 유통기한 등)
- 상단 TopBar에 `DHL Hospital Group > Korea > 한사랑종합병원 > zone-A` 4단계 breadcrumb
- 우측 상단에 알림 종 아이콘 + 배지

### Step 2. 대시보드 둘러보기 (1분)

URL: `#/dashboard`

화면 구성:
- **알림 카드** (상단) — 진행 중 알림 개수, 심각도별 분포
- **재고 현황 카드** — 18 + 시연 SKU(타이레놀·판콜에이·게보린·훼스탈) 표시
- **유통기한 위험** — expired / critical / warning 카운트
- **Stock Watchlist** — 부족·과다·임박 SKU 리스트
- **SKU Movement Top 5** — 최근 7일 picking 횟수 상위
- **Validity Top List** — 임박 batch
- **AI 모니터링** — detection_metrics 시계열 (fps / barcode_accuracy / detection_accuracy)

**클릭 동작**:
- 알림 카드 클릭 → `#/alerts`로 이동
- Stock Watchlist SKU 클릭 → `#/inventory/skus`로 이동 (해당 SKU 필터)

### Step 3. 재고 관리 — SKU 목록 (1분)

URL: `#/inventory/skus`

1. 사이드바 → **재고 관리** → **SKU 목록**
2. 18 + 4 SKU 표시 (capacity_rate 기준 오름차순 기본)
3. 필터:
   - zone: `zone-A` 선택
   - status: `warning` 선택 (또는 `normal`)
4. 검색창에 `타이레놀` 입력 → 자동 필터링

**클릭 동작**:
- SKU 행 클릭 → 상세 페이지(`#/inventory/sku-detail?sku_id=tmp-20763000001136`)
- **재고 조정** 버튼 → Adjust Stock modal
- **입고 등록** 버튼 → New Inbound modal

### Step 4. SKU 상세 + 재고 조정 (1분)

URL: `#/inventory/sku-detail?sku_id=tmp-20763000001136` (타이레놀)

표시 항목:
- SKU 이름·코드·바코드·카테고리
- 현재 재고 (`4/4` = normal 상태)
- Recent Stock Events (picking·replenishment 이력)
- Validity Summary (batch별 expiry_date)
- **Snapshot 보기** 버튼 (scan_id가 있는 event만)

**클릭 동작 — 시연 핵심**:
1. **재고 조정** 버튼 클릭 → Adjust Stock modal 열림
2. 현재 4 → adjusted_qty `3` 입력, 사유 `시연 출고` 입력
3. **저장** 클릭
4. 응답: 성공 메시지
5. **닫기** → 백그라운드로 알림 잡 자동 실행 (`asyncio.create_task`)
6. 0.3초 후 우측 상단 알림 종 배지 +1 (Change Stream → socket.io)
7. 사이드바 → **알림** → 알림 페이지로 이동

### Step 5. 알림 확인 (30초)

URL: `#/alerts`

1. **재고 부족 — 타이레놀 500mg (현재 3/4)** 카드 즉시 표시
2. severity: `warning`, status: `pending`
3. 카드 클릭 → 상세 view (target 정보, message)

**확인 포인트**:
- 알림이 **F5 새로고침 없이 자동 등장** — Change Stream + socket.io 실시간성

### Step 6. 입고 등록 — 알림 자동 close (1분)

URL: `#/inventory/sku-detail?sku_id=tmp-20763000001136`

1. SKU 상세로 돌아가기 (사이드바 → 재고 관리 → SKU 목록 → 타이레놀)
2. **입고 등록** 버튼 클릭 → New Inbound modal
3. 입력:
   - qty: `1`
   - expiry_date: `2026-12-31` (오늘 + 7개월)
4. **저장**
5. 응답: 성공
6. 백그라운드 알림 잡 → normal 복귀 감지 → 알림 자동 close
7. 사이드바 → **알림** → 알림 카드 **자동으로 사라짐** ✅

**확인 포인트**:
- 회복 시 자동 close — `_should_close_alert(watch, normal)=True`
- F5 새로고침 없이 socket.io로 자동 갱신

### Step 7. 유통기한 추적 (1분)

URL: `#/validity`

1. 사이드바 → **유통기한 관리**
2. 상단 chip 카운트:
   - **expired** (만료)
   - **critical** (≤7일)
   - **warning** (≤30일)
   - **normal** (그 외)
3. 시드 데이터:
   - **후시딘 연고** — expired (5일 전)
   - **베타딘 소독액** — warning (20일 후)
   - **아목시실린 250mg** — 90일 후 (normal)
4. 필터 `status=expired` 선택 → 후시딘만 표시
5. 정렬 `expiry_asc` (만료 임박 우선)

### Step 8. 섹션 상세 + Last Scan Information (1분)

URL: `#/zone/section?zone=zone-A&id=1`

1. 사이드바 → **zone 관리** → 섹션 클릭 (또는 직접 URL)
2. 화면 구성:
   - 섹션 정보 (zone-A · 섹션 1)
   - 진열된 SKU 목록 (타이레놀)
   - **Last Scan Information** 카드:
     - Detected: 4 (또는 3)
     - Identified: 4
     - Unknown: 0
     - Delta vs Prev: 0
     - Scan At: **방금 시각 (KST)** — 페이지 진입할 때마다 토글 갱신
3. F5 새로고침 → detected가 4·3 토글 (시연 mock)

### Step 9. 관리자 — 사용자·SKU 관리 (선택, 1분)

URL: `#/users`

1. 사이드바 → **관리자** → **사용자 관리**
2. 사용자 목록 (admin / ops_manager / field_manager / staff)
3. **사용자 추가** 버튼 → 새 사용자 생성 modal

URL: `#/admin/skus` 또는 동일 inventory/skus

4. SKU 추가 / 수정 (관리자 권한 전용)

## 3. 라이브 스캔 시연 (DCA 모드)

> 실제 박스 + DCA scan 흐름 시연. 박스 4개 중 시연 박스 2개 (section 1·2)를 카메라 영역에 진열.

### Pre-Demo Setup (운영자, 시연 시작 전)

[`docs/demo/demo_scenario_v1.md` §4](../docs/demo/demo_scenario_v1.md) 그대로:
- 박스 2개 `qty=4` reset
- pending 알림 close
- Redis 캐시 flush
- admin trigger-stock

### 라이브 흐름

1. **시연 시연자**: 카메라 ROI 안에서 타이레놀 박스 1개를 꺼냄
2. **AI 카메라**: PLOTTER_EXIT 이벤트 발행 → DCA scan-queue 트리거
3. **DCA**: goto_sec → snap → SSS analyze_overview (현재는 mock STUB, detected_item_count=3 반환)
4. **BE**: `process_scan_result` → reconcile → batches.total_qty: 4→3
5. **BE**: `asyncio.create_task(check_stock_alerts)` 자동 실행
6. **알림 잡**: rate=0.75 → watch → alerts.insert
7. **Change Stream**: alerts 변경 감지 → socket.io emit
8. **FE**: 알림 카드 즉시 표시 ✅
9. **시연 시연자**: 박스 다시 진열
10. **DCA**: 다음 스캔 (detected_item_count=4 반환)
11. **BE**: reconcile 3→4 + 알림 잡 → normal 복귀 → alerts auto-close
12. **FE**: 알림 카드 사라짐 ✅

전체 라이브 흐름 ~2분.

## 4. 화면별 라우팅 요약

| URL | 화면 | 권한 |
|---|---|---|
| `#/login` | 로그인 | (anon) |
| `#/dashboard` | 대시보드 | 로그인 |
| `#/inventory/skus` | SKU 목록 | 로그인 |
| `#/inventory/sku-detail?sku_id=...` | SKU 상세 + Adjust/Inbound | 로그인 |
| `#/zone` | zone 목록 | 로그인 |
| `#/zone/section?zone=&id=` | 섹션 상세 + Last Scan Info | 로그인 |
| `#/validity` | 유통기한 추적 | 로그인 |
| `#/alerts` | 알림 목록 | 로그인 |
| `#/alerts/settings` | 알림 설정 | ops_manager+ |
| `#/operational-stats` | 운영 통계 | ops_manager+ |
| `#/users` | 사용자 관리 | super_admin / ops_manager |
| `#/companies` | 고객사 관리 | super_admin |
| `#/ai-console` | AI 모니터링 | super_admin |

## 5. 시연 중 자주 사용하는 admin 명령

### 알림 상태 즉시 동기화 (시연 직전)
```bash
TOKEN=$(curl -s -X POST https://k14s302.p.ssafy.io/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' | jq -r '.data.access_token')

curl -X POST https://k14s302.p.ssafy.io/api/v1/admin/alerts/trigger-stock \
  -H "Authorization: Bearer $TOKEN"
```

### 박스 4개 reset
[`docs/demo/demo_scenario_v1.md` §4-1](../docs/demo/demo_scenario_v1.md) 명령 그대로.

### 시연 v2 (사람 행동 중심 + expiry safety net) 흐름
시나리오 상세: [`docs/demo/demo_scenario_v2.md`](../docs/demo/demo_scenario_v2.md).

행동 2번 narrative (시작 qty=6, standard_qty=6 으로 임시 변경, 사람 행동만 — modal 입력 없음):
1. **사람이 박스 3개 꺼냄** → vision PLOTTER_EXIT → ADR-014 compute lag → DCA `/scan-queue` → SSS scan (mock cycle index 0, count=3, expiry=[+180d]×3) → BE `process_scan_result` reconcile 6→3 → `check_stock_alerts` fanout → `stock_warning` 신규.
2. **사람이 박스 2개 보충** → vision PLOTTER_EXIT → 재 scan (mock cycle index 1, count=5, expiry=[+180,+180,+180,**+1d**,+180]) → BE reconcile:
   - 기존 batch qty 3→4 (정상 expiry 박스 1개 추가)
   - **새 batch (qty=1, expiry=+1d) 자동 등록**
   - `check_stock_alerts` + **`check_expiry_alerts`** fanout 동시 fire → `expiry_critical` 신규 (1일 남음)
   - stock_warning 회복 여부는 standard_qty=6 기준 watch 잔류

종료 상태: 알림 2건 (stock_warning + expiry_critical) pending. 후속 폐기·보충 행위로 자연 연결.

> v2 narrative는 **modal 수동 입력이 없음** — SSS scan 응답의 `ScanItem.expiry_date`로 backend가 batches를 자동 reconcile + 등록 (보충 박스의 expiry도 SSS가 barcode/OCR로 읽어 응답에 포함).
> 수동 modal (`POST /inventory/inbound`)은 SSS 다운/미등록 SKU/인식 실패 보정용 fallback 경로로만 살아있음.
>
> `#/sim` 디지털 트윈에서 ▶ 재생 → 위 흐름 한 번에 자동 시연. 라이브 실 박스로 검증할 땐 사람이 직접 박스 들고 와서 채우면 끝 (FE modal 조작 불필요 — SSS가 알아서 expiry까지 읽음).

사전 세팅 — 로컬:
```powershell
.\exec\demo\demo-reset-local.ps1        # DCA mock cycle reset + mongo batches 재시드 (6/6) + alerts close + redis flush
```

사전 세팅 — 운영 EC2:
```bash
bash exec/demo/v2-setup-ec2.sh         # standard_qty=6 + batches total_qty=6 으로 변경
bash exec/demo/v2-warmup-ec2.sh   # SSS_DEMO_STUB=true 환경: mock cycle reset
bash exec/demo/v2-teardown-ec2.sh      # 시연 후 standard_qty=4 복원
```

⚠️ Action 2 의 expiry 알림이 안 뜨면 [backend/app/api/v1/internal.py:85-87](../backend/app/api/v1/internal.py#L85-L87) 의 `check_expiry_alerts` fanout (`process_scan_result` 후 fire-and-forget) 정상 동작 확인.

### Mosquitto 실시간 보기 (시연 중 라이브 스캔)
```bash
sudo docker exec -it mosquitto mosquitto_sub -h localhost -p 1883 -t 'plotter/#' -v
```

## 6. 트러블슈팅 (시연 중)

| 증상 | 즉시 대응 |
|---|---|
| 알림이 즉시 안 보임 | F5 새로고침. 또는 admin trigger-stock 한 번 |
| Last Scan Information 옛 시각 | F5 새로고침 (mock이 매 호출 토글) |
| API 500 | backend log 확인 — `sudo docker logs --tail 50 backend` |
| MQTT timeout | `sudo docker logs mosquitto`로 Jetson 연결 확인 |
| 한글 mojibake | utf8mb4 재시드 ([runbook](../docs/plan/mysql_utf8mb4_reseed_runbook.md)) |

## 7. 관련 문서

- [`exec/porting_manual.md`](porting_manual.md) — 빌드·배포 상세
- [`exec/external_services.md`](external_services.md) — 외부 서비스 정보
- [`docs/demo/demo_scenario_v1.md`](../docs/demo/demo_scenario_v1.md) — 운영자용 walkthrough (사전 세팅 명령 포함)
- [`docs/api/dca/http_api.md`](../docs/api/dca/http_api.md) — DCA HTTP API
- [`docs/api/sss/external_api.md`](../docs/api/sss/external_api.md) — SSS 컨트랙트
- [`docs/api/mqtt/protocol.md`](../docs/api/mqtt/protocol.md) — Jetson MQTT
- [`docs/diagrams/system_architecture.md`](../docs/diagrams/system_architecture.md) — 전체 컴포넌트 관계
