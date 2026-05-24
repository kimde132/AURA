# AURA 시연 walkthrough (v1, 2026-05-20)

> **현재 시연 narrative는 [v2](./demo_scenario_v2.md) 사용.** 본 문서는 v1 (hotfix/be) 시점 historical record.
>
> v1 → v2 핵심 변화:
> - v1: 보충 후 "Inbound modal로 qty +1 등록"이 primary 옵션의 하나로 묘사됨 (§5-A Step 6).
> - v2: 보충은 SSS scan 응답의 `ScanItem.expiry_date`로 backend가 batches 자동 reconcile + 등록. 수동 modal 호출은 fallback (SSS 다운/미등록 SKU/인식 실패 보정)에만 사용.
> - 알림 fanout: scan result 처리 시 `check_stock_alerts` + `check_expiry_alerts` 모두 fire-and-forget ([internal.py:85-87](../../backend/app/api/v1/internal.py#L85-L87)). v1에서는 expiry 알림이 누락되어 cron 대기 필요했음.
>
> 본 v1 문서의 §5 scenarios는 historical reference. 시연 진행은 v2 따라가기.

> AI 비전 기반 지능형 재고 관리 — 라이브 시연 시나리오.
> 브랜치: `hotfix/be` (→ `master` 머지). 작성일: 2026-05-20.

## 1. 시연 환경

| 컴포넌트 | Endpoint / 경로 |
|---|---|
| Frontend | `https://k14s302.p.ssafy.io/` |
| Backend API | `https://k14s302.p.ssafy.io/api/v1/` |
| Device Control API (DCA) | `http://localhost:8001` (EC2 내부) — Mosquitto MQTT + HTTP 8001 외부 노출 |
| MongoDB | `aura` DB (batches / inventory_events / scan_sessions / alerts / scan_items / zone_access_events / detection_metrics / motion_logs / scan_logs / calibrations) |
| MySQL | `aura` 스키마 (customers / regions / sites / zones / sections / plotters / skus / users / capacity_settings / camera_roi_mappings / monthly_consumption / kpi_snapshots / image_assets / refill_requests) |
| Mosquitto MQTT 브로커 | `k14s302.p.ssafy.io:1883` (s302 / 1, allow_anonymous=true) |
| SSS (분석 서버) | `http://paymentinapp.iptime.org:9000` (enterprise) |

## 2. 시연 사용자 (Personas)

| 계정 | 권한 | 용도 |
|---|---|---|
| `admin` / `admin` | `super_admin` | 전체 권한. 시연 진행자. |
| `ops_manager_001` | `ops_manager` | site 단위 운영자 화면 |
| `field_001` | `field_manager` | zone 한정 권한 (zone-A 전용) |

## 3. 시연 SKU

### 3-1. 실제 박스 SKU (라이브 스캔에 사용할 물리적 박스)

2026-05-20 초기 스캔 중 SSS가 인식한 바코드를 운영자가 정식 SKU로 등록.
모든 박스는 `site-001 / zone-A / section_id=1`에 `standard_qty=4`로 배치 — 알림 흐름 시연용.

| sku_id | 약품명 (KO / EN) | 바코드 | 적정재고 | 시연 용도 |
|---|---|---|---|---|
| `tmp-20763000001136` | 타이레놀 500mg / Tylenol 500mg | `20763000001136` | 4 | 메인 시연 박스 — 출고·보충 |
| `tmp-20753000091136` | 판콜에이 / Pankol-A | `20753000091136` | 4 | 보조 시연 박스 |
| `tmp-20763000091136` | 게보린 / Geborin | `20763000091136` | 4 | 멀티 SKU 섹션 시연 |
| `tmp-20763000033617` | 훼스탈 플러스 / Festal Plus | `20763000033617` | 4 | FEFO 시연 (다중 expiry batch) |

> `tmp-` prefix는 `_map_sku` 자동 생성 흔적이지만 운영자가 수동 등록 후 `is_temp=FALSE`로 정식 등록. sku_id 자체는 그대로 두어 `batches`·`inventory_events`의 참조 정합 유지.

### 3-2. 시드 SKU (init-data.js / 02_data.sql — 18종)

대시보드·유통기한 페이지·analytics·물리 박스 불필요한 modal 시나리오용. `site-001` (한사랑종합병원)과 `site-002` (365약국 정자점)의 한글 처방약·OTC 18종.

## 4. 시연 직전 사전 세팅

매 시연 세션마다 1회 실행해서 시작 상태를 일관되게.

### 4-1. 박스 4개 `qty=4`로 복귀 (normal 상태)

```bash
MPASS=$(sudo grep '^MONGO_INITDB_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d= -f2)

sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MPASS" --authenticationDatabase admin --eval '
const demoIds = ["tmp-20763000001136","tmp-20753000091136","tmp-20763000091136","tmp-20763000033617"];
const today = new Date();
demoIds.forEach((id) => {
  db.batches.updateOne(
    { site_id:"site-001", sku_id: id },
    { $set: {
        site_id:"site-001",
        zone_id:"zone-A",
        section_id: 1,
        sku_id: id,
        total_qty: 4,
        fefo_status: "compliant",
        last_updated_at: today,
        batches: [{ batch_id: "batch-" + id + "-a",
                    expiry_date: "2026-08-20",
                    qty: 4,
                    registered_at: today,
                    source: "manual" }]
    }},
    { upsert: true }
  );
});
print("4개 박스 qty=4 reset 완료");
'
```

### 4-2. 잔여 pending stock 알림 close

```bash
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MPASS" --authenticationDatabase admin --eval '
const r = db.alerts.updateMany(
  { alert_type: { $in: ["stock_warning","stock_critical","out_of_stock","stock_overstock"] },
    status: "pending" },
  { $set: { status: "completed", completed_at: new Date() } }
);
print("닫은 알림: " + r.modifiedCount);
'
```

### 4-3. Redis stock-status 캐시 초기화 (새 정책으로 비교)

```bash
sudo docker exec -i redis redis-cli --scan --pattern "stock_status:*" \
  | xargs -r sudo docker exec -i redis redis-cli DEL
```

### 4-4. 알림 잡 1회 트리거 — baseline 동기화

```bash
TOKEN=$(curl -s -X POST https://k14s302.p.ssafy.io/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' | jq -r '.data.access_token')

curl -s -X POST https://k14s302.p.ssafy.io/api/v1/admin/alerts/trigger-stock \
  -H "Authorization: Bearer $TOKEN" | jq

# pending stock 알림 0건 확인
curl -s "https://k14s302.p.ssafy.io/api/v1/alerts?status=pending" \
  -H "Authorization: Bearer $TOKEN" | jq '.data.items | length'
```

## 5. 시연 시나리오

### 시나리오 A — 라이브 스캔 재고 알림 (메인, 약 3분)

**목표**: 실제 박스 제거 → SSS 자동 스캔 → BE reconcile → 즉시 알림 → 보충 → 알림 자동 해제까지 end-to-end 흐름 시연.

```
[Step 1] 대시보드 진입 (admin 로그인)
        Stock Watchlist 알림 없음.
        타이레놀 500mg / 판콜에이 / 게보린 / 훼스탈 플러스 모두 4/4 (normal).

[Step 2] 타이레놀 500mg 박스 1개를 section_id=1에서 물리적으로 꺼냄.
        AI 카메라(121.178.98.106)가 사람 감지 → PLOTTER_EXIT 이벤트 발행.
        DCA가 scan-queue를 큐잉 → goto_sec → snap → SSS analyze_overview 호출.
        SSS 응답: next_action=SECTION_FINISH + confirmed_items.

[Step 3] BE가 POST /api/v1/internal/scan/result 수신.
        process_scan_result → _reconcile_section → batches.total_qty: 4 → 3.
        asyncio.create_task(check_stock_alerts)를 백그라운드로 발사.

[Step 4] BE 알림 잡 실행 (~0.3초):
        _classify_stock(3, 4) = "watch"
        prev=normal → _should_alert_stock=True
        alerts.insert_one({ alert_type: "stock_warning",
                            target: { sku_id, display_name, current_qty:3, standard_qty:4 } })

[Step 5] FE Stock Watchlist에 즉시 반영 — MongoDB change stream + socket.io.
        "타이레놀 500mg — 재고 부족 (현재 3/4)" 카드가 severity와 함께 노출.

[Step 6] 보충: 박스를 다시 넣음 (v2 primary). v1 본 문서 시점에는 Inbound modal로 qty +1 등록도 옵션이었으나
        v2에선 SSS scan이 새 박스 expiry까지 자동 등록 → 수동 modal은 fallback (SSS 다운 시).
        BE: 새 스캔 (auto) 또는 POST /api/v1/inventory/inbound (manual fallback).
        batches.total_qty: 3 → 4 → check_stock_alerts → _should_close_alert(watch, normal)=True
        alerts.updateMany({ status: "pending" } → { status: "completed" }).

[Step 7] FE Stock Watchlist에서 카드 자동 제거.
```

### 시나리오 B — 수동 Adjust Stock modal (약 2분, SSS 미가용 시 백업)

**목표**: 물리적 스캔 없이 Adjust Stock modal로 동일한 알림 흐름 시연.

```
[Step 1] 재고 페이지 → sku-001 (아목시실린 250mg).
        Adjust Stock modal 열기.
        adjusted_qty = 3 (또는 capacity * 0.95 미만), 사유 입력 후 제출.

[Step 2] BE POST /api/v1/inventory/manual이 asyncio.create_task(check_stock_alerts) 발사.
        시나리오 A의 Step 4 이후와 동일.

[Step 3] Inbound modal: qty=1 추가 + expiry_date 입력 → 제출.
        BE POST /api/v1/inventory/inbound → 알림 자동 close.
```

### 시나리오 C — 유통기한 추적 & FEFO (약 2분)

**목표**: 18 시드 SKU로 유통기한 페이지(validity) 시연.

```
[Step 1] /validity (유통기한 추적) 페이지 진입.
[Step 2] 상단 chip에 카운트 노출: 만료 / 임박(≤7일) / 주의(≤30일) / 정상.
        sku-013 (후시딘 연고) — 이미 만료 (시드: expiry_date=expiryDays(-5)).
        sku-012 (베타딘 소독액) — 주의 (시드: expiry_date=expiryDays(20)).
        sku-001 (아목시실린 250mg) — 임박/정상 (시드: expiry(3), 약 90일).
[Step 3] 필터 status=warning → sku-012 외 30일 이내 batch 목록 표시.
[Step 4] sku-004 (아스피린 500mg) — fefo_status=violated 시드.
        /expiry/fefo/violations 에서 위반 항목으로 노출.
```

### 시나리오 D — 섹션 상세 & 멀티 SKU 섹션 (약 1분)

**목표**: 한 섹션에 여러 SKU가 동시 진열되는 케이스 시연.

```
[Step 1] zone 보기 → zone-D → section_id=10.
        해당 섹션이 sku-014, sku-015, sku-016을 동시에 보유.
[Step 2] 섹션 상세 페이지에서 SKU별 분해, 전체 capacity_rate, 직전 scan summary 노출.
```

### 시나리오 E — 멀티 섹션 scan queue + 자동 종료 정책 (약 1분)

**목표**: DCA가 `sections=[1, 2]`를 받아도 첫 섹션만 처리하고, SSS가 비정상 응답을 반복하면 자동 종료하는 정책 시연.

```
[Step 1] AI가 POST /scan-queue를 sections=[1, 2]로 발행.
[Step 2] DCA 로그: "sections=[1, 2] — 첫 섹션만 이동. 나머지는 SSS/AI 서버 주도".
        section_id=1을 처리 → SECTION_FINISH.
[Step 3] (선택) AI가 후속 /scan-queue로 section_id=2 요청.

비고: non-finish next_action 가드 (hotfix/be `fe0da3b`).
SSS가 같은 섹션에서 SECTION_FINISH 외 next_action(MOVE_* 등)을 2회 누적 반환하면
DCA가 강제 SECTION_FINISH + status="aborted" 발화 → 시연 시간 지연 방지.
"finished"(정상 종료) / "error"(실패)와 명확히 구분되는 "의도된 자동 종료" 시그널.
```

## 6. 시연 중 검증 명령

```bash
# 박스 4개 현재 qty
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MPASS" --authenticationDatabase admin --eval '
const demoIds = ["tmp-20763000001136","tmp-20753000091136","tmp-20763000091136","tmp-20763000033617"];
demoIds.forEach(id => {
  const d = db.batches.findOne({ sku_id: id });
  print(id + " → total_qty: " + (d ? d.total_qty : "doc 없음"));
});
'

# pending 알림 실시간
sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MPASS" --authenticationDatabase admin --eval '
db.alerts.find({ status: "pending" }).sort({ created_at: -1 }).limit(5)
  .forEach(d => print(d.alert_type + " | " +
                       (d.target?.display_name || d.target?.sku_id) +
                       " | " + d.message));
'

# 라이브 스캔 중 MQTT plotter topic 스트림
sudo docker exec -it mosquitto mosquitto_sub -h localhost -p 1883 -t 'plotter/#' -v

# backend 로그
sudo docker logs -f --tail 50 backend

# DCA 로그
sudo docker logs -f --tail 50 device_control
```

## 7. 트러블슈팅

| 증상 | 원인 추정 | 복구 방법 |
|---|---|---|
| `/expiry/batches`가 빈 배열 | Mongo 데이터의 `expiry_date` 누락 | `init-data.js` 재시드 (drop + insertMany) |
| `/inventory/stock` 500 | `sku_id` / `section_id` / `zone_id` null인 doc | 이미 방어 적용 (`hotfix/be c5d6b72`). backend 로그의 warning row 확인 |
| DCA 로그에 `unknown next_action=...` | SSS가 미정의 액션 반환 | `fe0da3b` 가드가 2회 누적 시 abort 처리. SSS 명세는 `docs/api/sss/external_api.md` |
| FE에 mojibake ("ê´€ë¦¬ìž") | MySQL 시드가 latin-1 charset으로 적재 | `02_data.sql`을 `mysql --default-character-set=utf8mb4`로 재실행 — `docs/plan/mysql_utf8mb4_reseed_runbook.md` |
| Jetson `goto_xy` / `snap` timeout | Jetson 측 네트워크 또는 ROS 노드 다운 | `mosquitto_sub`으로 `plotter/cmd`·`plotter/res` 확인. `plotter/res` 미도착이면 임베디드팀 협조 |
| qty 감소 후 알림 미발생 | 알림 잡이 트리거되지 않음 | `POST /api/v1/admin/alerts/trigger-stock` (admin 디버그) 또는 daily 00:05 UTC cron 대기 |
| 보충 후 알림 자동 close 안 됨 | Redis 상태 캐시가 옛 값 유지 | `stock_status:*` 키 flush 후 알림 잡 재트리거 |

## 8. 시연 당일 체크리스트

시연 당일 오전에 순서대로 실행:

1. ☐ GitLab에서 `hotfix/be` → `master` MR 머지
2. ☐ Mattermost에서 Jenkins 빌드 성공 확인
3. ☐ `sudo docker compose -f /home/ubuntu/app/docker-compose.yml up -d --force-recreate device_control backend`
4. ☐ `device_control` 부팅 로그에 enterprise SSS URL 노출 확인
5. ☐ **§4 사전 세팅** 전체 실행 (박스 reset, 알림 close, Redis flush, 알림 잡 trigger)
6. ☐ `/inventory/stock`, `/expiry/batches`, `/alerts` 응답 200 + 데이터 정상
7. ☐ Mosquitto sub로 `plotter/cmd` ↔ `plotter/res` round-trip 정상
8. ☐ 시크릿 모드 브라우저로 시나리오 A 1회 리허설
9. ☐ 시연 중 보조 터미널에 `sudo docker logs -f device_control`, `mosquitto_sub` 유지

## 9. 용어 정리

- **SSS** — Section Scan Server (외부 분석 API, `paymentinapp.iptime.org:9000`)
- **DCA** — Device Control API (온프레미스 FastAPI, port 8001)
- **PLOTTER_ENTER / PLOTTER_EXIT** — AI 카메라의 사람 감지 이벤트
- **goto_sec / snap / homing** — Jetson MQTT 액션 (`docs/api/mqtt/protocol.md`)
- **batches** — MongoDB 컬렉션. (site, zone, section, sku) 단위 doc 안에 expiry_date별 batch 배열
- **inventory_events** — MongoDB 컬렉션. picking / replenishment delta 단위로 기록
- **alerts** — MongoDB 컬렉션. `pending` → `in_process` → `completed` 라이프사이클
- **FEFO** — First-Expired-First-Out, 만료 빠른 batch 우선 출고 (ADR-013, ADR-044)
- **is_initial_scan** — `sections.last_scanned_at IS NULL` 시 batches 초기화만, inventory_events 미생성 (ADR-042)

## 10. 관련 문서

- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — SSS 컨트랙트
- [`docs/api/mqtt/protocol.md`](../api/mqtt/protocol.md) — Jetson MQTT 규약
- [`docs/api/dca/http_api.md`](../api/dca/http_api.md) — DCA HTTP endpoints
- [`docs/adr/adr_012_alert_send_conditions.md`](../adr/adr_012_alert_send_conditions.md) — 알림 발송 정책 (2026-05-20 watch 알림 + auto-close 갱신)
- [`docs/adr/adr_039_sss_integration_strategy.md`](../adr/adr_039_sss_integration_strategy.md) — enterprise SSS + DCA 주도 루프
- [`docs/adr/adr_041_inventory_absolute_value.md`](../adr/adr_041_inventory_absolute_value.md) — 절대값 reconcile
- [`docs/adr/adr_042_initial_scan_policy.md`](../adr/adr_042_initial_scan_policy.md) — `last_scanned_at IS NULL` 분기
- [`docs/plan/mysql_utf8mb4_reseed_runbook.md`](../plan/mysql_utf8mb4_reseed_runbook.md) — MySQL 한글 charset 복구
